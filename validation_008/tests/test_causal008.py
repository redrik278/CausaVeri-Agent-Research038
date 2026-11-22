import importlib.util
import tempfile
import unittest
from pathlib import Path
import numpy as np
from causaveri_causal008.simulator import (
    Case, cases_for_split, HOLDOUT_CONTEXTS, ACTIONS, OUTCOMES,
    simulator_smoke_test)
from causaveri_causal008.models import DynamicsEnsemble, metrics, paired_bootstrap_delta


class Causal008Tests(unittest.TestCase):
    def test_disjoint_contexts(self):
        train=cases_for_split('train',500,31)
        heldout=cases_for_split('heldout',300,32)
        self.assertTrue(all(c.context() not in HOLDOUT_CONTEXTS for c in train))
        self.assertTrue(all(c.context() in HOLDOUT_CONTEXTS for c in heldout))
        self.assertTrue(set(c.seed for c in train).isdisjoint(c.seed for c in heldout))

    def test_mechanism_shift_explicit(self):
        cases=cases_for_split('shift',30,14)
        self.assertTrue(all(c.regime=='jammed' and c.front=='door' for c in cases))

    def test_action_interventions_only_change_action(self):
        c=cases_for_split('train',1,5)[0]
        ca=c.with_action(2);cb=c.with_action(5)
        self.assertEqual(ca.context(),cb.context())
        self.assertNotEqual(ca.action,cb.action)
        self.assertEqual(ca.seed,cb.seed)

    def test_models_fit_and_predict(self):
        rng=np.random.default_rng(13)
        x=rng.integers(0,4,size=(260,7))
        y=np.stack([(x[:,0]==2)&(x[:,1]==0),
                    (x[:,0]==3)&(x[:,1]==2),
                    (x[:,0]==4)&(x[:,3]>0),
                    (x[:,0]==5)&(x[:,1]==4)],axis=1).astype(int)
        s=DynamicsEnsemble(seed=18,k=3,screened=True).fit(x[:180],y[:180],x[180:220],y[180:220])
        u=DynamicsEnsemble(seed=18,k=3,screened=False).fit(x[:180],y[:180])
        for model in (s,u):
            mean,var=model.predict(x[220:])
            self.assertEqual(mean.shape,(40,4))
            self.assertEqual(var.shape,(40,4))
            self.assertTrue(np.all((mean>=0)&(mean<=1)))
            self.assertTrue(np.all(var>=0))
            self.assertIn('parents',model.graph_report())
        m=metrics(y[220:],s.predict(x[220:])[0])
        self.assertGreaterEqual(m['macro_brier'],0)
        self.assertLessEqual(m['macro_brier'],1)

    def test_paired_ci(self):
        y=np.zeros((20,4))
        good=np.zeros_like(y)
        bad=np.full_like(y,.8)
        result=paired_bootstrap_delta(y,good,bad,replicates=50)
        self.assertAlmostEqual(result['unmasked_minus_screened_brier'],.64)
        self.assertEqual(result['n'],20)

    @unittest.skipUnless(importlib.util.find_spec('minigrid') and
                         importlib.util.find_spec('gymnasium'),
                         'Actual MiniGrid installation unavailable in build environment')
    def test_live_real_minigrid(self):
        self.assertTrue(simulator_smoke_test())

if __name__=='__main__':unittest.main()
