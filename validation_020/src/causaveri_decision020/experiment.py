"""Auditable experimental pipeline. No submission-readiness assertion.

No train/test data leakage: both primary models start with fixed preregistered
priors and get only their own public outcomes. Common-history probe gives
both models exactly identical observable evidence.
"""
from __future__ import annotations
import argparse,csv,datetime,hashlib,json,platform,random,statistics,time,traceback
from collections import defaultdict
from pathlib import Path
from causaveri_prepub.lab import STANCE,plan_path,goal_path
from .engine import REGIMES,GATES,context,make_engine,mechanism_profile
from .beliefs import make_model,StructuredBelief,GenericHistoryBelief
from .planner import evaluate,elapsed_for

POLICIES=('structured','generic','structured_frozen','generic_frozen','retry_heuristic','oracle')
PRIMARY=('attempt_short','clock_short','attempt_detour','load_switch','mixed_unseen')

def avg(values):return sum(values)/len(values) if values else 0.
def json_out(path,obj):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,indent=2,sort_keys=True,default=str)+'\n',encoding='utf-8')
def csv_out(path,rows):
    if not rows:return
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    cols=list(rows[0].keys())
    with path.open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=cols,extrasaction='ignore');writer.writeheader();writer.writerows(rows)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def play(seed,regime,policy,engine,budget,rate,trace=False):
    # Regime never enters learner: only environment construction / offline audit.
    ctx=context(seed,regime)
    env=make_engine(engine,seed,regime,budget,ctx)
    model=make_model(policy,rate)
    attempts={g:0 for g in GATES};first={g:None for g in GATES}
    open_gate=None;history=[];actions=[];nprobe=0;nswitch=0;last_gate=None
    hidden=mechanism_profile(seed,regime,ctx) if policy=='oracle' else None
    start=time.monotonic()
    try:
        while not env.done and open_gate is None:
            gate,action,scores,est=evaluate(env.state,set(),attempts,first,env.steps,policy,model,hidden)
            if last_gate is not None and last_gate!=gate:nswitch+=1
            last_gate=gate
            snapshot={'step':env.steps,'position':env.state,'choice':action,'gate':gate,
              'attempts':dict(attempts),'elapsed':{g:elapsed_for(g,env.steps,first) for g in GATES},
              'scores':{k:round(v,4) for k,v in scores.items()},'model_expected_actions':est}
            if trace:actions.append(snapshot)
            if action=='move':
                path=plan_path(env.state,STANCE[gate],set())
                if not path:raise AssertionError('planner says move but stance reached')
                for a in path:
                    if env.done:break
                    env.step(a)
            elif action=='wait':
                nprobe+=1;env.step(6)
            elif action=='toggle':
                if env.state!=STANCE[gate]:raise AssertionError('not facing gate')
                when=env.steps
                if first[gate] is None:first[gate]=when
                n=attempts[gate]
                effect=env.step(5)
                y=int(gate in effect['opened_new'])
                attempts[gate]+=1
                if hasattr(model,'update'):model.update(gate,n,when-first[gate],y)
                history.append({'gate':gate,'attempt_index':n,'elapsed_steps':when-first[gate],
                    'observable_opened':y,'time':when})
                if y:open_gate=gate
            else:raise AssertionError(action)
        if open_gate is not None and not env.done:
            for a in goal_path(env.state,{open_gate}):
                if env.done:break
                env.step(a)
        row={'regime':regime,'seed':seed,'policy':policy,'success':int(env.success),
             'steps':env.steps,'toggles':sum(attempts.values()),'waits':nprobe,
             'route_switches':nswitch,'first_gate':history[0]['gate'] if history else 'none',
             'observed_failures':sum(1-x['observable_opened'] for x in history),
             'n_model_updates':model.updates,'n_active_scalars':model.parameters,
             'engine':env.engine_name,'door_identity_intact':int(env.verify()),
             'run_seconds':round(time.monotonic()-start,5),
             'public_inputs_only':int(policy!='oracle'),'privileged_localization':True,
             'causal_structure_identified':False}
        return row,{'actions':actions,'outcomes':history}
    finally:env.close()

