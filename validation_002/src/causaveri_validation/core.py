"""Episode-disjoint, intervention-aware dynamics evaluation (local CPU).

This is a methodological VALIDATION OF A SYNTHETIC WORLD MODEL. It is not an
identified structural-causal-model proof, nor published benchmark performance.
"""
from __future__ import annotations
import csv, json, pickle, time
from pathlib import Path
import numpy as np
from sklearn.ensemble import ExtraTreesRegressor
from causaveri_research.world import KeyDoorWorld, ACTIONS, oracle_policy, STATE_FIELDS
from causaveri_research.causal import featurize, FEATURE_NAMES


def atomic_json(path, obj):
    p = Path(path); p.parent.mkdir(parents=True, exist_ok=True)
    temp = p.with_suffix(p.suffix + '.tmp')
    temp.write_text(json.dumps(obj, indent=2, default=lambda a: float(a) if isinstance(a, np.floating) else int(a) if isinstance(a, np.integer) else str(a)),encoding='utf-8')
    temp.replace(p)


def write_csv(path, rows, columns=None):
    p=Path(path); p.parent.mkdir(parents=True,exist_ok=True)
    cols=columns or (list(rows[0]) if rows else [])
    with p.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); w.writerows(rows)


class JamKeyDoorWorld(KeyDoorWorld):
    """Explicit mechanism-shift variant. Jam failures are observable only via sound/event.
    Not a native MiniGrid environment. Unsupported hidden confounders remain possible.
    """
    def __init__(self,*args,jam_probability=0.35,**kwargs):
        self.jam_probability=float(jam_probability)
        super().__init__(*args,**kwargs)
    def step(self, action):
        if (int(action)==5 and self.holding and not self.door_open and
            abs(self.x-3)+abs(self.y-2)<=1 and self.rng.random()<self.jam_probability):
            before=self.vector()
            self.steps+=1; self.last_event='door_jammed'
            return self.observation(),-0.01,self.steps>=self.max_steps,{'event':'door_jammed','prior':before.tolist()}
        return super().step(action)


def sample_episodes(start_seed: int, episodes: int, jam_probability=0.0, explore=0.3, max_steps=48):
    """Samples complete episodes, preserving group boundaries and action outcome labels."""
    X=[]; Y=[]; episode_ids=[]; regimes=[]; actions=[]; events=[]; before_states=[]
    for seed in range(start_seed,start_seed+episodes):
        env=JamKeyDoorWorld(seed=seed,max_steps=max_steps,jam_probability=jam_probability)
        rng=np.random.default_rng(seed+123456)
        for step in range(max_steps):
            before=env.vector().copy()
            a=int(rng.integers(len(ACTIONS))) if rng.random()<explore else int(oracle_policy(before))
            _,_,done,info=env.step(a)
            X.append(featurize(before,a));Y.append(env.vector().copy())
            episode_ids.append(seed);regimes.append(env.regime);actions.append(a)
            events.append(info['event']);before_states.append(before)
            if done:break
    return {'X':np.asarray(X,float),'Y':np.asarray(Y,float),
            'episode_id':np.asarray(episode_ids,dtype=int), 'regime':np.asarray(regimes,int),
            'action':np.asarray(actions,int),'event':np.asarray(events),
            'S':np.asarray(before_states,float)}


def fit_mask(X,Y,random_state=11):
    """Train-only predictive-dependence screening; not identified causal edges."""
    rng=np.random.default_rng(random_state)
    model=ExtraTreesRegressor(n_estimators=48,max_depth=15,random_state=random_state,n_jobs=1)
    model.fit(X,Y)
    use=rng.choice(len(X),size=min(350,len(X)),replace=False)
    baseline=model.predict(X[use]);base=((baseline-Y[use])**2).mean(axis=0)
    effect=np.zeros((Y.shape[1],X.shape[1]))
    for j in range(X.shape[1]):
        perm=X[use].copy();perm[:,j]=rng.permutation(perm[:,j]);p=model.predict(perm)
        effect[:,j]=np.maximum(((p-Y[use])**2).mean(axis=0)-base,0)
    threshold=np.maximum(effect.max(axis=1,keepdims=True)*0.08,0.00015)
    mask=effect>=threshold
    # Preserve action support and avoid degenerate outputs.
    for j in range(len(mask)):
        if mask[j].sum()<2:
            mask[j,:]=False
            mask[j,j]=True
            mask[j,len(STATE_FIELDS):]=True
    return mask,effect


class DynamicsModel:
    """Equal-budget masked/unmasked per-variable bootstrapped ExtraTrees ensembles."""
    def __init__(self,masked=True,n_members=3,n_estimators=8,random_state=17):
        self.masked=masked; self.n_members=n_members;self.n_estimators=n_estimators;self.random_state=random_state
        self.mask=None;self.effect=None;self.models=[]
    def fit(self,X,Y,mask=None):
        self.mask=np.asarray(mask,dtype=bool) if mask is not None and self.masked else np.ones((Y.shape[1],X.shape[1]),dtype=bool)
        if self.masked and mask is None: raise ValueError('Masked model requires train-only mask')
        self.models=[];rng=np.random.default_rng(self.random_state)
        for k in range(self.n_members):
            idx=rng.choice(len(X),len(X),replace=True)
            member=[]
            for j in range(Y.shape[1]):
                learner=ExtraTreesRegressor(n_estimators=self.n_estimators,max_depth=14,n_jobs=1,random_state=self.random_state+31*k+j)
                learner.fit(X[idx][:,self.mask[j]],Y[idx,j]);member.append(learner)
            self.models.append(member)
        return self
    def predict_members(self,X):
        X=np.asarray(X,float)
        if X.ndim==1:X=X[None,:]
        return np.stack([np.column_stack([m.predict(X[:,self.mask[j]]) for j,m in enumerate(member)]) for member in self.models])
    def predict(self,X):
        preds=self.predict_members(X)
        return preds.mean(axis=0), preds.std(axis=0)


