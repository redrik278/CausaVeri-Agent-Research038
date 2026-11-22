import json, unittest
from unittest.mock import patch, MagicMock
import numpy as np
from causaveri_nav.navigation import Tile, WALL, KEY, EMPTY, BOX
from causaveri_nav005.inventory import InventoryBeliefMap
from causaveri_nav006.integration import (
    parse_vlm_front, OutcomeEnsemble, LocalFrontVLM,
    CoordinatorAgent, VerificationAgent, FRONT_CLASSES
)
from causaveri_nav006.runner import run_episode, summarise

class FakeModel:
    def __init__(self,p):self.p=p
    def forward_probability(self,tile,carrying_key):return self.p

class FakeVLM:
    def recognize_front(self,image,mission):
        return {'front_type':'empty','valid':True,'latency_seconds':0.01,'error':None}

class TinyEnv:
    def __init__(self):
        self.unwrapped=self
        self.agent_pos=[0,0]
        self.max_steps=4
        self.t=0
    def reset(self,seed=0):
        self.t=0
        return self.obs(),{}
    def obs(self):
        im=np.zeros((7,7,3),dtype=np.uint8)
        im[3,6,0]=10
        im[3,5,:]=[4,0,2] # locked door in front
        return {'image':im,'direction':0,'mission':'open the door'}
    def step(self,action):
        self.t+=1
        return self.obs(),0.0,False,self.t>=4,{}
    def close(self):pass

class IntegrationTests(unittest.TestCase):
    def test_parse_strict_good(self):
        self.assertEqual(parse_vlm_front('output {"front_type":"wall"}'), 'wall')
    def test_parse_bad_class_raises(self):
        with self.assertRaises(ValueError):parse_vlm_front('{"front_type":"robot"}')
    def test_ensemble_mean_disagreement(self):
        e=OutcomeEnsemble([FakeModel(.1),FakeModel(.9)])
        mean,sd=e.forward_distribution(Tile(KEY),False)
        self.assertAlmostEqual(mean,.5)
        self.assertGreater(sd,0)
    def test_verifier_veto_disagreement(self):
        v=VerificationAgent()
        self.assertEqual(v.approve(3,'key','empty',True),(0,True))
    def test_verifier_does_not_veto_unknown(self):
        self.assertEqual(VerificationAgent().approve(3,'key','unknown',True),(3,False))
    def test_coordinator_has_six_roles(self):
        c=CoordinatorAgent()
        for p in ('planner','counterfactual','uncertainty','verifier','memory'):
            self.assertTrue(hasattr(c,p))
        self.assertTrue(callable(c.act))
    def test_vlm_requests_image_data(self):
        response=MagicMock()
        response.json.side_effect=[{'data':[{'id':'test-qwen'}]},
                                   {'choices':[{'message':{'content':'{"front_type":"door"}'}}]}]
        response.raise_for_status.return_value=None
        with patch('causaveri_nav006.integration.requests.get',return_value=response),\
             patch('causaveri_nav006.integration.requests.post',return_value=response) as post:
            v=LocalFrontVLM()
            result=v.recognize_front(np.zeros((32,32,3),dtype=np.uint8),'open the door')
            self.assertEqual(result['front_type'],'door')
            data=post.call_args.kwargs['json']
            uri=data['messages'][0]['content'][1]['image_url']['url']
            self.assertTrue(uri.startswith('data:image/png;base64,'))
    def test_runner_integration_mock_env(self):
        fake=TinyEnv()
        r=run_episode('fake',90001,'outcome_ensemble_vlm',model=OutcomeEnsemble([FakeModel(.7)]),
            vlm=FakeVLM(),step_cap=4,vlm_every=2,vlm_max_calls=2,
            env_factory=lambda _:fake,rgb_renderer=lambda env,obs:np.zeros((32,32,3),np.uint8))
        self.assertEqual(r['steps'],4)
        self.assertEqual(r['vlm_calls'],2)
        self.assertTrue(r['truncated'])
        self.assertEqual(r['success'],0)
    def test_grouped_summary(self):
        rows=[{'environment':'A','policy':'P','success':1,'steps':2,'runtime_seconds':1,
            'blocked_forward':0,'vlm_calls':1,'vlm_evaluable':1,'vlm_front_matches_symbolic':1}]
        self.assertEqual(summarise(rows)[0]['success_rate'],1.)

if __name__=='__main__':unittest.main()