def matched_offline(seed,regime,rate):
    """Fixed counterfactual feedback histories; NOT physical MiniGrid episodes.

    Offline replay may consult hidden profile to simulate the oracle truth, but
    each learner sees only the same executed actions and binary outcomes.
    """
    ctx=context(seed,regime);profile=mechanism_profile(seed,regime,ctx)
    a=StructuredBelief(rate);b=GenericHistoryBelief(rate)
    first={g:None for g in GATES};attempts={g:0 for g in GATES};time_index=0
    samples=[];opened={g:False for g in GATES}
    # Schedule includes wait probes and both gates. Neither learner chooses it.
    schedule=['short','wait','short','wait','wait','short','detour','short','wait','detour','short','short']
    for j,step in enumerate(schedule):
        if step=='wait':time_index+=1;continue
        g=step
        # Once a gate opened, a real policy would not keep toggling it closed.
        if opened[g]:time_index+=1;continue
        n=attempts[g]
        if first[g] is None:first[g]=time_index
        e=time_index-first[g]
        pa=a.predict(g,n,e);pb=b.predict(g,n,e)
        # Counterfactual policy choices under an *identical*, scripted public
        # action/outcome history (no on-policy trajectory confound).
        ca,aa,_,_=evaluate(STANCE['short'],set(),attempts,first,time_index,'structured',a)
        cb,ab,_,_=evaluate(STANCE['short'],set(),attempts,first,time_index,'generic',b)
        hidden_kind,hidden_k=profile[g]
        if hidden_kind=='attempt':truth=int(n>=hidden_k)
        else:truth=int(e>=hidden_k)
        samples.append({'regime':regime,'seed':seed,'index':j,'gate':g,
            'observed_attempt_before':n,'observed_elapsed':e,'public_result':truth,
            'structured_brier':round((pa-truth)**2,7),
            'generic_brier':round((pb-truth)**2,7),
            'structured_probability':round(pa,6),'generic_probability':round(pb,6),
            'structured_choice':ca+'_'+aa,'generic_choice':cb+'_'+ab,
            'decision_disagreement':int((ca,aa)!=(cb,ab))})
        a.update(g,n,e,truth);b.update(g,n,e,truth)
        if truth:opened[g]=True
        attempts[g]+=1;time_index+=1
    return samples

def intervals(paired,key,draws,seed=20520):
    groups=defaultdict(list)
    for p in paired:groups[p['repeat']].append(p)
    if len(groups)<3:return [None,None]
    reps=sorted(groups);rng=random.Random(seed);out=[]
    for _ in range(draws):
        res=[]
        for _ in reps:
            r=rng.choice(reps)
            res.extend(rng.choices(groups[r],k=len(groups[r])))
        out.append(avg([z[key] for z in res]))
    out.sort()
    return [round(out[int(.025*(len(out)-1))],6),round(out[int(.975*(len(out)-1))],6)]

def summarize(rows,offline,draws):
    groups=defaultdict(list)
    for x in rows:groups[(x['regime'],x['policy'])].append(x)
    summaries=[]
    for (regime,policy),items in sorted(groups.items()):
        summaries.append({'regime':regime,'policy':policy,'n':len(items),
             'success_rate':round(avg([r['success'] for r in items]),6),
             'mean_steps':round(avg([r['steps'] for r in items]),4),
             'mean_waits':round(avg([r['waits'] for r in items]),4),
             'mean_switches':round(avg([r['route_switches'] for r in items]),4)})
    blocks=defaultdict(dict)
    for r in rows:blocks[(r['repeat'],r['regime'],r['seed'])][r['policy']]=r
    paired=[]
    for (rep,regime,seed),v in blocks.items():
        if set(v)!=set(POLICIES):raise RuntimeError('unmatched policy seed block')
        a,b,h=v['structured'],v['generic'],v['retry_heuristic']
        paired.append({'repeat':rep,'regime':regime,'seed':seed,
            'success_delta_vs_generic':a['success']-b['success'],
            'steps_delta_vs_generic':a['steps']-b['steps'],
            'success_delta_vs_heuristic':a['success']-h['success'],
            'steps_delta_vs_heuristic':a['steps']-h['steps'],
            'success_delta_vs_frozen':a['success']-v['structured_frozen']['success'],
            'steps_delta_vs_frozen':a['steps']-v['structured_frozen']['steps'],
            'gate_disagree':int(a['first_gate']!=b['first_gate']),
            'wait_delta':a['waits']-b['waits']})
    def comparison(data):
        res={'matched_blocks':len(data)}
        for key in ('success_delta_vs_generic','steps_delta_vs_generic',
                    'success_delta_vs_heuristic','steps_delta_vs_heuristic',
                    'success_delta_vs_frozen','steps_delta_vs_frozen'):
            res[key]={'mean':round(avg([x[key] for x in data]),6),
                      'ci95_exploratory':intervals(data,key,draws)}
        res['first_gate_disagreements']=sum(x['gate_disagree'] for x in data)
        return res
    op=[r for r in offline if r['regime'] in PRIMARY]
    return {'summary':summaries,'paired':paired,
            'primary':comparison([r for r in paired if r['regime'] in PRIMARY]),
            'negative_control':comparison([r for r in paired if r['regime']=='paint_negative']),
            'offline_common_history':{
                'n':len(op),
                'structured_brier':round(avg([x['structured_brier'] for x in op]),7),
                'generic_brier':round(avg([x['generic_brier'] for x in op]),7),
                'decision_differences':sum(x['decision_disagreement'] for x in op)},
            'door_identity_violations':sum(1 for r in rows if not r['door_identity_intact'])}

