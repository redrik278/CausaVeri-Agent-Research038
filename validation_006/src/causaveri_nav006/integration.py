"""Honest MiniGrid integration: public symbolic belief + live RGB VLM verifier.

The numeric dynamics component estimates P(move | front tile, key) from
separate randomized MiniGrid training episodes. This is an action-outcome
model, NOT an identified structural causal model or full counterfactual SCM.
The VLM sees the rendered *public local observation*; its predictions are
measured and can veto an interaction. The structured map remains available,
so this is an assisted-hybrid, NOT a vision-only agent.
"""
from __future__ import annotations
import base64, io, json, re, time
from collections import Counter
from dataclasses import dataclass
import numpy as np
from PIL import Image
import requests
from causaveri_nav.navigation import DOOR, KEY, BALL, BOX, WALL, EMPTY, FLOOR, GOAL, UNSEEN
from causaveri_nav005.inventory import InventoryBeliefMap, InventoryPlanner

FRONT_CLASSES={
    EMPTY:'empty', FLOOR:'empty', WALL:'wall', DOOR:'door', KEY:'key',
    BALL:'ball', BOX:'box', GOAL:'goal', UNSEEN:'unknown'
}
VALID_FRONT=set(FRONT_CLASSES.values())


def parse_vlm_front(text):
    """Strict JSON parser, never treats malformed model output as verified."""
    if isinstance(text,list):
        text=' '.join(str(part.get('text','')) for part in text if isinstance(part,dict))
    match=re.search(r'\{[^{}]*\}',str(text), re.S)
    if match is None:raise ValueError('VLM returned no JSON object')
    obj=json.loads(match.group(0))
    name=str(obj.get('front_type','')).strip().lower()
    if name not in VALID_FRONT:raise ValueError('VLM front_type missing or invalid')
    return name


class LocalFrontVLM:
    """Queries a local OpenAI-compatible server. Real image bytes in request."""
    def __init__(self,url='http://127.0.0.1:18888/v1/chat/completions',timeout=150):
        self.url=url;self.timeout=int(timeout);self.calls=0
        base=url.rsplit('/chat/completions',1)[0]
        response=requests.get(base+'/models',timeout=12)
        response.raise_for_status()
        self.model_id=str(response.json()['data'][0]['id'])
    def recognize_front(self,rgb,mission):
        buf=io.BytesIO()
        Image.fromarray(np.asarray(rgb,dtype=np.uint8)).save(buf,'PNG')
        uri='data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode('ascii')
        prompt=(
            'You see the local forward-facing view of a MiniGrid/BabyAI environment. '
            'The agent faces upwards in this image. Look only at the CELL directly '
            'in front of the agent (one tile forward), not the distant mission target. '
            'Classify that tile as exactly one of: empty, wall, door, key, ball, box, goal, unknown. '
            'If visibility is ambiguous choose unknown. Do not infer a global map. '
            'Return ONLY JSON {"front_type":"..."}. Mission: '+str(mission)
        )
        payload={'model':self.model_id,'messages':[{'role':'user','content':[
            {'type':'text','text':prompt},
            {'type':'image_url','image_url':{'url':uri}}]}],
            'temperature':0,'max_tokens':90}
        start=time.monotonic()
        resp=requests.post(self.url,json=payload,timeout=self.timeout)
        resp.raise_for_status()
        self.calls+=1
        raw=resp.json()['choices'][0]['message']['content']
        try:
            return {'front_type':parse_vlm_front(raw),'valid':True,
                    'latency_seconds':round(time.monotonic()-start,3),
                    'error':None}
        except (ValueError,TypeError,json.JSONDecodeError) as exc:
            return {'front_type':'unknown','valid':False,
                    'latency_seconds':round(time.monotonic()-start,3),
                    'error':str(exc)}


