import unittest
from causaveri035.vision import rgb_settings
from causaveri035.mechanisms import MECHANISMS

class TestVisualDesign(unittest.TestCase):
    def test_all_new_mechanism_families_have_rgb_eval(self):
        grid=list(rgb_settings(3,2))
        self.assertEqual(len(grid),3*2*len(MECHANISMS))
        self.assertEqual({family for _,family,_,_ in grid},set(MECHANISMS))
        self.assertEqual(len({seed for _,_,_,seed in grid}),len(grid))
