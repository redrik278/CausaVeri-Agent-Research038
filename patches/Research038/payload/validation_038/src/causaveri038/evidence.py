"""Load true prior on-disk episode records and preserve byte-level provenance."""
from pathlib import Path
import csv,hashlib,json,sys,platform,importlib.metadata

def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def load_json(p):return json.loads(Path(p).read_text(encoding='utf8'))
def store(path,obj):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False)+'\n',encoding='utf8')

def read_rows(p):
    p=Path(p)
    if not p.is_file():raise FileNotFoundError(str(p))
    with p.open(newline='',encoding='utf-8-sig') as f:return list(csv.DictReader(f))

def read_prior_037(root):
    root=Path(root);runroot=root/'validation_037'/'runs'
    candidates=sorted(runroot.glob('research037-*/MASTER037_STATUS.json'))
    eligible=[]
    for p in candidates:
        try:
            s=load_json(p)
            if s.get('execution_complete') and s.get('stages',{}).get('new_mechanisms',{}).get('completed'):
                episodes=p.parent/'native'/'NATIVE037_EPISODES.csv'
                if episodes.is_file():eligible.append((p,episodes,s))
        except (ValueError,OSError,KeyError):continue
    if not eligible:raise FileNotFoundError('Completed original Research037 run and native CSV are required')
    status_path,episodes,status=eligible[-1]
    rows=read_rows(episodes)
    return {'run_dir':str(status_path.parent),'status_path':str(status_path),
            'status_sha256':sha(status_path),'episodes_path':str(episodes),
            'episodes_sha256':sha(episodes),'rows':rows,'status':status}

def audit(root,out,bootstrap=2000):
    from .stats import sensitivity
    root=Path(root);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    prior=read_prior_037(root)
    try:
        from causaveri036.main import reference,TRAINING_SHA
        training,actual_sha=reference(root)
        if actual_sha!=TRAINING_SHA:raise ValueError('Immutable training evidence SHA mismatch')
    except ImportError:
        raise RuntimeError('Original Research036 evidence validation module missing')
    rows=prior['rows']
    stats=sensitivity(rows,('generic42','neural42','heuristic'),110,bootstrap)
    store(out/'PRIOR037_ROBUSTNESS038.json',stats)
    artifacts={'research037_status':prior['status_path'],'research037_episodes':prior['episodes_path']}
    previous={}
    for ver in ('034','035','036'):
        path=root/('validation_'+ver)/'runs'
        files=sorted(path.glob(f'research{ver}-*/MASTER{ver}_STATUS.json')) if path.exists() else []
        good=[]
        for p in files:
            try:
                s=load_json(p)
                if s.get('execution_complete'):good.append((p,s))
            except Exception:continue
        previous[ver]={'verified_completed_runs':len(good),
              'latest_status_path':str(good[-1][0]) if good else None,
              'latest_sha256':sha(good[-1][0]) if good else None}
    module_root=Path(__file__).resolve().parent
    code_files=sorted(module_root.glob('*.py'))
    installed_versions={}
    for pkg in ('minigrid','gymnasium','numpy','torch','stable-baselines3'):
        try:installed_versions[pkg]=importlib.metadata.version(pkg)
        except importlib.metadata.PackageNotFoundError:installed_versions[pkg]='NOT_INSTALLED'
    source={'completed':True,'prior_037_run':Path(prior['run_dir']).name,
         'python_version':platform.python_version(),
         'software_versions':installed_versions,
         'research038_source_sha256':{p.name:sha(p) for p in code_files},
         'research037_status_sha256':prior['status_sha256'],
         'research037_native_episodes_sha256':prior['episodes_sha256'],
         'research037_native_episode_rows':len(rows),
         'training_sha256':actual_sha,
         'previous_runs':previous,
         'ppo_retrained':False,'external_camera_claim_auto_verified':False,
         'sensitivity':stats}
    store(out/'EVIDENCE038_STATUS.json',source)
    return source
