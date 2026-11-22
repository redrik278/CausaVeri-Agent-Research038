import unittest
import sys,types
from unittest.mock import patch
import numpy as np
from causaveri_nav.navigation import BeliefMap,MissionPlanner,Tile,FLOOR,WALL,BALL,DOOR,KEY,UNSEEN,EMPTY
from causaveri_nav.interventions import InterventionalForwardModel


def view():
    im=np.zeros((7,7,3),dtype=np.uint8)
    im[3,6,0]=10 # own tile
    im[3,5,0]=FLOOR
    im[3,4,0]=FLOOR
    return im

class NavigationTests(unittest.TestCase):
    def test_view_projection_direction_right(self):
        m=BeliefMap();im=view();im[3,3,0]=BALL
        m.observe(im,0)
        self.assertEqual(m.front_pos(),(1,0))
        self.assertEqual(m.tiles[(3,0)].typ,BALL)
        self.assertEqual(m.tiles[(2,0)].typ,FLOOR)
    def test_view_projection_direction_down(self):
        m=BeliefMap();im=view();im[3,3,0]=BALL
        m.observe(im,1)
        self.assertEqual(m.front_pos(),(0,1))
        self.assertEqual(m.tiles[(0,3)].typ,BALL)
    def test_no_forward_to_wall(self):
        m=BeliefMap();im=view();im[3,5,0]=WALL
        m.observe(im,0)
        act,reason=MissionPlanner().act(m,'go to the red ball')
        self.assertNotEqual(act,2)
    def test_goto_ball_with_oriented_planning(self):
        m=BeliefMap();im=view();im[3,3,0]=BALL;im[3,3,1]=0
        m.observe(im,0)
        act,reason=MissionPlanner().act(m,'go to the red ball')
        self.assertEqual(act,2)
        self.assertEqual(reason,'navigate_to_goto')
    def test_odometry(self):
        m=BeliefMap();m.observe(view(),0)
        m.on_action(2)
        self.assertEqual(m.pos,(1,0))
        m.on_action(1)
        self.assertEqual(m.direction,1)
    def test_empirical_intervention_probability(self):
        mod=InterventionalForwardModel()
        floor=Tile(FLOOR,0,0);wall=Tile(WALL,0,0)
        p_floor=mod.forward_probability(floor,False)
        p_wall=mod.forward_probability(wall,False)
        self.assertGreater(p_floor,p_wall)
        for _ in range(10):mod.update(floor,False,True)
        self.assertGreater(mod.forward_probability(floor,False),p_floor)
    def test_runner_with_stubbed_public_observation(self):
        from causaveri_nav.runner import run_episode
        class MockEnv:
            def __init__(self):
                self.unwrapped=self
                self.agent_pos=(0,0)
                self.agent_dir=0
            def make_obs(self):
                img=view()
                if self.agent_pos==(0,0):
                    img[3,4,0]=BALL
                    img[3,4,1]=0
                else:
                    img[3,5,0]=BALL
                return {'image':img,'direction':0,'mission':'go to the red ball'}
            def reset(self,seed):
                return self.make_obs(),{}
            def step(self,action):
                if action==2:self.agent_pos=(1,0)
                done=self.agent_pos==(1,0)
                return self.make_obs(),1.0 if done else 0.0,done,False,{}
            def close(self):pass
        fake_gym=types.ModuleType('gymnasium')
        fake_gym.make=lambda _:MockEnv()
        fake_minigrid=types.ModuleType('minigrid')
        with patch.dict(sys.modules,{'gymnasium':fake_gym,'minigrid':fake_minigrid}):
            result=run_episode('Fake',seed=10,policy='stateful_map',max_steps=4)
        self.assertEqual(result['success'],1)
        self.assertEqual(result['steps'],1)
        self.assertEqual(result['blocked_forward'],0)
        self.assertFalse(result['privileged_oracle_used_for_action_selection'])

    def test_door_locked_not_walkable(self):
        m=BeliefMap();m.tiles[(1,0)]=Tile(DOOR,0,2)
        self.assertFalse(m.walkable((1,0)))
        m.tiles[(1,0)]=Tile(DOOR,0,0)
        self.assertTrue(m.walkable((1,0)))

if __name__=='__main__': unittest.main()
