"""Controlled, paired interventions on the *actual* MiniGrid step implementation.

Experimental privilege: this module deliberately sets simulator internals BEFORE
executing an action. It is an intervention data collector, not an agent policy.
It never uses these privileged variables in the test-time BabyAI controller.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
import random
import numpy as np

ACTIONS = (2, 3, 4, 5)  # forward, pickup, drop, toggle
FRONTS = ('empty', 'wall', 'key', 'ball', 'door')
DOORS = ('none', 'locked', 'closed', 'open')
CARRIES = ('none', 'matching_key', 'wrong_key', 'ball')
FEATURES = ('action', 'front_type', 'door_state', 'carrying', 'door_color', 'front_color', 'decor')
OUTCOMES = ('moved', 'pickup', 'drop', 'toggle')
FRONT_CODES = {v: k for k, v in enumerate(FRONTS)}
DOOR_CODES = {v: k for k, v in enumerate(DOORS)}
CARRY_CODES = {v: k for k, v in enumerate(CARRIES)}
COLORS = ('yellow', 'blue')
# Entire context triples are held out, rather than individual transitions.
HOLDOUT_CONTEXTS = {
    ('door', 'locked', 'matching_key'),
    ('door', 'open', 'ball'),
    ('key', 'none', 'ball'),
    ('empty', 'none', 'matching_key'),
}

@dataclass(frozen=True)
class Case:
    seed: int
    action: int
    front: str
    door_state: str
    carrying: str
    door_color: str
    front_color: str
    decor: int
    regime: str = 'normal'

    def features(self):
        return [int(self.action), FRONT_CODES[self.front], DOOR_CODES[self.door_state],
                CARRY_CODES[self.carrying], COLORS.index(self.door_color),
                COLORS.index(self.front_color), int(self.decor)]

    def context(self):
        return (self.front, self.door_state, self.carrying)

    def with_action(self, action):
        obj = asdict(self); obj['action'] = int(action); return Case(**obj)


def sample_case(rng: random.Random, seed: int, split='train') -> Case:
    """Sample independent intervention settings; no outcome-dependent filtering."""
    if split not in ('train', 'structure', 'calibration', 'iid', 'heldout', 'shift'):
        raise ValueError(f'Unknown split: {split}')
    for _ in range(10000):
        front = rng.choice(FRONTS)
        door_state = rng.choice(DOORS[1:]) if front == 'door' else 'none'
        carrying = rng.choice(CARRIES)
        context = (front, door_state, carrying)
        heldout = context in HOLDOUT_CONTEXTS
        if split == 'heldout' and not heldout: continue
        if split in ('train', 'structure', 'calibration', 'iid') and heldout: continue
        if split == 'shift' and front != 'door': continue
        door_color = rng.choice(COLORS)
        front_color = rng.choice(COLORS)
        return Case(seed=int(seed), action=rng.choice(ACTIONS), front=front,
                    door_state=door_state, carrying=carrying,
                    door_color=door_color, front_color=front_color,
                    decor=rng.randrange(3), regime='jammed' if split=='shift' else 'normal')
    raise RuntimeError('Unable to sample requested context split')


def cases_for_split(split, n, seed):
    rng = random.Random(int(seed)); out=[]
    for i in range(int(n)):
        out.append(sample_case(rng,seed * 100000 + i, split))
    return out


def execute(case: Case) -> dict[str, int]:
    """One actual MiniGrid transition from an experimentally prepared starting state."""
    try:
        import gymnasium as gym
        import minigrid  # noqa: F401 -- registers MiniGrid environments
        from minigrid.core.world_object import Door, Key, Ball, Wall
    except ImportError as exc:
        raise RuntimeError('MiniGrid/Gymnasium missing from existing project virtualenv') from exc

    class JammedDoor(Door):
        def toggle(self, env, pos):
            # Explicit controlled *mechanism shift*; not an unmodified benchmark.
            return False

    env = gym.make('MiniGrid-Empty-6x6-v0')
    try:
        env.reset(seed=int(case.seed))
        u=env.unwrapped
        u.agent_pos=np.array((2,2),dtype=np.int64)
        u.agent_dir=0  # MiniGrid 0 faces east toward (3, 2)
        u.step_count=0
        obj=None
        if case.front == 'wall': obj=Wall()
        elif case.front == 'key': obj=Key(case.front_color)
        elif case.front == 'ball': obj=Ball(case.front_color)
        elif case.front == 'door':
            cls = JammedDoor if case.regime == 'jammed' else Door
            obj=cls(case.door_color, is_open=case.door_state=='open',
                    is_locked=case.door_state=='locked')
        u.grid.set(3,2,obj)
        carry=None
        if case.carrying == 'matching_key': carry=Key(case.door_color)
        elif case.carrying == 'wrong_key': carry=Key(COLORS[1-COLORS.index(case.door_color)])
        elif case.carrying == 'ball': carry=Ball('red')
        u.carrying=carry
        old_pos=tuple(map(int,u.agent_pos))
        old_carry=u.carrying
        old_front=u.grid.get(3,2)
        before_state=(getattr(old_front,'is_open',None),getattr(old_front,'is_locked',None))
        env.step(int(case.action))
        new_front=u.grid.get(3,2)
        after_state=(getattr(new_front,'is_open',None),getattr(new_front,'is_locked',None))
        # Outcome components are recorded after the simulator has executed action.
        event = {
            'moved':int(old_pos != tuple(map(int,u.agent_pos))),
            'pickup':int(case.action==3 and old_carry is None and u.carrying is not None),
            'drop':int(case.action==4 and old_carry is not None and u.carrying is None),
            'toggle':int(case.action==5 and before_state != after_state),
        }
        # Safety guard on data-generation assumptions; no model labels constructed
        # from a handwritten expected-transition rule.
        if sum(event.values()) > 1: raise RuntimeError('Unexpected simultaneous action effects: '+str(event))
        return event
    finally:
        env.close()


def dataset(cases):
    x=np.asarray([c.features() for c in cases],dtype=np.int64)
    effects=[execute(c) for c in cases]
    y=np.asarray([[effect[name] for name in OUTCOMES] for effect in effects],dtype=np.int64)
    return x,y


def simulator_smoke_test():
    """Fails loudly if installed MiniGrid changes action behavior or exposed APIs."""
    def test(front,ds,carrying,action):
        c=Case(42,action,front,ds,carrying,'yellow','yellow',0)
        return execute(c)
    assert test('empty','none','none',2)['moved']==1
    assert test('wall','none','none',2)['moved']==0
    assert test('key','none','none',3)['pickup']==1
    assert test('key','none','ball',3)['pickup']==0
    assert test('empty','none','matching_key',4)['drop']==1
    assert test('door','locked','matching_key',5)['toggle']==1
    assert test('door','locked','wrong_key',5)['toggle']==0
    assert test('door','closed','none',5)['toggle']==1
    shifted=Case(42,5,'door','locked','matching_key','yellow','yellow',0,'jammed')
    assert execute(shifted)['toggle']==0
    return True
