from __future__ import annotations
import unittest
import numpy as np
from causaveri_validation.core import JamKeyDoorWorld,sample_episodes,fit_mask,DynamicsModel,bootstrap_diff,outcome_metrics
from causaveri_validation.literature import REFERENCES

class ValidationTests(unittest.TestCase):
    def test_disjoint_groups(self):
        a=sample_episodes(11000,3,max_steps=14)
        b=sample_episodes(21000,3,max_steps=14)
        self.assertTrue(set(a['episode_id']).isdisjoint(b['episode_id']))
        self.assertEqual(a['X'].shape[1],15)
    def test_train_masked_versus_unmasked(self):
        a=sample_episodes(11000,12,max_steps=25)
        mask,_=fit_mask(a['X'],a['Y'])
        masked=DynamicsModel(masked=True,n_members=2,n_estimators=5).fit(a['X'],a['Y'],mask)
        unmasked=DynamicsModel(masked=False,n_members=2,n_estimators=5).fit(a['X'],a['Y'])
        for m in [masked,unmasked]:
            means,spread=m.predict(a['X'][:7])
            self.assertEqual(means.shape,(7,8))
            self.assertTrue(np.all(spread>=0))
    def test_jam_explicit_mechanism(self):
        events=[]
        for seed in range(100,110):
            env=JamKeyDoorWorld(seed=seed,jam_probability=1.)
            env.holding=1;env.x=2;env.y=2
            _,_,_,info=env.step(5)
            events.append(info['event'])
        self.assertEqual(set(events),{'door_jammed'})
    def test_bootstrap_paired(self):
        d=bootstrap_diff([1,1,0],[0,0,0],seed=9,reps=100)
        self.assertEqual(d['paired_n'],3)
        self.assertTrue(0<=d['mean_difference_A_minus_B']<=1)
    def test_literature_seed_set(self):
        self.assertGreaterEqual(len(REFERENCES),6)

if __name__=='__main__':unittest.main()
