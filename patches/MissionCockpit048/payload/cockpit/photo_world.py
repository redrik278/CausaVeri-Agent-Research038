"""Single-image *semantic* world sketch from local Qwen3-VL; never metric SLAM.

This output is generated for the current photo and is not research evidence.
Objects, coordinates, and depth ranks are model estimates, not measurements.
No connection to the simulator action execution path exists in this module.
"""
from __future__ import annotations

import base64
import json
import re
import urllib.error
import urllib.request
from agentstudio.server import QWEN_BASE, qwen_status

MAX_IMAGE=5*1024*1024
MAX_TEXT=24000
DEPTHS={'near','middle','far','unknown'}
RELATIONS={'left_of','right_of','above','below','in_front_of','behind','near','overlaps','on','next_to'}


def _text(value,limit=120):
    if not isinstance(value,str):return ''
    return re.sub(r'[\x00-\x1f\x7f]',' ',value).strip()[:limit]


def _fraction(value):
    if type(value) not in (int,float) or not 0<=value<=1:return None
    return round(float(value),4)


def _extract_json(raw):
    if not isinstance(raw,str) or not raw.strip() or len(raw)>MAX_TEXT:
        raise ValueError('Qwen did not return a bounded scene description')
    s=re.sub(r'<think>.*?</think>','',raw,flags=re.S)
    s=re.sub(r'^\s*```(?:json)?\s*|\s*```\s*$','',s.strip(),flags=re.I)
    try:return json.loads(s)
    except ValueError:pass
    # Common response: prose introducing one JSON object.
    decoder=json.JSONDecoder()
    for i,c in enumerate(s):
        if c=='{':
            try:obj,_=decoder.raw_decode(s[i:]);return obj
            except ValueError:continue
    raise ValueError('Qwen did not provide valid JSON coordinates. Retry with a clearer image.')


def parse_scene_response(raw):
    """Validate a Qwen result; reject guessed metric geometry and unsafe fields."""
    obj=_extract_json(raw)
    if not isinstance(obj,dict):raise ValueError('Qwen returned an invalid scene object')
    data=obj.get('objects')
    if not isinstance(data,list) or not 1<=len(data)<=12:
        raise ValueError('Qwen must identify 1 to 12 visible scene objects')
    objects=[];used=set()
    for i,item in enumerate(data):
        if not isinstance(item,dict):raise ValueError('Invalid visible object record')
        name=_text(item.get('name') or item.get('label'),58)
        if not name:raise ValueError('Missing visible object label')
        x=_fraction(item.get('x'));y=_fraction(item.get('y'))
        if x is None or y is None:raise ValueError('Image-relative object positions must be numbers from 0 to 1')
        ident='obj'+str(i+1)
        user_id=_text(item.get('id'),40)
        # IDs from the model are untrusted labels, not code or DOM selectors.
        if user_id and re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,30}',user_id) and user_id not in used:ident=user_id
        used.add(ident)
        depth=_text(item.get('depth'),20).lower()
        if depth=='mid':depth='middle'
        if depth not in DEPTHS:depth='unknown'
        conf=_text(item.get('confidence'),20).lower()
        if conf not in {'low','medium','high'}:conf='unverified'
        objects.append({'id':ident,'name':name,'category':_text(item.get('category'),24) or 'visible object',
                        'x':x,'y':y,'depth':depth,'confidence':conf})
    by_id={o['id'] for o in objects}
    relationships=[]
    for r in (obj.get('relationships') or [])[:16] if isinstance(obj.get('relationships'),list) else []:
        if not isinstance(r,dict):continue
        subject=_text(r.get('subject'),40);target=_text(r.get('object'),40)
        rel=_text(r.get('relation'),30).lower().replace(' ','_')
        if subject in by_id and target in by_id and subject!=target and rel in RELATIONS:
            relationships.append({'subject':subject,'relation':rel,'object':target})
    def text_list(key,maxitems):
        val=obj.get(key)
        return [_text(x,130) for x in val[:maxitems] if _text(x,130)] if isinstance(val,list) else []
    return {'source':'local_qwen3_vl_single_image',
            'coordinate_system':'image_relative_not_metric',
            'geometry_status':'unverified_approximate',
            'real_world_navigation_ready':False,
            'scene_summary':_text(obj.get('scene_summary'),350),
            'objects':objects,
            'relationships':relationships,
            'walkable_areas':text_list('walkable_areas',5),
            'uncertainties':text_list('uncertainties',5)+[
                'All coordinates are estimated image positions, not world or floor-plan coordinates.',
                'Metric distances, camera calibration, occluded areas and room geometry are unknown.']}


