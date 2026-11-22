"""Public-state decision policies. Oracle is deliberately segregated."""
from __future__ import annotations
from .mechanisms import COST_SUCCESS,COST_FAILURE,mechanics_probability

ARMS=('heuristic','unmasked','screened','random_size_mask','screened_frozen','oracle')


def expected_cost(action,p):
    return COST_SUCCESS[action]*p+COST_FAILURE[action]*(1-p)


def greedy_action(observation,predictor):
    preds={}
    for action in ('short','long'):
        context={'route':action,'load':observation['load'],**observation[action]}
        preds[action]=predictor.predict(context)
    costs={a:expected_cost(a,preds[a]['p']) for a in ('short','long')}
    costs['safe']=6.
    selected=min(('short','long','safe'),key=lambda a:(costs[a],('short','long','safe').index(a)))
    return selected,preds,costs


def choose_heuristic(observation):
    # Nonlearning rule using public material only; no mechanism oracle.
    if observation['short']['material']=='steel' and observation['load']=='low':return 'short'
    if observation['long']['material']=='wood':return 'long'
    return 'safe'


def choose_oracle(world):
    # Only upper bound: explicitly sees hidden mechanism and true probabilities.
    obs=world.public_observation()
    costs={'safe':6.}
    for action in ('short','long'):
        ctx={'route':action,'load':obs['load'],**obs[action]}
        costs[action]=expected_cost(action,mechanics_probability(action,ctx['material'],ctx['load'],
                                                              world._mode(world.index)))
    return min(('short','long','safe'),key=lambda a:(costs[a],('short','long','safe').index(a)))
