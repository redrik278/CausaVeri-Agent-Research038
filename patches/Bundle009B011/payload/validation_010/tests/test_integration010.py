import unittest
import numpy as np
from types import SimpleNamespace
from unittest.mock import patch
from causaveri_nav.navigation import KEY
from causaveri_integrate010.pipeline import (CoordinatorAgent,PerceptionAgent,
    VerificationAgent,DynamicsAgent)

class DummyDecoder:
    def decode(self,rgb):
        grid=np.zeros((7,7,3),np.uint8)
        grid[3,5]=[KEY,4,0]
        return SimpleNamespace(image=grid,front_exact=True,uncertain_tiles=0)

class PipelineTests(unittest.TestCase):
    def test_six_roles_are_explicit(self):
        self.assertEqual(len(CoordinatorAgent.roles),6)
        self.assertEqual(len(set(CoordinatorAgent.roles)),6)
    def test_rgb_does_not_require_symbolic_image_or_direction(self):
        perception=PerceptionAgent('rgb',DummyDecoder())
        with patch('causaveri_nav006.integration.render_public_rgb',return_value=np.zeros((112,112,3),np.uint8)):
            output=perception.sense(object(),{'mission':'pick up the yellow key'},3)
        self.assertEqual(output.direction,3)
        self.assertEqual(output.image[3,5,0],KEY)
    def test_symbolic_uses_public_direction(self):
        p=PerceptionAgent('symbolic')
        a=np.zeros((7,7,3),np.uint8)
        out=p.sense(object(),{'image':a,'direction':2,'mission':'hello'},0)
        self.assertEqual(out.direction,2)
    def test_coordinator_non_privileged_symbolic_step(self):
        c=CoordinatorAgent('symbolic')
        image=np.zeros((7,7,3),np.uint8)
        image[3,5]=[KEY,4,0]
        d=c.act(object(),{'image':image,'direction':0,'mission':'pick up the yellow key'})
        self.assertEqual(d['action'],3)
        c.after_execution(d['action'])
        img2=image.copy();img2[3,5]=[1,0,0]
        c.finish(object(),{'image':img2,'direction':0,'mission':'pick up the yellow key'})
        self.assertEqual(c.status()['verification']['successes'],1)
    def test_uncertain_vlm_cannot_veto(self):
        c=CoordinatorAgent('symbolic')
        self.assertFalse(hasattr(c,'vlm_veto'))
        self.assertEqual(c.status()['dynamics']['calls'],0)

if __name__=='__main__':unittest.main()
