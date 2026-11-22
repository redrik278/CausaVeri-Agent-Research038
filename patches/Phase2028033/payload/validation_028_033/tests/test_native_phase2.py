"""Live MiniGrid smoke: executes on Windows and skips only without MiniGrid."""
import importlib.util
import unittest

@unittest.skipUnless(importlib.util.find_spec('minigrid') and importlib.util.find_spec('gymnasium'),
                     'native MiniGrid/Gymnasium not installed in this test runtime')
class NativeWorldSmokeTests(unittest.TestCase):
    def test_actual_gates_and_babyai_identity(self):
        from causaveri_finalval import world
        from causaveri_phase2.model import AdaptiveEnsemble
        from causaveri_phase2.experiment import evaluate_one
        seed=8890123
        geom=world.layout(seed,True)
        prof=world.profile(seed,'shift_clock')
        trained={'adaptive':AdaptiveEnsemble()}
        for babyai in (False,True):
            result=evaluate_one('minigrid',seed,geom,prof,90,'adaptive',trained,babyai)
            self.assertEqual(result['verifier_violations'],0)
            self.assertEqual(result['six_roles_called'],1)
            self.assertLessEqual(result['steps'],90)

    def test_model_parameter_count_is_accounted_for(self):
        from causaveri_phase2.model import AdaptiveEnsemble
        self.assertEqual(AdaptiveEnsemble().parameters,20)
