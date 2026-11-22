import unittest,sys,tempfile
from pathlib import Path
from types import ModuleType
from unittest.mock import patch
from causaveri036.vision import raw_episode

class Image:
    def __init__(self,b):self.b=b
    def tobytes(self):return self.b
class RGBFake:
    def __init__(self):self.steps=0;self._image=b'same-image'
    def reset(self,seed):return {'mission':'reach object'},{}
    def step(self,action):
        self.steps+=1
        if action==0:
            self._image=b'changed-after-turn'
            return {'mission':'reach object'},1.0,True,False,{}
        return {'mission':'reach object'},0.0,self.steps>8,False,{}
    def close(self):pass
class ForwardOnlyQwen:
    def decide_action(self,rgb,mission,history):
        return {'valid':True,'action':2,'reason':'forward'}

class AttributedQwenTest(unittest.TestCase):
    def test_collision_guard_hybrid_success_not_credited_to_raw_model(self):
        import causaveri036.vision as vision
        n7=ModuleType('causaveri_nav007');runner=ModuleType('causaveri_nav007.runner')
        n6=ModuleType('causaveri_nav006');integration=ModuleType('causaveri_nav006.integration')
        runner.make_env=lambda _:RGBFake()
        integration.render_public_rgb=lambda env,obs:Image(env._image)
        with patch.dict(sys.modules,{
              'causaveri_nav007':n7,'causaveri_nav007.runner':runner,
              'causaveri_nav006':n6,'causaveri_nav006.integration':integration}):
            with tempfile.TemporaryDirectory() as tmp:
                raw=raw_episode('test',1,ForwardOnlyQwen(),Path(tmp)/'raw',7,False)
                hybrid=raw_episode('test',1,ForwardOnlyQwen(),Path(tmp)/'hybrid',7,True)
        self.assertEqual(raw['success'],0)
        self.assertEqual(raw['rule_based_action_overrides'],0)
        self.assertEqual(hybrid['success'],1)
        self.assertGreater(hybrid['rule_based_action_overrides'],0)
        self.assertFalse(hybrid['raw_qwen_only'])
    def test_failed_qwen_outputs_are_explicitly_counted_not_silently_claimed(self):
        n7=ModuleType('causaveri_nav007');runner=ModuleType('causaveri_nav007.runner')
        n6=ModuleType('causaveri_nav006');integration=ModuleType('causaveri_nav006.integration')
        runner.make_env=lambda _:RGBFake()
        integration.render_public_rgb=lambda env,obs:Image(env._image)
        class Invalid:
            def decide_action(self,*args):return {'valid':False,'action':2}
        with patch.dict(sys.modules,{'causaveri_nav007':n7,'causaveri_nav007.runner':runner,
                                     'causaveri_nav006':n6,'causaveri_nav006.integration':integration}):
            with tempfile.TemporaryDirectory() as tmp:
                result=raw_episode('test',1,Invalid(),tmp,3,False)
        self.assertEqual(result['valid_qwen_actions'],0)
        self.assertEqual(result['invalid_qwen_actions'],3)
        self.assertEqual(result['success'],0)

if __name__=='__main__':unittest.main()
