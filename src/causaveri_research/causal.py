"""Actual fitted, bootstrapped transition dynamics; sparse interventional graph probes.
Model is not assumed to identify a unique true causal DAG under confounding.
"""
from __future__ import annotations
import pickle
from pathlib import Path
import numpy as np
from sklearn.ensemble import ExtraTreesRegressor
from .world import ACTIONS, STATE_FIELDS

DIM=len(STATE_FIELDS)
FEATURE_NAMES=STATE_FIELDS+tuple('action_'+x for x in ACTIONS)

def featurize(state, action):
    oh=np.zeros(len(ACTIONS), dtype=float); oh[int(action)]=1
    return np.concatenate([np.asarray(state,dtype=float),oh])

class CausalDynamicsEnsemble:
    def __init__(self, members=5, seed=17):
        self.members=members; self.seed=seed; self.models=[]
        self.mask=np.ones((DIM,len(FEATURE_NAMES)),dtype=int)
        self.graph_importance=None
    def fit(self, X, Y, interventions=None):
        X=np.asarray(X,float);Y=np.asarray(Y,float)
        if len(X)<30 or X.shape[1]!=len(FEATURE_NAMES) or Y.shape[1]!=DIM:
            raise ValueError('Invalid training matrices')
        rng=np.random.default_rng(self.seed)
        self.models=[]
        for k in range(self.members):
            ids=rng.choice(len(X), len(X), replace=True)
            m=ExtraTreesRegressor(n_estimators=24,max_depth=13,
                                  min_samples_leaf=1,n_jobs=1,random_state=self.seed+k)
            m.fit(X[ids],Y[ids])
            self.models.append(m)
        # Interventional feature permutation tests are screening heuristics, not causal identification.
        ix=np.arange(len(X))
        if interventions is not None:
            intervention_indices=np.flatnonzero(np.asarray(interventions)>=0)
            if len(intervention_indices)>30: ix=intervention_indices
        ix=rng.choice(ix,min(180,len(ix)),replace=False)
        base=np.mean(np.stack([m.predict(X[ix]) for m in self.models]),axis=0)
        base_err=np.mean((Y[ix]-base)**2,axis=0)
        imp=np.zeros((DIM,X.shape[1]))
        for j in range(X.shape[1]):
            xperm=X[ix].copy(); xperm[:,j]=rng.permutation(xperm[:,j])
            perm=np.mean(np.stack([m.predict(xperm) for m in self.models]),axis=0)
            imp[:,j]=np.maximum(0,np.mean((Y[ix]-perm)**2,axis=0)-base_err)
        self.graph_importance=imp
        # Predictive dependence candidates. Mask is reported; do not treat as identified DAG.
        self.mask=(imp>np.maximum(np.max(imp,axis=1,keepdims=True)*.04, .00015)).astype(int)
        return self
    def predict_members(self,state,action):
        x=featurize(state,action).reshape(1,-1)
        return np.stack([m.predict(x)[0] for m in self.models])
    def predict(self,state,action):
        preds=self.predict_members(state,action)
        mean=preds.mean(axis=0)
        mean[:2]=np.clip(mean[:2],[0,0],[5,4])
        mean[4:7]=np.clip(mean[4:7],0,1)
        return mean, preds.std(axis=0)
    def counterfactual(self,factual_state,factual_action,observed_next,alternative_action):
        # Additive-noise abduction/action/prediction approximation. Categorical causal
        # counterfactuals not identifiable by this approximation alone.
        factual_prediction,_=self.predict(factual_state,factual_action)
        noise=np.asarray(observed_next)-factual_prediction
        alternative,_=self.predict(factual_state,alternative_action)
        return alternative+noise
    def rollout(self,state,actions):
        trajectory=[];current=np.asarray(state,dtype=float)
        total_uncertainty=0.
        for a in actions:
            current,scale=self.predict(current,a)
            trajectory.append(current.copy());total_uncertainty+=float(np.mean(scale))
        return trajectory, total_uncertainty
    def save(self,path):
        p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('wb') as f: pickle.dump(self,f)
    @staticmethod
    def load(path):
        with Path(path).open('rb') as f: return pickle.load(f)
