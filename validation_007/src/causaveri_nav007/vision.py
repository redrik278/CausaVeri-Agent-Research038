"""RGB-only VLM interface and reproducible MiniGrid front-tile geometry.

The visual agent sees ONLY rendered public local RGB, mission text and its own
past action/visual history. MiniGrid symbolic observations and hidden pose may
be used solely by the offline evaluator and structured-observation controls.
"""
from __future__ import annotations
import base64
import hashlib
import io
import json
import re
import time
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw
import requests

FRONT_LABELS = {'empty', 'wall', 'door', 'key', 'ball', 'box', 'goal', 'unknown'}
ACTION_LABELS = {'left': 0, 'right': 1, 'forward': 2, 'pickup': 3,
                 'drop': 4, 'toggle': 5, 'done': 6}
ACTION_NAMES = {v:k for k,v in ACTION_LABELS.items()}


def parse_json_object(value: Any) -> dict:
    if isinstance(value, list):
        value = ' '.join(str(p.get('text','')) for p in value if isinstance(p, dict))
    if not isinstance(value,str): raise ValueError('Model content is not a string')
    match = re.search(r'\{[^{}]*\}',value,re.S)
    if not match: raise ValueError('No JSON object in model reply')
    data = json.loads(match.group(0))
    if not isinstance(data, dict):raise ValueError('Not a JSON object')
    return data


def parse_front(value: Any) -> str:
    obj = parse_json_object(value)
    val = str(obj.get('front_type','')).lower().strip()
    if val not in FRONT_LABELS:raise ValueError('Missing or invalid front_type')
    return val


def parse_action(value: Any) -> tuple[int, str]:
    obj = parse_json_object(value)
    val = str(obj.get('action','')).strip().lower()
    if val not in ACTION_LABELS:raise ValueError('Missing or invalid action')
    rationale = str(obj.get('reason',''))[:200]
    return ACTION_LABELS[val],rationale


def front_rect(rgb: np.ndarray, grid_size: int = 7) -> tuple[int,int,int,int]:
    """Front pixel tile in standard MiniGrid agent-pov RGB image.

    MiniGrid symbolic indexing is x-major: [n//2, n-2]. RGB output is y-major
    (row then column). No access to global grid or simulator agent coordinates.
    Images of a different orientation require a new calibrated renderer adapter;
    the audit montage makes this orientation assumption directly inspectable.
    """
    image=np.asarray(rgb)
    if image.ndim != 3 or image.shape[-1] != 3:
        raise ValueError('Expected RGB image HxWx3')
    h,w=image.shape[:2]
    if h != w or h % grid_size or w % grid_size:
        raise ValueError('Expected square RGB view divisible by grid size')
    tile=h//grid_size
    col=grid_size//2
    row=grid_size-2
    return (col*tile,row*tile,(col+1)*tile,(row+1)*tile)


def front_image(rgb: np.ndarray, grid_size: int=7, upscale: int=8) -> Image.Image:
    if upscale < 1:raise ValueError('upscale must be positive')
    x0,y0,x1,y1=front_rect(rgb,grid_size)
    crop=Image.fromarray(np.asarray(rgb,dtype=np.uint8)).crop((x0,y0,x1,y1))
    return crop.resize((crop.width*upscale,crop.height*upscale),Image.Resampling.NEAREST)


