import sys, unittest, tempfile, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))

class HiddenPhysicsTests(unittest.TestCase):
    def test_custom_families_are_not_old_mechanisms(self):
        from causaveri037.physics import FAMILIES
        self.assertGreaterEqual(len(FAMILIES),3)
        self.assertFalse(set(FAMILIES) & {'alternating_latch','cross_gate_latch','epoch_reset',
            'refractory_wait','pulse_window','cross_gate_negative'})
    def test_heldout_parameters_are_deterministic_and_not_exposed(self):
        from causaveri037.physics import rule_config
        self.assertEqual(rule_config('cooldown_hazard',44),rule_config('cooldown_hazard',44))
        self.assertNotEqual(rule_config('cooldown_hazard',44),rule_config('cooldown_hazard',45))
    def test_no_hidden_family_or_config_in_policy_inputs(self):
        from causaveri037.native import run_episode
        import inspect
        s=inspect.signature(run_episode)
        self.assertNotIn('hidden_config',s.parameters)
    def test_blocked_toggle_translates_to_native_wait_but_non_toggle_unchanged(self):
        from causaveri037.physics import NewChallengeKernel
        class Fake:
            def __init__(self):
                self.steps=0;self.calls=[]
                self.env=type('E',(),{'unwrapped':type('U',(),{'agent_pos':(1,2),'agent_dir':0})()})()
            def step(self,action):self.calls.append(action);self.steps+=1;return action
        f=Fake();geom=type('G',(),{'stance':{'short':(1,2,0),'detour':(2,2,0)}})()
        w=NewChallengeKernel(f,geom,'cooldown_hazard',31)
        self.assertEqual(w.step(2),2)
        self.assertEqual(w.step(5),6)
        self.assertEqual(f.calls,[2,6])
    def test_wait_duration_can_change_second_probe(self):
        from causaveri037.physics import NewChallengeKernel
        class Fake:
            def __init__(self):
                self.steps=0;self.calls=[]
                self.env=type('E',(),{'unwrapped':type('U',(),{'agent_pos':(1,2),'agent_dir':0})()})()
            def step(self,action):self.steps+=1;self.calls.append(action);return action
        geom=type('G',(),{'stance':{'short':(1,2,0),'detour':(2,2,0)}})()
        immediate=NewChallengeKernel(Fake(),geom,'cooldown_hazard',31)
        delayed=NewChallengeKernel(Fake(),geom,'cooldown_hazard',31)
        immediate.step(5);delayed.step(5)
        direct=immediate.step(5)
        for _ in range(8):delayed.step(6)
        waited=delayed.step(5)
        self.assertEqual(direct,6);self.assertEqual(waited,5)

class VisualAttributionTests(unittest.TestCase):
    def test_qwen_only_invalid_action_is_not_replaced_with_oracle(self):
        from causaveri037.visual import decide_step
        self.assertEqual(decide_step({'valid':False},0,False,False)['action'],6)
    def test_image_collision_recovery_is_hybrid_only(self):
        from causaveri037.visual import decide_step
        a=decide_step({'valid':True,'action':2},3,True,True)
        self.assertNotEqual(a['action'],2)
        self.assertTrue(a['override'])
        b=decide_step({'valid':True,'action':2},3,False,True)
        self.assertEqual(b['action'],2)
        self.assertFalse(b['override'])
    def test_qwen_visual_wall_veto_is_real_attributed_override(self):
        from causaveri037.visual import grounded_gate
        action,used=grounded_gate(2,{'valid':True,'front_type':'wall'})
        self.assertNotEqual(action,2);self.assertTrue(used)
    def test_qwen_uncertain_is_not_false_visual_ground_truth(self):
        from causaveri037.visual import grounded_gate
        self.assertEqual(grounded_gate(2,{'valid':False,'front_type':'wall'}),(2,False))

