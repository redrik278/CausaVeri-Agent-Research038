import unittest,sys
from types import SimpleNamespace, ModuleType
from unittest.mock import patch
from causaveri036.experiment import episode
from causaveri036.models import GenericHistory42

class FakeWorld:
    def __init__(self):
        self.steps=0;self.done=False;self.success=False;self.babyai=False
        self.identity_violations=0;self.open=False
        self.env=SimpleNamespace(unwrapped=SimpleNamespace(agent_pos=(1,1),agent_dir=0))
    def public_front(self):return ('door',int(self.open))
    def step(self,action):
        self.steps+=1
        if action==5:self.open=True;self.success=True;self.done=True
        return self.public_front()
    def verify(self):return True
    def close(self):pass
class Geom:
    start=(1,1,0)
    stance={'short':(1,1,0),'detour':(3,2,0)}
    def path(self,pos,goal,opened):return []
    def finish_path(self,pos,opened,babyai):return []
def decide(model,paths,attempts,first,last,now):
    return SimpleNamespace(gate='short',action='toggle')

class NativeAdapterTest(unittest.TestCase):
    def test_new_overlay_changes_real_action_and_returns_success(self):
        import causaveri034.native as native
        world=SimpleNamespace(make_world=lambda *a,**kw:FakeWorld())
        pkg=ModuleType('causaveri_finalval');pkg.world=world
        with patch.dict(sys.modules,{'causaveri_finalval':pkg}),patch.object(native,'_deps',return_value=(
                world,lambda pos,action,geom,opened:pos,lambda a,b:bool(b[1] and not a[1]),decide)):
            out=episode(101,Geom(),None,30,GenericHistory42(),'generic42','alternating_latch')
        self.assertEqual(out['success'],1)
        self.assertEqual(out['toggles'],2)
        self.assertEqual(out['native_verifier_violations'],0)

if __name__=='__main__':unittest.main()