def babyai_check(output,seeds,train_seeds,rgb_train,max_steps,rate):
    """Integration control, not synthetic mechanism-parameter transfer.

    Guarded no-wait adaptation should prevent the known attempt-jam failure
    mode. With no alternate route in these BabyAI missions it may simply tie
    the RGB baseline; do NOT claim a causal superiority result from it.
    """
    from causaveri_adapt014.babyai_transfer import (
        TASKS,REGIMES,run_episode,training_from_public_babyai)
    from causaveri_nav007b.runner import fit_decoder
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    decoder=fit_decoder(TASKS,seed_start=2700000,episodes=rgb_train,steps=95)
    training=training_from_public_babyai(decoder,range(5700000,5700000+train_seeds),max_steps)
    policies=[('rgb_recovery','rgb_recovery',False),
              ('legacy_wait_adapter','module_local_rgb',True),
              ('guarded_no_wait','module_local_rgb',False),
              ('generic_no_wait','capacity_matched_diffuse_rgb',False)]
    rows=[]
    for env_id in TASKS:
        for regime in REGIMES:
            for seed in range(6700000,6700000+seeds):
                for name,internal,can_wait in policies:
                    r,tr=run_episode(env_id,regime,seed,internal,decoder,training,
                        max_steps,rate,.55,allow_wait=can_wait,trace=(seed==6700000))
                    r['policy']=name;r['guarded_wait_action']=int(can_wait)
                    rows.append(r)
                    if tr:json_out(output/'traces'/f'{env_id}__{regime}__{seed}__{name}.json',tr)
                print(f'[020/BABYAI] {env_id} {regime} seed={seed} complete',flush=True)
    csv_out(output/'BABYAI020_EPISODES.csv',rows)
    summ=[]
    for env_id in TASKS:
        for regime in REGIMES:
            for name,_,_ in policies:
                v=[r for r in rows if r['environment']==env_id and r['regime']==regime and r['policy']==name]
                summ.append({'environment':env_id,'regime':regime,'policy':name,'n':len(v),
                    'success_rate':round(avg([r['success'] for r in v]),6),
                    'mean_steps':round(avg([r['steps'] for r in v]),4),
                    'mean_extra_waits':round(avg([r['n_extra_wait_actions'] for r in v]),4)})
    csv_out(output/'BABYAI020_SUMMARY.csv',summ)
    blocks=defaultdict(dict)
    for r in rows:blocks[(r['environment'],r['regime'],r['seed'])][r['policy']]=r
    cmp=[]
    for k,parts in blocks.items():
        if set(parts)!={p[0] for p in policies}:raise RuntimeError('missing BabyAI matched arm')
        a,b,c=parts['guarded_no_wait'],parts['rgb_recovery'],parts['legacy_wait_adapter']
        cmp.append({'environment':k[0],'regime':k[1],'seed':k[2],
            'guarded_minus_rgb_steps':a['steps']-b['steps'],
            'guarded_minus_legacy_steps':a['steps']-c['steps'],
            'guarded_minus_rgb_success':a['success']-b['success']})
    csv_out(output/'BABYAI020_PAIRED.csv',cmp)
    status={'completed':True,'episodes':len(rows),'matched_blocks':len(blocks),
        'training_records':len(training),'door_identity_violations':sum(r['identity_missing']!=0 for r in rows),
        'guarded_minus_rgb_steps':round(avg([r['guarded_minus_rgb_steps'] for r in cmp]),6),
        'guarded_minus_legacy_steps':round(avg([r['guarded_minus_legacy_steps'] for r in cmp]),6),
        'guarded_minus_rgb_success':round(avg([r['guarded_minus_rgb_success'] for r in cmp]),6),
        'method_transfer_only':True,'new_020_weights_transferred':False,
        'does_not_test_alt_route_in_babyai':True,
        'does_not_demonstrate_qwen_rgb_policy':True}
    json_out(output/'BABYAI020_STATUS.json',status)
    lines=['# Patch 020 — BabyAI guarded recovery control','',
      'Existing RGB-driven BabyAI controller with independent BabyAI-domain training.',
      '**No synthetic mechanism weights or alternate-route model is transferred.**',
      'The no-wait arm disables harmful extra waits on attempt-based delayed doors,',
      'and is expected to match (not beat) the ordinary RGB controller on those tasks.','',
      f"- Episodes: {len(rows)}; matched blocks: {len(blocks)}",
      f"- Identity violations: {status['door_identity_violations']}",
      f"- Guarded minus RGB steps: {status['guarded_minus_rgb_steps']:+.3f}",
      f"- Guarded minus legacy-wait steps: {status['guarded_minus_legacy_steps']:+.3f}",
      '', '| Task | Regime | Policy | N | Success | Mean steps | Extra waits |',
      '|---|---|---|---:|---:|---:|---:|']
    lines.extend(f"| {s['environment']} | {s['regime']} | {s['policy']} | {s['n']} | {s['success_rate']:.1%} | {s['mean_steps']:.2f} | {s['mean_extra_waits']:.2f} |" for s in summ)
    lines+=['','**Limitations:** This is method-level integration with renderer-specific RGB',
            'decoding, not general visual grounding, learned-weight transfer, causal',
            'discovery or evidence of a superior BabyAI planner.','']
    (output/'BABYAI020_REPORT.md').write_text('\n'.join(lines),encoding='utf-8')
    return status