def _coordinate(v):
    """Accept explicit normalized coordinates; never guess a pixel-to-world conversion."""
    if isinstance(v, str):
        t=v.strip()
        if re.fullmatch(r"[0-9]{1,3}(?:\.[0-9]+)?%", t):
            n=float(t[:-1])/100
            return round(n,4) if 0<=n<=1 else None
        try:v=float(t)
        except ValueError:return None
    return _fraction(v)


def _extract_labeled_list(raw):
    """Recover only *explicit* model-listed objects from simple natural-language replies."""
    if not isinstance(raw,str):return []
    match=re.search(r'(?:visible\s+)?(?:objects|items|entities)\s*[:：]\s*([^\n\r]+)', raw, re.I)
    if not match:return []
    labels=[x.strip(' .:-*\t') for x in re.split(r'[,;]',match.group(1))]
    return [v for v in labels[:12] if 1<len(v)<=58 and not re.search(r'[{}\[\]]',v)]


def parse_scene_recoverable(raw):
    """Tolerant, evidence-safe model-output adapter.

    Empty/unstructured output is a *partial result*, not a false scene or HTTP 400.
    Unlocalized objects stay unlocalized: x/y=None; no fake spatial points.
    """
    if not isinstance(raw,str):raw=''
    if len(raw)>MAX_TEXT:raw=raw[:MAX_TEXT]
    stripped=re.sub(r'<think>.*?</think>','',raw,flags=re.S|re.I).strip()
    stripped=re.sub(r'^\s*```(?:json)?\s*|\s*```\s*$','',stripped,flags=re.I)
    try:payload=_extract_json(stripped)
    except ValueError:
        try:payload=json.loads(stripped)
        except (ValueError,TypeError):payload=None
    if isinstance(payload,dict):
        for key in ('scene','scene_model','result','image_analysis','analysis','data'):
            if isinstance(payload.get(key),dict) and any(k in payload[key] for k in ('objects','visible_objects','entities','detected_objects')):
                payload=payload[key];break
    data=[];summary='';raw_rels=[];areas=[];unc=[]
    if isinstance(payload,dict):
        for key in ('objects','visible_objects','detected_objects','entities'):
            if isinstance(payload.get(key),list):data=payload[key];break
        summary=payload.get('scene_summary') or payload.get('summary') or payload.get('description') or ''
        raw_rels=payload.get('relationships',[])
        areas=payload.get('walkable_areas',[])
        unc=payload.get('uncertainties',[])
    elif isinstance(payload,list):data=payload
    if not data:data=_extract_labeled_list(stripped)
    objects=[];seen=set()
    for item in data[:12]:
        if isinstance(item,str):name=_text(item,58);item={'name':name}
        if not isinstance(item,dict):continue
        name=_text(item.get('name') or item.get('label') or item.get('object') or item.get('type'),58)
        if not name or name.lower() in seen:continue
        seen.add(name.lower())
        n=len(objects)+1;id=_text(item.get('id'),34)
        ident=id if re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,30}',id or '') and id not in {o['id'] for o in objects} else 'obj'+str(n)
        pos=item.get('position') or item.get('center') or item.get('coordinates')
        x=item.get('x');y=item.get('y')
        if isinstance(pos,dict):
            if x is None:x=pos.get('x')
            if y is None:y=pos.get('y')
        elif isinstance(pos,(list,tuple)) and len(pos)>=2:
            if x is None:x=pos[0]
            if y is None:y=pos[1]
        if (x is None or y is None) and isinstance(item.get('bbox'),(list,tuple)) and len(item['bbox'])==4:
            b=[_coordinate(v) for v in item['bbox']]
            if None not in b and b[0]<=b[2] and b[1]<=b[3]:
                x=(b[0]+b[2])/2;y=(b[1]+b[3])/2
        x=_coordinate(x);y=_coordinate(y)
        if x is None or y is None:x=y=None
        depth=_text(item.get('depth') or item.get('distance'),20).lower()
        if depth in ('mid','medium'):depth='middle'
        if depth not in DEPTHS:depth='unknown'
        confidence=_text(item.get('confidence'),20).lower()
        if confidence not in ('low','medium','high'):confidence='unverified'
        objects.append({'id':ident,'name':name,'category':_text(item.get('category'),24) or 'visible object',
                        'x':x,'y':y,'depth':depth,'confidence':confidence,
                        'position_status':'estimated' if x is not None else 'unlocated'})
    ids={o['id'] for o in objects}
    relations=[]
    if isinstance(raw_rels,list):
        for entry in raw_rels[:16]:
            if not isinstance(entry,dict):continue
            subject=_text(entry.get('subject'),40);target=_text(entry.get('object'),40)
            rel=_text(entry.get('relation'),30).lower().replace(' ','_')
            if subject in ids and target in ids and subject!=target and rel in RELATIONS:
                relations.append({'subject':subject,'relation':rel,'object':target})
    def list_text(x):return [_text(v,120) for v in x[:5] if _text(v,120)] if isinstance(x,list) else []
    placed=sum(o['x'] is not None for o in objects)
    status='mapped' if placed==len(objects) and placed else 'partially_localized' if placed else 'unlocalized' if objects else 'unstructured'
    if not isinstance(summary,str) or not summary.strip():
        if payload is None:summary=_text(re.sub(r'\s+',' ',stripped),350)
        else:summary='Qwen returned object observations without a complete scene description.' if objects else 'Qwen returned no usable visible-object observations.'
    notes=[]
    if placed<len(objects):notes.append('Some reported objects have no reliable image-relative position and are listed without being plotted.')
    if not objects:notes.append('Qwen did not provide recognizable object labels; no objects or positions have been invented.')
    return {'source':'local_qwen3_vl_single_image','coordinate_system':'image_relative_not_metric',
            'geometry_status':'unverified_approximate','real_world_navigation_ready':False,
            'extraction_status':status,'positioned_objects':placed,'scene_summary':_text(summary,350),
            'objects':objects,'relationships':relations,'walkable_areas':list_text(areas),
            'uncertainties':list_text(unc)+notes+[
                'All plotted coordinates are model estimates in image space, never measured world coordinates.',
                'Occluded geometry, metric scale, camera pose and traversability are unverified.']}


