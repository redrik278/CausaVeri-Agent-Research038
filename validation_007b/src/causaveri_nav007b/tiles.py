"""Template-based RGB-to-symbolic tile learner.

Supervision uses public MiniGrid symbolic observations on TRAINING episodes only.
The inference API accepts an RGB ndarray; it has no access to symbolic
observations, directions, simulator poses or mission objects. This is a
renderer-specific supervised visual decoder, NOT a novel VLM or causal model.
"""
from __future__ import annotations
from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
import numpy as np


def split_tiles(rgb, grid_size=7):
    rgb=np.asarray(rgb,dtype=np.uint8)
    if rgb.ndim!=3 or rgb.shape[2]!=3 or rgb.shape[0]!=rgb.shape[1] or rgb.shape[0]%grid_size:
        raise ValueError('Expected square RGB view, divisible by grid size')
    step=rgb.shape[0]//grid_size
    if step<4:raise ValueError('Tile size is unexpectedly small')
    # MiniGrid public RGB is y-major, not x-major.
    return [rgb[y*step:(y+1)*step,x*step:(x+1)*step].copy()
            for x in range(grid_size) for y in range(grid_size)]


def _sig(rgb):return hashlib.sha256(np.ascontiguousarray(rgb).tobytes()).hexdigest()


@dataclass
class DecodedView:
    image:np.ndarray
    exact_fraction:float
    agreement_margin:float
    uncertain_tiles:int
    front_exact:bool
    front_margin:float


class TileTemplateModel:
    def __init__(self,grid_size=7, max_templates=8192):
        self.grid_size=grid_size;self.max_templates=max_templates
        self.counts=defaultdict(Counter)
        self.raw={}
        self.n_training_frames=0
        self.n_supervised_tiles=0
        self._labels=[]
        self._vectors=None
        self.collisions=0

    def add_training_frame(self,rgb,public_symbolic):
        """Only use with train-seed public symbolic labels, NEVER at evaluation."""
        labels=np.asarray(public_symbolic)
        n=self.grid_size
        if labels.shape!=(n,n,3):raise ValueError('Public symbolic view has wrong shape')
        tiles=split_tiles(rgb,n)
        for x in range(n):
            for y in range(n):
                tile=tiles[x*n+y]
                key=_sig(tile)
                label=tuple(int(v) for v in labels[x,y,:])
                if key not in self.raw:
                    if len(self.raw)>=self.max_templates:continue
                    self.raw[key]=tile
                self.counts[key][label]+=1
                self.n_supervised_tiles+=1
        self.n_training_frames+=1

    def finalize(self):
        if not self.raw:raise ValueError('No visual templates were trained')
        self._keys=list(self.raw)
        self._labels=[self.counts[k].most_common(1)[0][0] for k in self._keys]
        self.collisions=sum(len(self.counts[k])>1 for k in self._keys)
        # Vectorized nearest-template fallback handles previously unseen sprites.
        vectors=[self.raw[k].astype(np.float32).reshape(-1) for k in self._keys]
        self._vectors=np.vstack(vectors)
        self._norm=(self._vectors*self._vectors).sum(axis=1)
        return self

    def predict_tile(self,tile):
        if self._vectors is None:raise ValueError('Call finalize() before inference')
        key=_sig(tile)
        if key in self.counts:
            labels=self.counts[key]
            return labels.most_common(1)[0][0],True, 1.0 if len(labels)==1 else 0.0
        v=np.asarray(tile,dtype=np.float32).reshape(-1)
        if len(v)!=self._vectors.shape[1]:raise ValueError('RGB tile resolution does not match training')
        ds=np.maximum(0,self._norm + float(v@v) - 2*self._vectors@v)
        ix=int(ds.argmin());best=float(ds[ix])
        label=self._labels[ix]
        # Margin against the nearest template with DIFFERENT label.
        other=[i for i,lab in enumerate(self._labels) if lab!=label]
        second=float(np.min(ds[other])) if other else best
        margin=max(0.,min(1.,(second-best)/max(second,1.))) if second>0 else 0.
        return label,False,margin

    def decode(self,rgb):
        n=self.grid_size;tiles=split_tiles(rgb,n)
        out=np.zeros((n,n,3),dtype=np.uint8)
        exact=0;uncertain=0;margins=[];front_exact=False;front_margin=0.
        for x in range(n):
            for y in range(n):
                label,is_exact,margin=self.predict_tile(tiles[x*n+y])
                out[x,y,:]=label
                exact+=int(is_exact);uncertain+=int((not is_exact) and margin<.20)
                margins.append(margin)
                if x==n//2 and y==n-2:
                    front_exact=is_exact;front_margin=margin
        return DecodedView(out,exact/(n*n),float(np.mean(margins)),uncertain,front_exact,front_margin)

    def details(self):
        return {'training_frames':self.n_training_frames,'supervised_tiles':self.n_supervised_tiles,
                'unique_templates':len(self.raw),'ambiguous_sprite_hashes':self.collisions,
                'image_resolution':'fixed per MiniGrid renderer'}
