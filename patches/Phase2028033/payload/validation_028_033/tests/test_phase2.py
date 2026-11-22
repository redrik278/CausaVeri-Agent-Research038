"""Fail-first regression specifications for 028--033; standard unittest."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from causaveri_phase2.model import AdaptiveEnsemble
from causaveri_phase2.agent import SixRoleController
from causaveri_phase2.experiment import benchmark
from causaveri_phase2.evidence import scientific_gate, create_manuscript_addendum


class AdaptiveModelTests(unittest.TestCase):
    def test_posterior_predictions_are_valid(self):
        m=AdaptiveEnsemble()
        for gate in ('short','detour'):
            self.assertTrue(0 < m.predict(gate,0,None,None) < 1)
            self.assertAlmostEqual(sum(m.mechanisms.posterior(gate)),1,places=9)

    def test_updates_require_only_public_history_and_outcome(self):
        m=AdaptiveEnsemble()
        prior=m.predict('short',1,2,0)
        m.update('short',1,2,0,False)
        self.assertNotEqual(prior,m.predict('short',1,2,0))
        self.assertEqual(m.updates,1)

    def test_frozen_does_not_change_after_feedback(self):
        m=AdaptiveEnsemble(frozen=True)
        prior=copy.deepcopy((m.mechanisms.logits,m.generic.weights,m.expert_logloss))
        m.update('short',2,1,0,True)
        self.assertEqual(prior,(m.mechanisms.logits,m.generic.weights,m.expert_logloss))
        self.assertEqual(m.updates,0)

    def test_generic_fallback_increases_after_structured_misprediction(self):
        m=AdaptiveEnsemble(eta=.65)
        before=m.generic_share('short')
        for _ in range(9):
            ps=m.mechanisms.predict('short',4,4,0)
            pg=m.generic.predict('short',4,4,0)
            m.update('short',4,4,0,int(ps < pg))
        self.assertGreater(m.generic_share('short'),before)

    def test_cannot_accept_mechanism_label_as_action_data(self):
        m=AdaptiveEnsemble()
        with self.assertRaises(TypeError):m.update('short',2,1,0,True,hidden='cooldown')


class SixRoleTests(unittest.TestCase):
    def test_six_roles_audited_and_no_hidden_mechanism_used(self):
        agent=SixRoleController(AdaptiveEnsemble())
        choice=agent.act({'short':8,'detour':15},{'short':0,'detour':0},
                         {'short':None,'detour':None},{'short':None,'detour':None},0,
                         public_front=(4,0,1))
        self.assertIn(choice.gate,('short','detour'))
        self.assertEqual(set(agent.role_calls),{'perception','memory','world_model','uncertainty','planning','verification'})
        self.assertTrue(all(v==1 for v in agent.role_calls.values()))
        self.assertEqual(agent.last_obs['front'],(4,0,1))


class BenchmarkTests(unittest.TestCase):
    def test_native_emulator_paint_control_is_paired(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            status=benchmark(out,'abstract',repeats=3,seeds=2,train_episodes=5,budget=80,
                            babyai_seeds=1,bootstrap=80)
            self.assertTrue(status['completed'])
            self.assertTrue(status['paint_control_passed'])
            self.assertFalse(status['native_evidence'])
            self.assertEqual(status['n_minigrid'],3*2*7*4)
            self.assertEqual(status['n_babyai'],3*1*4)
            self.assertTrue((out/'PAIRED028.csv').exists())
            self.assertTrue((out/'COMMON_HISTORY028.csv').exists())
            self.assertTrue((out/'INTEGRATION031_STATUS.json').exists())

    def test_invalid_engine_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                benchmark(Path(tmp),'unknown',3,1,4,80,1,80)

    def test_no_arbitrary_success_claims_without_data(self):
        flags=scientific_gate({'comparisons':{'cost_delta_generic':{'ci95':[-2.,-1.]},
                                                 'cost_delta_frozen':{'ci95':[-2.,-1.]}},
                                'paint_control_passed':True,'native_evidence':True},
                               {'completed':True,'qwen_policy_successes':0},
                               {'matched_neural':False})
        self.assertFalse(flags['all_objectives_achieved'])
        self.assertFalse(flags['qwen_only_autonomy_supported'])

    def test_manuscript_never_proclaims_submission_ready(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'notes.md'
            create_manuscript_addendum(p,{'completed':True,'comparisons':{},'native_evidence':False},
                                      {'completed':False}, {'completed':False},
                                      {'all_objectives_achieved':False})
            content=p.read_text()
            self.assertIn('NOT SUBMISSION-READY',content)
            self.assertIn('emulator',content.lower())


if __name__=='__main__': unittest.main()

class IntegrationPipelineTests(unittest.TestCase):
    def test_reuses_only_complete_prior_neural_evidence(self):
        from causaveri_phase2.main import reuse_verified_ppo
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            src=root/'validation_pathb'/'runs'/'pathb-example'/'neural'
            src.mkdir(parents=True)
            prior={'completed':True,'upstream_commit':'pinned-commit-example',
                   'runs':[{'trained':True,'evaluated':True,
                            'metrics':{'mean_reward':0.0}} for _ in range(3)]}
            (src/'NEURAL025_STATUS.json').write_text(json.dumps(prior))
            res=reuse_verified_ppo(root,root/'validation_028_033'/'neural',3)
            self.assertTrue(res['completed'])
            self.assertTrue(res['reused_historical_evidence'])
            self.assertFalse(res['matched_neural'])
            self.assertTrue(res['training_not_reexecuted'])

    def test_rejects_failed_neural_status(self):
        from causaveri_phase2.main import reuse_verified_ppo
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);p=root/'validation_pathb'/'runs'/'a'/'neural'
            p.mkdir(parents=True)
            (p/'NEURAL025_STATUS.json').write_text(json.dumps({'completed':False,'runs':[]}))
            with self.assertRaises(RuntimeError):
                reuse_verified_ppo(root,root/'out',3)

    def test_no_false_certification_even_with_some_positive_metrics(self):
        from causaveri_phase2.evidence import scientific_gate
        flags=scientific_gate({
              'native_evidence':True,'paint_control_passed':True,
              'comparisons':{'cost_delta_generic':{'ci95':[-4,-2]},
                             'cost_delta_frozen':{'ci95':[-2,-1]},
                             'success_delta_generic':{'ci95':[0.,0.]}}},
              {'qwen_completed':True,'qwen_policy_successes':2},
              {'completed':True,'matched_neural':False},
              {'all_six_roles_audited':True,'direct_rgb_qwen_into_mechanism_planner':False})
        self.assertFalse(flags['all_objectives_achieved'])
        self.assertFalse(flags['external_visual_generalization_supported'])
        self.assertFalse(flags['capacity_matched_adaptive_vs_generic'])

    def test_output_inventory_excludes_mutable_master_status(self):
        from causaveri_phase2.evidence import output_inventory
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'file.txt').write_text('science')
            (root/'MASTER_STATUS028033.json').write_text('{}')
            n=output_inventory(root)
            self.assertEqual(n,1)
            hashes=json.loads((root/'OUTPUT_SHA256.json').read_text())
            self.assertEqual(set(hashes),{'file.txt'})
