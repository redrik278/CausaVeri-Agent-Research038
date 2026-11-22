"""009B: bounded feedback recovery and memoized intervention-trained predictions.

Only public local MiniGrid observations, prior actions, and observed transitions enter
controllers. Simulator internal state is ONLY allowed to evaluate actions offline.
This is a predictive-model engineering ablation, NOT causal identification.
"""
from __future__ import annotations
from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Optional
import numpy as np
from causaveri_nav.navigation import DOOR, KEY, BALL, WALL, BOX, EMPTY, FLOOR, GOAL, UNSEEN
from causaveri_nav005.inventory import InventoryPlanner
from causaveri_causal008.simulator import FRONT_CODES, DOOR_CODES, CARRY_CODES, OUTCOMES

TYPES={DOOR:'door',KEY:'key',BALL:'ball',WALL:'wall',EMPTY:'empty',FLOOR:'empty',GOAL:'empty'}
EVENT={2:'moved',3:'pickup',4:'drop',5:'toggle'}
COLOR_INDEX={4:0,2:1}  # only two colors in Patch008 training; never imply others were supported


def encode_context(belief, action):
    """Return controlled-model features and limitations, no fabricated evidence.

    Irrelevant default colors (empty/wall) are NOT treated as OOD because color
    is not semantically meaningful for those cells. Colored objects beyond the
    two training colors are marked unsupported; their nominal values are only
    placeholders and cannot justify a risk-based veto.
    """
    front=belief.front();typ=TYPES.get(int(front.typ))
    if typ is None:return None,('unknown_front_type',)
    flags=[]
    state='none'
    if int(front.typ)==DOOR:state={0:'open',1:'closed',2:'locked'}.get(int(front.state),'none')
    carrying='none'
    if belief.carrying_key:
        if int(front.typ)==DOOR:
            held=getattr(belief,'held_key_color',None)
            if held is None:
                carrying='matching_key';flags.append('unknown_held_key_color')
            else:
                carrying='matching_key' if int(held)==int(front.color) else 'wrong_key'
        else:carrying='matching_key'
    if int(front.typ) in (DOOR, KEY, BALL, BOX):
        col=COLOR_INDEX.get(int(front.color))
        if col is None:flags.append('untrained_object_color');col=0
    else:col=0
    return tuple([int(action),FRONT_CODES[typ],DOOR_CODES[state],CARRY_CODES[carrying],col,col,0]),tuple(flags)


@dataclass(frozen=True)
class Forecast:
    event:str
    probability:float
    sd:float
    unsupported:tuple
    sampled_from_model:bool
    calibrated_probability:float


