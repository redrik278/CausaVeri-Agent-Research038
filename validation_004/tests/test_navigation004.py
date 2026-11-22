import unittest
import numpy as np
from causaveri_nav.navigation import Tile, EMPTY, WALL, KEY, DOOR, BOX, FLOOR
from causaveri_nav004.hierarchy import VerifiedBeliefMap, PrerequisitePlanner
from causaveri_nav004.runner import summarize, paired_bootstrap, evaluate_episode


def seen_view(front_type=EMPTY, front_state=0, front_color=0):
    im=np.zeros((7,7,3),dtype=np.uint8)
    im[3,6,0]=10  # own cell
    im[3,5,:]=[front_type,front_color,front_state]
    return im


def setup_map(front=Tile(EMPTY), extra=None, carrying=False):
    m=VerifiedBeliefMap()
    m.observe(seen_view(front.typ,front.state,front.color),direction=0)
    m.tiles={(0,0):Tile(EMPTY),(1,0):front}
    if extra:m.tiles.update(extra)
    m._front=front
    m.carrying_key=carrying
    return m

class PrerequisiteTests(unittest.TestCase):
    def test_locked_door_requires_key_before_box(self):
        m=setup_map(Tile(KEY,2),{(2,0):Tile(DOOR,2,2),(3,0):Tile(BOX,0)})
        action,reason=PrerequisitePlanner().act(m,'pick up the red box')
        self.assertEqual((action,reason),(3,'pickup_prerequisite_key'))

    def test_key_held_unlocks_door(self):
        m=setup_map(Tile(DOOR,2,2),{(2,0):Tile(BOX,0)},carrying=True)
        action,reason=PrerequisitePlanner().act(m,'pick up the red box')
        self.assertEqual((action,reason),(5,'toggle_prerequisite_door'))

    def test_closed_unlocked_door_is_explored(self):
        m=setup_map(Tile(DOOR,1,1))
        action,reason=PrerequisitePlanner().act(m,'pick up the red box')
        self.assertEqual((action,reason),(5,'toggle_exploration_door'))

    def test_direct_goal_precedes_door(self):
        m=setup_map(Tile(BOX,0),{(2,0):Tile(DOOR,2,2)})
        action,reason=PrerequisitePlanner().act(m,'pick up the red box')
        self.assertEqual((action,reason),(3,'pickup_mission_target'))

    def test_deadlock_is_explicit_not_endless_rotation(self):
        m=setup_map(Tile(WALL),{(0,1):Tile(WALL),(-1,0):Tile(WALL),(0,-1):Tile(WALL)})
        action,reason=PrerequisitePlanner().act(m,'pick up the red box')
        self.assertEqual(action,6)
        self.assertTrue(reason.startswith('deadlock'))

    def test_pickup_prediction_rejected_from_next_view(self):
        m=setup_map(Tile(KEY,2))
        m.on_action(3)
        self.assertTrue(m.carrying_key)
        m.observe(seen_view(KEY,front_color=2),direction=0)
        self.assertFalse(m.carrying_key)
        self.assertEqual(m.rejected_pickups,1)

    def test_paired_bootstrap_identical_policies_zero_delta(self):
        rows=[]
        for seed in range(12):
            for p in ('stateful_map','prerequisite_map'):
                rows.append({'environment':'E','seed':seed,'policy':p,'success':int(seed%2==0),
                             'steps':10,'blocked_forward':0,'deadlock':0,'truncated':0})
        ci=paired_bootstrap(rows)
        self.assertEqual(ci[0]['success_difference'],0)
        self.assertEqual(ci[0]['ci95_high'],0)
        self.assertEqual(summarize(rows)[0]['n'],12)

    def test_runner_exits_deadlock_early(self):
        class MockEnv:
            unwrapped=None
            spec=None
            max_steps=20
            def __init__(self): self.unwrapped=self;self.agent_pos=(0,0);self.agent_dir=0;self.steps=0
            def reset(self,seed):
                im=np.zeros((7,7,3),dtype=np.uint8)
                # All visible cells are walls except the occupied center.
                im[:,:,0]=WALL
                im[3,6,0]=10
                return {'image':im,'direction':0,'mission':'pick up the red box'},{}
            def step(self,action):
                self.steps+=1
                if action==0:self.agent_dir=(self.agent_dir-1)%4
                if action==1:self.agent_dir=(self.agent_dir+1)%4
                if self.steps>10:raise AssertionError('Expected explicit deadlock, not spinning indefinitely')
                obs,_=self.reset(0)
                obs['direction']=self.agent_dir
                return obs,0.0,False,False,{}
            def close(self):pass
        # To isolate runner stopping semantics, override to a prepared map scenario
        # with a deliberately wall-only observation and zero usable frontiers.
        # Most image cells default to UNSEEN; the planner will record a deadlock.
        row=evaluate_episode('Mock',1,'prerequisite_map',env_factory=lambda _:MockEnv())
        self.assertEqual(row['deadlock'],1)
        self.assertEqual(row['success'],0)
        self.assertLessEqual(row['steps'],9)
        self.assertEqual(row['decisions'],row['steps']+1)

if __name__=='__main__':unittest.main()
