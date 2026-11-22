import tempfile
import unittest
from pathlib import Path
import numpy as np
from causaveri_research.world import KeyDoorWorld, oracle_policy
from causaveri_research.perception import RGBPerception,AudioPerception
from causaveri_research.causal import CausalDynamicsEnsemble,featurize
from causaveri_research.agents import MemoryAgent

class SystemTests(unittest.TestCase):
    def test_env_oracle_solvability(self):
        for seed in range(8):
            env=KeyDoorWorld(seed)
            for _ in range(45):
                env.step(oracle_policy(env.vector()))
                if env.goal: break
            self.assertEqual(env.goal,1)

    def test_actual_visual_audio(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);env=KeyDoorWorld(seed=3)
            rgb=RGBPerception().decode(env.render(p/'a.png'))
            self.assertEqual((rgb['x'],rgb['y']),(0,2))
            self.assertEqual(rgb['has_key'],0)
            env.last_event='key_picked'
            event=AudioPerception().decode(env.audio(p/'a.wav'))
            self.assertEqual(event,'key_picked')

    def test_learned_ensemble(self):
        xs=[];ys=[]
        for seed in range(20):
            env=KeyDoorWorld(seed)
            for _ in range(15):
                a=int((seed+_)%7);state=env.vector();env.step(a)
                xs.append(featurize(state,a));ys.append(env.vector())
        m=CausalDynamicsEnsemble(members=2).fit(np.array(xs),np.array(ys))
        self.assertEqual(m.predict(xs[0][:8],0)[0].shape,(8,))
        self.assertTrue(np.isfinite(m.counterfactual(xs[0][:8],0,ys[0],1)).all())

    def test_memory(self):
        with tempfile.TemporaryDirectory() as td:
            db=MemoryAgent(Path(td)/'memory.db')
            b={'x':0,'y':0,'has_key':0,'door_open':0}
            db.store(3,1,b,2,'moved',0,'v0')
            self.assertEqual(db.count(),1)
            self.assertEqual(len(db.retrieve(b)),1)
            db.close()

if __name__=='__main__':unittest.main()
