"""Matched bootstrap tree ensembles with learned interventional parent screening.

Outputs are candidate temporal mechanisms, NOT identified causal effects without
additional assumptions. Both models use identical tree budgets and training rows.
"""
from __future__ import annotations
import numpy as np
from sklearn.tree import DecisionTreeClassifier
from .simulator import FEATURES, OUTCOMES


def proba_positive(model,x):
    p=model.predict_proba(x)
    classes=list(model.classes_)
    return p[:,classes.index(1)] if 1 in classes else np.zeros(x.shape[0],dtype=float)


def brier(p,y):
    return float(np.mean((np.asarray(p,dtype=float)-np.asarray(y,dtype=float))**2))


class DynamicsEnsemble:
    def __init__(self, seed=123, k=5, max_depth=6, min_leaf=5, screened=False):
        self.seed=int(seed);self.k=int(k);self.max_depth=int(max_depth)
        self.min_leaf=int(min_leaf);self.screened=bool(screened)
        self.parent_indices={};self.importances={};self.trees={}

    def _tree(self, seed):
        return DecisionTreeClassifier(max_depth=self.max_depth,
                                      min_samples_leaf=self.min_leaf,
                                      random_state=int(seed))

    def screen(self, x_train,y_train,x_structure,y_structure):
        rng=np.random.default_rng(self.seed)
        for j,target in enumerate(OUTCOMES):
            baseline=self._tree(self.seed+41+j)
            baseline.fit(x_train,y_train[:,j])
            base=brier(proba_positive(baseline,x_structure),y_structure[:,j])
            scores=[]
            for feature in range(x_train.shape[1]):
                increments=[]
                for _ in range(4):
                    xp=x_structure.copy()
                    rng.shuffle(xp[:,feature])
                    increments.append(brier(proba_positive(baseline,xp),y_structure[:,j])-base)
                scores.append(float(np.mean(increments)))
            strongest=max(max(scores),0.0)
            # Every output is potentially caused by the assigned action, so
            # include action as an experimental intervention variable.
            selected=[0]+[i for i in range(1,len(FEATURES))
                          if scores[i]>max(0.002,0.06*strongest)]
            self.parent_indices[target]=sorted(set(selected))
            self.importances[target]={FEATURES[i]:round(v,7) for i,v in enumerate(scores)}

    def fit(self,x_train,y_train,x_structure=None,y_structure=None):
        if self.screened:
            if x_structure is None:raise ValueError('Parent screening requires separate structure split')
            self.screen(x_train,y_train,x_structure,y_structure)
        else:
            self.parent_indices={t:list(range(len(FEATURES))) for t in OUTCOMES}
        n=len(x_train);rng=np.random.default_rng(self.seed+123)
        for j,target in enumerate(OUTCOMES):
            cols=self.parent_indices[target]
            self.trees[target]=[]
            for member in range(self.k):
                idx=rng.integers(0,n,size=n)
                tree=self._tree(self.seed+member*103+j)
                tree.fit(x_train[idx][:,cols],y_train[idx,j])
                self.trees[target].append(tree)
        return self

    def predict_members(self,x):
        x=np.asarray(x,dtype=np.int64)
        if x.ndim==1: x=x[None,:]
        results=np.zeros((self.k,len(x),len(OUTCOMES)),dtype=float)
        for j,target in enumerate(OUTCOMES):
            cols=self.parent_indices[target]
            for k,tree in enumerate(self.trees[target]):
                results[k,:,j]=proba_positive(tree,x[:,cols])
        return results

    def predict(self,x):
        m=self.predict_members(x)
        return m.mean(axis=0),m.var(axis=0)

    def graph_report(self):
        return {'name':'predictive_interventional_parent_screen' if self.screened else 'unmasked_baseline',
                'not_identified_SCM':True,
                'source_nodes':list(FEATURES),'target_nodes':list(OUTCOMES),
                'parents':{t:[FEATURES[i] for i in self.parent_indices[t]] for t in OUTCOMES},
                'permutation_validation_brier_delta':self.importances,
                'warning':'Predictive parents under controlled interventions; not proof of graph identifiability.'}


def metrics(y,p):
    y=np.asarray(y);p=np.asarray(p)
    classification=(p>=0.5).astype(int)
    vals={}
    for j,target in enumerate(OUTCOMES):
        true=y[:,j];pred=classification[:,j]
        tp=int(np.sum((pred==1)&(true==1)))
        fp=int(np.sum((pred==1)&(true==0)))
        fn=int(np.sum((pred==0)&(true==1)))
        f1=2*tp/max(1,(2*tp+fp+fn))
        # Ten-bin expected calibration error; exploratory with small splits.
        conf=p[:,j]; ece=0.0
        for a,b in zip(np.linspace(0,1,11)[:-1],np.linspace(0,1,11)[1:]):
            inbin=(conf>=a)&(conf<b if b<1 else conf<=b)
            if inbin.any():
                ece+=float(inbin.mean())*abs(float(conf[inbin].mean())-float(true[inbin].mean()))
        vals[target]={'brier':round(brier(conf,true),6),'f1':round(f1,6),
                      'ece10':round(ece,6),'positive_n':int(true.sum())}
    vals['macro_brier']=round(float(np.mean((p-y)**2)),6)
    vals['macro_f1']=round(float(np.mean([vals[t]['f1'] for t in OUTCOMES])),6)
    vals['macro_ece10']=round(float(np.mean([vals[t]['ece10'] for t in OUTCOMES])),6)
    return vals


def paired_bootstrap_delta(y,p_screened,p_unmasked,seed=123,replicates=1000):
    """Positive delta means screened model has lower paired Brier loss."""
    rng=np.random.default_rng(seed)
    y=np.asarray(y)
    per_case_u=np.mean((p_unmasked-y)**2,axis=1)
    per_case_s=np.mean((p_screened-y)**2,axis=1)
    diff=per_case_u-per_case_s
    idx=rng.integers(0,len(diff),size=(replicates,len(diff)))
    dist=diff[idx].mean(axis=1)
    return {'n':int(len(diff)),'unmasked_minus_screened_brier':round(float(diff.mean()),7),
            'ci95':[round(float(v),7) for v in np.quantile(dist,[.025,.975])],
            'exploratory':True}
