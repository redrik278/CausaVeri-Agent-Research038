"""Closed-loop route-action planning with real retry/detour/time-probe choices.

Crucially a change in model belief changes action scores. Stage 009 compared
predictors without reliably changing the chosen actions; this planner does not.
"""
from __future__ import annotations
from causaveri_prepub.lab import START,STANCE,plan_path,goal_path
from .beliefs import StructuredBelief,GenericHistoryBelief
from .engine import GATES

def route_moves(state,opened,gate):
    return len(plan_path(state,STANCE[gate],opened))

def downstream(gate,opened):
    return len(goal_path(STANCE[gate],opened|{gate}))

def elapsed_for(g,now,first):
    return None if first[g] is None else max(0,now-first[g])

def oracle_remaining(g,attempts,first,now,hidden):
    kind,n=hidden[g]
    if kind=='attempt':return max(1,n-attempts[g]+1)
    if kind=='clock':
        return (n+2 if first[g] is None else max(0,n-(now-first[g]))+1)
    raise ValueError(kind)

def evaluate(state,opened,attempts,first,now,policy,model,hidden=None):
    """Only oracle may receive hidden profile. All other decisions are history only."""
    if policy=='oracle' and hidden is None:raise ValueError('oracle-only hidden argument missing')
    score={};est={}
    for g in GATES:
        elapsed=elapsed_for(g,now,first)
        if policy=='oracle':remaining=oracle_remaining(g,attempts,first,now,hidden)
        elif policy=='retry_heuristic':
            remaining=1 if (g=='short' and attempts[g]<3) or g=='detour' else 30
        else:
            remaining=model.expected_gate_actions(g,attempts[g],elapsed)
            # A conservative explicit escape hatch for repeatedly falsified
            # hypotheses: does not inspect the actual hidden mechanism.
            if not model.frozen:remaining+=max(0,attempts[g]-4)*2.0
            else:remaining+=max(0,attempts[g]-5)*2.0
        try:score[g]=route_moves(state,opened,g)+downstream(g,opened)+remaining
        except RuntimeError:score[g]=float('inf')
        est[g]=round(remaining,5)
    best=min(GATES,key=lambda g:(score[g],g!='short'))
    if score[best]==float('inf'):raise RuntimeError('no feasible path')
    e=elapsed_for(best,now,first)
    if state!=STANCE[best]:return best,'move',score,est
    if policy=='oracle' and first[best] is not None:
        if hidden[best][0]=='clock' and e<hidden[best][1]:return best,'wait',score,est
    if isinstance(model,StructuredBelief) and attempts[best]>=1:
        # This is a real action 6 (native MiniGrid no-op), used ONLY when a
        # clock mechanism is plausible and detouring is not cheaper.
        time_weight=model.time_hypothesis(best)
        if time_weight>.35 and e is not None and e<4:
            return best,'wait',score,est
    if isinstance(model,GenericHistoryBelief) and attempts[best]>=1:
        pnow=model.predict(best,attempts[best],e)
        pafter=model.predict(best,attempts[best],(e or 0)+2)
        if pafter-pnow>.24 and 2+1/max(.05,pafter)<1/max(.05,pnow):
            return best,'wait',score,est
    return best,'toggle',score,est
