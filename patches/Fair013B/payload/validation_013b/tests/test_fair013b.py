import tempfile,unittest
from pathlib import Path
from causaveri_decision013.models import training_data
from causaveri_decision013.mechanisms import RouteWorld
from causaveri_fair013b.models import HierarchicalPredictor
from causaveri_fair013b.experiment import run_episode,common_decisions,paired_stats,run,parse

class Fair013BTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.rows=training_data(550,739)
    def test_models_share_parent_support(self):
        a=HierarchicalPredictor(self.rows,False)
        b=HierarchicalPredictor(self.rows,True)
        for paint in ('red','blue','gray'):
            ctx=dict(route='short',material='wood',load='high',paint=paint)
            ap=a.predict(ctx);bp=b.predict(ctx)
            self.assertEqual(ap['shared_parent_count'],bp['shared_parent_count'])
            self.assertEqual(ap['supported'],bp['supported'])
            self.assertGreaterEqual(bp['paint_weight'],0)
    def test_no_route_only_fallback_for_rare_color(self):
        a=HierarchicalPredictor(self.rows,False)
        x={'route':'short','material':'wood','load':'high','paint':'blue'}
        y={'route':'short','material':'wood','load':'high','paint':'gray'}
        self.assertEqual(a.predict(x)['p'],a.predict(y)['p'])
        self.assertEqual(a.predict(x)['shared_parent_count'],a.predict(y)['shared_parent_count'])
    def test_online_public_feedback_only(self):
        m=HierarchicalPredictor(self.rows,True)
        ctx={'route':'long','material':'glass','load':'low','paint':'gray'}
        before=m.predict(ctx)['p']
        m.update(ctx,0)
        after=m.predict(ctx)['p']
        self.assertLess(after,before)
        self.assertEqual(m.n_feedback,1)
    def test_frozen_model_ignores_feedback(self):
        m=HierarchicalPredictor(self.rows,True,online=False)
        c={'route':'long','material':'glass','load':'low','paint':'gray'}
        before=m.predict(c)['p'];m.update(c,0)
        self.assertEqual(m.predict(c)['p'],before)
        self.assertEqual(m.n_feedback,0)
    def test_positive_hyperparams(self):
        with self.assertRaises(ValueError):HierarchicalPredictor(self.rows,True,shrinkage=-1)
    def test_no_hidden_mechanism_in_public_observation(self):
        o=RouteWorld(20,'short_jam').public_observation()
        self.assertNotIn('family',o);self.assertNotIn('mode',o)
    def test_episode_same_seed_deterministic(self):
        a,t=run_episode(208,'short_jam','unmasked_fair',self.rows,40,28,True)
        b,u=run_episode(208,'short_jam','unmasked_fair',self.rows,40,28,True)
        self.assertEqual(a,b);self.assertEqual(t,u)
        self.assertNotIn('family',t[0]['public_observation'])
    def test_trace_pred_is_not_oracle(self):
        _,trace=run_episode(208,'short_jam','screened_fair',self.rows,40,28,True)
        for item in trace:
            self.assertNotIn('p_true',str(item['selected_prediction']))
    def test_common_decision_shared_support_exact(self):
        records=common_decisions(123,'load_penalty',self.rows,28)
        self.assertEqual(len(records),8)
        self.assertEqual(sum(not d['matched_parent_support'] for d in records),0)
    def test_paired_stats_keep_repeat_clusters(self):
        rows=[]
        for repeat in range(2):
            for i in range(5):
                for arm in ('screened_fair','unmasked_fair'):
                    rows.append({'repeat':repeat,'family':'short_jam','seed':i,
                         'policy':arm,'completed':int(arm=='screened_fair'),
                         'total_cost':30 if arm=='screened_fair' else 45,
                         'initial_action':'short' if arm=='screened_fair' else 'long'})
        r=paired_stats(rows,100)['primary']
        self.assertEqual(r['success_difference'],1.0)
        self.assertEqual(r['cost_difference'],-15)
        self.assertEqual(r['initial_action_differences'],10)
    def test_small_end_to_end_outputs_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'run'
            args=parse(['--output-dir',str(out),'--repeats','2','--seeds','5',
                      '--train','400','--screen-trials','300','--bootstrap','100',
                      '--traces-per-family','1'])
            r=run(args)
            self.assertTrue(r['completed']);self.assertFalse(r['ready_for_q1_submission'])
            self.assertEqual(r['total_policy_episodes'],2*5*4*6)
            self.assertEqual(r['common_context']['support_mismatch_n'],0)
            for name in ('DECISION013B_REPORT.md','DECISION013B_STATUS.json','PREREGISTRATION013B.json',
                         'episodes.csv','summary.csv','PAIRED013B.json','COMMON_CONTEXT_ACTIONS.csv'):
                self.assertTrue((out/name).exists())
            with self.assertRaises(RuntimeError):run(args)

if __name__=='__main__':unittest.main()