def _validate_photo(body):
    if not isinstance(body,dict):raise ValueError('Invalid image request')
    raw=body.get('image_base64')
    if not isinstance(raw,str) or not 16<=len(raw)<=7*1024*1024:raise ValueError('Choose a photo up to 5 MB')
    try:image=base64.b64decode(raw,validate=True)
    except Exception as ex:raise ValueError('Invalid image encoding') from ex
    if len(image)>MAX_IMAGE or len(image)<12:raise ValueError('Image must be between 12 bytes and 5 MB')
    if image.startswith(b'\x89PNG\r\n\x1a\n'):mime='image/png'
    elif image.startswith(b'\xff\xd8\xff'):mime='image/jpeg'
    elif image[:4]==b'RIFF' and image[8:12]==b'WEBP':mime='image/webp'
    else:raise ValueError('Only PNG, JPEG and WebP files are supported')
    mission=body.get('mission','')
    if not isinstance(mission,str) or len(mission)>500:raise ValueError('Mission too long')
    return raw,mime,mission


def qwen_scene_map(body):
    """One non-executing local multimodal request; no source image is saved."""
    raw,mime,mission=_validate_photo(body)
    status=qwen_status()
    if not status['connected']:raise ConnectionError('Qwen vision server is not ready on port 18888')
    prompt=(
        'Analyze this single RGB photograph to create an EXPLORATORY semantic scene sketch. '
        'Only list visually observable objects, not imagined geometry. The user may want: '+mission[:300]+'\n'
        'Output ONLY valid JSON, using this exact schema: '
        '{"scene_summary":"one sentence",'
        '"objects":[{"id":"sofa","name":"sofa","category":"furniture",'
        '"x":0.7,"y":0.7,"depth":"near","confidence":"medium"}],'
        '"relationships":[{"subject":"sofa","relation":"left_of","object":"table"}],'
        '"walkable_areas":["visibly clear floor in center"],'
        '"uncertainties":["occluded exits unknown"]}. '
        'IMPORTANT: These are schema examples, do NOT copy sample objects unless truly visible. '
        'Use x/y CENTER coordinates normalized to image width/height 0.0..1.0. '
        'Depth only near/middle/far/unknown as a visual guess. '
        'List 1..10 visible salient objects with distinct ids. '
        'Relationships only between listed object ids: left_of/right_of/above/below/near/next_to/overlaps/on. '
        'Never invent a metric map, robot pose, floor dimensions, coordinates in meters, hidden paths, '
        'collision-free route, or claims of real 3D reconstruction. '
        'Walkability is only a visual guess; if unsure say unknown. '
        'No Markdown. Keep JSON compact.'
    )
    def request_scene(current_prompt, max_tokens, timeout=150):
        payload={'model':status['model'],'stream':False,'temperature':0,'max_tokens':max_tokens,
                 'messages':[{'role':'user','content':[{'type':'text','text':current_prompt},
                   {'type':'image_url','image_url':{'url':'data:'+mime+';base64,'+raw}}]}]}
        req=urllib.request.Request(QWEN_BASE+'/v1/chat/completions',
               data=json.dumps(payload).encode('utf8'),headers={'Content-Type':'application/json'},method='POST')
        with urllib.request.urlopen(req,timeout=timeout) as res:
            response=json.loads(res.read(200000))
        choices=response.get('choices') or []
        content=choices[0].get('message',{}).get('content','') if choices else ''
        if isinstance(content,list):content=' '.join(str(v.get('text','')) for v in content if isinstance(v,dict))
        return content if isinstance(content,str) else ''

    try:
        first=request_scene(prompt,1000)
    except urllib.error.HTTPError as e:raise ConnectionError('Qwen scene-analysis HTTP '+str(e.code)) from e
    except (urllib.error.URLError,TimeoutError,OSError) as e:raise ConnectionError('Qwen scene-analysis connection failed: '+str(e)[:130]) from e
    parsed=parse_scene_recoverable(first)
    # A weak vision model can return empty/wrapped/prose-only JSON. One independent
    # image-aware retry asks for an explicitly *localized* compact object list.
    # Never synthesize boxes or coordinates merely to satisfy the rendering contract.
    if parsed['positioned_objects']==0:
        repair_prompt=(
            'Look again at the ATTACHED PHOTO. Return a SHORT JSON object, no Markdown or reasoning. '
            'Identify only visible objects with image-relative center coordinates. '
            'Format: {"objects":[{"name":"visible object label","x":0.50,"y":0.50}],'
            '"scene_summary":"one short description"}. '
            'x/y are decimal fractions of image width/height from 0 to 1, NOT meters or pixel counts. '
            'Do not copy the sample label; name what is actually in this image. '
            'If no coordinates can be inferred, list visible object names without x/y. '
            'Never invent unseen objects. Return at most 8 observed objects.'
        )
        try:
            second=request_scene(repair_prompt,900,timeout=120)
            candidate=parse_scene_recoverable(second)
            if (candidate['positioned_objects'],len(candidate['objects'])) > (parsed['positioned_objects'],len(parsed['objects'])):
                parsed=candidate
            else:
                parsed['uncertainties'].insert(0,'A second localization attempt did not produce additional reliable positions.')
        except (urllib.error.URLError,urllib.error.HTTPError,TimeoutError,OSError,ValueError,TypeError):
            parsed['uncertainties'].insert(0,'Additional localization was unavailable; showing only the validated partial response.')
    return {'model':status['model'],'scene':parsed,'proposal':None,
            'notice':'Image-derived visual observations only; no metric SLAM, no simulator execution or new scientific evidence.'}
