import importlib.util,json,math,tempfile,unittest
from pathlib import Path
from causaveri_prepub.lab import START,STANCE
from causaveri_decision020.engine import (
    REGIMES,GATES,context,make_engine,mechanism_profile)
from causaveri_decision020.beliefs import (
    StructuredBelief,GenericHistoryBelief,make_model)
from causaveri_decision020.planner import evaluate
from causaveri_decision020.experiment import (
    POLICIES,PRIMARY,play,matched_offline,summarize,run,parse)

class Patch020Tests(unittest.TestCase):
    def test_all_regimes_profiles_complete(self):
        for regime in REGIMES:
            p=mechanism_profile(20200000,regime,context(20200000,regime))
            self.assertEqual(set(p),set(GATES))
            self.assertTrue(all(x[0] in ('attempt','clock') for x in p.values()))

    def test_parameter_count_same(self):
        a,b=StructuredBelief(),GenericHistoryBelief()
        self.assertEqual(a.parameters,6)
        self.assertEqual(b.parameters,6)
        self.assertAlmostEqual(a.predict('short',0,None),b.predict('short',0,None),places=8)

    def test_feedback_changes_mechanism_posterior(self):
        a=StructuredBelief()
        before=a.posterior('short')
        a.update('short',0,0,0)
        self.assertLess(a.posterior('short')[0],before[0])
        self.assertEqual(a.updates,1)

    def test_time_probe_evidence_distinguishes(self):
        a=StructuredBelief(rate=.8)
        a.update('short',0,0,0)
        a.update('short',1,4,1)
        self.assertGreater(a.time_hypothesis('short'),.6)

    def test_frozen_does_not_update(self):
        a=make_model('structured_frozen',.5)
        p=a.posterior('short')
        a.update('short',0,0,0)
        self.assertEqual(p,a.posterior('short'))
        self.assertEqual(a.updates,0)

    def test_public_color_invariance(self):
        normal=context(20200000,'paint_control')
        flipped=context(20200000,'paint_negative')
        self.assertEqual(normal['material'],flipped['material'])
        self.assertEqual(normal['load'],flipped['load'])
        self.assertNotEqual(normal['paint'],flipped['paint'])
        self.assertEqual(mechanism_profile(20200000,'paint_control',normal),
                         mechanism_profile(20200000,'paint_negative',flipped))

    def test_clock_can_open_after_time_without_attempts(self):
        seed=20200000;regime='clock_short'
        env=make_engine('abstract',seed,regime,80,context(seed,regime))
        try:
            env.step(2) # at short stance
            self.assertEqual(env.state,STANCE['short'])
            effect=env.step(5);self.assertFalse(effect['opened_new'])
            for _ in range(7):env.step(6)
            effect=env.step(5)
            self.assertIn('short',effect['opened_new'])
            self.assertEqual(env.attempts['short'],2)
        finally:env.close()

    def test_attempt_not_released_by_waiting(self):
        seed=20200000;regime='attempt_short'
        env=make_engine('abstract',seed,regime,80,context(seed,regime))
        try:
            env.step(2);env.step(5)
            for _ in range(14):env.step(6)
            self.assertNotIn('short',env.opened)
            for _ in range(7):env.step(5)
            self.assertIn('short',env.opened)
        finally:env.close()

    def test_planner_actions_wired_to_model(self):
        a,b=StructuredBelief(rate=.8),GenericHistoryBelief(rate=.8)
        first={'short':0,'detour':None};attempts={'short':1,'detour':0}
        a.update('short',0,0,0);b.update('short',0,0,0)
        self.assertEqual(evaluate(STANCE['short'],set(),attempts,first,1,'structured',a)[1],'wait')
        self.assertNotEqual(evaluate(STANCE['short'],set(),attempts,first,1,'generic',b)[1],'wait')

    def test_oracle_must_have_hidden(self):
        with self.assertRaises(ValueError):
            evaluate(START,set(),{'short':0,'detour':0},{'short':None,'detour':None},
                     0,'oracle',make_model('oracle',.5))

    def test_all_policies_complete_abstract(self):
        for regime in REGIMES:
            for policy in POLICIES:
                row,_=play(20200000,regime,policy,'abstract',80,.55)
                self.assertIn(row['success'],(0,1))
                self.assertLessEqual(row['steps'],80)
                self.assertTrue(row['door_identity_intact'])

    def test_matched_offline_decisions(self):
        obs=matched_offline(20200000,'clock_short',.55)
        self.assertGreaterEqual(len(obs),4)
        self.assertTrue(all('decision_disagreement' in x for x in obs))
        self.assertTrue(any(x['decision_disagreement'] for x in obs))
        self.assertTrue(all(x['gate'] in GATES for x in obs))

    def test_paint_negative_control_policy_pairs(self):
        for p in POLICIES:
            a,_=play(20200000,'paint_control',p,'abstract',80,.55)
            b,_=play(20200000,'paint_negative',p,'abstract',80,.55)
            self.assertEqual((a['success'],a['steps'],a['waits']),
                             (b['success'],b['steps'],b['waits']))

    def test_invalid_engine(self):
        with self.assertRaises(ValueError):
            make_engine('imaginary',1,'clock_short',80,context(1,'clock_short'))

    def test_full_pipeline_creates_no_go_and_raw_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            args=parse(['--project-root',tmp,'--run-id','unit020','--engine','abstract',
                        '--repeats','3','--seeds','3','--bootstrap','100',
                        '--babyai-seeds','0','--traces','0'])
            out=run(args)
            status=json.loads((out/'DECISION020_STATUS.json').read_text())
            analysis=json.loads((out/'ANALYSIS020.json').read_text())
            self.assertTrue(status['completed_synthetic'])
            self.assertFalse(status['ready_for_q1_submission'])
            self.assertFalse(status['causal_superiority_demonstrated'])
            self.assertEqual(status['n_policy_episodes'],3*3*len(REGIMES)*len(POLICIES))
            self.assertTrue(analysis['paint_negative_control']['success_and_steps_identical'])
            self.assertTrue((out/'OUTPUT_SHA256.json').is_file())
            self.assertTrue((out/'PAIRED020.csv').is_file())
            self.assertTrue((out/'EVIDENCE_GATE020.md').is_file())

    @unittest.skipUnless(importlib.util.find_spec('minigrid') and importlib.util.find_spec('gymnasium'),
                         'MiniGrid not installed in local build environment; Windows installer runs this test')
    def test_native_minigrid_door_and_noop(self):
        seed=20200000
        e=make_engine('minigrid',seed,'clock_short',80,context(seed,'clock_short'))
        try:
            e.step(2)
            e.step(5)
            self.assertNotIn('short',e.opened)
            for _ in range(7):e.step(6)
            eff=e.step(5)
            self.assertIn('short',eff['opened_new'])
            self.assertTrue(e.verify())
        finally:e.close()

if __name__=='__main__':unittest.main()
