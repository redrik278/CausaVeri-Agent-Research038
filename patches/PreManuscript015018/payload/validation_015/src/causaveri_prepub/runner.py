"""Pre-manuscript 015--018 controlled execution and evidence-gated reporting.

Never calls cloud endpoints, never overwrites past runs, never generates a
submission-ready manuscript or asserts causal identifiability.
"""
from __future__ import annotations
import argparse,csv,hashlib,json,os,platform,random,statistics,sys,time,traceback
from pathlib import Path
from collections import defaultdict
from .models import make_model,train_records,key,KEYS
from .lab import make_engine,public_context,hidden_delays,GATE_POS,STANCE,START,REGIMES,plan_path,goal_path

POLICIES=('local','diffuse','local_frozen','model_based_reference','ucb_style','thompson_style','shortest','oracle')
PRIMARY=('short_jam','detour_jam','load_penalty')
EVAL_SEED_BASE=95150000
TRAIN_SEED_BASE=85150000

def write_json(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,sort_keys=True,default=str)+'\n',encoding='utf-8')

def write_text(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(value,encoding='utf-8')

def write_csv(path,rows):
    if not rows:return
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    cols=sorted({k for row in rows for k in row})
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=cols,extrasaction='ignore');w.writeheader();w.writerows(rows)

def mean(items):return sum(items)/len(items) if items else 0.

