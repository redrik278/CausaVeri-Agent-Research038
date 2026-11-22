"""Narrow Gymnasium render_mode adapter to the original CausaVeri TwoGateEnv.

The upstream official PPO runner always calls gym.make(env_id,render_mode=None).
Original TwoGateEnv accepts only (train,budget), so this subclass adds the
standard interface without changing environment physics, rewards or observations.
"""
from causaveri_upgrade024.baseline_env import TwoGateEnv, TRAIN_ID, TEST_ID

class RenderModeTwoGateEnv(TwoGateEnv):
    def __init__(self, train=True, budget=110, render_mode=None):
        if render_mode not in (None, 'rgb_array'):
            raise ValueError('Unsupported Gymnasium render_mode: '+str(render_mode))
        super().__init__(train=train, budget=budget)
        self.render_mode=render_mode

def register():
    from gymnasium.envs.registration import registry, register as gym_register
    specs=((TRAIN_ID, True),(TEST_ID,False))
    for env_id, _ in specs:
        if env_id in registry:
            raise RuntimeError('Compatibility environment already registered: '+env_id)
    for env_id, train in specs:
        gym_register(id=env_id,
                     entry_point='causaveri_neural024_renderfix.compat:RenderModeTwoGateEnv',
                     kwargs={'train':train})
    return [e for e,_ in specs]
