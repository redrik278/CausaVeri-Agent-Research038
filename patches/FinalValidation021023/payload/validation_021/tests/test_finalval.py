import importlib.util,json,tempfile,unittest,copy
from pathlib import Path
from causaveri_finalval.world import (GATES,FAMILIES,Geometry,layout,profile,training_profile,make_world,hunit)
from causaveri_finalval.agents import (POLICIES,init_models,TabularRL,choose,odometry,opened_by_observation)
from causaveri_finalval.experiment import (play,train,model_for,compare,compare_baby,run,parse)

class FinalValidationTests(unittest.TestCase):
    def test_heldout_layouts_are_other_than_train(self):
        tr={ (layout(s,False).short_y,layout(s,False).detour_y) for s in range(100)}
        te={ (layout(s,True).short_y,layout(s,True).detour_y) for s in range(100)}
        self.assertFalse(tr&te)

    def test_pairwise_public_layout_nav(self):
        for s in range(100):
            g=layout(s,True)
            for gate in GATES:
                p=g.path(g.start,g.stance[gate],set())
                self.assertTrue(p)
                f=g.finish_path(g.stance[gate],{gate},False)
                self.assertTrue(f)

    def test_reject_hidden_family(self):
        with self.assertRaises(ValueError):profile(1,'invented')

    def test_paint_only_changes_visual_not_hidden(self):
        for s in range(50):
            self.assertEqual(profile(s,'paint_original'),profile(s,'paint_flip'))

    def test_stochastic_potential_outcomes_deterministic(self):
        self.assertEqual(hunit('potential',100,'short',5),hunit('potential',100,'short',5))
        self.assertNotEqual(hunit('potential',100,'short',5),hunit('potential',101,'short',5))

    def test_attempt_gate_heldout_threshold(self):
        p={'short':('attempt',5),'detour':('attempt',0)}
        g=Geometry(3,4,3)
        w=make_world('abstract',1,g,p,100)
        try:
            for i in range(5):self.assertFalse(w.permits('short',i))
            self.assertTrue(w.permits('short',6))
        finally:w.close()

    def test_cooldown_requires_elapsed_time_since_attempt(self):
        g=Geometry(3,4,3)
        w=make_world('abstract',1,g,{'short':('cooldown',3),'detour':('attempt',0)},100)
        try:
            self.assertFalse(w.permits('short',2))
            self.assertFalse(w.permits('short',4))
            self.assertTrue(w.permits('short',7))
        finally:w.close()

    def test_training_equal_shared_parameter_counts(self):
        m=init_models(1,.55)
        self.assertEqual(m['structured'].parameters,m['generic'].parameters)
        self.assertEqual(m['structured'].parameters,6)

    def test_frozen_uses_pretrained_copy(self):
        m=init_models(1,.55)
        m['structured'].update('short',0,0,0)
        v=model_for('structured_frozen',m)
        self.assertEqual(m['structured'].logits,v.logits)
        v.update('short',1,2,1)
        self.assertEqual(m['structured'].logits,v.logits)

    def test_tabular_q_td(self):
        q=TabularRL(1)
        q.update((0,0,0,0),'short',1,(1,0,0,0),True)
        self.assertGreater(q.q[(0,0,0,0)][0],0)
        self.assertEqual(q.planning_updates,0)

    def test_dyna_replays_same_real_records(self):
        d=TabularRL(1,True,planning_steps=8)
        d.update((0,0,0,0),'short',1,(1,0,0,0),True)
        self.assertEqual(d.real_updates,1)
        self.assertEqual(d.planning_updates,8)

    def test_odometry_uses_only_actions_public_map(self):
        g=Geometry(3,4,3)
        p=g.start
        p=odometry(p,2,g,set())
        self.assertEqual(p,g.stance['short'])
        self.assertFalse(opened_by_observation((4,1,1),(4,1,1)))
        self.assertTrue(opened_by_observation((4,1,1),(4,1,0)))

    def test_emulator_native_minigrid_success_babyai_success(self):
        g=Geometry(3,4,3)
        p={'short':('attempt',0),'detour':('attempt',0)}
        for babyai in (False,True):
            a,t=play('abstract',12,g,p,'retry_heuristic',None,110,babyai=babyai)
            self.assertEqual(a['success'],1)
            self.assertTrue(a['odometry_correct'])

    def test_every_policy_in_heldout_families(self):
        g=layout(42000000,True)
        for family in FAMILIES:
            for p in POLICIES:
                m=model_for(p,init_models(1,.55))
                a,_=play('abstract',42000000,g,profile(42000000,family),p,m,110)
                self.assertIn(a['success'],(0,1))
                self.assertLessEqual(a['steps'],110)

    def test_training_split_and_weights_preserved(self):
        m,s=train('abstract',1,3,110,.55)
        self.assertGreater(s['train_records'],0)
        q=model_for('structured',m)
        self.assertEqual(q.logits,m['structured'].logits)
        q.update('short',0,0,0)
        self.assertNotEqual(q.logits,m['structured'].logits)

    def test_paint_neg_control_native_vis_variation(self):
        g=layout(42000000,True)
        p=profile(42000000,'paint_original')
        for name in POLICIES:
            models=init_models(3,.55)
            a,_=play('abstract',42000000,g,p,name,model_for(name,models),110,paint=False)
            b,_=play('abstract',42000000,g,p,name,model_for(name,models),110,paint=True)
            self.assertEqual((a['steps'],a['success']),(b['steps'],b['success']))

    def test_aggregate_report_and_no_go(self):
        with tempfile.TemporaryDirectory() as td:
            args=parse(['--project-root',td,'--engine','abstract','--run-id','unitfinal',
                '--repeats','3','--seeds','2','--train-episodes','3',
                '--babyai-seeds','1','--bootstrap','100','--traces','0'])
            out=run(args)
            status=json.loads((out/'FINAL023_STATUS.json').read_text())
            self.assertTrue(status['completed_021'] and status['completed_022'] and status['completed_023'])
            self.assertTrue(status['paint_invariance'])
            self.assertFalse(status['ready_for_q1_submission'])
            self.assertEqual(status['minigrid_episodes'],3*2*7*7)
            self.assertEqual(status['babyai_episodes'],3*1*3*7)
            self.assertTrue((out/'TRANSFER022_LEARNED_WEIGHTS.json').exists())
            self.assertTrue((out/'BASELINES023_REPORT.md').exists())

    @unittest.skipUnless(importlib.util.find_spec('gymnasium') and importlib.util.find_spec('minigrid'),
        'Live MiniGrid not installed here; installer MUST run this test on Windows')
    def test_native_minigrid_and_babyai_real_rewards_verifier(self):
        g=Geometry(3,4,3)
        p={'short':('attempt',0),'detour':('attempt',0)}
        for babyai in (False,True):
            row,_=play('minigrid',222,g,p,'retry_heuristic',None,110,babyai=babyai)
            self.assertEqual(row['success'],1,'native verifier rejected planned route')
            self.assertTrue(row['odometry_correct'])
            self.assertEqual(row['identity_violations'],0)
            if babyai:self.assertEqual(row['babyai_verifier_native'],1)

if __name__=='__main__':unittest.main()
