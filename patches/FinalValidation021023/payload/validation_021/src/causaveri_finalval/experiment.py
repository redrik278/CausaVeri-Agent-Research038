"""All-in-one pre-submission native MiniGrid + BabyAI scientific validation.

Runs Stage 021 held-out mechanisms, Stage 022 direct learned-weight transfer
into an altered native BabyAI mission, and Stage 023 independent statistics
and algorithm-level baselines; no claim of SOTA or SCM identification.
"""
from __future__ import annotations
import argparse,copy,csv,datetime,hashlib,json,random,statistics,traceback
from collections import defaultdict
from pathlib import Path
from .world import (GATES,FAMILIES,PRIMARY,layout,profile,training_profile,make_world,hunit)
from .agents import (POLICIES,init_models,TabularRL,frozen_copy,state_key,choose,odometry,opened_by_observation)

def mean(xs):return sum(xs)/len(xs) if xs else 0.
def dump(path,obj):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,indent=2,sort_keys=True,default=str)+'\n',encoding='utf8')
def csvwrite(path,rows):
    if not rows:return
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def play(engine,seed,geom,phys,policy,model,budget,babyai=False,paint=False,learning=True,trace=False):
    """Decision code does not read hidden physics or native env state after reset.

    Physics enters only through the native world and in oracle-scoring.
    Perception is MiniGrid's public egocentric object/door observation, not RGB.
    """
    w=make_world(engine,seed,geom,phys,budget,babyai,paint)
    pos=geom.start;opened=set();first={g:None for g in GATES};attempts={g:0 for g in GATES}
    toggles=0;waits=0;switches=0;last=None;steps_to_open=None;decisions=[];feedback=[]
    try:
        while not w.done and not opened:
            g,act,scores=choose(geom,pos,opened,attempts,first,w.steps,policy,model,phys if policy=='oracle' else None,babyai=babyai)
            if last is not None and last!=g:switches+=1
            last=g
            if trace and len(decisions)<150:
                decisions.append({'t':w.steps,'pos':pos,'gate':g,'action':act,
                    'attempts':dict(attempts),'scores':{k:round(v,3) for k,v in scores.items()}})
            if act=='move':
                for a in geom.path(pos,geom.stance[g],opened):
                    if w.done:break
                    w.step(a);pos=odometry(pos,a,geom,opened)
            elif act=='wait':
                w.step(6);waits+=1
            elif act=='toggle':
                if pos!=geom.stance[g]:raise AssertionError('toggle performed away from gate')
                before=w.public_front()
                if first[g] is None:first[g]=w.steps
                at=attempts[g];elapsed=w.steps-first[g]
                skey=state_key(attempts,first,w.steps)
                oldsteps=w.steps
                after=w.step(5)
                succeeded=opened_by_observation(before,after)
                attempts[g]+=1;toggles+=1
                if succeeded:opened.add(g);steps_to_open=w.steps
                nxt=state_key(attempts,first,w.steps)
                if learning and hasattr(model,'update'):
                    if isinstance(model,TabularRL):
                        reward=15.0 if succeeded else -max(1,w.steps-oldsteps)
                        model.update(skey,g,reward,nxt,succeeded)
                    else:model.update(g,at,elapsed,int(succeeded))
                feedback.append({'gate':g,'attempt_before':at,'elapsed':elapsed,'opened':int(succeeded)})
            else:raise ValueError(act)
        if opened and not w.done:
            for a in geom.finish_path(pos,opened,babyai):
                if w.done:break
                w.step(a);pos=odometry(pos,a,geom,opened)
            # BabyAI verifier is evaluated after action; it should terminate
            # upon facing the original target via the last planned step.
        actual=w.success
        if not w.verify():raise AssertionError('native object identity broken')
        native_pose=w.env.unwrapped.agent_pos if hasattr(w,'env') else w._pos[:2]
        odometry_correct=tuple(map(int,native_pose))==pos[:2]
        if not odometry_correct:raise AssertionError('action odometry disagrees with true pose')
        row={'engine':w.engine_name,'policy':policy,'seed':seed,'success':int(actual),
            'steps':w.steps,'toggles':toggles,'waits':waits,'route_switches':switches,
            'first_gate':feedback[0]['gate'] if feedback else 'none',
            'opened_gate':next(iter(opened)) if opened else 'none',
            'identity_violations':w.identity_violations,'odometry_correct':int(odometry_correct),
            'n_feedback_records':len(feedback),'paint_changed':int(paint),
            'babyai_verifier_native':int(babyai and w.engine_name=='babyai_native_verifier'),
            'learned_weights_shared_with_minigrid':int(babyai and policy in ('structured','generic','structured_frozen'))}
        return row,{'decisions':decisions,'feedback':feedback}
    finally:w.close()