class OutcomeEnsemble:
    """Ensemble trained on disjoint *training seeds*; no test labels used.

    Models use MiniGrid public tile semantics as priors, a limitation to report.
    """
    def __init__(self, models):
        if not models:raise ValueError('Need at least one trained outcome model')
        self.models=list(models)
    def forward_probability(self,tile,carrying_key):
        return float(np.mean([m.forward_probability(tile,carrying_key) for m in self.models]))
    def forward_distribution(self,tile,carrying_key):
        vals=np.array([m.forward_probability(tile,carrying_key) for m in self.models],float)
        return float(vals.mean()), float(vals.std(ddof=1) if len(vals)>1 else 0.)


@dataclass
class AgentDecision:
    action:int
    reason:str
    planned_action:int
    predicted_forward_prob:float
    outcome_uncertainty:float
    vetoed:bool=False
    vlm_front:str|None=None
    vlm_valid:bool=False
    vlm_correct:bool|None=None


class PlanningAgent:
    def __init__(self,world_model=None):self.impl=InventoryPlanner(world_model)
    def propose(self,belief,mission):return self.impl.act(belief,mission)

class CounterfactualAgent:
    """One-step alternative-action screen; *not* causal SCM counterfactuals."""
    def __init__(self,world_model=None):self.model=world_model
    def compare(self,belief,action):
        if self.model is None:return 0.,0.
        return self.model.forward_distribution(belief.front(),belief.carrying_key)

class UncertaintyAgent:
    def evaluate(self,mean,sd):return {'forward_prob':mean,'model_disagreement':sd}

class VerificationAgent:
    def approve(self,action,front_symbolic,vlm_front=None,vlm_valid=False):
        """Advisory VLM gate: veto obvious interaction disagreement.

        A VLM disagreement is not ground truth. We log every gate and test
        whether gates harm or improve completion rates.
        """
        if not vlm_valid or vlm_front in (None,'unknown'):return action,False
        if action==3 and front_symbolic not in ('key','ball','box'):
            return action,False  # existing planner issue: do not blame VLM
        if action==3 and vlm_front in ('wall','empty','door','goal'):
            return 0,True
        if action==5 and front_symbolic=='door' and vlm_front in ('empty','wall'):
            return 0,True
        return action,False

class MemoryAgent:
    def __init__(self):self.counts=Counter();self.last=None
    def record(self,decision,reason):
        self.counts[reason]+=1;self.last=(decision,reason)

class CoordinatorAgent:
    def __init__(self, model=None):
        self.planner=PlanningAgent(model)
        self.counterfactual=CounterfactualAgent(model)
        self.uncertainty=UncertaintyAgent()
        self.verifier=VerificationAgent()
        self.memory=MemoryAgent()
    def act(self,belief,mission,front_observation=None):
        action,reason=self.planner.propose(belief,mission)
        mean,sd=self.counterfactual.compare(belief,action)
        risk=self.uncertainty.evaluate(mean,sd)
        vlm=front_observation or {}
        front_label=FRONT_CLASSES.get(belief.front().typ,'unknown')
        matched=None
        if vlm.get('valid') and vlm.get('front_type')!='unknown':
            matched=(vlm['front_type']==front_label)
        approved,veto=self.verifier.approve(action,front_label,vlm.get('front_type'),bool(vlm.get('valid')))
        if veto:reason='vlm_veto_'+reason
        result=AgentDecision(int(approved),reason,int(action),risk['forward_prob'],
            risk['model_disagreement'],veto,vlm.get('front_type'),bool(vlm.get('valid')),matched)
        self.memory.record(result,reason)
        return result


def render_public_rgb(env,raw_obs,tile_size=16):
    """RGB from current PUBLIC partial observation; no env state inspection."""
    from minigrid.wrappers import RGBImgPartialObsWrapper
    renderer=RGBImgPartialObsWrapper(env,tile_size=tile_size)
    return np.asarray(renderer.observation(raw_obs)['image'],dtype=np.uint8)
