"""Transport-level mock exercising real BabyAI adapter loop; NOT live MiniGrid."""
import sys,types,unittest
from unittest.mock import patch
import numpy as np
from causaveri_adapt014.babyai_transfer import run_episode

class Door:
    def __init__(self):self.is_open=False
    def toggle(self,env,pos):
        self.is_open=True
        return True

class Grid:
    width=3;height=3
    def __init__(self,door):self.door=door
    def get(self,x,y):return self.door if (x,y)==(1,1) else None

class Desc:
    def __init__(self,door):self.obj_set=[door]
class Instr:
    def __init__(self,door):self.desc=Desc(door)

class Env:
    def __init__(self):
        self.door=Door();self.grid=Grid(self.door);self.instrs=Instr(self.door)
        self.step_count=0;self.max_steps=30;self.unwrapped=self
        self.agent_pos=np.array([0,0]);self.agent_dir=0
    def reset(self,seed):return {'mission':'open a door'},{}
    def step(self,action):
        self.step_count+=1
        if action==5:self.door.toggle(self,(1,1))
        ended=self.door.is_open
        return {'mission':'open a door'},float(ended),ended,False,{}
    def close(self):pass

class Tile:
    def __init__(self,env):self.typ=4;self.color=2;self.state=0 if env.door.is_open else 2
class Belief:
    carrying_key=True
    def __init__(self,env):self.env=env
    def front(self):return Tile(self.env)
class Memory:
    def __init__(self,env):self.belief=Belief(env)

class Agent:
    def __init__(self,mode,decoder):self.env=None;self.memory=None;self.pending=None
    def act(self,env,obs):
        self.env=env
        if self.memory is None:self.memory=Memory(env)
        self.pending=((0,0),5,self.memory.belief.front(),True,None)
        return {'action':5,'reason':'toggle_target'}
    def after_execution(self,action):pass
    def finish(self,env,obs):pass

class Decoder:
    def __init__(self,env):self.env=env
    def decode(self,rgb):
        v=np.zeros((7,7,3),dtype=np.uint8);v[3,5,:]=[4,2,0 if self.env.door.is_open else 2]
        return types.SimpleNamespace(image=v)

class BabyAIMock(unittest.TestCase):
    def test_model_attached_to_real_step_loop_and_delay_preserves_identity(self):
        for regime in ('normal','valid_delayed_door'):
            env=Env()
            fake_modules={
                'gymnasium':types.SimpleNamespace(make=lambda env_id,env=env:env),
                'minigrid':types.ModuleType('minigrid'),
                'minigrid.core':types.ModuleType('minigrid.core'),
                'minigrid.core.world_object':types.SimpleNamespace(Door=Door),
                'causaveri_integrate010':types.ModuleType('causaveri_integrate010'),
                'causaveri_integrate010.pipeline':types.SimpleNamespace(CoordinatorAgent=Agent),
                'causaveri_nav006':types.ModuleType('causaveri_nav006'),
                'causaveri_nav006.integration':types.SimpleNamespace(render_public_rgb=lambda e,o:np.zeros((56,56,3),dtype=np.uint8))
            }
            with self.subTest(regime=regime),patch.dict(sys.modules,fake_modules):
                row,trace=run_episode('BabyAI-Unlock-v0',regime,100,'module_local_rgb',
                       Decoder(env),[((2,1),1)],20,.38,.01,trace=True)
                self.assertTrue(row['success'])
                self.assertEqual(row['identity_missing'],0)
                self.assertEqual(row['n_toggle_attempts'],3 if regime=='valid_delayed_door' else 1)
                self.assertEqual(row['n_parameters'],6)

if __name__=='__main__':unittest.main()