def training_records(engine,seed,geom,phys,budget):
    """ONE common scripted sequence of real physical outcomes for all learners.

    Staged observation collection, separate from evaluation seeds. Both six-
    scalar models see exactly the same gate actions and feedback. Q/Dyna use
    the same macro transitions.
    """
    w=make_world(engine,seed,geom,phys,budget,False)
    position=geom.start;opened=set();first={g:None for g in GATES};attempts={g:0 for g in GATES}
    observations=[]
    try:
        for t in range(9):
            g=GATES[(seed+t//3)%2]
            if opened or w.done:break
            try:path=geom.path(position,geom.stance[g],opened)
            except RuntimeError:break
            for a in path:
                if w.done:break
                w.step(a);position=odometry(position,a,geom,opened)
            if w.done:break
            if t%3==2:
                for _ in range(3):
                    if w.done:break
                    w.step(6)
            if w.done:break
            before=w.public_front();at=attempts[g]
            if first[g] is None:first[g]=w.steps
            elapsed=w.steps-first[g]
            s=state_key(attempts,first,w.steps)
            after=w.step(5)
            y=int(opened_by_observation(before,after));attempts[g]+=1
            if y:opened.add(g)
            next_state=state_key(attempts,first,w.steps)
            observations.append((g,at,elapsed,y,s,next_state,15. if y else -1.))
        if not w.verify():raise AssertionError('identity broken in independent training')
        return observations
    finally:w.close()

def train(engine,rep,train_episodes,budget,rate):
    models=init_models(721000+rep,rate)
    records=0;seeds=[]
    for j in range(train_episodes):
        s=31000000+rep*100000+j*31;seeds.append(s)
        geom=layout(s,heldout=False)
        # Public intervention training, same scripted outcomes for all arms.
        obs=training_records(engine,s,geom,training_profile(s),budget)
        for g,at,elapsed,y,s0,s1,reward in obs:
            for name in ('structured','generic'):
                models[name].update(g,at,elapsed,y)
            for name in ('q_learning','dyna_q'):
                models[name].update(s0,g,reward,s1,bool(y))
            records+=1
    return models,{'train_episodes':train_episodes,'train_records':records,
        'train_seed_min':min(seeds),'train_seed_max':max(seeds),
        'same_training_transitions_for_all_arms':True,
        'structured_parameters':models['structured'].parameters,
        'generic_parameters':models['generic'].parameters,
        'dyna_planning_replays':models['dyna_q'].planning_updates}

def model_for(policy,pretrained):
    if policy=='structured_frozen':return frozen_copy(pretrained['structured'])
    if policy in pretrained:return copy.deepcopy(pretrained[policy])
    return None

def calibration(engine,seed,geom,phys,budget,models,rep,family):
    """Identical held-out actions/outcomes for each predictor; no policy confound.

    This is a prequential *offline* diagnostic, not online-policy reward.
    """
    a,b=copy.deepcopy(models['structured']),copy.deepcopy(models['generic'])
    records=training_records(engine,seed,geom,phys,budget)
    rows=[]
    for g,at,elapsed,y,s0,s1,reward in records:
        pa=a.predict(g,at,elapsed);pb=b.predict(g,at,elapsed)
        rows.append({'repeat':rep,'family':family,'seed':seed,'gate':g,
            'attempt_before':at,'elapsed':elapsed,'outcome':y,
            'brier_structured':(pa-y)**2,'brier_generic':(pb-y)**2})
        a.update(g,at,elapsed,y);b.update(g,at,elapsed,y)
    return rows

def bootstrap_repeats(rows,field,draws=600):
    groups=defaultdict(list)
    for x in rows:groups[x['repeat']].append(x[field])
    repeats=sorted(groups)
    if len(repeats)<3:return [None,None]
    vals=[mean(groups[r]) for r in repeats]
    rng=random.Random(2026021);dist=[]
    for _ in range(draws):dist.append(mean(rng.choices(vals,k=len(vals))))
    dist.sort();return [round(dist[int(.025*(draws-1))],5),round(dist[int(.975*(draws-1))],5)]

def compare(rows,budget,bootstrap):
    arms=defaultdict(dict)
    for row in rows:arms[(row['repeat'],row['family'],row['seed'])][row['policy']]=row
    paired=[]
    for (rep,family,seed),v in sorted(arms.items()):
        if set(v)!=set(POLICIES):raise RuntimeError(f'unmatched arms: {rep}/{family}/{seed}')
        a=v['structured'];b=v['generic'];h=v['retry_heuristic'];f=v['structured_frozen'];q=v['q_learning'];d=v['dyna_q']
        penalty=lambda z:z['steps']+(2*budget if not z['success'] else 0)
        paired.append({'repeat':rep,'family':family,'seed':seed,
            'success_delta_generic':a['success']-b['success'],
            'steps_delta_generic':a['steps']-b['steps'],
            'cost_delta_generic':penalty(a)-penalty(b),
            'cost_delta_heuristic':penalty(a)-penalty(h),
            'cost_delta_frozen':penalty(a)-penalty(f),
            'cost_delta_q':penalty(a)-penalty(q),
            'cost_delta_dyna':penalty(a)-penalty(d),
            'first_gate_diff':int(a['first_gate']!=b['first_gate'])})
    target=[r for r in paired if r['family'] in PRIMARY]
    metrics={k:{'mean':round(mean([x[k] for x in target]),5),'repeat_ci95_exploratory':bootstrap_repeats(target,k,bootstrap)}
             for k in ('success_delta_generic','steps_delta_generic','cost_delta_generic',
                 'cost_delta_heuristic','cost_delta_frozen','cost_delta_q','cost_delta_dyna')}
    metrics['primary_n']=len(target)
    metrics['first_gate_differences']=sum(x['first_gate_diff'] for x in target)
    by_family=[]
    for family in PRIMARY:
        sub=[x for x in paired if x['family']==family]
        by_family.append({'family':family,'n':len(sub),
            'success_delta_generic':round(mean([x['success_delta_generic'] for x in sub]),5),
            'cost_delta_generic':round(mean([x['cost_delta_generic'] for x in sub]),5),
            'ci95_cost':bootstrap_repeats(sub,'cost_delta_generic',bootstrap)})
    return paired,metrics,by_family

def report_table(rows,groups):
    out=['| Mechanism | Policy | N | Success | Steps | Penalized cost |','|---|---|---:|---:|---:|---:|']
    for group in groups:
        for p in POLICIES:
            part=[r for r in rows if r['family']==group and r['policy']==p]
            if not part:continue
            out.append(f"| {group} | {p} | {len(part)} | {mean([v['success'] for v in part]):.1%} | {mean([v['steps'] for v in part]):.2f} | {mean([v['penalized_cost'] for v in part]):.2f} |")
    return '\n'.join(out)

def run(args):
    if args.repeats<3 or args.seeds<1 or args.budget<35 or args.train_episodes<2 or args.bootstrap<100 or not 0<args.rate<=1:
        raise ValueError('invalid experimental controls')
    root=Path(args.project_root)
    runid=args.run_id or 'finalval-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    out=root/'validation_021'/'runs'/runid
    if out.exists():raise FileExistsError(out)
    out.mkdir(parents=True)
    protocol={'engine':args.engine,'repeats':args.repeats,'eval_seeds_per_repeat':args.seeds,
        'train_episodes_per_repeat':args.train_episodes,'families':FAMILIES,'primary':PRIMARY,
        'policies':POLICIES,'babyai_native_mission':'BabyAI-GoToRedBallNoDists-v0',
        'babyai_seeds_per_repeat':args.babyai_seeds,'budget':args.budget,'rate':args.rate,
        'heldout_train_eval_seed_spaces':True,'trained_six_scalars_shared_directly_to_babyai':True,
        'match_control':'structured/generic receive identical actions and observations during training',
        'negative_control':'paint_original vs paint_flip; matched seed, geometry, physics',
        'failure_penalty':'2*budget','repeat_cluster_bootstrap_draws':args.bootstrap,
        'real_native_missions_only_if_engine_minigrid':True,
        'perception':'public MiniGrid 7x7 symbolic observation and known-start action odometry; not RGB VLM',
        'published_babyai_neural_baseline_reproduced':False}
    dump(out/'PREREGISTERED021_023.json',protocol)
    rows=[];baby=[];checkpoints=[];trainstats=[];brier=[]
    try:
        for rep in range(args.repeats):
            models,traininfo=train(args.engine,rep,args.train_episodes,args.budget,args.rate)
            trainstats.append({'repeat':rep,**traininfo})
            # Learned 020 model weights are *identical* objects copied into BabyAI,
            # not reinitialized using BabyAI feedback.
            checkpoints.append({'repeat':rep,'structured':models['structured'].logits,
                'generic':models['generic'].weights})
            for si in range(args.seeds):
                seed=41000000+rep*100000+si*23
                geo=layout(seed,heldout=True)
                for family in FAMILIES:
                    hidden=profile(seed,family)
                    if family in PRIMARY:
                        brier.extend(calibration(args.engine,seed,geo,hidden,args.budget,models,rep,family))
                    for p in POLICIES:
                        row,trace=play(args.engine,seed,geo,hidden,p,model_for(p,models),
                            args.budget,paint=(family=='paint_flip'),trace=(si<args.traces))
                        row.update({'repeat':rep,'family':family,'layout':'unseen'})
                        row['penalized_cost']=row['steps']+(2*args.budget if not row['success'] else 0)
                        rows.append(row)
                        if si<args.traces:dump(out/'traces_mini'/f'{rep}_{family}_{seed}_{p}.json',trace)
            print(f'[021/HELDOUT] Repeat {rep+1}/{args.repeats} complete',flush=True)
            if args.babyai_seeds>0:
                for si in range(args.babyai_seeds):
                    seed=51000000+rep*100000+si*37
                    geo=layout(seed,heldout=True)
                    for family in args.babyai_families:
                        hidden=profile(seed,family)
                        for p in POLICIES:
                            row,trace=play(args.engine,seed,geo,hidden,p,model_for(p,models),
                                args.budget,babyai=True,trace=(si<args.traces))
                            row.update({'repeat':rep,'family':family,'layout':'unseen'})
                            row['penalized_cost']=row['steps']+(2*args.budget if not row['success'] else 0)
                            baby.append(row)
                            if si<args.traces:dump(out/'traces_babyai'/f'{rep}_{family}_{seed}_{p}.json',trace)
                print(f'[022/BABYAI] Repeat {rep+1}/{args.repeats} native verifier complete',flush=True)
        csvwrite(out/'MINIGRID021_EPISODES.csv',rows)
        csvwrite(out/'BABYAI022_EPISODES.csv',baby)
        csvwrite(out/'TRAINING021.csv',trainstats)
        csvwrite(out/'PREDICTION023_COMMON_HISTORY.csv',brier)
        dump(out/'TRANSFER022_LEARNED_WEIGHTS.json',checkpoints)
        paired,metrics,families=compare(rows,args.budget,args.bootstrap)
        metrics['prequential_brier_structured']=round(mean([v['brier_structured'] for v in brier]),6)
        metrics['prequential_brier_generic']=round(mean([v['brier_generic'] for v in brier]),6)
        metrics['prequential_common_observations']=len(brier)
        csvwrite(out/'PAIRED021.csv',paired)
        dump(out/'GENERALIZATION021_STATUS.json',{'completed':True,'engine':args.engine,'policy_episodes':len(rows),
            'paired_settings':len(paired),'metrics':metrics,'per_family':families,
            'identity_violations':sum(r['identity_violations'] for r in rows),
            'native_minigrid':args.engine=='minigrid','known_start_pose_and_public_map':True})
        # Strong negative control: holding gate stochastic outcomes, layout, and
        # training fixed, changing ONLY door color must not change behavior.
        pair=defaultdict(dict)
        for r in rows:
            if r['family'] in ('paint_original','paint_flip'):
                pair[(r['repeat'],r['seed'],r['policy'])][r['family']]=r
        paint_ok=all(set(v)=={'paint_original','paint_flip'} and
            (v['paint_original']['steps'],v['paint_original']['success'],v['paint_original']['toggles'])==
            (v['paint_flip']['steps'],v['paint_flip']['success'],v['paint_flip']['toggles']) for v in pair.values())
        bcmp=bmetrics=None
        if baby:
            bcmp,bmetrics,bfamilies=compare_baby(baby,args.budget,args.bootstrap)
            csvwrite(out/'PAIRED022.csv',bcmp)
            dump(out/'TRANSFER022_STATUS.json',{'completed':True,
                'native_babyai':args.engine=='minigrid','policy_episodes':len(baby),
                'paired_settings':len(bcmp),'metrics':bmetrics,'per_family':bfamilies,
                'trained_checkpoint_reused_directly_from_mini':True,
                'identity_violations':sum(r['identity_violations'] for r in baby),
                'symbolic_egocentric_observation_not_rgb':True})
        else:
            dump(out/'TRANSFER022_STATUS.json',{'completed':False,'reason':'babyai_seeds=0'})
        # Final gate is intentionally conservative, never infer publication
        # superiority from one instrumented, known-map task family.
        publish=False
        def upper_below_zero(m):
            v=m.get('repeat_ci95_exploratory',[None,None])
            return v[1] is not None and v[1]<0
        candidate=(upper_below_zero(metrics['cost_delta_generic']) and
                   upper_below_zero(metrics['cost_delta_heuristic']) and
                   bmetrics is not None and
                   upper_below_zero(bmetrics['cost_delta_generic']) and
                   upper_below_zero(bmetrics['cost_delta_heuristic']))
        status={'completed_021':True,'completed_022':bool(baby),
            'completed_023':True,'native_physics':args.engine=='minigrid',
            'primary_paired_settings':metrics['primary_n'],'minigrid_episodes':len(rows),
            'babyai_episodes':len(baby),'repeat_clusters':args.repeats,
            'negative_control_matched_pairs':len(pair),'paint_invariance':paint_ok,
            'modeled_six_scalar_parameters_matched':True,
            'published_babyai_neural_paper_baselines_reproduced':False,
            'oracle_is_privileged':True,
            'scm_identification':False,'general_vlm_autonomy':False,
            'causal_superiority_proven':False,'ready_for_q1_submission':publish,
            'exploratory_cross_domain_efficiency_signal':bool(candidate),
            'minigrid_primary_metrics':metrics,'babyai_primary_metrics':bmetrics,
            'evidence_gate':'NO_GO_FOR_BROAD_CAUSAL_SUPERIORITY_CLAIM'}
        dump(out/'FINAL023_STATUS.json',status)
        (out/'GENERALIZATION021_REPORT.md').write_text('\n'.join([
            '# Stage 021 — Held-out native MiniGrid evaluation','',
            f'- Engine: `{args.engine}`; {len(rows)} policy episodes; {len(paired)} paired settings.',
            f'- Distinct training episodes per repeat: {args.train_episodes}; training records: {[v["train_records"] for v in trainstats]}.',
            '- Holdout layout uses new barrier gate positions and start rows, public to all policies.',
            '- Evaluation includes unseen mechanism families cooldown, stochastic, and switching.',
            '- These families are not represented by the three predefined hypotheses in the structured model.',
            '- Absolute pose is maintained via **known-start action odometry** (not true RGB navigation).',
            '- Goal/task success uses native reward/termination only if `engine=minigrid`.','',
            f'- Mean structured-generic penalized-cost delta: {metrics["cost_delta_generic"]}',
            f'- Mean structured-simple-heuristic penalized-cost delta: {metrics["cost_delta_heuristic"]}',
            f'- Mean structured-Dyna-Q penalized-cost delta: {metrics["cost_delta_dyna"]}',
            f'- Paired paint-only visual invariance: **{paint_ok}**.','',
            report_table(rows,PRIMARY),'',
            '**Scientific constraint:** This benchmark does not establish external visual generalization or causal graph identification.','']),encoding='utf8')
        (out/'TRANSFER022_REPORT.md').write_text('\n'.join([
            '# Stage 022 — Direct learned-parameter BabyAI transfer','',
            f'- Native BabyAI episodes: {len(baby)}; executed using the ORIGINAL mission verifier if engine=minigrid.',
            '- BabyAI GoToRedBallNoDists-v0 native level is modified to provide two routes while preserving its red-ball target.',
            '- The same `StructuredBelief.logits` and `GenericHistoryBelief.weights` learned from the MiniGrid training split are copied unchanged into BabyAI.',
            '- BabyAI evaluation updates online only when the policy permits; the pretrained weights themselves are never retrained on BabyAI.',
            '- No simulator position is supplied to the action policy; an exact known starting pose and the public map are assumed.',
            '- This is not an unmodified canonical BabyAI benchmark task, and it is not RGB/Qwen3-VL autonomy.','',
            str(bmetrics) if bmetrics is not None else 'BabyAI experiment disabled','',
            report_table(baby,args.babyai_families) if baby else 'No episodes.','']),encoding='utf8')
        (out/'BASELINES023_REPORT.md').write_text('\n'.join([
            '# Stage 023 — Baselines, statistics and reproducibility','',
            '- Tabular Q-learning: one-step off-policy Bellman maximum TD updates (learning rate 0.25, gamma 0.95).',
            '- Tabular Dyna-Q: same real TD update plus eight model replay updates per observation.',
            '- These are canonical algorithm-family implementations on engineered high-level states.',
            '- They are **not** replications of the original BabyAI IL/RL checkpoints nor modern world-model papers.',
            '- Structured vs generic have six active scalars; tabular algorithms have variable parameter count.',
            '- Matched mechanism profiles, stochastic potential outcomes, per-repeat seed blocks, identical action limits.',
            '- Penalized cost = native action count + two full-budget penalties for failure.',
            '- Exploratory confidence intervals resample independent training-repeat means (not treating episodes as independent repetitions).',
            '- Any CI with few repeat clusters remains exploratory, not a paper-level proof.',
            '- Prequential Brier scores use IDENTICAL independent held-out public action/outcome trajectories for both models.',
            '- Sources: Sutton 1990 Dyna https://mlanthology.org/icml/1990/sutton1990icml-integrated/ ;',
            '  BabyAI 2019 official project https://github.com/mila-iqia/babyai .','',
            '## MiniGrid primary paired effect sizes','',str(metrics),'',
            '## BabyAI paired effect sizes','',str(bmetrics) if bmetrics else 'Not run','',
            f'## Paint-only paired invariance: {paint_ok}','']),encoding='utf8')
        (out/'SCIENTIFIC_GATE023.md').write_text('\n'.join([
            '# Combined scientific go/no-go','',
            f'- Native MiniGrid physics: {args.engine=="minigrid"}',
            f'- Native BabyAI verifier with direct learned weight transfer: {bool(baby) and args.engine=="minigrid"}',
            f'- Held-out mechanism families and held-out layout configurations: True',
            f'- Paint-only negative control: {paint_ok}',
            '- Published BabyAI neural methods faithfully reproduced: **NO**',
            '- Learned structural causal graph: **NO**',
            '- General autonomous image-to-action VLM policy: **NO**',
            '- Privileged route topology and exact known starting pose remain.',
            f'- Exploratory cross-domain cost signal (NOT external proof): {candidate}',
            '- Q1 causal-superiority manuscript ready: **NO**',
            '- Revisions may report positive AND negative results without overclaiming.','']),encoding='utf8')
        files=[]
        for p in sorted(out.rglob('*')):
            if p.is_file() and p.name!='SHA256_OUTPUT023.json':
                files.append({'path':str(p.relative_to(out)).replace('\\','/'),'sha256':sha(p),'bytes':p.stat().st_size})
        dump(out/'SHA256_OUTPUT023.json',files)
        print(f'[023/COMPLETE] {out}',flush=True)
        print('[023/GATE] NO_GO_FOR_BROAD_CAUSAL_SUPERIORITY_CLAIM',flush=True)
        if not paint_ok:raise RuntimeError('Paint-only paired invariance failed; results preserved')
        return out
    except Exception:
        dump(out/'FAILED023.json',{'traceback':traceback.format_exc(),
            'minigrid_episode_count':len(rows),'babyai_episode_count':len(baby),
            'repeats_with_training':len(trainstats),'partial_results_preserved':True})
        csvwrite(out/'PARTIAL_MINIGRID021.csv',rows)
        csvwrite(out/'PARTIAL_BABYAI022.csv',baby)
        raise

def compare_baby(rows,budget,bootstrap):
    # Use same comparison contract as MiniGrid; only selected BabyAI regimes
    # are available, so temporarily set a primary family whitelist.
    paired,metric_tuple,allfamilies=compare_baby_inner(rows,budget,bootstrap)
    return paired,metric_tuple[0],allfamilies

def compare_baby_inner(rows,budget,bootstrap):
    arms=defaultdict(dict)
    for r in rows:arms[(r['repeat'],r['family'],r['seed'])][r['policy']]=r
    paired=[]
    penalty=lambda z:z['steps']+2*budget*(1-z['success'])
    for (rep,family,seed),v in arms.items():
        if set(v)!=set(POLICIES):raise RuntimeError('incomplete BabyAI arms')
        a,b,h,d=v['structured'],v['generic'],v['retry_heuristic'],v['dyna_q']
        paired.append({'repeat':rep,'family':family,'seed':seed,
            'success_delta_generic':a['success']-b['success'],
            'cost_delta_generic':penalty(a)-penalty(b),
            'cost_delta_heuristic':penalty(a)-penalty(h),
            'cost_delta_dyna':penalty(a)-penalty(d)})
    summary={k:{'mean':mean([r[k] for r in paired]),'repeat_ci95_exploratory':bootstrap_repeats(paired,k,bootstrap)}
             for k in ('success_delta_generic','cost_delta_generic','cost_delta_heuristic','cost_delta_dyna')}
    family=[]
    for name in sorted({r['family'] for r in paired}):
        r=[x for x in paired if x['family']==name]
        family.append({'family':name,'n':len(r),'cost_delta_generic':mean([v['cost_delta_generic'] for v in r])})
    return paired,(summary,),family

def parse(argv=None):
    p=argparse.ArgumentParser(description='One-pass Stages 021-023 scientific campaign')
    p.add_argument('--project-root',required=True)
    p.add_argument('--run-id',default='')
    p.add_argument('--engine',choices=('minigrid','abstract'),default='minigrid')
    p.add_argument('--repeats',type=int,default=5)
    p.add_argument('--seeds',type=int,default=12)
    p.add_argument('--train-episodes',type=int,default=32)
    p.add_argument('--babyai-seeds',type=int,default=5)
    p.add_argument('--babyai-families',nargs='+',default=['shift_clock','ood_cooldown','ood_stochastic'])
    p.add_argument('--budget',type=int,default=110)
    p.add_argument('--rate',type=float,default=.55)
    p.add_argument('--bootstrap',type=int,default=700)
    p.add_argument('--traces',type=int,default=1)
    return p.parse_args(argv)

if __name__=='__main__':run(parse())
