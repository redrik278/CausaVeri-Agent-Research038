"""Sequential 014 synthetic + BabyAI execution, with persistent partial status."""
import argparse,time,traceback,sys
from pathlib import Path
from .experiment import run as synthetic_run,parse as synthetic_parse,json_out
from .babyai_transfer import run as babyai_run,parse as babyai_parse


def main(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument('--root',required=True)
    p.add_argument('--run-name',required=True)
    p.add_argument('--repeats',type=int,default=6)
    p.add_argument('--seeds',type=int,default=60)
    p.add_argument('--train',type=int,default=1500)
    p.add_argument('--screen-trials',type=int,default=900)
    p.add_argument('--budget',type=int,default=40)
    p.add_argument('--bootstrap',type=int,default=700)
    p.add_argument('--rate',type=float,default=.38)
    p.add_argument('--babyai-seeds',type=int,default=4)
    p.add_argument('--babyai-train-seeds',type=int,default=5)
    p.add_argument('--babyai-max-steps',type=int,default=600)
    p.add_argument('--rgb-train-episodes',type=int,default=14)
    p.add_argument('--risk-threshold',type=float,default=.55)
    a=p.parse_args(argv)
    root=Path(a.root);out=root/'validation_014'/'runs'/a.run_name
    if out.exists() and any(out.iterdir()):raise FileExistsError('Never reuse a Patch014 run directory')
    out.mkdir(parents=True,exist_ok=True)
    final=out/'PATCH014_STATUS.json'
    status={'patch':'014','started_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),
            'completed':False,'ready_for_q1_submission':False,
            'synthetic_completed':False,'babyai_transfer_completed':False,
            'research_warnings':['Not an identified SCM','Synthetic mechanism is not native BabyAI',
                 'BabyAI uses the same update algorithm with independent domain-specific training, not cross-domain pretrained weights',
                 'No Qwen VLM policy control or published baseline reproduction']}
    json_out(final,status)
    try:
        cmd=['--output-dir',str(out/'synthetic'),'--repeats',str(a.repeats),
             '--seeds',str(a.seeds),'--train',str(a.train),
             '--screen-trials',str(a.screen_trials),'--budget',str(a.budget),
             '--bootstrap',str(a.bootstrap),'--rate',str(a.rate)]
        synthetic=synthetic_run(synthetic_parse(cmd))
        status['synthetic_completed']=True
        status['synthetic']={'episodes':synthetic['policy_episodes'],
                'primary':synthetic['paired']['primary'],
                'common_history':synthetic['common_history']}
        json_out(final,status)
        if a.babyai_seeds>0:
            babycmd=['--output-dir',str(out/'babyai'),'--seeds',str(a.babyai_seeds),
                     '--train-seeds',str(a.babyai_train_seeds),'--max-steps',str(a.babyai_max_steps),
                     '--rgb-train-episodes',str(a.rgb_train_episodes),
                     '--rate',str(a.rate),'--risk-threshold',str(a.risk_threshold)]
            print('[014/BABYAI] Actual BabyAI adapter integration on held-out seeds...',flush=True)
            babyai=babyai_run(babyai_parse(babycmd))
            status['babyai_transfer_completed']=True
            status['babyai']=babyai
        else:
            status['babyai']={'completed':False,'reason':'Skipped at user request',
                     'actual_babyai_algorithm_transfer_completed':False}
        status['completed']=True
        status['finished_utc']=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())
        json_out(final,status)
        lines=['# Patch 014 — Combined research findings','',
            '**Exploratory research: does not establish causal identification, universal advantage or Q1 readiness.**','',
            '## Capacity-matched synthetic experiment','',
            f"- Policy episodes: {synthetic['policy_episodes']}",
            f"- Success difference (module minus diffuse): {synthetic['paired']['primary']['success_difference']:+.4f}",
            f"- Exploratory 95% interval: {synthetic['paired']['primary']['success_ci95_exploratory']}",
            f"- Common-history action differences: {synthetic['common_history']['different']}/{synthetic['common_history']['n']}",
            '- Both models use 12 active parameters and identical initial training and feedback budgets.',
            '', '## BabyAI transfer of the adaptation method','']
        if status['babyai_transfer_completed']:
            lines += [f"- BabyAI policy episodes: {babyai['policy_episodes']}",
               f"- Distinct matched conditions: {babyai['unique_task_regime_seed_settings']}",
               f"- Paired settings with action/step/success differences: {babyai['n_policy_difference_blocks']}",
               f"- Door verifier identity violations: {babyai['identity_violations']}",
               '- Weights were trained from fresh BabyAI RGB interaction data, NOT transferred from synthetic RouteWorld.',
               '- This is an adaptation algorithm integration test, not a general causal-transfer performance proof.']
        else:lines.append('- Not run.')
        lines+=['','## Reports to evaluate','',
                '- `synthetic/DECISION014_REPORT.md` and `synthetic/DECISION014_STATUS.json`',
                '- `babyai/BABYAI014_REPORT.md` and `babyai/BABYAI014_STATUS.json` (if enabled)',
                '- `PATCH014_STATUS.json` (combined gate)',
                '', '## Remaining Q1 research blockers','',
                '- Robust mechanism-specific decision improvement versus more than one strong fair comparator',
                '- Causal identification or a precise, defensible alternative contribution',
                '- Large independent replications, public baseline reproduction, external visual generalization',
                '- Verified journal scope/rank, independent code and data reproducibility audit.','']
        (out/'PATCH014_REPORT.md').write_text('\n'.join(lines),encoding='utf-8')
        print('[014/COMPLETE] Report:',out/'PATCH014_REPORT.md',flush=True)
        print('[014/COMPLETE] Status:',final,flush=True)
        return 0
    except Exception as e:
        status['error']=f'{type(e).__name__}: {e}'
        status['traceback']=traceback.format_exc()
        json_out(final,status)
        print('[014/FAILED]',status['error'],file=sys.stderr,flush=True)
        raise

if __name__=='__main__':raise SystemExit(main())
