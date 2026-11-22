"""Gymnasium registrations for upstream neural PPO on identical physical two-route gates.

Controls are native MiniGrid physics from Stage021. This baseline observes only
public partial symbolic image + mission, whereas CausaVeri's fixed-layout policy
has privileged public route map and initial localization. It is a complementary
neural baseline, not fully information-matched and not Qwen/RGB-only.
"""
from __future__ import annotations
import itertools

TRAIN_ID='CausaVeri-MechTrain024-v0'
TEST_ID='CausaVeri-MechHeldout024-v0'

# Gymnasium & minigrid are only required for native on-device execution.
try:
    import gymnasium as gym
    from gymnasium import spaces
except ImportError:
    gym=None
    spaces=None

class TwoGateEnv(gym.Env if gym is not None else object):
    metadata={'render_modes':['rgb_array'],'render_fps':6}
    def __init__(self,train=True,budget=110):
        if gym is None:raise RuntimeError('gymnasium and minigrid required')
        import minigrid
        self.train=bool(train);self.budget=int(budget);self.native=None
        self.n=0;self._base_seed=2400000 if train else 51000000
        tmp=gym.make('MiniGrid-Empty-8x8-v0')
        try:
            self.observation_space=tmp.observation_space
            self.action_space=tmp.action_space
        finally:tmp.close()
        self.last_family=None
    def reset(self,*,seed=None,options=None):
        from causaveri_finalval.world import layout,profile,training_profile,make_world,PRIMARY
        if seed is not None:
            super().reset(seed=int(seed))
            self._base_seed=int(seed)
        elif not hasattr(self,'np_random'):
            super().reset(seed=self._base_seed)
        self.n+=1
        # Independent episode sub-seeds, with separate train vs held-out ranges.
        episode_seed=int(self._base_seed+self.n*7919)
        if self.train:
            family='training_profiles';phys=training_profile(episode_seed)
        else:
            family=PRIMARY[(self.n-1)%len(PRIMARY)]
            phys=profile(episode_seed,family)
        if self.native is not None:self.native.close()
        self.native=make_world('minigrid',episode_seed,layout(episode_seed,heldout=not self.train),
                               phys,self.budget,False,False)
        self.last_family=family
        return dict(self.native._lastobs),{'benchmark_family_for_scoring_only':family}
    def step(self,action):
        if self.native is None:raise RuntimeError('reset first')
        self.native.step(int(action))
        terminated=bool(self.native.success)
        truncated=bool(self.native.done and not terminated)
        return dict(self.native._lastobs),float(1 if terminated else 0),terminated,truncated,{}
    def render(self):
        if self.native is None:return None
        return self.native.env.render()
    def close(self):
        if self.native is not None:self.native.close();self.native=None

def register():
    if gym is None:raise RuntimeError('gymnasium and minigrid required')
    import minigrid
    from gymnasium.envs.registration import register as gym_register,registry
    if TRAIN_ID not in registry:gym_register(id=TRAIN_ID,entry_point='causaveri_upgrade024.baseline_env:TwoGateEnv',kwargs={'train':True})
    if TEST_ID not in registry:gym_register(id=TEST_ID,entry_point='causaveri_upgrade024.baseline_env:TwoGateEnv',kwargs={'train':False})
    return [TRAIN_ID,TEST_ID]
