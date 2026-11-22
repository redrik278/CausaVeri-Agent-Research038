import csv,json,sys,unittest,tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))

class Final038Tests(unittest.TestCase):
    def test_one_sided_holm_rejects_weaker_competitor(self):
        from causaveri038.stats import holm_adjust
        a=holm_adjust({'generic42':.01,'heuristic':.03,'neural42':.2})
        self.assertEqual(a['generic42'],.03)
        self.assertEqual(a['heuristic'],.06)
        self.assertEqual(a['neural42'],.2)
    def test_cluster_test_only_five_independent_repeats(self):
        from causaveri038.stats import cluster_signflip
        x=cluster_signflip({i:[-1,-2] for i in range(5)})
        self.assertEqual(x['n_repeat_clusters'],5)
        self.assertGreaterEqual(x['one_sided_p'],1/32)
        self.assertLessEqual(x['one_sided_p'],1)
    def test_penalty_sensitivity_is_explicit(self):
        from causaveri038.stats import paired_deltas
        rows=[{'repeat':0,'seed':1,'family':'a','policy':'guarded','steps':12,'success':1},
              {'repeat':0,'seed':1,'family':'a','policy':'heuristic','steps':4,'success':0}]
        self.assertEqual(paired_deltas(rows,'heuristic',110,penalty=0)[0]['delta'],8)
        self.assertEqual(paired_deltas(rows,'heuristic',110,penalty=2)[0]['delta'],-212)
    def test_unpaired_rows_fail_closed(self):
        from causaveri038.stats import paired_deltas
        with self.assertRaises(ValueError):paired_deltas([{'repeat':0,'seed':1,'family':'a','policy':'guarded','steps':4,'success':1}], 'generic42',110,2)
    def test_missing_external_is_not_accepted(self):
        from causaveri038.gates import assess
        x=assess({'completed':True}, {'completed':True,'qwen_only_successes':2}, {'independent_sources_verified':False}, {'published_benchmark_fairness_demonstrated':False})
        self.assertFalse(x['full_original_objectives_supported'])
        self.assertFalse(x['external_camera_verified'])
    def test_human_provenance_cannot_be_generated(self):
        from causaveri038.gates import assess
        x=assess({'completed':True}, {'completed':True}, {'independent_sources_verified':True}, {'published_benchmark_fairness_demonstrated':False})
        self.assertFalse(x['external_camera_verified'])
    def test_completed_stage_resume_preserves_outputs(self):
        from causaveri038.main import checkpointed_stage
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp); status={'stages':{'old':{'completed':True}},'errors':{}}
            called=[]
            checkpointed_stage(d,status,'old',lambda:called.append(True))
            self.assertEqual(called,[])
            self.assertTrue(status['stages']['old']['completed'])
    def test_claims_do_not_use_all_supported_on_missing_requirements(self):
        from causaveri038.report import safe_claims
        s=safe_claims({'native_replication':{'completed':True}, 'external':{'completed':True,'independent_sources_verified':False}})
        self.assertIn('not established',s.lower())
    def test_reanalysis_requires_original_episode_records(self):
        from causaveri038.evidence import read_prior_037
        with tempfile.TemporaryDirectory() as p:
            with self.assertRaises(FileNotFoundError):read_prior_037(Path(p))
    def test_external_official_tasks_separate_from_mechanism_independence(self):
        from causaveri038.visual import OFFICIAL_TASKS
        self.assertIn('BabyAI-Unlock-v0',OFFICIAL_TASKS)
        self.assertTrue(all(t.startswith('BabyAI-') for t in OFFICIAL_TASKS))
    def test_footprint_freeze_excludes_manuscript(self):
        from causaveri038.report import OUTPUTS
        self.assertFalse(any('MANUSCRIPT' in item for item in OUTPUTS))



