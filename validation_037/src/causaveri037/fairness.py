"""Audit, never fabricate, matched published neural and external-data evidence."""
from __future__ import annotations
from pathlib import Path
import json,hashlib

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def audit(root,out):
    from causaveri036.main import neural_fairness_audit,load
    root=Path(root);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    base=neural_fairness_audit(root,out/'previous_ppo_audit')
    original=sorted((root/'validation_036'/'runs').glob('research036-*/MASTER036_STATUS.json'))
    good=[]
    for path in original:
        try:
            st=load(path)
            if st.get('execution_complete') and st.get('stages',{}).get('native42',{}).get('completed'):
                good.append(path)
        except (OSError,ValueError):continue
    if not good:raise FileNotFoundError('Audited completed Research036 native run required')
    ref=good[-1];result=load(ref)
    meta={'completed':True,
          'source_036_run':ref.parent.name,
          'source_036_status_sha256':sha(ref),
          'original_036_scientific_verdict':result.get('scientific_verdict'),
          'reused_prior_PPO':True,'retrained_previous_PPO':False,
          'published_PPO_observation_matched':base['published_neural_baseline_fairly_matched'],
          'neural42_is_small_hazard_predictor_not_published_PPO':True,
          'matched_public_information_for_42_parameter_hazard_predictors':True,
          'matched_neural_training_compute':False,
          'published_benchmark_fairness_demonstrated':False,
          'external_source_provenance_verified':False,
          'external_independent_mechanism_design_verified':False}
    (out/'FAIRNESS037_STATUS.json').write_text(json.dumps(meta,indent=2)+'\n')
    return meta