class CachedOutcomeModel:
    """Batch/cache all four output factors once per unique input.

    At most one model ensemble evaluation occurs per unique feature vector;
    subsequent path computations reuse the result. No model is evaluated on
    turn/orientation actions. OOD states cannot authorize behavioral changes.
    """
    def __init__(self, model, max_evals=800):
        self.model=model;self.cache={};self.max_evals=int(max_evals)
        self.calls=0;self.hits=0;self.ood=Counter();self.feedback=defaultdict(Counter)

    def _predict(self,x):
        if x in self.cache:
            self.hits+=1;return self.cache[x],True
        if self.calls>=self.max_evals:return None,False
        arr=np.asarray(x,dtype=np.int64).reshape(1,-1)
        member=self.model.predict_members(arr)[:,0,:]
        means=member.mean(axis=0)
        sds=member.std(axis=0,ddof=1) if len(member)>1 else np.zeros(len(OUTCOMES))
        self.cache[x]=(means,sds)
        self.calls+=1
        return self.cache[x],False

    def forecast(self,belief,action):
        action=int(action)
        if action not in EVENT:return None
        x,flags=encode_context(belief,action)
        if x is None:
            self.ood.update(flags)
            return Forecast(EVENT[action],.5,.5,flags,False,.5)
        if flags:self.ood.update(flags)
        result,cachehit=self._predict(x)
        if result is None:
            return Forecast(EVENT[action],.5,.5,('model_budget_exhausted',)+flags,False,.5)
        j=OUTCOMES.index(EVENT[action])
        p=float(result[0][j]);sd=float(result[1][j])
        counts=self.feedback[(x,EVENT[action])]
        # Shrink toward observed *publicly verifiable* outcomes only once there
        # are at least two such outcomes in precisely this local context.
        posterior=(1.+counts[1])/(2.+counts[0]+counts[1])
        weight=min(.65,(counts[0]+counts[1])/8.) if (counts[0]+counts[1])>1 else 0.
        return Forecast(EVENT[action],p,sd,flags,not cachehit, (1.-weight)*p+weight*posterior)

    def observe_verified(self,belief_before,action,confirmed):
        if confirmed is None or int(action) not in EVENT:return
        x,flags=encode_context(belief_before,action)
        if x is None or flags:return
        counts=self.feedback[(x,EVENT[int(action)])]
        counts[1 if confirmed else 0]+=1

    def forward_probability(self,tile,carrying_key):
        class Proxy:
            def front(self):return tile
        proxy=Proxy();proxy.carrying_key=bool(carrying_key);proxy.held_key_color=None
        forecast=self.forecast(proxy,2)
        # Preserve neutral navigation if unsupported or unavailable; otherwise
        # use bounded cost. No speculative large penalties for color labels.
        if forecast is None or forecast.unsupported:return 1.
        return max(.15,forecast.calibrated_probability)


class OutcomeVerifier:
    """Verify local effects from consecutive PUBLIC partial observations.

    Does not consume env.unwrapped position/carrying or reward; those remain
    offline scoring only. No ground truth from the simulator is passed back.
    """
    @staticmethod
    def compare(front_before,front_after,action,carried_before=False):
        a=int(action)
        if a==5 and front_before.typ==DOOR and front_after.typ==DOOR:
            return bool(int(front_before.state)!=int(front_after.state))
        if a==3 and front_before.typ in (KEY,BALL,BOX):
            return bool(front_after.typ!=front_before.typ)
        if a==4 and carried_before and front_before.typ==EMPTY:
            return bool(front_after.typ==KEY)
        if a==2 and front_before.typ==WALL:return False
        return None


class RecoveryPlanner:
    """Inventory navigation with bounded outcome-based retries, no scan macros."""
    def __init__(self,adapter=None,max_failed_toggles=5):
        self.adapter=adapter
        self.planner=InventoryPlanner(adapter)
        self.max_failed_toggles=int(max_failed_toggles)
        self.failed_toggle_sites=Counter()
        self.events=Counter()
        self.last_site=None
        self.last_verification=None

    def decide(self,belief,mission):
        action,reason=self.planner.act(belief,mission)
        action=int(action);site=(tuple(belief.pos),int(belief.direction))
        if action==5 and self.failed_toggle_sites[site]>=self.max_failed_toggles:
            self.events['bounded_toggle_deadlock']+=1
            return 6,'deadlock_toggle_retry_budget',None
        prediction=None
        if self.adapter is not None and action in EVENT:
            prediction=self.adapter.forecast(belief,action)
            if prediction and prediction.unsupported:self.events['unsupported_prediction']+=1
        # Do NOT turn left/right based solely on a noisy risk score. A one-step
        # probability cannot establish that a scan is informative or beneficial.
        return action,str(reason),prediction

    def feedback(self,site,action,verified,before=None):
        self.last_verification=verified
        if int(action)==5 and verified is False:
            self.failed_toggle_sites[site]+=1;self.events['failed_toggle']+=1
        elif int(action)==5 and verified is True:
            self.failed_toggle_sites.pop(site,None);self.events['successful_toggle']+=1
        if verified is not None and self.adapter is not None and before is not None:
            self.adapter.observe_verified(before,action,verified)

    @property
    def model_calls(self):return self.adapter.calls if self.adapter else 0
