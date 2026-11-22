"""External visual evaluation contract. Missing sources never imply success."""
from __future__ import annotations
from pathlib import Path
import csv
ALLOWED={'door','ball','key','wall','empty','lava','goal','box','other'}

def inspect_external_dataset(folder):
    root=Path(folder).resolve()
    manifest=root/'manifest.csv'
    base={'state':'NOT_EVALUATED','generalization_proven':False,
          'n_images':0,'verified_sources':0,'reason':'No independent external annotated image dataset supplied'}
    if not manifest.is_file():return base
    try:
        with manifest.open(newline='',encoding='utf8') as stream:rows=list(csv.DictReader(stream))
        if not rows:return {**base,'state':'INVALID','reason':'Manifest contains no records'}
        required={'image','front_type','source_id','split'}
        if not required.issubset(rows[0]):return {**base,'state':'INVALID','reason':'Missing required columns'}
        items=[]
        for r in rows:
            img=root/r['image']
            if not img.resolve().is_relative_to(root) or not img.is_file():
                return {**base,'state':'INVALID','reason':'Escaping or missing image path'}
            if img.suffix.lower() not in ('.png','.jpg','.jpeg','.webp'):
                return {**base,'state':'INVALID','reason':'Unsupported external image format'}
            if not r['source_id'].strip() or r['front_type'] not in ALLOWED:
                return {**base,'state':'INVALID','reason':'Unverified label or empty independent source identifier'}
            if r['split']!='heldout':return {**base,'state':'INVALID','reason':'External evaluation must be heldout only'}
            items.append(r)
        # provenance is self-reported; no independent provenance verification.
        return {'state':'READY_FOR_EVALUATION','generalization_proven':False,
                'n_images':len(items),'verified_sources':0,
                'self_reported_sources':len({x['source_id'] for x in items}),
                'reason':'Image labels and provenance must be audited before performance claims'}
    except (OSError,UnicodeError,ValueError) as exc:
        return {**base,'state':'INVALID','reason':f'{type(exc).__name__}: {exc}'}


def evaluate_external_dataset(folder,client,out):
    """Evaluates user-provided independent RGB images; no fake image generation.

    Dataset provenance remains self-reported and must be manually reviewed.
    """
    import json
    import numpy as np
    from PIL import Image
    from .eval import dump_csv
    root=Path(folder).resolve();check=inspect_external_dataset(root)
    if check['state']!='READY_FOR_EVALUATION':return check
    with (root/'manifest.csv').open(newline='',encoding='utf8') as f:records=list(csv.DictReader(f))
    outcome=[]
    for i,r in enumerate(records):
        try:
            with Image.open(root/r['image']) as im:
                rgb=np.asarray(im.convert('RGB'))
            pred=client.classify_front(rgb,'Identify the object immediately ahead of the agent','full')
            label=str(pred.get('front_type','unknown')) if pred.get('valid') else 'unknown'
            error=str(pred.get('transport_error') or pred.get('parse_error') or '')
        except Exception as exc:
            label='unknown';error=f'{type(exc).__name__}: {exc}'
        outcome.append({'index':i,'image':r['image'],'source_id':r['source_id'],
                        'ground_truth':r['front_type'],'prediction':label,
                        'correct':int(label==r['front_type']),'error':error[:500]})
    Path(out).mkdir(parents=True,exist_ok=True)
    dump_csv(Path(out)/'EXTERNAL034_PREDICTIONS.csv',outcome)
    result={**check,'state':'EVALUATED_UNVERIFIED_PROVENANCE',
            'qwen_accuracy':sum(x['correct'] for x in outcome)/len(outcome),
            'qwen_evaluable':sum(not x['error'] for x in outcome),
            'verified_sources':0,'generalization_proven':False}
    (Path(out)/'EXTERNAL034_STATUS.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    return result
