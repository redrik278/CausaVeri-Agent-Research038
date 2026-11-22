import json,tempfile,unittest
from pathlib import Path
from causaveri_decision013.mechanisms import (RouteWorld,mechanics_probability,stable_u,FAMILIES)
from causaveri_decision013.models import (training_data,intervention_parent_screen,make_models,FEATURES)
from causaveri_decision013.policies import greedy_action,expected_cost,choose_oracle
from causaveri_decision013.experiment import (evaluate_episode,paired_primary,run,parse)

class Decision013Tests(unittest.TestCase):
    def test_public_observation_cannot_see_hidden_mechanism(self):
        w=RouteWorld(42,'short_jam')
        o=w.public_observation()
        self.assertNotIn('family',o);self.assertNotIn('mode',o)
        self.assertNotIn('p_true',str(o))
        self.assertEqual(o['remaining_gates'],8)
    def test_counterfactual_consistency_and_seed_determinism(self):
        a=RouteWorld(123,'short_jam');b=RouteWorld(123,'short_jam')
        self.assertEqual(a.counterfactual('short'),b.counterfactual('short'))
        self.assertEqual(a.gates,b.gates)
        v=a.counterfactual('long')
        self.assertEqual(v['cost'],4 if v['success'] else 8)
    def test_synthetic_paint_has_zero_mechanism_effect(self):
        p=mechanics_probability('short','steel','high')
        self.assertEqual(p,mechanics_probability('short','steel','high'))
        screen=intervention_parent_screen(818,1000)
        self.assertEqual(screen['effects']['paint'],0.0)
        self.assertIn('material',screen['selected_parents'])
        self.assertIn('load',screen['selected_parents'])
        self.assertNotIn('paint',screen['selected_parents'])
    def test_both_real_hidden_mechanism_families_change_law(self):
        self.assertLess(mechanics_probability('short','steel','low','short_jam'),
                        mechanics_probability('short','steel','low','normal'))
        self.assertLess(mechanics_probability('long','wood','low','long_jam'),
                        mechanics_probability('long','wood','low','normal'))
        self.assertEqual(mechanics_probability('short','wood','low','short_jam'),
                         mechanics_probability('short','wood','low','normal'))
    def test_world_uses_same_potential_outcomes_across_policies(self):
        a=RouteWorld(123,'load_penalty');b=RouteWorld(123,'load_penalty')
        a.step('short');b.step('safe')
        self.assertEqual(a.counterfactual('long',1),b.counterfactual('long',1))
    def test_train_and_predict_is_not_privileged(self):
        tr=training_data(500,333)
        self.assertNotIn('mode',tr[0])
        mdl=make_models(tr,('route','material','load'))
        ctx={'route':'short','material':'steel','load':'low','paint':'gray'}
        for name,m in mdl.items():
            p=m.predict(ctx)
            self.assertTrue(0<=p['p']<=1)
            m.update(ctx,False)
            self.assertEqual(m.n_feedback,0 if name=='screened_frozen' else 1)
    def test_action_cost_calculus(self):
        self.assertEqual(expected_cost('safe',1),6)
        self.assertAlmostEqual(expected_cost('short',0.5),6)
        self.assertEqual(expected_cost('long',0),8)
    def test_episode_follows_budget_and_public_obs(self):
        tr=training_data(650,33)
        row,trace=evaluate_episode(123,'short_jam','screened',tr,
                                   ('route','material','load'),save_trace=True)
        self.assertEqual(row['gates'],8);self.assertEqual(len(trace),8)
        self.assertNotIn('mode',trace[0]['public_observation'])
        self.assertEqual(row['completed'],int(row['total_cost']<=row['budget']))
        self.assertEqual(sum(t['public_outcome']['cost'] for t in trace),row['total_cost'])
        self.assertTrue(all(t['selected_prediction'] is None or 'p_true' not in t['selected_prediction'] for t in trace))
    def test_oracle_explicitly_separated(self):
        w=RouteWorld(987,'short_jam')
        self.assertIn(choose_oracle(w),('short','long','safe'))
    def test_reproducible_seed_and_feedback(self):
        tr=training_data(650,33)
        a,_=evaluate_episode(1234,'long_jam','unmasked',tr,FEATURES)
        b,_=evaluate_episode(1234,'long_jam','unmasked',tr,FEATURES)
        self.assertEqual(a,b)
    def test_bootstrap_pair_sign_and_valid(self):
        rows=[]
        for i in range(20):
            for p in ('screened','unmasked','heuristic','random_size_mask','oracle'):
                rows.append({'repeat':i//10,'family':'short_jam','episode_seed':i%10,
                             'policy':p,'completed':1 if p!='unmasked' else 0,
                             'total_cost':32 if p!='unmasked' else 52})
        r=paired_primary(rows,bootstrap=100)
        self.assertEqual(r['screened_minus_unmasked_success'],1)
        self.assertEqual(r['matched_episode_seed_blocks'],20)
    def test_small_end_to_end_creates_reports_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'experiment'
            args=parse(['--output-dir',str(out),'--repeats','2','--seeds','5','--train','400',
                        '--screen-trials','500','--bootstrap','30','--traces-per-family','1'])
            status=run(args)
            self.assertTrue(status['completed'])
            self.assertFalse(status['ready_for_q1_submission'])
            self.assertEqual(status['total_policy_episodes'],2*5*4*6)
            for file in ('DECISION013_REPORT.md','DECISION013_STATUS.json',
                         'PREREGISTRATION.json','episodes.csv','ACTION_DIFFERENCES.json'):
                self.assertTrue((out/file).is_file())
            with self.assertRaises(RuntimeError):run(args)

if __name__=='__main__':unittest.main()
