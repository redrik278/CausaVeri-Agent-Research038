"""Adaptive multi-hypothesis + generic fallback.

No causal identification claim. Explicit hypothesis library; generic fallback is a
separate four-feature predictor. This arm uses MORE parameters than generic:
eight mixture logits + eight logistic coefficients + four expert scores.
Equal observations and feedback, NOT equal model capacity.
"""
from __future__ import annotations
import math
from causaveri_pathb.mechanism import MechanismPosterior, LogisticControl, clipped, GATES


class AdaptiveEnsemble:
    def __init__(self,rate=.45,eta=.65,decay=.92,frozen=False):
        self.mechanisms=MechanismPosterior(rate=rate, frozen=frozen)
        self.generic=LogisticControl(rate=rate, frozen=frozen)
        self.expert_logloss={gate:[0.,0.] for gate in GATES}
        self.frozen=bool(frozen)
        self.rate=float(rate);self.eta=float(eta);self.decay=float(decay)
        self.updates=0

    @property
    def parameters(self):
        # 8 structured logits + 8 generic weights + 4 expert-score states.
        return 20

    def generic_share(self,gate):
        if gate not in GATES:raise ValueError(gate)
        structured,generic=self.expert_logloss[gate]
        x=max(-15.,min(15.,self.eta*(structured-generic)))
        # prior encourages a general predictor when uncertain; 0.5 at equal loss
        return max(.05,min(.95,1./(1.+math.exp(-x))))

    def predict(self,gate,attempts,elapsed,gap):
        ps=self.mechanisms.predict(gate,attempts,elapsed,gap)
        pg=self.generic.predict(gate,attempts,elapsed,gap)
        weight=self.generic_share(gate)
        return clipped((1.-weight)*ps+weight*pg)

    def update(self,gate,attempts,elapsed,gap,opened):
        if self.frozen:return
        outcome=int(bool(opened))
        before=(self.mechanisms.predict(gate,attempts,elapsed,gap),
                self.generic.predict(gate,attempts,elapsed,gap))
        loss=self.expert_logloss[gate]
        self.expert_logloss[gate]=[
            self.decay*loss[i] - math.log(max(.015, p if outcome else 1.-p))
            for i,p in enumerate(before)]
        self.mechanisms.update(gate,attempts,elapsed,gap,outcome)
        self.generic.update(gate,attempts,elapsed,gap,outcome)
        self.updates+=1
