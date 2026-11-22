"""Uncertain, intervention-conditional mechanism planner and a matched logistic control.

Each arm has exactly four active scalars per gate. The structured arm encodes
four falsifiable failure-process hypotheses; the logistic arm has four history
coefficients per gate. Both see exactly the same public intervention outcomes.
This is *not* SCM identification. Structural inductive biases differ, as do
hypothesis support and function classes, despite equal parameter counts.
"""
from __future__ import annotations
from dataclasses import dataclass
import math

GATES = ('short', 'detour')
HYPOTHESES = ('free', 'attempt_threshold', 'clock_delay', 'cooldown')


def clipped(p):
    return max(.015, min(.985, float(p)))


def sigmoid(x):
    return 1.0/(1.0+math.exp(-max(-30, min(30, x))))


class MechanismPosterior:
    """Likelihood-weighted mixture, with no access to simulator mechanism labels."""
    def __init__(self, rate=.55, frozen=False):
        self.rate = rate
        self.frozen = bool(frozen)
        self.logits = {g: [math.log(.25)]*4 for g in GATES}
        self.updates = 0

    @property
    def parameters(self):
        return 8

    def posterior(self, gate):
        a=self.logits[gate]
        m=max(a)
        vals=[math.exp(x-m) for x in a]
        return tuple(x/sum(vals) for x in vals)

    def component_probs(self, gate, attempts, elapsed, gap):
        """Outcomes under `toggle` for observed public-action histories only.

        None elapsed/gap indicates no previous attempt; gap is time since
        *previous* attempt. Assumes environmental stationarity within episode.
        """
        if gate not in GATES:raise ValueError('unknown gate')
        n=max(0,int(attempts))
        t=max(0,int(elapsed or 0))
        d=max(0,int(gap or 0))
        return (.92,
                .83 if n>=3 else .06,
                .88 if (n>=1 and t>=4) else .05,
                .86 if (n>=1 and gap is not None and d>=3) else .05)

    def predict(self, gate, attempts, elapsed, gap):
        w=self.posterior(gate)
        p=self.component_probs(gate,attempts,elapsed,gap)
        return clipped(sum(a*b for a,b in zip(w,p)))

    def update(self, gate, attempts, elapsed, gap, opened):
        if self.frozen:return
        outcome=int(bool(opened))
        for j,p in enumerate(self.component_probs(gate, attempts, elapsed, gap)):
            likelihood=p if outcome else (1-p)
            self.logits[gate][j]+=self.rate*math.log(max(.015,likelihood))
        self.updates+=1


class LogisticControl:
    """Unstructured four-feature hazard predictor with matched scalar count."""
    def __init__(self, rate=.55, frozen=False):
        self.rate=rate
        self.frozen=bool(frozen)
        self.weights={g:[0.,0.,0.,0.] for g in GATES}
        self.updates=0

    @property
    def parameters(self):return 8

    @staticmethod
    def features(attempts,elapsed,gap):
        return (1., min(7,max(0,int(attempts)))/3.,
                min(12,max(0,int(elapsed or 0)))/6.,
                min(10,max(0,int(gap or 0)))/5.)

    def predict(self,gate,attempts,elapsed,gap):
        if gate not in GATES:raise ValueError('unknown gate')
        return clipped(sigmoid(sum(w*x for w,x in zip(self.weights[gate],self.features(attempts,elapsed,gap)))))

    def update(self,gate,attempts,elapsed,gap,opened):
        if self.frozen:return
        p=self.predict(gate,attempts,elapsed,gap)
        for j,x in enumerate(self.features(attempts,elapsed,gap)):
            self.weights[gate][j]=max(-12.,min(12.,self.weights[gate][j]+self.rate*(int(bool(opened))-p)*x))
        self.updates+=1


@dataclass(frozen=True)
class ActionProposal:
    gate: str
    action: str   # 'toggle' | 'wait' | 'move'
    expected_cost: float
    navigation_cost: float


def sequence_expected_cost(model,gate,attempts,elapsed,gap,sequence,fail_cost=14.):
    """Expected cost of *one predeclared action sequence* using public model only.

    The sequence consists of 'wait' or 'toggle' macro actions. It terminates
    upon a predicted successful toggle. Nonopening at horizon gets fail_cost.
    """
    n=int(attempts);t=None if elapsed is None else max(0,int(elapsed))
    since=None if gap is None else max(0,int(gap))
    fail=1.;expected=0.
    for act in sequence:
        if act not in ('wait','toggle'):raise ValueError('unsupported action')
        expected+=fail
        if t is not None:t+=1
        if since is not None:since+=1
        if act=='toggle':
            # Toggling at current step, conditional on no earlier success.
            p=model.predict(gate,n,t,since)
            fail*=1-p
            n+=1
            if t is None:t=0
            since=0
    return expected+fail*fail_cost


def candidate_sequences():
    # One short probe, uninterrupted retries, and delayed probes. These are
    # fixed *before* seeing evaluation outcomes; no hidden simulator oracle.
    seqs=[('toggle',)*k for k in (4,7,10)]
    for wait in (1,2,3,4,5,7):
        seqs.append(('wait',)*wait+('toggle',)*7)
        seqs.append(('toggle',)+('wait',)*wait+('toggle',)*6)
    return seqs


def best_sequence(model,gate,attempts,elapsed,gap):
    choices=[(sequence_expected_cost(model,gate,attempts,elapsed,gap,seq),seq)
             for seq in candidate_sequences()]
    return min(choices,key=lambda x:(x[0],x[1][0]=='wait'))


def expected_open_cost(model,gate,attempts,elapsed,gap):
    return best_sequence(model,gate,attempts,elapsed,gap)[0]


def select_gate(model,path_costs,attempts,first,last,now):
    """Choose between two publicly mapped routes, retry, and information wait.

    `path_costs` are navigation+finish costs derived from public geometry;
    simulator hidden physics and model oracle are not accepted by this API.
    """
    proposals=[]
    for gate in GATES:
        nav=path_costs.get(gate,math.inf)
        if not math.isfinite(nav):continue
        elapsed=None if first[gate] is None else max(0,int(now-first[gate]))
        gap=None if last[gate] is None else max(0,int(now-last[gate]))
        cost,seq=best_sequence(model,gate,attempts[gate],elapsed,gap)
        proposals.append(ActionProposal(gate,seq[0],nav+cost,nav))
    if not proposals:raise ValueError('no feasible public route')
    return min(proposals,key=lambda a:(a.expected_cost,a.gate!='short'))