def run(args):
    if args.repeats<2 or args.seeds<1 or args.budget<25 or not 0<args.rate<=1 or args.bootstrap<100:
        raise ValueError('invalid Patch020 experiment parameters')
    root=Path(args.project_root).resolve()
    run_id=args.run_id or 'decision020-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    out=root/'validation_020'/'runs'/run_id
    if out.exists():raise FileExistsError(f'refusing to overwrite run: {out}')
    out.mkdir(parents=True)
    prior={'patch':'020','engine':args.engine,'repeats':args.repeats,
        'eval_seeds_per_repeat':args.seeds,'regimes':list(REGIMES),'policies':list(POLICIES),
        'budget':args.budget,'rate':args.rate,'bootstrap':args.bootstrap,
        'primary_regimes':list(PRIMARY),'negative_control':'paired paint_control versus paint_negative',
        'eval_seed_formula':'20200000 + repeat*100000 + seed_index*17',
        'control':'same six active scalars, public context and matched offline histories; not equal expressiveness',
        'outcome':'MiniGrid native episode success and steps; no artificial success reward',
        'prior_calibration':'fixed preregistered priors; no train-set examples used',
        'babyai_run':args.babyai_seeds>0,'seed_blocks_independent':True,
        'hard_limitations':['Fixed privileged route map and agent location','Mechanism hypothesis library predefined',
             'No SCM identification','No Qwen autonomy','No faithful published-BabyAI baseline reproduction']}
    json_out(out/'PROTOCOL020.json',prior)
    rows=[];offline=[];started=time.monotonic()
    for rep in range(args.repeats):
        for si in range(args.seeds):
            seed=20200000+rep*100000+si*17
            for regime in REGIMES:
                for policy in POLICIES:
                    row,trace=play(seed,regime,policy,args.engine,args.budget,args.rate,
                                   trace=(si<args.traces))
                    row['repeat']=rep;rows.append(row)
                    if trace['actions'] or trace['outcomes']:
                        if si<args.traces:
                            json_out(out/'traces'/f'{rep}_{regime}_{seed}_{policy}.json',trace)
                offline.extend({'repeat':rep,**r} for r in matched_offline(seed,regime,args.rate))
        print(f'[020/ROUTES] Repeat {rep+1}/{args.repeats} completed',flush=True)
    csv_out(out/'EPISODES020.csv',rows)
    csv_out(out/'COMMON_HISTORY020.csv',offline)
    analysis=summarize(rows,offline,args.bootstrap)
    csv_out(out/'PAIRED020.csv',analysis['paired'])
    csv_out(out/'SUMMARY020.csv',analysis['summary'])
    json_out(out/'ANALYSIS020.json',analysis)
    # Matched negative control tests whether changing only irrelevant paint
    # changes outcomes for the SAME policy, repeat and native environment seed.
    neg=defaultdict(dict)
    for r in rows:
        if r['regime'] in ('paint_control','paint_negative'):
            neg[(r['repeat'],r['seed'],r['policy'])][r['regime']]=r
    paint_consistent=all(set(b)=={'paint_control','paint_negative'} and
        b['paint_control']['success']==b['paint_negative']['success'] and
        b['paint_control']['steps']==b['paint_negative']['steps']
        for b in neg.values())
    analysis['paint_negative_control']={'matched_policy_pairs':len(neg),
        'success_and_steps_identical':paint_consistent}
    json_out(out/'ANALYSIS020.json',analysis)
    core=analysis['primary'];sd=core['success_delta_vs_generic'];st=core['steps_delta_vs_generic']
    stable_primary=(sd['ci95_exploratory'][0] is not None and sd['ci95_exploratory'][0]>0 and
                   st['ci95_exploratory'][1] is not None and st['ci95_exploratory'][1]<0)
    status={'completed_synthetic':True,'engine':args.engine,'n_policy_episodes':len(rows),
        'n_distinct_settings':len(analysis['paired']),'n_independent_repeat_clusters':args.repeats,
        'synthetic_local_test_only':args.engine=='abstract',
        'door_identity_violations':analysis['door_identity_violations'],
        'primary_vs_generic_success_delta':sd,'primary_vs_generic_steps_delta':st,
        'primary_vs_frozen':{'success_delta':core['success_delta_vs_frozen'],
            'steps_delta':core['steps_delta_vs_frozen']},
        'primary_vs_heuristic':{'success_delta':core['success_delta_vs_heuristic'],
            'steps_delta':core['steps_delta_vs_heuristic']},
        'paint_negative_control':analysis['paint_negative_control'],
        'mechanism_hypothesis_predeclared_not_discovered':True,
        'causal_superiority_demonstrated':False,'ready_for_q1_submission':False,
        'go_criterion_exploratory_only':stable_primary}
    json_out(out/'DECISION020_STATUS.json',status)
    lines=['# CausaVeri-Agent Patch 020 — Decision improvement evaluation','',
      '**This is a controlled route-choice isolate, not RGB-only autonomous causal planning.**',
      f'- Engine: `{args.engine}`; {len(rows)} policy episodes / {len(analysis["paired"])} distinct blocks',
      f'- Independent repeat clusters: {args.repeats}',
      '- Same map and outcome physics across policy arms in each block.',
      '- Structured and generic arms have six active parameters each, but **different inductive biases**.',
      '- No offline learner training: preregistered priors and identical online feedback budget.',
      '- Mechanism profiles within each named regime are deterministic; seed repeats do not sample unseen physics.',
      '- The held-out mixed regime uses a new combination/severity of predefined hypotheses; not a new mechanism type.',
      f'- Structured minus generic success: {sd["mean"]:+.4f}; exploratory CI {sd["ci95_exploratory"]}',
      f'- Structured minus generic steps: {st["mean"]:+.4f}; exploratory CI {st["ci95_exploratory"]}',
      f'- Structured minus simple heuristic steps: {core["steps_delta_vs_heuristic"]["mean"]:+.4f}',
      f'- Structured minus frozen-structured steps: {core["steps_delta_vs_frozen"]["mean"]:+.4f}',
      f'- Matched offline Brier: structured {analysis["offline_common_history"]["structured_brier"]:.6f} vs generic {analysis["offline_common_history"]["generic_brier"]:.6f}',
      f'- Matched public-history choice differences: {analysis["offline_common_history"]["decision_differences"]}/{analysis["offline_common_history"]["n"]}',
      f'- Paint-only paired invariance: {analysis["paint_negative_control"]["success_and_steps_identical"]}',
      f'- Identity violations: {analysis["door_identity_violations"]}',
      '', '| Regime | Policy | N | Success | Steps | Waits | Route switches |',
      '|---|---|---:|---:|---:|---:|---:|']
    lines.extend(f"| {s['regime']} | {s['policy']} | {s['n']} | {s['success_rate']:.1%} | {s['mean_steps']:.2f} | {s['mean_waits']:.2f} | {s['mean_switches']:.2f} |" for s in analysis['summary'])
    lines+=['','## Validity boundaries','',
            '- Door mechanism is set by an external intervention while MiniGrid itself executes every physics step.',
            '- A correct controller might tie the simple retry/detour heuristic; superiority is NOT assumed.',
            '- The `oracle` sees hidden profiles and must never be treated as a deployable baseline.',
            '- Offline common-history evaluation uses deterministic analytic outcome replay, not real environment trials.',
            '- No causal identification, learned structural equations, general-perception transfer or SOTA comparison.',
            '- Prior evidence from Patches 009–018, including negative findings, remains in force.','']
    (out/'DECISION020_REPORT.md').write_text('\n'.join(lines),encoding='utf-8')
    print('[020/REPORT] '+str(out/'DECISION020_REPORT.md'),flush=True)
    babyai_status={'completed':False,'reason':'BabyAI disabled by user-provided seeds=0'}
    if args.babyai_seeds>0:
        try:
            babyai_status=babyai_check(out/'babyai',args.babyai_seeds,args.babyai_train_seeds,
                              args.rgb_train_episodes,args.babyai_max_steps,args.rate)
        except Exception as exc:
            babyai_status={'completed':False,'reason':f'{type(exc).__name__}: {exc}',
                           'traceback':traceback.format_exc()}
            print('[020/BABYAI/WARNING] '+babyai_status['reason'],flush=True)
    status['completed_babyai']=bool(babyai_status['completed'])
    status['babyai_status']=babyai_status
    status['elapsed_seconds']=round(time.monotonic()-started,3)
    json_out(out/'DECISION020_STATUS.json',status)
    decision=['# Patch 020 — Evidence gate','',
        f'- Engine: `{args.engine}`',
        f'- MiniGrid complete: True',
        f'- BabyAI continuity check complete: {babyai_status["completed"]}',
        f'- Exploratory primary double-advantage check: {stable_primary}',
        f'- Causal superiority claim justified: **NO**',
        f'- Q1 submission ready: **NO**','',
        'A successful execution does not imply significant positive results.',
        'A BabyAI no-wait improvement over an old waiting adapter is not evidence that the',
        'new structured two-route model transferred to BabyAI.',
        'Strong published methods, actual multimodal vision and cross-environment',
        'mechanism-parameter transfer still need independent evaluation.','']
    (out/'EVIDENCE_GATE020.md').write_text('\n'.join(decision),encoding='utf-8')
    audit=[]
    for path in sorted(out.rglob('*')):
        if path.is_file() and path.name!='OUTPUT_SHA256.json':
            audit.append({'path':str(path.relative_to(out)).replace('\\','/'),
                          'size':path.stat().st_size,'sha256':sha(path)})
    json_out(out/'OUTPUT_SHA256.json',audit)
    print('[020/GATE] No automatic causal superiority or Q1 submission claim.',flush=True)
    if args.babyai_seeds and not babyai_status['completed']:
        raise RuntimeError('BabyAI stage incomplete; all MiniGrid results preserved in '+str(out))
    return out

def parse(argv=None):
    p=argparse.ArgumentParser(description='CausaVeri Patch 020 matched planning experiments')
    p.add_argument('--project-root',required=True)
    p.add_argument('--run-id',default='')
    p.add_argument('--engine',choices=('minigrid','abstract'),default='minigrid')
    p.add_argument('--repeats',type=int,default=5)
    p.add_argument('--seeds',type=int,default=20)
    p.add_argument('--budget',type=int,default=80)
    p.add_argument('--bootstrap',type=int,default=600)
    p.add_argument('--rate',type=float,default=.55)
    p.add_argument('--traces',type=int,default=1)
    p.add_argument('--babyai-seeds',type=int,default=3)
    p.add_argument('--babyai-train-seeds',type=int,default=6)
    p.add_argument('--rgb-train-episodes',type=int,default=16)
    p.add_argument('--babyai-max-steps',type=int,default=600)
    return p.parse_args(argv)

if __name__=='__main__':run(parse())
