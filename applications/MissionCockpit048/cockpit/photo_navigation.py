"""Human-approved *image-space* cursor walk. Absolutely no robot or simulator control.

A photograph has no trustworthy floor occupancy or metric camera pose. Movement
here is a visual annotation over Qwen-estimated image coordinates only; the
operator explicitly supplies the start and optionally waypoints.
"""
from __future__ import annotations
import copy
import math
import secrets
import threading

class InvalidPhotoPlan(ValueError):
    pass


def point(p):
    if not isinstance(p, dict):
        raise InvalidPhotoPlan('Select a valid position on the uploaded image.')
    x,y=p.get('x'),p.get('y')
    if type(x) not in (float,int) or type(y) not in (float,int):
        raise InvalidPhotoPlan('Image coordinates must be numeric, not booleans or labels.')
    if not (math.isfinite(x) and math.isfinite(y) and 0<=x<=1 and 0<=y<=1):
        raise InvalidPhotoPlan('Image coordinates must be fractions between 0 and 1.')
    return {'x':round(float(x),4),'y':round(float(y),4)}


def _samples(points):
    """Visual interpolation, NOT traversability, pathfinding or metric motion."""
    full=[points[0]]
    for a,b in zip(points,points[1:]):
        d=math.hypot(a['x']-b['x'],a['y']-b['y'])
        n=max(1,math.ceil(d/.055))
        for j in range(1,n+1):
            f=j/n
            full.append({'x':round(a['x']+(b['x']-a['x'])*f,4),
                         'y':round(a['y']+(b['y']-a['y'])*f,4)})
    if len(full)>41:
        # Bounded visual walkthrough, preserving end position and endpoints.
        count=40
        full=[full[round(i*(len(full)-1)/count)] for i in range(count+1)]
    return full


class PhotoNavigation:
    """One tab-oriented local demo, approval tokens rotate after every step."""
    def __init__(self):
        self._lock=threading.RLock()
        self._scene=None
        self._scene_token=None
        self._route=None
        self._frames=[]
        self._index=0
        self._approval=None

    def set_scene(self,scene):
        with self._lock:
            self._scene=copy.deepcopy(scene)
            self._scene_token=secrets.token_hex(16)
            self._route=None
            self._frames=[]
            self._index=0
            self._approval=None
            return self._scene_token

    def reset(self):
        with self._lock:
            self._route=None
            self._frames=[]
            self._index=0
            self._approval=None
            return self.snapshot()

    def plan(self,scene_token,start,target_id=None,target_point=None,waypoints=None):
        with self._lock:
            if not self._scene or not isinstance(scene_token,str) or scene_token!=self._scene_token:
                raise InvalidPhotoPlan('The photo analysis is missing or has changed. Analyze the current image first.')
            # The fallback is a *visual UI anchor*, not an inferred agent/camera pose.
            # It is used only when the operator requests a route without choosing a start.
            start_origin='DEFAULT_IMAGE_BOTTOM_CENTER_VIRTUAL_ONLY' if start is None else 'OPERATOR_SELECTED_IMAGE_POINT'
            start=point({'x':0.5,'y':0.92} if start is None else start)
            if waypoints is None:waypoints=[]
            if not isinstance(waypoints,list) or len(waypoints)>6:
                raise InvalidPhotoPlan('Select at most six operator-defined image waypoints.')
            waypoints=[point(w) for w in waypoints]
            if target_point is not None:
                if target_id:
                    raise InvalidPhotoPlan('Choose either a named object or a selected image point, not both.')
                dest=point(target_point)
                target={'id':'user_point','label':'Operator-selected image point','x':dest['x'],'y':dest['y'],
                        'evidence':'Operator image click; not a detected map coordinate'}
            else:
                if not isinstance(target_id,str) or not target_id:
                    raise InvalidPhotoPlan('Choose a detected object or select a target point on the image.')
                obj=next((o for o in self._scene.get('objects',[]) if o.get('id')==target_id),None)
                if not obj:raise InvalidPhotoPlan('The selected object is absent from the current image analysis.')
                if obj.get('x') is None or obj.get('y') is None:
                    raise InvalidPhotoPlan('The selected object has no estimated image position. Choose an image point instead.')
                dest=point({'x':obj['x'],'y':obj['y']})
                target={'id':target_id,'label':str(obj.get('name') or target_id)[:80],
                        **dest,'evidence':'Qwen-estimated image center, unverified'}
            points=[start]+waypoints+[dest]
            frames=_samples(points)
            if len(frames)<2:
                raise InvalidPhotoPlan('Image route needs at least one visual step.')
            self._frames=frames
            self._index=0
            self._approval=secrets.token_hex(16)
            self._route={'scene_token':self._scene_token,'coordinate_system':'image_relative_not_metric',
                         'start_origin':start_origin,
                         'start_justification':('Automatic illustrative anchor at the lower middle of the image, NOT a measured robot or camera pose.'
                                                if start_origin.startswith('DEFAULT_') else
                                                'Operator manually selected this image-space coordinate, NOT a measured robot pose.'),
                         'mode':'OPERATOR_APPROVED_SYMBOLIC_WALKTHROUGH',
                         'route_safety':'UNKNOWN_TRAVERSABILITY',
                         'physical_navigation_ready':False,'simulator_navigation_ready':False,
                         'target':target,'points':points,'frames':frames,
                         'total_steps':len(frames)-1,
                         'disclosure':('This is an illustrative image-space cursor walkthrough. Waypoints are human annotated, '
                                       'object positions are unverified Qwen estimates, and line segments are not checked '
                                       'for collision or reachability. It does not move the simulator, robot, or camera.')}
            return self.snapshot()['route']

    def snapshot(self):
        with self._lock:
            if self._route is None:
                return {'route':None,'progress':None,'scene_token':self._scene_token}
            progress={'completed_steps':self._index,'total_steps':len(self._frames)-1,
                      'position':self._frames[self._index].copy(),
                      'token':self._approval if self._index<len(self._frames)-1 else None,
                      'complete':self._index>=len(self._frames)-1,
                      'action':'Virtual marker only: no simulator, SLAM, hardware, or robot commands.'}
            return {'route':{**copy.deepcopy(self._route),'progress':progress},
                    'progress':progress,'scene_token':self._scene_token}

    def batch(self,approval_token,confirmed,max_steps):
        with self._lock:
            if confirmed is not True:
                raise InvalidPhotoPlan('Explicit human approval required for the bounded walkthrough.')
            if type(max_steps) is not int or not 1<=max_steps<=12:
                raise InvalidPhotoPlan('A walkthrough batch must request 1 to 12 virtual steps.')
            progress=None
            for _ in range(max_steps):
                progress=self.step(approval_token,True)
                approval_token=progress['token']
                if progress['complete']:break
            return progress

    def step(self,approval_token,confirmed):
        with self._lock:
            if confirmed is not True:
                raise InvalidPhotoPlan('Explicit human approval required for each symbolic step.')
            if self._route is None or self._approval is None or not isinstance(approval_token,str) or approval_token!=self._approval:
                raise InvalidPhotoPlan('No pending symbolic step or approval token is stale.')
            if self._index>=len(self._frames)-1:
                raise InvalidPhotoPlan('The virtual marker is already at its image-space target.')
            self._index+=1
            self._approval=secrets.token_hex(16) if self._index<len(self._frames)-1 else None
            return self.snapshot()['progress']
