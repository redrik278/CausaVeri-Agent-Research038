"""Risk-aware, short counterfactual-action rollouts wrapped around inventory planning.

Unlike a genuine identified SCM, the model here predicts *population outcome*
probabilities after do(action) under a prepared simulator dataset. The current
belief is only a local symbolic partial observation, and the model lacks full
spatial dynamics. The hierarchical navigator supplies long-horizon goals.

No privileged simulator state is allowed in these interfaces.
"""
from __future__ import annotations
from dataclasses import dataclass
from collections import Counter
import numpy as np
from causaveri_nav.navigation import Tile, WALL, EMPTY, FLOOR, GOAL, KEY, BALL, BOX, DOOR
from causaveri_nav005.inventory import InventoryPlanner
from causaveri_causal008.simulator import FEATURES, OUTCOMES, FRONT_CODES, DOOR_CODES, CARRY_CODES

COLOR_INDEX = {4:0, 2:1}  # yellow=4, blue=2 MiniGrid palette; other colors OOD
TYPE_NAME = {WALL:'wall', EMPTY:'empty', FLOOR:'empty', GOAL:'empty', KEY:'key', BALL:'ball', DOOR:'door'}
EVENT = {2:'moved',3:'pickup',4:'drop',5:'toggle'}


def belief_features(belief, action):
    """Bridge observed local tile/inventory to Patch008 input features.

    Unsupported object types and non-yellow/blue colors trigger explicit OOD
    flags, not a silent reliability claim. Color defaults are ONLY for mapping
    the existing model's feature schema; those instances are marked OOD.
    """
    tile = belief.front()
    typ = TYPE_NAME.get(tile.typ)
    if typ is None: return None, ['unsupported_front_type']
    flags = []
    if int(tile.typ)==DOOR:
        ds = {0:'open',1:'closed',2:'locked'}.get(int(tile.state),'none')
    else: ds = 'none'
    held = bool(belief.carrying_key)
    if held and int(tile.typ)==DOOR:
        c = getattr(belief, 'held_key_color', None)
        if c is None:
            carry='matching_key';flags.append('unknown_key_color')
        else: carry='matching_key' if int(c)==int(tile.color) else 'wrong_key'
    elif held: carry='matching_key'
    else: carry='none'
    color = int(tile.color)
    color_code = COLOR_INDEX.get(color)
    if color_code is None:
        color_code=0;flags.append('out_of_support_tile_color')
    # Patch008 conditioned on two nominal color features; both map the visible
    # front tile here; unknown held-key color remains flagged above.
    x = np.array([int(action), FRONT_CODES[typ],DOOR_CODES[ds],
                  CARRY_CODES[carry], color_code, color_code,0],dtype=np.int64)
    return x, flags


@dataclass
class Prediction:
    action: int
    target_event: str
    probability: float
    epistemic_sd: float
    unsupported: tuple[str,...] = ()
    alternatives: tuple[tuple[int,float],...] = ()


class LearnedOutcomeAdapter:
    """Translate Patch008 trained DynamicsEnsemble into planner action costs."""
    def __init__(self, model): self.model=model

    def assess(self, belief, action):
        action=int(action)
        if action not in EVENT:
            return Prediction(action,'orientation',1.0,0.0)
        x,flags=belief_features(belief,action)
        if x is None:
            return Prediction(action,EVENT[action],0.5,0.5,tuple(flags))
        members=self.model.predict_members(x[None,:])[:,0,:]
        j=OUTCOMES.index(EVENT[action])
        p=float(members[:,j].mean());sd=float(members[:,j].std(ddof=1)) if len(members)>1 else 0.0
        pairs=[]
        for act in (2,3,4,5):
            xx=x.copy();xx[0]=act
            mm=self.model.predict_members(xx[None,:])[:,0,OUTCOMES.index(EVENT[act])]
            pairs.append((act,float(mm.mean())))
        return Prediction(action,EVENT[action],p,sd,tuple(flags),tuple(pairs))

    def forward_probability(self,tile,carrying_key):
        """Path-search cost; cannot infer held key color from a bare tile."""
        class Proxy:
            def front(self):return tile
            held_key_color=None
        obj=Proxy();obj.carrying_key=bool(carrying_key)
        return self.assess(obj,2).probability


class ModelCostPlanner(InventoryPlanner):
    """Reuse verified hierarchical navigation, weight traversals by learned risks."""
    def __init__(self,model):super().__init__(model)


@dataclass
class Decision:
    action:int
    nominal_action:int
    reason:str
    prediction:Prediction|None
    selected_macro:str
    deliberate_deviation:bool


class RiskCounterfactualController:
    """Select between a planned interaction and a two-turn information macro.

    This is a limited three-action heuristic; it is not a full-state SCM rollout.
    The turn pair must return to the original orientation. Every decision is
    logged so an ineffective heuristic cannot masquerade as a research gain.
    """
    def __init__(self,adapter=None,threshold=.6,weight=.7,enable_recovery=True):
        self.adapter=adapter
        self.navigator=ModelCostPlanner(adapter) if adapter else InventoryPlanner()
        self.threshold=float(threshold);self.weight=float(weight)
        self.enable_recovery=bool(enable_recovery)
        self.pending_restore=None
        self.scanned=set()
        self.last_outcome=None
        self.memory=Counter()
        self.decisions=0

    def decide(self,belief,mission):
        self.decisions+=1
        nominal,reason=self.navigator.act(belief,mission)
        if self.pending_restore is not None:
            # Rotate back to original heading before reconsidering the world.
            turn=self.pending_restore;self.pending_restore=None
            return Decision(turn,nominal,'complete_information_turn',None,'scan_restore',turn!=nominal)
        if reason.startswith('deadlock_') or nominal not in EVENT or self.adapter is None:
            return Decision(nominal,nominal,reason,None,'nominal',False)
        pred=self.adapter.assess(belief,nominal)
        key=(tuple(belief.pos),int(belief.direction),int(nominal),int(belief.steps)//12)
        # Information gain is only a surrogate, not calibrated. An earlier
        # verified failed action is a separate reason to inspect surroundings.
        failed=self.memory[(tuple(belief.pos),int(belief.direction),int(nominal),'fail')]
        if self.enable_recovery and key not in self.scanned and (
            (pred.probability < self.threshold and pred.epistemic_sd > .04) or failed>=1):
            self.scanned.add(key)
            self.pending_restore=1
            return Decision(0,nominal,'information_scan_before_'+reason,pred,'scan_left_restore',True)
        return Decision(nominal,nominal,reason,pred,'nominal',False)

    def verify_transition(self,before_pos,before_orientation,action,after_pos,success_event):
        # Called ONLY with post-step feedback for updating retrospective memory.
        self.last_outcome=bool(success_event)
        if int(action) in EVENT and not success_event:
            self.memory[(tuple(before_pos),int(before_orientation),int(action),'fail')]+=1


def compare_actions(adapter_a,adapter_b,belief,nominal):
    a=adapter_a.assess(belief,nominal)
    b=adapter_b.assess(belief,nominal)
    return {'nominal_action':int(nominal),'screened_p':a.probability,
            'unmasked_p':b.probability,'screened_sd':a.epistemic_sd,
            'unmasked_sd':b.epistemic_sd,'ood_flags':sorted(set(a.unsupported+b.unsupported))}