class ScienceAuditTests(unittest.TestCase):
    def test_scientific_gate_requires_heuristic_and_generic(self):
        from causaveri037.gates import decide
        x=decide({'generic42':[-2,-.1],'heuristic':[-.1,.1],'frozen42':[-1,-.5]},False,False,False)
        self.assertFalse(x['better_than_both_generic_and_heuristic'])
        self.assertFalse(x['all_supported'])
    def test_external_dataset_provenance_cannot_be_auto_verified(self):
        from causaveri037.gates import decide
        x=decide({'generic42':[-2,-.1],'heuristic':[-1,-.5],'frozen42':[-1,-.5]},True,False,True)
        self.assertFalse(x['all_supported'])
    def test_uncertainty_bands_require_three_independent_repeats(self):
        from causaveri037.gates import repeat_cluster_interval
        with self.assertRaises(ValueError):repeat_cluster_interval({0:[-1],1:[-2]})
    def test_scientific_no_go_when_no_external_data(self):
        from causaveri037.gates import decide
        x=decide({'generic42':[-2,-.1],'heuristic':[-3,-2],'frozen42':[-5,-1]},True,True,False)
        self.assertFalse(x['all_supported'])
    def test_no_manuscript_generation_in_runner(self):
        from pathlib import Path
        src=Path(__file__).resolve().parents[1]/'src'/'causaveri037'/'main.py'
        self.assertNotIn('MANUSCRIPT_V',src.read_text().upper())

if __name__=='__main__':unittest.main()

class PairedNativeIntegrationTests(unittest.TestCase):
    def test_primary_name_matches_audited_paired_summary_contract(self):
        from causaveri037.native import POLICIES
        self.assertEqual(POLICIES[0],'guarded')
        self.assertIn('generic42',POLICIES)
        self.assertIn('heuristic',POLICIES)

class ExistingStatisticsCompatibilityTests(unittest.TestCase):
    def test_new_native_arms_are_accepted_by_original_paired_bootstrap(self):
        from causaveri037.native import POLICIES
        from causaveri034.eval import paired_summary,aggregate_paired
        rows=[]
        for rep in range(3):
            for seed in (1,2):
                for arm in POLICIES:
                    rows.append({'repeat':rep,'family':'cooldown_hazard','seed':seed,
                        'policy':arm,'steps':12 if arm=='guarded' else 14,'success':1})
        paired=paired_summary(rows,POLICIES,110)
        x=aggregate_paired(paired,['cooldown_hazard'],POLICIES,100)
        self.assertEqual(len(paired),6)
        self.assertEqual(x['comparisons']['generic42']['cost_delta']['mean'],-2)
        self.assertEqual(x['comparisons']['heuristic']['cost_delta']['mean'],-2)

class RealInterventionProtocolFakePhysicsTest(unittest.TestCase):
    def test_cloned_world_treatment_and_negative_control_are_both_real_actions(self):
        import types
        from unittest.mock import patch
        from causaveri037.interventions import _one
        class Geometry:
            start=(1,2,0)
            stance={'short':(1,2,0),'detour':(2,2,0)}
            def path(self,*a):return []
        class FakeWorld:
            def __init__(self):
                self.steps=0;self.done=False;self._open=False
                self.env=types.SimpleNamespace(unwrapped=types.SimpleNamespace(agent_pos=(1,2),agent_dir=0))
            def public_front(self):return self._open
            def step(self,action):
                if action==5:self._open=True
                self.steps+=1
                return self._open
            def verify(self):return True
            def close(self):pass
        world=types.ModuleType('causaveri_finalval.world')
        world.layout=lambda *args,**kwargs:Geometry()
        world.profile=lambda *args,**kwargs:object()
        world.make_world=lambda *args,**kwargs:FakeWorld()
        agents=types.ModuleType('causaveri_finalval.agents')
        agents.odometry=lambda pos,*args:pos
        agents.opened_by_observation=lambda before,after:int(not before and bool(after))
        finalval=types.ModuleType('causaveri_finalval')
        finalval.world=world
        with patch.dict(sys.modules,{
            'causaveri_finalval':finalval,'causaveri_finalval.world':world,
            'causaveri_finalval.agents':agents}):
            first=_one(371, 'cooldown_hazard',0)
            delayed=_one(371,'cooldown_hazard',8)
            negative=_one(371,'cross_probe',8)
        self.assertEqual((first['opened'],delayed['opened'],negative['opened']),(0,1,0))
        self.assertEqual(delayed['elapsed_actions']-first['elapsed_actions'],8)

