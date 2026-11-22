"""Action-conditioned empirical dynamics from separate MiniGrid training seeds.

Labels use simulator outcomes only during offline TRAINING (and evaluation logs).
The test policy does not access the simulator's hidden agent position.
Not an independently identified causal DAG / SCM.
"""
from __future__ import annotations
from collections import defaultdict
from dataclasses import dataclass
import json
import numpy as np
from .navigation import Tile,DOOR,PASSABLE

@dataclass
class Counts:
    successes:int=0
    trials:int=0

class InterventionalForwardModel:
    def __init__(self):
        self.counts=defaultdict(Counts)
        self.n_training_episodes=0
        self.n_forward_interventions=0

    @staticmethod
    def context(tile,carrying_key):
        return (int(tile.typ),int(tile.state) if tile.typ==DOOR else -1,int(bool(carrying_key)))

    def update(self,tile,carrying_key,moved):
        c=self.counts[self.context(tile,carrying_key)]
        c.trials+=1;c.successes+=int(bool(moved));self.n_forward_interventions+=1

    def forward_probability(self,tile,carrying_key):
        # Prior explicitly based on public action semantics; the delta from
        # training is reported and tested (not portrayed as wholly learned).
        likely_passable=(tile.typ in PASSABLE or (tile.typ==DOOR and tile.state==0))
        a,b=(2.,1.) if likely_passable else (1.,2.)
        c=self.counts[self.context(tile,carrying_key)]
        return (c.successes+a)/(c.trials+a+b)

    def to_json(self):
        return {'method':'Intervention-conditioned empirical forward dynamics with semantic Beta priors; not identified SCM',
                'n_training_episodes':self.n_training_episodes,
                'n_forward_interventions':self.n_forward_interventions,
                'contexts':[{'object_type':k[0],'door_state':k[1],'carrying_key':k[2],
                             'successes':v.successes,'trials':v.trials} for k,v in sorted(self.counts.items())]}


def train_model(env_ids,episodes_per_env=25,seed_start=81000,step_budget=90):
    import gymnasium as gym
    import minigrid
    model=InterventionalForwardModel()
    rng=np.random.default_rng(4133)
    from .navigation import BeliefMap,DOOR,KEY
    for env_id in env_ids:
        for seed in range(seed_start,seed_start+episodes_per_env):
            env=gym.make(env_id)
            obs,_=env.reset(seed=seed)
            model.n_training_episodes+=1
            try:
                for t in range(step_budget):
                    symbolic=obs['image']
                    # These are public partial observations. The training
                    # label comes from privileged simulator action feedback.
                    bm=BeliefMap();bm.observe(symbolic,obs['direction'])
                    front=bm.front()
                    carried=env.unwrapped.carrying is not None and getattr(env.unwrapped.carrying,'type','')=='key'
                    if front.typ==KEY and not carried and rng.random()<0.5:action=3
                    elif front.typ==DOOR and rng.random()<0.35:action=5
                    else:action=int(rng.choice([0,1,2,2,2,3,5]))
                    before=tuple(int(i) for i in env.unwrapped.agent_pos)
                    obs,r,term,trunc,info=env.step(action)
                    after=tuple(int(i) for i in env.unwrapped.agent_pos)
                    if action==2:model.update(front,carried,after!=before)
                    if term or trunc:break
            finally:env.close()
    return model
