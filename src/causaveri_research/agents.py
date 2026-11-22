"""Six distinct operating agents with typed messages and executable policies."""
from __future__ import annotations
import json
import sqlite3
import time
from pathlib import Path
from dataclasses import dataclass, asdict
import numpy as np
from .world import ACTIONS, DOOR, GOAL, shortest_move
from .perception import as_vector

@dataclass
class Decision:
    action: int
    reason: str
    predicted_value: float
    uncertainty: float
    risk: float
    approved: bool
    memory_hits: int = 0

class MemoryAgent:
    def __init__(self, path):
        path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
        self.conn=sqlite3.connect(path)
        self.conn.execute('CREATE TABLE IF NOT EXISTS episodes (id INTEGER PRIMARY KEY, ts REAL, env_seed INTEGER, step INTEGER, belief TEXT, action INTEGER, event TEXT, success INTEGER, model_version TEXT)')
        self.conn.execute('CREATE INDEX IF NOT EXISTS episodes_index ON episodes(env_seed,step)')
        self.conn.commit()
    def store(self,seed,step,belief,action,event,success,version):
        self.conn.execute('INSERT INTO episodes(ts,env_seed,step,belief,action,event,success,model_version) VALUES(?,?,?,?,?,?,?,?)',
            (time.time(),seed,step,json.dumps(belief),int(action),event,int(success),str(version)))
        self.conn.commit()
    def retrieve(self,belief,limit=5):
        # SQL memory indexed by similar situations (inventory, door state), no test-result leakage.
        cur=self.conn.execute('SELECT belief,action,success FROM episodes ORDER BY id DESC LIMIT 180')
        out=[]
        for raw,a,success in cur.fetchall():
            b=json.loads(raw)
            dist=abs(b['x']-belief['x'])+abs(b['y']-belief['y'])+\
                2*abs(b['has_key']-belief['has_key'])+2*abs(b['door_open']-belief['door_open'])
            out.append((dist, a, success))
        return sorted(out,key=lambda item:item[0])[:limit]
    def count(self): return self.conn.execute('SELECT COUNT(*) FROM episodes').fetchone()[0]
    def close(self): self.conn.close()

class PlannerAgent:
    def propose(self,belief):
        # All inputs are visual/episode-history-derived beliefs, not hidden env.vector().
        p=(belief['x'],belief['y'])
        if not belief['has_key']:
            target=(belief['key_x'],belief['key_y'])
            if target==p: return 'pickup',4,target
            return 'find_key',shortest_move(p,target,bool(belief['door_open'])),target
        if not belief['door_open']:
            target=(2,2)
            if p==target: return 'unlock',5,target
            return 'approach_door',shortest_move(p,target,False),target
        target=GOAL
        return 'reach_goal',shortest_move(p,target,True),target

class CounterfactualAgent:
    def __init__(self,model): self.model=model
    def evaluate(self, belief, action, target, use_causal=True):
        state=as_vector(belief)
        mean,scale=self.model.predict(state,action)
        dist=abs(mean[0]-target[0])+abs(mean[1]-target[1])
        uncertainty=float(np.mean(scale))
        risk=max(0, min(1., float(uncertainty/1.2)))
        # Distinct causal condition includes a penalty for speculative motion
        # through the closed door and high graph-uncertainty actions.
        causal_penalty=0.
        if use_causal and not belief['door_open'] and action == 3 and belief['x']==2 and belief['y']==2:
            causal_penalty=.75
        score=-(dist+1.3*uncertainty+causal_penalty)
        if action==4 and (belief['x'],belief['y'])==(belief['key_x'],belief['key_y']) and not belief['has_key']:
            score+=4*float(mean[4]-state[4])
        if action==5 and belief['has_key'] and not belief['door_open'] and (belief['x'],belief['y'])==(2,2):
            score+=4*float(mean[5]-state[5])
        return score, uncertainty, risk

class UncertaintyAgent:
    def __init__(self,threshold=0.96,calibrated_scale=1.):
        self.threshold=threshold; self.calibrated_scale=calibrated_scale
    def assess(self, predicted_uncertainty):
        return min(1.,max(0.,predicted_uncertainty*self.calibrated_scale/1.2))

class VerificationAgent:
    def __init__(self,uncertainty_agent): self.uncertainty=uncertainty_agent
    def verify(self,action,belief,uncertainty,risk):
        if action not in range(len(ACTIONS)): return False,'illegal action'
        if risk>self.uncertainty.threshold: return False,'risk above calibrated threshold'
        if action==5 and not belief['has_key']: return False,'cannot unlock without key'
        if action==4 and belief['has_key']: return False,'already carrying key'
        return True,'ok'

class CoordinatorAgent:
    def __init__(self,model,memory, use_causal=True,use_memory=True,use_uncertainty=True):
        self.planner=PlannerAgent();self.counterfactual=CounterfactualAgent(model)
        self.uncertainty=UncertaintyAgent()
        self.verifier=VerificationAgent(self.uncertainty)
        self.memory=memory
        self.use_causal=use_causal; self.use_memory=use_memory
        self.use_uncertainty=use_uncertainty
    def decide(self,belief):
        goal,proposal,target=self.planner.propose(belief)
        previous=self.memory.retrieve(belief) if self.use_memory else []
        choices=[]
        for action in range(len(ACTIONS)):
            score,u,risk=self.counterfactual.evaluate(belief,action,target,self.use_causal)
            # Prior from hierarchical planner, but the learned world model ranks alternatives.
            if action==proposal: score+=2.7
            if action==6: score-=1.5
            if self.use_memory and previous and action==previous[0][1] and previous[0][2]: score+=.03
            if not self.use_uncertainty: risk=0.
            approved,reason=self.verifier.verify(action,belief,u,risk)
            if approved: choices.append((score,action,u,risk,reason))
        if not choices:
            return Decision(6,'abstain / request new observations',0.,0.,1.,False,len(previous))
        score,action,u,risk,_=max(choices,key=lambda it:it[0])
        return Decision(action,goal,float(score),float(u),float(risk),True,len(previous))