class ImageOnlyControllerIntegrationTests(unittest.TestCase):
    def test_real_control_loop_attributes_collision_overrides_without_oracle(self):
        import types
        from unittest.mock import patch
        from causaveri037.visual import qwen_episode
        class FakeEnv:
            def __init__(self):self.count=0
            def reset(self,seed):return {'mission':'reach a ball'},{}
            def step(self,action):
                self.count+=1
                return ({'mission':'reach a ball'},0.0,False,self.count>=7,{})
            def close(self):pass
        class FakeRGB:
            def tobytes(self):return b'unchanged_pixel_bytes'
        class FakeClient:
            def decide_action(self,*a):return {'valid':True,'action':2}
        runner=types.ModuleType('causaveri_nav007.runner');runner.make_env=lambda _:FakeEnv()
        integration=types.ModuleType('causaveri_nav006.integration')
        integration.render_public_rgb=lambda *a:FakeRGB()
        nav7=types.ModuleType('causaveri_nav007');nav7.runner=runner
        nav6=types.ModuleType('causaveri_nav006');nav6.integration=integration
        with tempfile.TemporaryDirectory() as tmp,patch.dict(sys.modules,{
            'causaveri_nav007':nav7,'causaveri_nav007.runner':runner,
            'causaveri_nav006':nav6,'causaveri_nav006.integration':integration}):
            raw=qwen_episode('toy',1,FakeClient(),Path(tmp)/'raw',steps=7,guard=False)
            guarded=qwen_episode('toy',1,FakeClient(),Path(tmp)/'hybrid',steps=7,guard=True)
        self.assertEqual(raw['safety_overrides'],0)
        self.assertGreater(guarded['safety_overrides'],0)
        self.assertTrue(raw['raw_qwen_only'])
        self.assertFalse(guarded['raw_qwen_only'])

class MixedReportSchemaTests(unittest.TestCase):
    def test_hybrid_and_qwen_rows_preserve_distinct_columns_in_one_csv(self):
        import csv
        from causaveri037.visual import write_mixed_csv
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'mixed.csv'
            write_mixed_csv(path,[
                {'controller':'template','success':1,'qwen_semantic_calls':0},
                {'controller':'raw','success':0,'qwen_action_calls':4,'safety_overrides':0},
                {'controller':'hybrid','success':1,'qwen_action_calls':4,'safety_overrides':2}])
            with path.open(newline='',encoding='utf8') as f:rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),3)
        self.assertEqual(rows[1]['qwen_action_calls'],'4')
        self.assertEqual(rows[2]['safety_overrides'],'2')
        self.assertEqual(rows[0]['qwen_action_calls'],'')

class ResumableWholeRunnerTests(unittest.TestCase):
    def test_complete_offline_run_honestly_reports_no_go_and_reuses_evidence(self):
        from argparse import Namespace
        from unittest.mock import patch
        import causaveri037.main as app
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            args=Namespace(project=str(root),mode='external',resume_run='',
                repeats=5,seeds=2,budget=110,bootstrap=110,babyai_seeds=1,
                intervention_seeds=2,rgb_train=1,qwen_seeds=1,qwen_steps=5,
                vlm_timeout=7,enable_qwen=False,auto_start_qwen=False,
                external_dataset='')
            source=[{'repeat':i} for i in range(5)]
            from causaveri036.main import TRAINING_SHA
            with patch.object(app,'reference',return_value=(source,TRAINING_SHA)),\
                 patch('causaveri037.fairness.audit',return_value={'completed':True,
                       'published_benchmark_fairness_demonstrated':False}),\
                 patch('causaveri035.main.external_evaluation',return_value={
                       'completed':True,'state':'NOT_EVALUATED',
                       'independent_sources_verified':False}):
                self.assertEqual(app.run(args),0)
                out=next((root/'validation_037'/'runs').iterdir())
                initial=(out/'MASTER037_STATUS.json').read_bytes()
                record=json.loads(initial)
                self.assertTrue(record['execution_complete'])
                self.assertFalse(record['all_objectives_supported'])
                self.assertEqual(record['scientific_verdict'],'NO_GO_FOR_ALL_ORIGINAL_CLAIMS')
                first_evidence=record['stages']['external'].copy()
                args.resume_run=str(out)
                self.assertEqual(app.run(args),0)
                second=json.loads((out/'MASTER037_STATUS.json').read_text())
                self.assertEqual(second['stages']['external'],first_evidence)
                self.assertFalse(list(out.glob('*MANUSCRIPT*')))
                args.enable_qwen=True
                with self.assertRaises(ValueError):app.run(args)
                args.enable_qwen=False
                args.seeds=3
                with self.assertRaises(ValueError):app.run(args)
