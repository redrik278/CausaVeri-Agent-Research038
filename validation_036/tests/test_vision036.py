import unittest
from causaveri036.vision import CollisionMemory, safe_discrete_action, deterministic_rgb_fingerprint

class CollisionPolicyTest(unittest.TestCase):
    def test_collision_memory_blocks_repeated_forward_into_unchanged_rgb(self):
        m=CollisionMemory()
        m.after_step(before=b'a',after=b'a',action=2)
        m.after_step(before=b'a',after=b'a',action=2)
        self.assertTrue(m.stuck)
        new,changed=m.guard(2)
        self.assertEqual(new,0)
        self.assertTrue(changed)
    def test_genuine_visual_change_resets_stuck(self):
        m=CollisionMemory()
        m.after_step(b'a',b'a',2);m.after_step(b'a',b'b',2)
        self.assertFalse(m.stuck)
    def test_nonforward_action_is_not_replaced(self):
        m=CollisionMemory()
        m.after_step(b'a',b'a',2);m.after_step(b'a',b'a',2)
        self.assertEqual(m.guard(5),(5,False))
    def test_invalid_model_output_cannot_claim_action(self):
        self.assertIsNone(safe_discrete_action({'valid':False,'action':2}))
        self.assertIsNone(safe_discrete_action({'valid':True,'action':10}))
        self.assertEqual(safe_discrete_action({'valid':True,'action':1}),1)
    def test_fingerprint_is_image_only(self):
        self.assertEqual(deterministic_rgb_fingerprint(b'abc'),deterministic_rgb_fingerprint(b'abc'))
        self.assertNotEqual(deterministic_rgb_fingerprint(b'abc'),deterministic_rgb_fingerprint(b'xyz'))

if __name__=='__main__':unittest.main()
