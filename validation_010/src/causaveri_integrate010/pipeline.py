"""Six functional roles integrated into a single transparent local BabyAI loop.

Roles: perception, spatial memory, learned dynamics, counterfactual-risk planner,
public-observation verifier, coordinator. RGB uses disjoint-supervised fixed-renderer
perception; local Qwen3-VL is audited separately, never silently a policy oracle.
"""
from __future__ import annotations
import time
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from collections import Counter
import numpy as np
from causaveri_nav005.inventory import InventoryBeliefMap
from causaveri_repair009b.recovery import CachedOutcomeModel,RecoveryPlanner,OutcomeVerifier,EVENT


@dataclass
class Percept:
    image:object
    direction:int
    mission:str
    front_exact:bool|None=None
    uncertain_tiles:int|None=None


class PerceptionAgent:
    def __init__(self,mode='symbolic',decoder=None):
        assert mode in ('symbolic','rgb')
        if mode=='rgb' and decoder is None:raise ValueError('RGB mode needs separately trained decoder')
        self.mode=mode;self.decoder=decoder;self.frames=0

    def sense(self,env,obs,believed_direction):
        self.frames+=1
        if self.mode=='symbolic':
            return Percept(obs['image'],int(obs['direction']),str(obs.get('mission','')))
        from causaveri_nav006.integration import render_public_rgb
        rgb=render_public_rgb(env,obs)
        decoded=self.decoder.decode(rgb)
        # IMPORTANT: for RGB policy, obs['image'], obs['direction'], env.unwrapped
        # and simulator hidden state are never passed to any decision component.
        return Percept(decoded.image,int(believed_direction),str(obs.get('mission','')),
                       bool(decoded.front_exact),int(decoded.uncertain_tiles))


class SpatialMemoryAgent:
    def __init__(self):self.belief=InventoryBeliefMap();self.frames=0
    def update(self,percept):
        self.belief.observe(percept.image,percept.direction);self.frames+=1
        return self.belief
    def executed(self,action):self.belief.on_action(int(action))


class DynamicsAgent:
    def __init__(self,learned_model=None,max_evals=800):
        self.estimator=CachedOutcomeModel(learned_model,max_evals) if learned_model is not None else None
    def snapshot(self):
        m=self.estimator
        return {'calls':m.calls,'cache_hits':m.hits,'cache_size':len(m.cache),
                'unsupported_counts':dict(m.ood)} if m else {'calls':0,'cache_hits':0,'cache_size':0,'unsupported_counts':{}}


class CounterfactualPlanningAgent:
    """One-step outcome-aware hierarchical policy with no unjustified scanning.

    The model can modify map traversal costs through cached probabilities; it
    cannot issue arbitrary interaction actions on the basis of a mismatch.
    Alternative-action scores are diagnostics, not stochastic SCM rollouts.
    """
    def __init__(self,estimator=None):
        self.controller=RecoveryPlanner(estimator)
        self.last_risk=None
    def propose(self,belief,mission):
        action,reason,pred=self.controller.decide(belief,mission)
        self.last_risk=pred
        return action,reason,pred
    def verified(self,site,action,feedback,before=None):
        self.controller.feedback(site,action,feedback,before)


class VerificationAgent:
    def __init__(self):self.checked=0;self.confirmed=0;self.rejected=0;self.unknown=0
    def check(self,prior_front,new_front,action,prior_carry):
        outcome=OutcomeVerifier.compare(prior_front,new_front,action,prior_carry)
        if outcome is None:self.unknown+=1
        else:
            self.checked+=1;self.confirmed+=int(outcome);self.rejected+=int(not outcome)
        return outcome
    def snapshot(self):return {'verified':self.checked,'successes':self.confirmed,'failures':self.rejected,'unverifiable':self.unknown}


class CoordinatorAgent:
    """Owns six named, non-privileged functional roles and their handoffs."""
    roles=('perception','spatial_memory','learned_dynamics','counterfactual_planning','verification','coordination')
    def __init__(self,mode='symbolic',decoder=None,learned_model=None,max_model_evals=800):
        self.perception=PerceptionAgent(mode,decoder)
        self.memory=SpatialMemoryAgent()
        self.dynamics=DynamicsAgent(learned_model,max_model_evals)
        self.planning=CounterfactualPlanningAgent(self.dynamics.estimator)
        self.verifier=VerificationAgent()
        self.actions=Counter();self.last_action=None;self.pending=None
        self.step_count=0;self.decisions=[];self.rgb_front_correct=0;self.rgb_front_total=0

    def act(self,env,obs):
        percept=self.perception.sense(env,obs,self.memory.belief.direction)
        belief=self.memory.update(percept)
        if self.pending is not None:
            site,action,old_front,held,before=self.pending
            verified=self.verifier.check(old_front,belief.front(),action,held)
            self.planning.verified(site,action,verified,before)
            self.pending=None
        if percept.front_exact is not None:
            # This field is a template-coverage diagnostic, NOT reference accuracy.
            self.rgb_front_total+=1;self.rgb_front_correct+=int(percept.front_exact)
        action,reason,pred=self.planning.propose(belief,percept.mission)
        self.actions[int(action)]+=1
        decision={'action':int(action),'reason':reason,'predicted_probability':None,
                  'epistemic_sd':None,'unsupported':[],'model_queried':False,
                  'perception_mode':self.perception.mode,'front_template_exact':percept.front_exact}
        if pred is not None:
            decision.update(predicted_probability=round(pred.probability,6),
                epistemic_sd=round(pred.sd,6),unsupported=list(pred.unsupported),
                model_queried=bool(pred.sampled_from_model),
                feedback_calibrated_probability=round(pred.calibrated_probability,6))
        if reason.startswith('deadlock_') or reason=='goal_stance_without_environment_success':
            self.decisions.append(decision);return decision
        old=SimpleNamespace(front=lambda tile=belief.front():tile,
            carrying_key=bool(belief.carrying_key),held_key_color=getattr(belief,'held_key_color',None))
        site=(tuple(belief.pos),int(belief.direction))
        self.pending=(site,int(action),belief.front(),bool(belief.carrying_key),old)
        self.decisions.append(decision);self.step_count+=1
        return decision

    def after_execution(self,action):
        self.memory.executed(action)

    def finish(self,env,obs):
        """Consume terminal public observation only, to verify last action."""
        if self.pending is None:return
        percept=self.perception.sense(env,obs,self.memory.belief.direction)
        belief=self.memory.update(percept)
        site,action,old_front,held,before=self.pending
        verified=self.verifier.check(old_front,belief.front(),action,held)
        self.planning.verified(site,action,verified,before)
        self.pending=None

    def status(self):
        return {'roles':list(self.roles),'perception_mode':self.perception.mode,
                'dynamics':self.dynamics.snapshot(),'verification':self.verifier.snapshot(),
                'recovery_events':dict(self.planning.controller.events),
                'front_exact_template_fraction':(self.rgb_front_correct/self.rgb_front_total if self.rgb_front_total else None)}
