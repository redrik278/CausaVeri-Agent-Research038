import csv,json,sys,tempfile,unittest,shutil
from pathlib import Path
from argparse import Namespace
from causaveri_prepub.lab import (START,STANCE,GATE_POS,WALLS,REGIMES,
    FakeEngine,MiniGridEngine,plan_path,goal_path,hidden_delays,public_context)
from causaveri_prepub.models import (KEYS,FeedbackModel,train_records,key,make_model)
from causaveri_prepub.runner import (run_episode,run,common_feedback,cluster_ci,
    choose_gate,PRIMARY,POLICIES)

class PrepubTests(unittest.TestCase):
    def test_disjoint_source_of_public_context(self):
        for regime in REGIMES:
            ctx=public_context(123,regime)
            self.assertEqual(set(ctx),{'material','load','paint'})
            self.assertNotIn('lag',ctx)

    def test_paint_only_changes_nuisance(self):
        original=public_context(123,'short_jam')
        flipped=public_context(123,'paint_flip_only')
        self.assertEqual(original['material'],flipped['material'])
        self.assertEqual(original['load'],flipped['load'])
        self.assertNotEqual(original['paint'],flipped['paint'])

    def test_gate_map_has_two_valid_routes(self):
        self.assertEqual(len(GATE_POS),2)
        for gate,stance in STANCE.items():
            self.assertTrue(plan_path(START,stance,set()))
            self.assertTrue(goal_path(stance,{gate}))

    def test_paths_never_walk_through_closed_gates(self):
        path=plan_path(START,STANCE['detour'],set())
        env=FakeEngine(123,'paint_flip_only',80,public_context(123,'paint_flip_only'))
        for act in path:env.step(act)
        self.assertEqual(env.state,STANCE['detour'])
        self.assertEqual(env.opened,set())

    def test_modular_and_diffuse_equal_initial_predictions_capacity(self):
        d=train_records(20,8)
        a=FeedbackModel(d,'local');b=FeedbackModel(d,'diffuse')
        self.assertEqual(a.parameters,b.parameters)
        self.assertEqual(a.parameters,12)
        for k in KEYS:self.assertAlmostEqual(a.predict(k),b.predict(k))

    def test_update_mass_local_vs_diffuse(self):
        d=train_records(20,8)
        a=FeedbackModel(d,'local');b=FeedbackModel(d,'diffuse')
        k=KEYS[0];old={q:a.predict(q) for q in KEYS}
        a.update(k,0);b.update(k,0)
        self.assertEqual(a.updates,b.updates)
        changed_local=[q for q in KEYS if abs(a.predict(q)-old[q])>1e-9]
        changed_diff=[q for q in KEYS if abs(b.predict(q)-old[q])>1e-9]
        self.assertEqual(changed_local,[k]);self.assertGreater(len(changed_diff),1)

    def test_unknown_context_raises(self):
        m=FeedbackModel(train_records(3,4))
        with self.assertRaises(ValueError):m.predict(('short','purple','low'))

    def test_frozen_no_feedback(self):
        m=FeedbackModel(train_records(4,3),frozen=True)
        x=m.predict(KEYS[0]);m.update(KEYS[0],0)
        self.assertEqual(m.updates,0);self.assertEqual(m.predict(KEYS[0]),x)

    def test_hidden_profile_never_appears_in_policy_input(self):
        ctx=public_context(124,'short_jam')
        hidden=hidden_delays(124,'short_jam',ctx)
        self.assertGreater(hidden['short'],0)
        data=train_records(4,4)
        m=FeedbackModel(data)
        # Nonoracle cannot see the profile and does not require it.
        choice,pr,cost=choose_gate(START,ctx,set(),{'short':0,'detour':0},'local',m)
        self.assertIn(choice,('short','detour'))
        with self.assertRaises(ValueError):choose_gate(START,ctx,set(),{'short':0,'detour':0},'oracle')

    def test_all_policy_episodes_run_abstract(self):
        d=train_records(5,31)
        for regime in REGIMES:
            for policy in POLICIES:
                row,trace=run_episode(95150000,regime,policy,d,45,.38,'abstract',True)
                self.assertIn(row['success'],(0,1))
                self.assertTrue(0<row['steps']<=45)
                self.assertEqual(row['verifier_identity_intact'],1)
                self.assertEqual(row['engine'],'abstract_debug_only')

    def test_common_histories_same_feedback(self):
        d=train_records(8,3)
        rows=common_feedback(95150007,'short_jam',d,.38)
        self.assertEqual(len(rows),8)
        self.assertTrue(all(0<=r['local_brier']<=1 for r in rows))

    def test_cluster_ci_n_repeats_guard(self):
        x=[{'repeat':0,'difference':.1}]
        self.assertEqual(cluster_ci(x,'difference',100),[None,None])

    def test_engine_rejects_invalid_action(self):
        e=FakeEngine(1,'short_jam',30,public_context(1,'short_jam'))
        with self.assertRaises(ValueError):e.step(22)

    def test_pipeline_creates_four_stages_and_no_ready_claim(self):
        with tempfile.TemporaryDirectory() as root:
            evidence_source=Path(__file__).resolve().parents[2]/'validation_018'/'evidence'
            shutil.copytree(evidence_source,Path(root)/'validation_018'/'evidence')
            args=Namespace(project_root=root,run_id='unit-regression',repeats=2,seeds=2,
                 train_per_cell=4,bootstrap=100,budget=45,rate=.38,babyai_seeds=0,
                 babyai_train_seeds=2,rgb_train=2,babyai_maxsteps=90,
                 traces_per_family=0,engine='abstract')
            self.assertEqual(run(args),0)
            s=json.loads((Path(root)/'validation_018/runs/unit-regression/PRESUBMISSION018_STATUS.json').read_text())
            self.assertTrue(s['completed']);self.assertFalse(s['ready_for_q1_submission'])
            self.assertFalse(s['conditions']['actual_minigrid_engine'])
            self.assertEqual(s['unique_settings'],16)
            self.assertEqual(s['policy_episodes'],16*len(POLICIES))
            self.assertTrue((Path(root)/'validation_015/runs/unit-regression/MECHANISM015_REPORT.md').exists())
            self.assertTrue((Path(root)/'validation_016/runs/unit-regression/TRANSFER016_REPORT.md').exists())
            self.assertTrue((Path(root)/'validation_017/runs/unit-regression/BASELINES017_REPORT.md').exists())
            with self.assertRaises(FileExistsError):run(args)

    @unittest.skipUnless('minigrid' in sys.modules or __import__('importlib').util.find_spec('minigrid'),
                         'Actual MiniGrid installed on Windows runner only')
    def test_actual_minigrid_doors_and_goals(self):
        data=train_records(10,42)
        row,events=run_episode(95150000,'short_jam','oracle',data,65,.38,'minigrid',True)
        self.assertEqual(row['engine'],'minigrid_actual_physics')
        self.assertEqual(row['verifier_identity_intact'],1)
        self.assertEqual(row['success'],1)
        self.assertEqual(row['first_gate'],'detour')

if __name__=='__main__':unittest.main()
