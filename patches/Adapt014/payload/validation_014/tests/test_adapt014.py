"""No GPU or MiniGrid needed for core controls; live BabyAI is tested on Windows."""
import json, tempfile, unittest
from pathlib import Path
from causaveri_adapt014.adapter import EqualCapacityAdapter,ROUTE_CELLS,DOOR_CELLS,route_key,babyai_key
from causaveri_adapt014.experiment import run_episode, common_history, compute_pairs, cluster_ci, run, parse
from causaveri_adapt014.babyai_transfer import infer_public_toggle_effect,model_for,context_from_agent
from causaveri_decision013.models import training_data

class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.train=[(k,(int(i%3==0))) for i,k in enumerate(ROUTE_CELLS)]*3
    def test_parameter_counts_identical(self):
        a=EqualCapacityAdapter(ROUTE_CELLS,self.train,'local')
        b=EqualCapacityAdapter(ROUTE_CELLS,self.train,'diffuse')
        self.assertEqual(a.n_parameters,b.n_parameters)
        self.assertEqual(a.n_parameters,12)
    def test_initial_predictions_same_all_cells(self):
        a=EqualCapacityAdapter(ROUTE_CELLS,self.train,'local')
        b=EqualCapacityAdapter(ROUTE_CELLS,self.train,'diffuse')
        for k in ROUTE_CELLS:self.assertEqual(a.predict(k),b.predict(k))
    def test_both_receive_single_public_update(self):
        a=EqualCapacityAdapter(ROUTE_CELLS,self.train,'local')
        b=EqualCapacityAdapter(ROUTE_CELLS,self.train,'diffuse')
        a.update(ROUTE_CELLS[0],0);b.update(ROUTE_CELLS[0],0)
        self.assertEqual(a.updates,1);self.assertEqual(b.updates,1)
        self.assertNotEqual(a.predict(ROUTE_CELLS[0]),b.predict(ROUTE_CELLS[0]))
    def test_no_hidden_fallback(self):
        a=EqualCapacityAdapter(ROUTE_CELLS,self.train)
        with self.assertRaises(ValueError):a.predict(('short','gold','low'))
    def test_invalid_feedback_rejected(self):
        a=EqualCapacityAdapter(ROUTE_CELLS,self.train)
        with self.assertRaises(ValueError):a.update(ROUTE_CELLS[0],2)
    def test_frozen_model_no_update(self):
        a=EqualCapacityAdapter(ROUTE_CELLS,self.train,'local',online=False)
        p=a.predict(ROUTE_CELLS[0]);a.update(ROUTE_CELLS[0],0)
        self.assertEqual(a.predict(ROUTE_CELLS[0]),p)
        self.assertEqual(a.updates,0)
    def test_synthetic_common_history_exists(self):
        train=training_data(120,121212)
        rows=common_history(456456,'long_jam',train,40,.38)
        self.assertEqual(len(rows),8)
        self.assertTrue(any(x['after_mechanism_shift'] for x in rows))
    def test_synthetic_episode_done(self):
        train=training_data(120,121212)
        row,tr=run_episode(1234,'long_jam','module_local',train,40,.38,trace=True)
        self.assertEqual(len(tr),8)
        self.assertEqual(row['model_params'],12)
    def test_cluster_ci_and_pairs(self):
        records=[]
        for rep in (0,1):
          for fam in ('short_jam','long_jam','load_penalty','paint_flip_only'):
           for pol in ('module_local','capacity_matched_diffuse','module_frozen'):
            records.append({'repeat':rep,'family':fam,'seed':100+rep,'policy':pol,
                            'success':1,'cost':30,'first_action':'short'})
        r=compute_pairs(records,100)
        self.assertEqual(r['primary']['success_difference'],0)
        self.assertEqual(r['primary']['matched_instances'],6)
    def test_end_to_end_synthetic(self):
        with tempfile.TemporaryDirectory() as p:
            a=parse(['--output-dir',p+'/run','--repeats','2','--seeds','5',
                     '--train','120','--screen-trials','120','--bootstrap','100',
                     '--trace-per-family','0'])
            status=run(a)
            self.assertEqual(status['policy_episodes'],2*5*4*6)
            self.assertEqual(status['module_parameter_count'],status['diffuse_parameter_count'])
            self.assertTrue((Path(p)/'run'/'DECISION014_REPORT.md').exists())
    def test_public_visual_effect(self):
        self.assertEqual(infer_public_toggle_effect((4,2,1),(4,2,0)),1)
        self.assertEqual(infer_public_toggle_effect((4,2,2),(4,2,2)),0)
        self.assertEqual(infer_public_toggle_effect((3,0,0),(3,0,0)),0)
    def test_babyai_model_capacity(self):
        train=[((2,1),1),((2,1),0),((1,0),0)]
        a=model_for('module_local_rgb',train,.38)
        b=model_for('capacity_matched_diffuse_rgb',train,.38)
        self.assertEqual(a.n_parameters,b.n_parameters)
        self.assertEqual(a.n_parameters,6)
    def test_front_context_from_public_agent_only(self):
        class Tile:typ=4;state=2;color=2
        class Belief:carrying_key=True
        class Memory:belief=Belief()
        class Agent:memory=Memory()
        Agent.memory.belief.front=lambda :Tile()
        self.assertEqual(context_from_agent(Agent()),(2,1))

if __name__=='__main__':unittest.main()