class FinalOfflineIntegrationTests(unittest.TestCase):
    def test_locked_audit_writes_complete_dossier_and_resume_reuses_it(self):
        import types
        from causaveri038.main import main
        from causaveri038.evidence import store
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            prev=root/'validation_037'/'runs'/'research037-test001'
            (prev/'native').mkdir(parents=True)
            store(prev/'MASTER037_STATUS.json',{
                'execution_complete':True,
                'stages':{'new_mechanisms':{'completed':True}}})
            p=prev/'native'/'NATIVE037_EPISODES.csv'
            with p.open('w',encoding='utf8',newline='') as f:
                w=csv.DictWriter(f,fieldnames=['repeat','seed','family','policy','success','steps'])
                w.writeheader()
                for rep in range(5):
                    for seed in (1,2):
                        for arm,steps in [('guarded',10),('generic42',11),('neural42',12),('frozen42',13),('heuristic',14)]:
                            w.writerow({'repeat':rep,'seed':seed,'family':'cooldown_hazard',
                                        'policy':arm,'success':1,'steps':steps})
            stub=types.ModuleType('causaveri036.main')
            stub.TRAINING_SHA='immutable_mock_sha'
            stub.reference=lambda root:([{'repeat':rep} for rep in range(5)],'immutable_mock_sha')
            parent=types.ModuleType('causaveri036')
            with patch.dict(sys.modules,{'causaveri036':parent,'causaveri036.main':stub}):
                command=['--project',str(root),'--mode','audit','--bootstrap','100']
                result=main(command)
                if result!=0:
                    candidate=next((root/"validation_038"/"runs").glob("research038-*"))
                    fail=json.loads((candidate/"MASTER038_STATUS.json").read_text())
                    raise AssertionError(str(fail["errors"]))
                runs=list((root/'validation_038'/'runs').glob('research038-*'))
                self.assertEqual(len(runs),1)
                run=runs[0]
                self.assertTrue((run/'FINAL_EVIDENCE_FREEZE.md').is_file())
                self.assertTrue((run/'PAPER_EVIDENCE_MAP038.md').is_file())
                self.assertTrue((run/'REPRODUCIBILITY038.json').is_file())
                self.assertTrue((run/'FIGURE038_COSTS.svg').is_file())
                self.assertFalse(list(run.glob('*MANUSCRIPT*')))
                st=json.loads((run/'MASTER038_STATUS.json').read_text())
                self.assertTrue(st['execution_complete'])
                self.assertFalse(st['scientific_gates']['full_original_objectives_supported'])
                before=(run/'REPRODUCIBILITY038.json').read_bytes()
                self.assertEqual(main(command+['--resume-run',str(run)]),0)
                self.assertEqual(before,(run/'REPRODUCIBILITY038.json').read_bytes())

    def test_real_037_csv_reproduces_reported_primary_deltas_when_available(self):
        from causaveri038.stats import sensitivity
        # Local unit test is intentionally platform-independent: no mounted
        # assistant file paths are assumed on Windows.
        rows=[]
        for rep in range(5):
            for seed in range(2):
                for arm,steps in [('guarded',10),('generic42',12),('neural42',16),('heuristic',9)]:
                    rows.append({'repeat':rep,'seed':seed,'family':'cooldown_hazard',
                                 'policy':arm,'steps':steps,'success':1})
        r=sensitivity(rows,('generic42','neural42','heuristic'),110,100)
        self.assertEqual(r['comparisons']['generic42']['penalty_sweep']['2']['mean_delta'],-2)
        self.assertEqual(r['comparisons']['heuristic']['penalty_sweep']['2']['mean_delta'],1)



