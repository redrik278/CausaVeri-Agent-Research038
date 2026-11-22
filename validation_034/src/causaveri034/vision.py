"""Explicit RGB-to-mechanism feedback bridge; no simulator symbolic fallback."""
from __future__ import annotations
from dataclasses import dataclass

@dataclass(frozen=True)
class FrontRGBSignal:
    object_id:int|None
    door_state:int|None
    confidence:float

def signal_from_decoder(decoded):
    # MiniGrid partial view: agent [3,6] facing [3,5], categorical encoding.
    try:
        pix=decoded.image[3,5]
        confidence=float(decoded.front_margin)
        return FrontRGBSignal(object_id=int(pix[0]),door_state=int(pix[2]),confidence=confidence)
    except (AttributeError,ValueError,IndexError,TypeError) as e:
        raise ValueError(f'RGB decoder result has no valid front tile: {e}') from e

def open_from_rgb_transition(before,after):
    # Return None when visual evidence is missing, never use hidden physics.
    if before.confidence<.2 or after.confidence<.2:return None
    if before.object_id!=4 or before.door_state not in (1,2):return None
    if after.object_id==4 and after.door_state==0:return True
    if after.object_id==4 and after.door_state in (1,2):return False
    return None

def resolve_rgb_outcome(before,after):return open_from_rgb_transition(before,after)

def decision_control(qwen_reply,fallback=5):
    action=qwen_reply.get('action') if isinstance(qwen_reply,dict) and qwen_reply.get('valid') else None
    if type(action) is int and action in (5,6):return action,True
    return int(fallback),False

def public_rgb_from_world(w):
    from causaveri_nav006.integration import render_public_rgb
    env=w.env
    # Public partial symbolic observation is used by a simulator renderer to
    # produce RGB. No policy component receives the symbolic observation.
    obs=env.unwrapped.gen_obs()
    return render_public_rgb(env,obs)

def observe_front(w,decoder,variant='original'):
    from causaveri_upgrade024.vision import appearance
    rgb=appearance(public_rgb_from_world(w),variant)
    dec=decoder.decode(rgb)
    return signal_from_decoder(dec),rgb,dec