def annotated_rgb(rgb: np.ndarray, grid_size: int=7) -> Image.Image:
    image=Image.fromarray(np.asarray(rgb,dtype=np.uint8)).copy()
    draw=ImageDraw.Draw(image)
    x0,y0,x1,y1=front_rect(rgb,grid_size)
    draw.rectangle((x0,y0,x1-1,y1-1),outline=(255,0,255),width=max(2,image.width//56))
    return image


def combined_image(rgb: np.ndarray) -> Image.Image:
    """Unlabeled raw view plus a visual-only front crop (no symbolic reference)."""
    full=annotated_rgb(rgb)
    crop=front_image(rgb,upscale=max(1,full.height//(full.height//7)))
    full=full.resize((224,224),Image.Resampling.NEAREST)
    crop=crop.resize((224,224),Image.Resampling.NEAREST)
    out=Image.new('RGB',(448,248),'white')
    out.paste(full,(0,24));out.paste(crop,(224,24))
    draw=ImageDraw.Draw(out)
    draw.text((8,6),'FULL LOCAL VIEW',fill='black')
    draw.text((234,6),'MAGNIFIED FRONT CELL',fill='black')
    return out


def png_bytes(img: Image.Image | np.ndarray) -> bytes:
    if not isinstance(img,Image.Image):img=Image.fromarray(np.asarray(img,dtype=np.uint8))
    buf=io.BytesIO();img.save(buf,format='PNG');return buf.getvalue()


def image_hash(image: np.ndarray) -> str:
    return hashlib.sha256(np.asarray(image,dtype=np.uint8).tobytes()).hexdigest()[:16]


class LocalVisionClient:
    """Real local llama.cpp OpenAI-compatible multimodal inference; no fake fallback."""
    def __init__(self,url='http://127.0.0.1:18888/v1/chat/completions',timeout=180):
        self.url=url; self.timeout=int(timeout);self.calls=0
        r=requests.get(url.rsplit('/chat/completions',1)[0]+'/models',timeout=12)
        r.raise_for_status();self.model=str(r.json()['data'][0]['id'])

    def complete(self,image: Image.Image | np.ndarray,prompt: str,max_tokens=160) -> dict:
        uri='data:image/png;base64,'+base64.b64encode(png_bytes(image)).decode('ascii')
        payload={'model':self.model,'messages':[{'role':'user','content':[
            {'type':'text','text':prompt},{'type':'image_url','image_url':{'url':uri}}
        ]}],'temperature':0,'max_tokens':int(max_tokens)}
        start=time.monotonic();self.calls+=1
        try:
            r=requests.post(self.url,json=payload,timeout=self.timeout)
            r.raise_for_status()
            content=r.json()['choices'][0]['message']['content']
            return {'raw':content,'transport_error':None,'latency_seconds':round(time.monotonic()-start,3)}
        except (requests.RequestException,ValueError,KeyError,IndexError) as exc:
            return {'raw':None,'transport_error':f'{type(exc).__name__}: {exc}',
                    'latency_seconds':round(time.monotonic()-start,3)}

    def classify_front(self,rgb,mission,variant='full') -> dict:
        if variant=='full':
            img=annotated_rgb(rgb)
            detail='The magenta outline marks exactly the cell to classify.'
        elif variant=='crop':
            img=front_image(rgb)
            detail='This image is an enlarged crop of the cell directly in front of the agent.'
        else:raise ValueError('variant must be full or crop')
        prompt=(
            'You are reading a rendered MiniGrid/BabyAI visual observation. '
            +detail+' Do not infer a far-away mission object. '
            'Classify the contents of that ONE cell as exactly one of: '
            'empty, wall, door, key, ball, box, goal, unknown. '
            'A plain colored floor is empty. If uncertain output unknown. '
            'Answer only JSON: {"front_type":"empty"}. '
            'Mission context: '+str(mission)[:200]
        )
        answer=self.complete(img,prompt,max_tokens=100)
        answer['front_type']='unknown';answer['valid']=False
        if answer['transport_error'] is None:
            try:
                answer['front_type']=parse_front(answer['raw'])
                answer['valid']=True
            except (ValueError,TypeError) as exc:
                answer['parse_error']=str(exc)
        return answer

    def decide_action(self,rgb,mission,history) -> dict:
        """Action uses RGB pixels, text mission and PREVIOUS OWN ACTIONS ONLY."""
        image=combined_image(rgb)
        recent=history[-10:]
        prompt=(
          'You are controlling a BabyAI agent using ONLY the attached rendered '
          'local visual observation and the mission. The view is egocentric: '
          'the agent faces toward the top of the FULL LOCAL VIEW; the second '
          'panel zooms the cell immediately in front. '
          'Your actions: left (rotate left), right (rotate right), forward '
          '(move one cell), pickup (object directly ahead), drop (held object '
          'into EMPTY front cell), toggle (open/unlock door directly ahead), '
          'done. You may hold only one item. You need a matching key to unlock '
          'a locked door, and must drop the key into an empty cell before '
          'picking up another object. Avoid repeating an action if the image '
          'did not change. Search systematically by turning and navigating. '
          'Return ONLY JSON e.g. {"action":"left","reason":"look for key"}. '
          'Mission: '+str(mission)[:200]+'; own prior action summaries: '
          +json.dumps(recent,ensure_ascii=True)
        )
        result=self.complete(image,prompt,max_tokens=140)
        result['valid']=False;result['action']=None;result['reason']=''
        if result['transport_error'] is None:
            try:
                result['action'],result['reason']=parse_action(result['raw'])
                result['valid']=True
            except (TypeError,ValueError) as exc:
                result['parse_error']=str(exc)
        return result