def outcome_metrics(model,batch,calibration_radius=None):
    target=batch['Y']; avg,sd=model.predict(batch['X'])
    per_sample=np.mean(np.abs(avg-target),axis=1)
    absmax=np.max(np.abs(avg-target),axis=1)
    one_step_error=float(((avg-target)**2).mean())
    # Door state after action is binary. Clip regressor output before Brier.
    door_prob=np.clip(avg[:,5],0,1);door_label=target[:,5]
    result={'transitions':int(len(target)),'episodes':int(len(set(batch['episode_id']))),
            'mse':one_step_error,'mae':float(per_sample.mean()),
            'brier_door_open':float(np.mean((door_prob-door_label)**2)),
            'mean_ensemble_spread':float(np.mean(sd)),
            'fail_unlock_interventions':int(np.sum(batch['event']=='door_jammed'))}
    if calibration_radius is not None:
        result['transition_joint_state_coverage']=float(np.mean(absmax<=calibration_radius))
        groups=sorted(set(batch['episode_id']))
        result['episode_joint_state_coverage']=float(np.mean([np.max(absmax[batch['episode_id']==episode])<=calibration_radius for episode in groups]))
        result['calibration_radius']=float(calibration_radius)
    return result


def bootstrap_diff(a,b,seed=817,reps=2000):
    a=np.asarray(a,float);b=np.asarray(b,float)
    if len(a)!=len(b) or len(a)==0: raise ValueError('paired samples required')
    diff=a-b;rng=np.random.default_rng(seed)
    ids=rng.integers(0,len(diff),size=(reps,len(diff)))
    boots=diff[ids].mean(axis=1)
    return {'paired_n':len(diff),'mean_difference_A_minus_B':float(diff.mean()),
            'bootstrap_95pct_ci':list(map(float,np.quantile(boots,[0.025,.975])))}


def by_episode_losses(model,batch):
    pred,_=model.predict(batch['X']); per=((pred-batch['Y'])**2).mean(axis=1)
    return {int(s):float(per[batch['episode_id']==s].mean()) for s in sorted(set(batch['episode_id']))}


def run_dynamics(out, train_episodes=60, calibration_episodes=22, test_episodes=30, jam_probability=0.35):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    # Fixed nonoverlapping episode-ID spaces; no global reset leakage.
    train=sample_episodes(11000,train_episodes)
    calibr=sample_episodes(21000,calibration_episodes)
    test=sample_episodes(31000,test_episodes)
    shift=sample_episodes(41000,test_episodes,jam_probability=jam_probability)
    groups=[set(b['episode_id']) for b in (train,calibr,test,shift)]
    assert all(groups[i].isdisjoint(groups[j]) for i in range(4) for j in range(i+1,4))
    mask,effect=fit_mask(train['X'],train['Y'])
    models={}
    for name,is_masked in [('causal_screen_masked',True),('matched_unmasked',False)]:
        model=DynamicsModel(masked=is_masked).fit(train['X'],train['Y'],mask=mask if is_masked else None)
        models[name]=model
        with (out/f'{name}.pkl').open('wb') as f:pickle.dump(model,f)
    radii={}
    for name,model in models.items():
        pred,_=model.predict(calibr['X'])
        per_episode=np.array([max(np.max(np.abs(pred[calibr['episode_id']==s]-calibr['Y'][calibr['episode_id']==s]),axis=1)) for s in sorted(set(calibr['episode_id']))])
        # Episode-block conformal quantile; finite sample correction; conservative at small n.
        quantile=min(1.0,np.ceil((len(per_episode)+1)*.9)/len(per_episode))
        radii[name]=float(np.quantile(per_episode,quantile,method='higher'))
    result={'protocol':{'train_seeds':[11000,11000+train_episodes-1],
                        'calibration_seeds':[21000,21000+calibration_episodes-1],
                        'test_seeds':[31000,31000+test_episodes-1],
                        'shift_seeds':[41000,41000+test_episodes-1],
                        'jam_probability':jam_probability,'train_samples':len(train['X']),
                        'calibration_samples':len(calibr['X']),
                        'notes':'Synthetic KeyDoor world; train-only predictive-edge screen; VLM is not involved in this state-supervised offline analysis.'},
            'edges_screened':[[STATE_FIELDS[j],FEATURE_NAMES[i],float(effect[j,i])] for j,i in zip(*np.where(mask))],
            'models':{},'comparisons':{}}
    for name,model in models.items():
        result['models'][name]={'iid_heldout':outcome_metrics(model,test,radii[name]),
                                'jam_heldout':outcome_metrics(model,shift,radii[name]),
                                'calibration_q90_episode_worst_error':radii[name]}
    for condition,data in [('iid_heldout',test),('jam_heldout',shift)]:
        a=by_episode_losses(models['causal_screen_masked'],data)
        b=by_episode_losses(models['matched_unmasked'],data)
        result['comparisons'][condition+'_per_episode_mse_diff']=bootstrap_diff([a[s] for s in a],[b[s] for s in b])
    atomic_json(out/'dynamics_validation.json',result)
    rows=[]
    for model_name,conditions in result['models'].items():
        for cond in ('iid_heldout','jam_heldout'):
            rows.append({'model':model_name,'condition':cond,**conditions[cond]})
    write_csv(out/'dynamics_results.csv',rows)
    return result
