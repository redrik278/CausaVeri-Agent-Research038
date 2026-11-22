"""RGB, video, audio and text perception with optional *required* VLM verification.

The RGB detector is an explicitly labeled deterministic reference implementation.
The multimodal/VLM mode sends actual image bytes to the local OpenAI-style server.
"""
from __future__ import annotations
import base64
import os
import json
import re
import wave
from pathlib import Path
from typing import Any
import numpy as np
from PIL import Image
import requests
from .world import W, H, DOOR, GOAL, STATE_FIELDS

PURPLE = np.array([0x6b, 0x4d, 0xe6]); RED = np.array([0xed, 0x33, 0x3b]); BLUE = np.array([0x23, 0x78, 0xe9])

def near(a, b): return np.linalg.norm(np.array(a,dtype=float)-np.array(b,dtype=float)) < 18

class AudioPerception:
    def decode(self, wav_path: Path):
        with wave.open(str(wav_path), 'rb') as f:
            assert f.getsampwidth()==2 and f.getnchannels()==1
            sr=f.getframerate(); buf=f.readframes(f.getnframes())
        sig=np.frombuffer(buf, dtype='<i2').astype(float)
        if np.max(np.abs(sig), initial=0) < 50: return 'silence'
        freq=np.fft.rfftfreq(len(sig), 1/sr)[np.abs(np.fft.rfft(sig)).argmax()]
        choices={240:'blocked_or_failed', 520:'key_picked', 760:'door_unlocked', 950:'goal_reached'}
        return min(choices.items(),key=lambda p:abs(p[0]-freq))[1]

class RGBPerception:
    def decode(self, image_path: Path, previous=None, feedback=None):
        rgb=np.array(Image.open(image_path).convert('RGB'))
        cell=rgb.shape[1]//W
        pos=None; key=None; color=None
        for y in range(H):
            for x in range(W):
                px=rgb[y*cell+cell//2, x*cell+cell//2]
                if near(px, PURPLE): pos=(x,y)
                if near(px, RED) or near(px, BLUE):
                    key=(x,y); color=int(near(px, BLUE))
        if pos is None: raise ValueError('RGB perception could not locate player')
        door_rgb = rgb[DOOR[1]*cell+8, DOOR[0]*cell+8]
        door_open = int(door_rgb[1] > 170 and door_rgb[0] < 160)
        has_key=bool(previous and previous['has_key'])
        if feedback and feedback.get('last_event') == 'key_picked': has_key=True
        if key is None and previous:
            key=(int(previous['key_x']), int(previous['key_y']))
            color=int(previous['key_color'])
        if key is None: key=(0,0)
        if color is None: color=0
        return {"x":pos[0], "y":pos[1], "key_x":key[0], "key_y":key[1],
                "has_key":int(has_key), "door_open":door_open,
                "at_goal":int(pos==GOAL and door_open), "key_color":color}

class VisionLanguageModel:
    def __init__(self, url=None, timeout=180):
        self.url=url or os.environ.get('CAUSAVERI_VLM_URL', 'http://127.0.0.1:18888/v1/chat/completions')
        self.timeout=timeout
        self.model_id=None
    def describe(self, image_path:Path, instruction:str):
        raw=Path(image_path).read_bytes()
        mimetype='image/png' if str(image_path).lower().endswith('.png') else 'image/jpeg'
        uri='data:'+mimetype+';base64,'+base64.b64encode(raw).decode('ascii')
        prompt=('Examine the image of a 6-column x 5-row grid. Purple circle = agent; '
                'red/blue small circle = key; brown tile = locked door; turquoise tile = open door; '
                'green tile = goal. Top-left grid coordinates 0,0. '
                'Give ONLY a JSON object with integer keys x,y,key_x,key_y,door_open, '
                'key_color (0=red,1=blue). Use -1 if key is not visible. '
                'Do not guess invisible state. Mission: '+instruction)
        if self.model_id is None:
            models_url=self.url.rsplit('/chat/completions',1)[0]+'/models'
            try:
                model_data=requests.get(models_url,timeout=12).json()
                self.model_id=str(model_data['data'][0]['id'])
            except (ValueError,KeyError,IndexError,requests.RequestException):
                self.model_id='local'
        payload={'model':self.model_id, 'messages':[{'role':'user','content':[
            {'type':'text','text':prompt}, {'type':'image_url','image_url':{'url':uri}}]}],
            'temperature':0,'max_tokens':180}
        resp=requests.post(self.url, json=payload, timeout=self.timeout)
        resp.raise_for_status()
        content=resp.json()['choices'][0]['message']['content']
        if isinstance(content,list): content=' '.join(str(p.get('text','')) for p in content if isinstance(p,dict))
        match=re.search(r'\{[^{}]+\}',str(content),flags=re.S)
        if not match: raise ValueError('VLM did not return parsable state JSON: '+str(content)[:150])
        state=json.loads(match.group(0))
        if not isinstance(state,dict) or not all(k in state for k in ('x','y','door_open')):
            raise ValueError('VLM missing required fields')
        return {k:int(state[k]) for k in state if k in ('x','y','key_x','key_y','door_open','key_color')}

class MultimodalPerception:
    def __init__(self, require_vlm=False, vlm_every=4, url=None):
        self.rgb=RGBPerception(); self.audio=AudioPerception()
        self.require_vlm=require_vlm; self.vlm_every=int(vlm_every)
        self.vlm=VisionLanguageModel(url) if url else VisionLanguageModel()
        self.calls=0; self.last_vlm=None

    def observe(self, image_path, audio_path, instruction, previous=None, feedback=None, step=0):
        visual=self.rgb.decode(Path(image_path), previous=previous, feedback=feedback)
        sound=self.audio.decode(Path(audio_path))
        evidence={'image_path':str(image_path),'audio_path':str(audio_path),
                  'video_reference':[str(image_path)], 'instruction':instruction,
                  'audio_event':sound, 'perception_mode':'deterministic_rgb_reference'}
        if self.require_vlm and (step == 0 or step % self.vlm_every == 0):
            vlm_state=self.vlm.describe(Path(image_path), instruction)
            self.calls += 1; self.last_vlm=vlm_state
            evidence['vlm_observation']=vlm_state
            evidence['perception_mode']='VLM_plus_RGB_guard'
            # Use local VLM to observe and verify coordinates; cannot assume it is correct.
            # Keep guards against malformed / out-of-bounds predictions.
            px,py=vlm_state.get('x',-1),vlm_state.get('y',-1)
            evidence['vlm_rgb_disagreement']= (px != visual['x'] or py != visual['y'])
            if 0<=px<W and 0<=py<H: visual['x'],visual['y']=px,py
            if vlm_state.get('key_x',-1)>=0 and vlm_state.get('key_y',-1)>=0:
                visual['key_x'],visual['key_y']=vlm_state['key_x'],vlm_state['key_y']
            if vlm_state.get('door_open') in (0,1): visual['door_open']=vlm_state['door_open']
            visual['at_goal']=int((visual['x'],visual['y'])==GOAL and visual['door_open']==1)
        elif self.require_vlm:
            evidence['perception_mode']='temporally_propagated_RGB_guard'
        if sound=='key_picked' or (previous and previous.get('has_key')):
            visual['has_key']=1
        return visual, evidence


def as_vector(belief): return np.array([belief[k] for k in STATE_FIELDS], dtype=float)