def sha256(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _route_cost(state,opened,gate,p,attempts,policy):
    try:
        to_stance=len(plan_path(state,STANCE[gate],opened))
        after_open=len(goal_path(STANCE[gate],opened|{gate}))
        estimate=to_stance+after_open+1/max(.05,p)
        return estimate
    except RuntimeError:return float('inf')


def choose_gate(state,ctx,opened,attempts,policy,model=None,hidden=None):
    """Only oracle receives `hidden`. Other arms use public context/history."""
    if policy=='oracle':
        if hidden is None:raise ValueError('oracle hidden profile required')
        probabilities={gate:1/(max(0,hidden[gate]-attempts[gate])+1) for gate in ('short','detour')}
    elif policy=='shortest':
        # The heuristic's fixed fallback is preregistered and independent of lag.
        probabilities={'short':.95 if attempts['short']<3 else .03,'detour':.95}
    else:
        probabilities={g:model.predict(key(g,ctx)) for g in ('short','detour')}
    costs={g:_route_cost(state,opened,g,probabilities[g],attempts,policy) for g in ('short','detour')}
    selected=min(('short','detour'),key=lambda g:(costs[g],g!='short'))
    return selected,probabilities,costs


def run_episode(seed,regime,policy,data,budget,rate,engine='minigrid',trace=False):
    ctx=public_context(seed,regime)
    env=make_engine(engine,seed,regime,budget,ctx)
    model=make_model(policy,data,seed+13,rate)
    known_open=set();attempts={'short':0,'detour':0};observed_open=False
    switches=0;last_gate=None;first_gate=None;blocked=0;path_actions=0
    outcome_log=[];success=False;started=time.monotonic();is_open_by_public={g:False for g in ('short','detour')}
    hidden=hidden_delays(seed,regime,ctx) if policy=='oracle' else None
    try:
        # All policies share the same physical map, start, goal and public context.
        while not env.done and not known_open:
            gate,p,cost=choose_gate(env.state,ctx,known_open,attempts,policy,model,hidden)
            if first_gate is None:first_gate=gate
            if last_gate is not None and gate!=last_gate:switches+=1
            last_gate=gate
            path=plan_path(env.state,STANCE[gate],known_open)
            for a in path:
                if env.done:break
                env.step(a);path_actions+=1
            if env.done:break
            # Toggle only when facing the selected gate; native action 5.
            if env.state!=STANCE[gate]:raise RuntimeError('Failed to reach gate stance')
            effect=env.step(5)
            attempts[gate]+=1
            y=int(gate in effect['opened_new'])
            if not y:blocked+=1
            if model is not None:model.update(key(gate,ctx),y)
            if trace:
                outcome_log.append({'gate':gate,'public_context':ctx,'attempt':attempts[gate],
                    'observable_open_effect':y,'predictions':p,'estimated_cost':cost,
                    'step_count':env.steps,'position':env.state})
            if y:
                known_open.add(gate);is_open_by_public[gate]=True
            if sum(attempts.values())>=budget//2 and not known_open:break
        if known_open and not env.done:
            for a in goal_path(env.state,known_open):
                if env.done:break
                env.step(a);path_actions+=1
        success=bool(env.success)
        # Validator-only state check; no route-choice policy sees hidden mechanism.
        identity_integrity=1
        if engine=='minigrid':
            u=env.env.unwrapped
            identity_integrity=int(all(u.grid.get(*GATE_POS[g]) is d for g,d in env.doors.items()))
        row={'seed':seed,'regime':regime,'policy':policy,'success':int(success),
             'steps':env.steps,'runtime_s':round(time.monotonic()-started,5),
             'toggle_attempts':sum(attempts.values()),'failed_toggles':blocked,
             'switches':switches,'first_gate':first_gate or 'none','model_updates':model.updates if model else 0,
             'model_parameters':(model.parameters if hasattr(model,'parameters') else (24 if model else 0)),
             'verifier_identity_intact':identity_integrity,'engine':env.engine_name,
             'observation_scope':'public route context + toggle feedback; privileged localization (not image-only)',
             'identified_scm':False}
        return row,outcome_log
    finally:env.close()


def common_feedback(seed,regime,data,rate):
    """Matched action histories under the same public feedback, not on-policy.

    Hidden lag consulted only by offline scorer after both models predict.
    This arm deliberately does not execute MiniGrid and cannot prove transfer.
    """
    ctx=public_context(seed,regime)
    a=make_model('local',data,seed,rate)
    b=make_model('diffuse',data,seed,rate)
    hidden=hidden_delays(seed,regime,ctx)
    attempts={'short':0,'detour':0};rows=[]
    for j in range(8):
        gate=('short','detour')[j%2]
        predictions_a={g:a.predict(key(g,ctx)) for g in ('short','detour')}
        predictions_b={g:b.predict(key(g,ctx)) for g in ('short','detour')}
        # Public route decision, not taking the action, uses same start for both.
        action_a,_,_=choose_gate(START,ctx,set(),attempts,'local',a)
        action_b,_,_=choose_gate(START,ctx,set(),attempts,'diffuse',b)
        # Deterministic potential outcome for *next* public toggle attempt.
        truth={g:int(attempts[g]>=hidden[g]) for g in ('short','detour')}
        rows.append({'seed':seed,'regime':regime,'observation_index':j,
                     'local_action':action_a,'diffuse_action':action_b,
                     'different':int(action_a!=action_b),
                     'local_brier':mean([(predictions_a[g]-truth[g])**2 for g in truth]),
                     'diffuse_brier':mean([(predictions_b[g]-truth[g])**2 for g in truth])})
        # Fixed alternating public behavior; both see exactly same feedback.
        y=truth[gate];attempts[gate]+=1
        a.update(key(gate,ctx),y);b.update(key(gate,ctx),y)
    return rows


def cluster_ci(pairs,field,draws,seed=122345):
    clusters=defaultdict(list)
    for row in pairs:clusters[row['repeat']].append(row)
    reps=sorted(clusters)
    if len(reps)<2:return [None,None]
    rng=random.Random(seed);out=[]
    for _ in range(draws):
        draws_for_ci=[]
        for __ in reps:
            r=rng.choice(reps)
            draws_for_ci.extend(rng.choices(clusters[r],k=len(clusters[r])))
        out.append(mean([v[field] for v in draws_for_ci]))
    out.sort()
    return [round(out[int(.025*(len(out)-1))],6),round(out[int(.975*(len(out)-1))],6)]


def analyze(episodes,common,draws):
    blocks=defaultdict(dict)
    for row in episodes:blocks[(row['repeat'],row['regime'],row['seed'])][row['policy']]=row
    paired=[]
    for (rep,regime,seed),v in blocks.items():
        if any(p not in v for p in POLICIES):raise ValueError('Incomplete paired block')
        a,b=v['local'],v['diffuse']
        paired.append({'repeat':rep,'regime':regime,'seed':seed,
            'success_difference':a['success']-b['success'],
            'step_difference':a['steps']-b['steps'],
            'first_action_difference':int(a['first_gate']!=b['first_gate']),
            'frozen_success_difference':a['success']-v['local_frozen']['success']})
    primary=[x for x in paired if x['regime'] in PRIMARY]
    def result(rows):
        return {'n_matched_blocks':len(rows),
                'local_minus_diffuse_success':round(mean([x['success_difference'] for x in rows]),6),
                'success_ci95_exploratory':cluster_ci(rows,'success_difference',draws),
                'local_minus_diffuse_steps':round(mean([x['step_difference'] for x in rows]),6),
                'steps_ci95_exploratory':cluster_ci(rows,'step_difference',draws,seed=133),
                'local_minus_frozen_success':round(mean([x['frozen_success_difference'] for x in rows]),6),
                'different_first_actions':sum(x['first_action_difference'] for x in rows)}
    summary=[]
    for regime in REGIMES:
        for policy in POLICIES:
            sub=[x for x in episodes if x['regime']==regime and x['policy']==policy]
            summary.append({'regime':regime,'policy':policy,'n':len(sub),
                  'success_rate':round(mean([x['success'] for x in sub]),6),
                  'mean_steps':round(mean([x['steps'] for x in sub]),3),
                  'mean_switches':round(mean([x['switches'] for x in sub]),3),
                  'mean_runtime_s':round(mean([x['runtime_s'] for x in sub]),4)})
    return {'primary':result(primary),
            'by_regime':{regime:result([x for x in paired if x['regime']==regime]) for regime in REGIMES},
            'independent_training_repeat_clusters':len(set(x['repeat'] for x in episodes)),
            'paired_blocks':len(paired),
            'common_history':{'n':len(common),'action_differences':sum(x['different'] for x in common),
                 'local_brier':round(mean([x['local_brier'] for x in common]),6),
                 'diffuse_brier':round(mean([x['diffuse_brier'] for x in common]),6)},
            'summary':summary,
            'statistics_caveat':'Exploratory repeat-cluster paired bootstrap. Episodes within training repeat are not independent training replications.'}


def version_inventory():
    result={'python':sys.version.split()[0],'platform':platform.platform()}
    for pkg in ('minigrid','gymnasium','numpy','scikit-learn'):
        try:
            from importlib.metadata import version
            result[pkg]=version(pkg)
        except Exception:result[pkg]=None
    return result


def write_outputs_for_stages(root,run_id,pre,rows,common,analysis,transfer,engine,elapsed):
    root=Path(root)
    r015=root/'validation_015'/'runs'/run_id
    r016=root/'validation_016'/'runs'/run_id
    r017=root/'validation_017'/'runs'/run_id
    r018=root/'validation_018'/'runs'/run_id
    for p in (r015,r016,r017,r018):p.mkdir(parents=True,exist_ok=True)
    write_csv(r015/'EPISODES015.csv',rows)
    write_csv(r015/'COMMON_HISTORY015.csv',common)
    write_json(r015/'PRE_REGISTER015.json',pre)
    write_json(r015/'ANALYSIS015.json',{'primary':analysis['primary'],'by_regime':analysis['by_regime'],
                                      'common_history':analysis['common_history']})
    write_json(r015/'STAGE015_STATUS.json',{'completed':True,'engine':engine,'policy_episodes':len(rows),
                                           'distinct_settings':analysis['paired_blocks'],
                                           'causal_scm_identified':False})
    text=['# Stage 015 — Decision-sensitive MiniGrid mechanism pilot','',
          '**Scientific context:** all actual gate actions and rewards use MiniGrid only if `engine=minigrid`. ',
          'The fixed public map and privileged localization make this a **route-choice isolate**, not a general visual agent.','',
          f'- Engine: `{engine}`','- Hidden mechanism shifts: '+', '.join(REGIMES),
          f'- {len(rows)} policy episodes; {analysis["paired_blocks"]} matched settings.',
          f'- Local minus diffuse success: {analysis["primary"]["local_minus_diffuse_success"]:+.4f}',
          f'- Exploratory CI: {analysis["primary"]["success_ci95_exploratory"]}',
          f'- Local minus diffuse steps: {analysis["primary"]["local_minus_diffuse_steps"]:+.3f}',
          f'- Common-feedback route disagreements: {analysis["common_history"]["action_differences"]}/{analysis["common_history"]["n"]}',
          '- Main comparison: same 12 active parameters, training records, features, priors and public feedback; only update locality changes.',
          '- **No identified SCM, no VLM decision policy, no published-paper baseline replication.**','',
          '| Regime | Policy | N | Success | Mean steps |', '|---|---|---:|---:|---:|']
    for s in analysis['summary']:
        text.append(f"| {s['regime']} | {s['policy']} | {s['n']} | {s['success_rate']:.1%} | {s['mean_steps']:.2f} |")
    write_text(r015/'MECHANISM015_REPORT.md','\n'.join(text)+'\n')
    if transfer.get('completed'):
        # Previous pipeline's report remains in 016 tree, not duplicated/rewritten.
        source=r016/'BABYAI014_REPORT.md'
        lines=['# Stage 016 — Independent BabyAI continuity / algorithm integration','',
               'This is a new-seed **method-level transfer check** using the existing Patch 014 BabyAI-domain model.',
               'The 015 two-gate model weights are **NOT** transferred to BabyAI.',
               f"- Actual BabyAI policy episodes: {transfer.get('policy_episodes',0)}",
               f"- Distinct task/seed/regime blocks: {transfer.get('unique_task_regime_seed_settings',0)}",
               f"- Verifier identity violations: {transfer.get('identity_violations','unknown')}",
               f"- Matched blocks with behavior differences: {transfer.get('n_policy_difference_blocks','unknown')}",
               '- Qwen3-VL image-only planning not demonstrated.',
               '- This cannot establish 015 world-model transfer or causal superiority.',
               f'- Detailed BabyAI report: `{source.name}`','']
    else:
        lines=['# Stage 016 — BabyAI transfer not completed','',
               f"Reason: {transfer.get('error',transfer.get('reason','not run'))}",
               'No transfer claims may be made.','']
    write_text(r016/'TRANSFER016_REPORT.md','\n'.join(lines))
    write_json(r016/'TRANSFER016_STATUS.json',{'completed':bool(transfer.get('completed')),
                'method_continuity_only':True,'new_two_gate_weights_transferred':False,
                'babyai_detail':transfer})
    write_csv(r017/'BASELINE017_SUMMARY.csv',analysis['summary'])
    references={
      'Sutton_Dyna_1990':'https://mlanthology.org/icml/1990/sutton1990icml-integrated/',
      'Auer_UCB1_2002':'https://doi.org/10.1023/A:1013689704352',
      'Russo_Thompson_Tutorial_2018':'https://mlanthology.org/ftml/2018/russo2018ftml-tutorial/'}
    write_json(r017/'BASELINE017_STATUS.json',{'completed':True,
      'algorithm_family_references_implemented':True,
      'named_baseline_papers_faithfully_reproduced':False,
      'comparators':list(POLICIES),'matched_capacity_primary_only':['local','diffuse'],
      'references':references,'strong_published_babyai_baselines_reproduced':False})
    lines=['# Stage 017 — Baseline comparison and ablations','',
      '**The UCB, Thompson and tabular-model baselines are small reference implementations inspired by published algorithm families, NOT faithful replications of those papers.**','',
      '- Same physical environments, seed blocks and budget for every policy.',
      '- Matched parameter/feature capacity is guaranteed only for local and diffuse.',
      '- Frozen-local isolates online update value; shortest and oracle bracket simple control/privileged upper bound.',
      '- Published strong BabyAI methods (e.g. modern RL/world-model agents) have NOT been reproduced.',
      '- Do not use these tables to claim SOTA superiority.','',
      '| Comparator | Classification |','|---|---|',
      '| local vs diffuse | 12-parameter matched update-locality primary ablation |',
      '| local_frozen | no-online-feedback ablation |',
      '| model_based_reference | tabular receding-horizon, Dyna-inspired **not Dyna-Q replication** |',
      '| ucb_style | cost-aware confidence bonus, UCB1-inspired **not UCB1 replication** |',
      '| thompson_style | beta sampling, Thompson-inspired **not paper reproduction** |',
      '| shortest | nonlearning baseline |','| oracle | privileged environment-knowledge ceiling |','',
      '### Verifiable source literature',*(f'- {k}: {v}' for k,v in references.items()),'']
    write_text(r017/'BASELINES017_REPORT.md','\n'.join(lines))
    # Stage 018 gate deliberately conservative: no automatic "ready" even with positive results.
    primary=analysis['primary']
    ci=primary['success_ci95_exploratory'];step_ci=primary['steps_ci95_exploratory']
    study_positive=bool(ci[0] is not None and ci[0]>0 and step_ci[1] is not None and step_ci[1]<0)
    conditions={'actual_minigrid_engine':engine=='minigrid',
      'matched_local_diffuse':True,'independent_repeats_ge_5':pre['repeats']>=5,
      'babyai_continuity_completed':bool(transfer.get('completed')),
      'direct_babyai_transfer_of_015_model':False,
      'published_strong_baselines_reproduced':False,
      'independently_verified_causal_identification':False,
      'qwen_rgb_autonomous_policy_validated':False,
      'primary_success_and_steps_gain_ci_exclude_zero':study_positive,
      'independent_external_visual_generalization':False}
    status={'completed':True,'ready_for_q1_submission':False,'manuscript_written':False,
      'research_gate':'NO_GO_FOR_CAUSAL_SUPERIORITY_CLAIM',
      'conditions':conditions,'engine':engine,'run_id':run_id,
      'policy_episodes':len(rows),'unique_settings':analysis['paired_blocks'],
      'elapsed_seconds':round(elapsed,3),'versions':version_inventory(),
      'primary':primary,
      'unresolved_claim':'Intervention-conditioned mechanism modeling has not shown robust causal superiority over sufficiently matched noncausal comparators across real BabyAI shifts.',
      'study_cautions':['Fixed map and privileged localization for 015',
        '014-domain adapter re-trained for 016, not direct learned-weight transfer',
        'Published-paper baseline reproduction incomplete',
        'Exploratory confidence intervals with finite independent training repeats',
        'Unidentified structural causal model']}
    # Hash all outputs of stages, then write 018 audit (avoids circular self-hash).
    manifest=[]
    for d in (r015,r016,r017):
        for f in sorted(d.rglob('*')):
            if f.is_file():manifest.append({'file':str(f.relative_to(root)).replace('\\','/'),
                          'size':f.stat().st_size,'sha256':sha256(f)})
    # Verify immutable copies of prior user-uploaded evidence before review.
    evidence_root=root/'validation_018'/'evidence'
    evidence_index=json.loads((evidence_root/'PRIOR_EVIDENCE_INDEX.json').read_text(encoding='utf-8'))
    provenance=[]
    for item in evidence_index['evidence']:
        filename=item['file']
        if '/' in filename or '..' in filename:raise RuntimeError('Unsafe evidence name')
        p=evidence_root/filename
        if not p.exists() or sha256(p)!=item['sha256']:
            raise RuntimeError('Prior-evidence integrity failed: '+filename)
        x=json.loads(p.read_text(encoding='utf-8'))
        provenance.append({'filename':filename,'sha256':item['sha256'],
            'prior_reported_submission_ready':bool(x.get('ready_for_submission',x.get('ready_for_q1_submission',False))),
            'verified_summary_only':True})
    if any(p['prior_reported_submission_ready'] for p in provenance):
        raise RuntimeError('Prior evidence unexpectedly claims submission readiness')
    status['prior_evidence_verified']=len(provenance)
    status['prior_evidence_review_scope']='Uploaded summary snapshots only, not reanalysis of previous raw traces.'
    write_json(r018/'PRIOR_EVIDENCE_VERIFICATION.json',provenance)
    write_json(r018/'OUTPUT_SHA256.json',manifest)
    write_json(r018/'PRESUBMISSION018_STATUS.json',status)
    readme=['# Stage 018 — Pre-manuscript evidence audit and go/no-go decision','',
            '**Research packaging finished; manuscript preparation deliberately excluded.**','',
            '## Decision: NO-GO for a Q1 causal superiority claim','',
            f"- Engine: `{engine}`; actual MiniGrid physics tested: {conditions['actual_minigrid_engine']}",
            f'- Success difference: {primary["local_minus_diffuse_success"]:+.4f}; exploratory interval {ci}.',
            f'- Steps difference: {primary["local_minus_diffuse_steps"]:+.2f}; exploratory interval {step_ci}.',
            '- Stage 016 is only continuity of independently trained BabyAI-domain adaptation, not direct transfer.',
            '- Stage 017 implements reference algorithm families; no faithful strong published baseline replication.',
            '- Stage 015 has a fixed public layout and privileged route-localization helper, not image-driven navigation.',
            '- Audit is not a formal peer review or software correctness proof.',
            f'- Verified {len(provenance)} prior status snapshots by SHA-256; this is NOT independent reanalysis of their raw traces.','',
            '## Remaining scientific gates','']
    for k,v in conditions.items():readme.append(f'- [{"x" if v else " "}] {k.replace("_"," ")}')
    readme+=['','## Reproducibility','',
             '- SHA-256 file inventory in `OUTPUT_SHA256.json`.',
             '- All preregistered parameters and seed ranges in Stage 015 `PRE_REGISTER015.json`.',
             '- Paired episode-level measurements in Stage 015 `EPISODES015.csv`.',
             '- Exact source/installation information in Stage 018 `PRESUBMISSION018_STATUS.json`.',
             '- To submit a strong causal paper, repeat on independent held-out mechanism families with matched published methods, actual BabyAI planning intervention, and externally validated perception.','']
    write_text(r018/'PRESUBMISSION018_REPORT.md','\n'.join(readme))
    return status


def run_babyai(root,run_id,seeds,train_seeds,rgb_train,maxsteps,rate):
    out=Path(root)/'validation_016'/'runs'/run_id
    out.mkdir(parents=True,exist_ok=True)
    if seeds<1:return {'completed':False,'reason':'BabyAI continuity skipped (0 seeds)'}
    from causaveri_adapt014.babyai_transfer import run as run_014,parse as parse_014
    cmd=['--output-dir',str(out),'--seeds',str(seeds),'--train-seeds',str(train_seeds),
          '--seed-start','96160000','--train-seed-start','86160000',
          '--max-steps',str(maxsteps),'--rgb-train-episodes',str(rgb_train),
          '--rate',str(rate),'--risk-threshold','0.55','--traces-per-condition','1']
    print('[016/BABYAI] Executing public-RGB BabyAI domain-specific adapter continuity study',flush=True)
    result=run_014(parse_014(cmd))
    return {'completed':True,**result}


def run(args):
    if args.repeats<2 or args.seeds<2 or args.train_per_cell<3 or args.bootstrap<100 or args.budget<30:
        raise ValueError('Research parameter range invalid')
    if args.engine not in ('minigrid','abstract'):raise ValueError('engine invalid')
    root=Path(args.project_root)
    if not root.exists():raise FileNotFoundError(root)
    run_id=args.run_id
    if any((root/f'validation_{stage}'/'runs'/run_id).exists() for stage in ('015','016','017','018')):
        raise FileExistsError('Run ID already exists; never overwrite old results')
    out=root/'validation_015'/'runs'/run_id
    out.mkdir(parents=True)
    prereg={'study':'Stages 015-018 single pre-manuscript pipeline',
       'primary':'matched local-minus-diffuse success and step count on 3 mechanism shifts',
       'negative_control':'paint_flip_only',
       'engine':args.engine,'repeats':args.repeats,'seeds_per_family_repeat':args.seeds,
       'train_per_cell':args.train_per_cell,'bootstrap_draws':args.bootstrap,
       'episode_budget':args.budget,'update_rate':args.rate,
       'regimes':list(REGIMES),'policies':list(POLICIES),
       'train_seed_base':TRAIN_SEED_BASE,'eval_seed_base':EVAL_SEED_BASE,
       'babyai_seeds':args.babyai_seeds,'babyai_train_seeds':args.babyai_train_seeds,
       'max_babyai_steps':args.babyai_maxsteps,
       'criterion':'Both success and cost confidence intervals must favor local model, independently replicated and with real BabyAI transfer and strong published baselines before any scientific claim.',
       'bias':'Preplanned public fixed-map mechanism choice test. Oracle sees hidden lags and is an unattainable privileged control.',
       'published_paper_baselines_reproduced':False,'identified_scm':False}
    write_json(out/'PRE_REGISTER015.json',prereg)
    start=time.monotonic();episodes=[];common=[]
    try:
        for rep in range(args.repeats):
            training=train_records(args.train_per_cell,TRAIN_SEED_BASE+rep*8377)
            for fi,regime in enumerate(REGIMES):
                for j in range(args.seeds):
                    seed=EVAL_SEED_BASE+rep*100000+fi*10000+j
                    for policy in POLICIES:
                        row,trace=run_episode(seed,regime,policy,training,args.budget,args.rate,args.engine,
                            trace=(j<args.traces_per_family and rep==0))
                        row['repeat']=rep;episodes.append(row)
                        if trace:write_json(out/'traces'/f'{regime}_{seed}_{policy}.json',trace)
                    for c in common_feedback(seed,regime,training,args.rate):
                        c['repeat']=rep;common.append(c)
            print(f'[015] Repeat {rep+1}/{args.repeats} finished: all policies / regimes',flush=True)
        result=analyze(episodes,common,args.bootstrap)
        transfer={'completed':False,'reason':'BabyAI not executed'}
        try:
            transfer=run_babyai(root,run_id,args.babyai_seeds,args.babyai_train_seeds,
                                args.rgb_train,args.babyai_maxsteps,args.rate)
        except Exception as e:
            transfer={'completed':False,'error':f'{type(e).__name__}: {e}','traceback':traceback.format_exc()}
            print('[016/WARNING] BabyAI check failed, preserving 015/017/018 evidence:',transfer['error'],flush=True)
        gate=write_outputs_for_stages(root,run_id,prereg,episodes,common,result,transfer,
                                args.engine,time.monotonic()-start)
        for i,path in [('015',out/'MECHANISM015_REPORT.md'),
           ('016',root/'validation_016'/'runs'/run_id/'TRANSFER016_REPORT.md'),
           ('017',root/'validation_017'/'runs'/run_id/'BASELINES017_REPORT.md'),
           ('018',root/'validation_018'/'runs'/run_id/'PRESUBMISSION018_REPORT.md')]:
            print(f'[{i}/COMPLETE] {path}',flush=True)
        print('[018/GATE]',gate['research_gate'],flush=True)
        return 0
    except Exception as e:
        write_json(out/'RUN_FAILED.json',{'exception':f'{type(e).__name__}: {e}',
                                         'traceback':traceback.format_exc(),
                                         'partial_rows':len(episodes)})
        raise


def parse(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument('--project-root',required=True)
    p.add_argument('--run-id',required=True)
    p.add_argument('--repeats',type=int,default=5)
    p.add_argument('--seeds',type=int,default=24)
    p.add_argument('--train-per-cell',type=int,default=35)
    p.add_argument('--budget',type=int,default=75)
    p.add_argument('--bootstrap',type=int,default=600)
    p.add_argument('--rate',type=float,default=.38)
    p.add_argument('--babyai-seeds',type=int,default=6)
    p.add_argument('--babyai-train-seeds',type=int,default=7)
    p.add_argument('--rgb-train',type=int,default=16)
    p.add_argument('--babyai-maxsteps',type=int,default=600)
    p.add_argument('--traces-per-family',type=int,default=1)
    p.add_argument('--engine',choices=['minigrid','abstract'],default='minigrid')
    return p.parse_args(argv)

if __name__=='__main__':raise SystemExit(run(parse()))