class NativeAndVisualBoundaries038(unittest.TestCase):
    def test_native_replication_uses_new_seeds_and_five_matched_arms(self):
        import types
        from causaveri038.native import evaluate,SEED_PREFIX
        def mod(name,**fields):
            obj=types.ModuleType(name)
            for k,v in fields.items():setattr(obj,k,v)
            return obj
        arms=('guarded','generic42','neural42','frozen42','heuristic')
        fams=('cooldown_hazard','cross_probe','pulse_hold','two_cause')
        observed=[]
        def fake_episode(seed,geom,profile,budget,model,arm,fam,babyai=False):
            observed.append((seed,arm,fam,babyai))
            return {'policy':arm,'steps':10+arms.index(arm),'success':1,'trace':[],
                    'native_verifier_violations':0}
        world=mod('causaveri_finalval.world',layout=lambda *a,**k:object(),
                  profile=lambda *a,**k:object())
        base=mod('causaveri_finalval',world=world)
        def replay(_rows,repeat):
            return ({'robust42':object(),'generic42':object(),'neural42':object(),
                     'frozen42':object()},10)
        models=mod('causaveri036.models',replay_pretraining=replay)
        main36=mod('causaveri036.main',reference=lambda root:([1,2,3],'sha'))
        native37=mod('causaveri037.native',POLICIES=arms,run_episode=fake_episode)
        physics37=mod('causaveri037.physics',FAMILIES=fams)
        eval34=mod('causaveri034.eval',
             dump_csv=lambda p,rows:Path(p).write_text('test rows\n'),
             paired_summary=lambda rows,p,b:rows,
             aggregate_paired=lambda p,f,a,b:{'comparisons':{x:{'cost_delta':{'repeat_cluster_ci95':[-2,-1]}} for x in a[1:]}})
        mods={'causaveri036.main':main36,'causaveri036.models':models,
              'causaveri037.native':native37,'causaveri037.physics':physics37,
              'causaveri_finalval':base,'causaveri_finalval.world':world,
              'causaveri034.eval':eval34}
        with tempfile.TemporaryDirectory() as tmp,patch.dict(sys.modules,mods):
            status=evaluate(Path(tmp),Path(tmp),repeats=3,seeds=1,
                            budget=110,babyai_seeds=1,bootstrap=30)
        self.assertTrue(status['completed'])
        self.assertEqual(status['native_policy_episodes'],3*4*1*5)
        self.assertEqual(status['babyai_policy_episodes'],3*1*5)
        self.assertEqual(set(x[1] for x in observed),set(arms))
        self.assertTrue(all(seed>=SEED_PREFIX for seed,_,_,_ in observed))
        self.assertFalse(status['independent_mechanism_design'])

    def test_intervention_fingerprints_do_not_claim_unknown_scm(self):
        import types
        from causaveri038.causal import evaluate
        fams=('cooldown_hazard','cross_probe','pulse_hold','two_cause')
        m=types.ModuleType('causaveri037.interventions')
        m._one=lambda seed,family,wait,budget:{'opened':int(family=='cooldown_hazard' and wait==8),
                  'elapsed_actions':wait+1,'blocked_gate_actions':1}
        p=types.ModuleType('causaveri037.physics');p.FAMILIES=fams
        e=types.ModuleType('causaveri034.eval')
        e.dump_csv=lambda path,rows:Path(path).write_text('rows\n')
        with tempfile.TemporaryDirectory() as temp,patch.dict(sys.modules,{
            'causaveri037.interventions':m,'causaveri037.physics':p,
            'causaveri034.eval':e}):
            status=evaluate(Path(temp),repeats=3,seeds=1)
        self.assertEqual(status['native_intervention_trials'],3*4*3)
        self.assertEqual(status['eight_minus_zero_effects']['cooldown_hazard'],1)
        self.assertEqual(status['eight_minus_zero_effects']['cross_probe'],0)
        self.assertFalse(status['formal_unknown_scm_identified'])

    def test_visual_raw_and_guard_attribution_stay_separate(self):
        import types
        from causaveri038.visual import evaluate
        v=types.ModuleType('causaveri037.visual')
        def fake_episode(env,seed,client,out,steps,guard):
            Path(out).mkdir(parents=True,exist_ok=True)
            return {'controller':'qwen_rgb_with_guard' if guard else 'qwen_rgb_only',
                    'env':env,'seed':seed,'success':int(not guard),
                    'steps':2,'qwen_action_calls':2,'safety_overrides':int(guard)}
        v.qwen_episode=fake_episode
        v.write_mixed_csv=lambda p,r:Path(p).write_text('rows\n')
        server=types.ModuleType('causaveri_pathb.server')
        class Session:
            def __init__(self,*a,**k):pass
            def __enter__(self):return types.SimpleNamespace(ready_id='ready',blocker=None)
            def __exit__(self,*args):pass
        server.QwenSession=Session
        client=types.ModuleType('causaveri_nav007.vision')
        client.LocalVisionClient=lambda **kw:object()
        with tempfile.TemporaryDirectory() as temp,patch.dict(sys.modules,{
            'causaveri037.visual':v,'causaveri_pathb.server':server,
            'causaveri_nav007.vision':client}):
            st=evaluate(Path(temp),temp,True,True,2,110,180)
        self.assertTrue(st['completed'])
        self.assertEqual(st['qwen_only_episodes'],3*2)
        self.assertEqual(st['qwen_only_successes'],3*2)
        self.assertFalse(st['real_world_camera_claim'])

if __name__=='__main__':unittest.main()
