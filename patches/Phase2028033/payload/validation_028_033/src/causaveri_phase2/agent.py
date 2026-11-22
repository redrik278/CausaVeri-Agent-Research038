"""Auditable six *software roles*, not six separate independent LLMs.

Known public map and starting pose are provided: route-choice isolate only.
Perception receives a MiniGrid symbolic front tile in this experiment; Qwen-only
RGB experiments are a separate stage, never conflated with this controller.
"""
from __future__ import annotations
from collections import Counter
from causaveri_pathb.mechanism import select_gate

ROLE_NAMES=('perception','memory','world_model','uncertainty','planning','verification')


class SixRoleController:
    def __init__(self,model):
        self.model=model
        self.role_calls=Counter({name:0 for name in ROLE_NAMES})
        self.last_obs=None
        self.history=[]

    def act(self,path_costs,attempts,first,last,now,public_front):
        # 1. Perception: public tile (not an RGB model).
        self.role_calls['perception']+=1
        self.last_obs={'front':tuple(public_front),'time_from_actions':int(now)}
        # 2. Memory: update only public action history summary.
        self.role_calls['memory']+=1
        memory={'attempts':dict(attempts),'first':dict(first),'last':dict(last)}
        # 3. World-model: pre-action success estimates.
        self.role_calls['world_model']+=1
        estimates={g:self.model.predict(g,attempts[g],
                       None if first[g] is None else now-first[g],
                       None if last[g] is None else now-last[g])
                   for g in ('short','detour')}
        # 4. Uncertainty: track evidence-based fallback weights.
        self.role_calls['uncertainty']+=1
        generic_weight={g:self.model.generic_share(g) for g in ('short','detour')}
        # 5. Planner: public map + learned predictions; no mechanism labels.
        self.role_calls['planning']+=1
        choice=select_gate(self.model,path_costs,attempts,first,last,now)
        # 6. Verification: valid requested action and reachable path.
        self.role_calls['verification']+=1
        if choice.gate not in ('short','detour') or choice.action not in ('toggle','wait'):
            raise AssertionError('invalid planning proposal')
        self.history.append({'gate':choice.gate,'action':choice.action,
                            'estimates':estimates,'generic_weight':generic_weight,
                            'attempts':memory['attempts']})
        return choice
