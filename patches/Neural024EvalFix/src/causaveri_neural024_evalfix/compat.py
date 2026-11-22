"""Adapt upstream PPO's singleton-array actions to Gymnasium Discrete scalars.

The parent Gymnasium wrapper, original TwoGateEnv, native physics and learned PPO
checkpoint are unchanged. Multi-action or noninteger inputs are rejected.
"""
from __future__ import annotations
import numbers
import numpy as np
from causaveri_neural024_renderfix.compat import (
    RenderModeTwoGateEnv, TRAIN_ID, TEST_ID)


def normalize_action(action, n_actions=None) -> int:
    if isinstance(action, (bool, np.bool_)):
        raise TypeError('Boolean is not a discrete action')
    if isinstance(action, numbers.Integral):
        scalar = int(action)
    else:
        # Upstream torch-ac evaluation can return ndarray([action]) instead of int.
        # For any tensor-like object, require a single element; never truncate.
        if hasattr(action, 'detach'):
            action = action.detach().cpu().numpy()
        array = np.asarray(action)
        if array.size != 1:
            raise ValueError(f'Expected exactly one discrete action, got shape={array.shape}')
        value = array.item()
        if isinstance(value, (bool, np.bool_)) or not isinstance(value, numbers.Integral):
            raise TypeError(f'Expected integral discrete action, got {type(value).__name__}')
        scalar = int(value)
    if n_actions is not None and not (0 <= scalar < int(n_actions)):
        raise ValueError(f'Action {scalar} outside Discrete({n_actions})')
    return scalar


class EvalActionTwoGateEnv(RenderModeTwoGateEnv):
    """Evaluation-only entrypoint; inherits identical physics and observation API."""
    def step(self, action):
        return super().step(normalize_action(action, self.action_space.n))


def register():
    from gymnasium.envs.registration import registry, register as gym_register
    specs = ((TRAIN_ID, True), (TEST_ID, False))
    for env_id, _ in specs:
        if env_id in registry:
            raise RuntimeError(f'Already registered; refuse conflicting entrypoint: {env_id}')
    for env_id, train in specs:
        gym_register(id=env_id,
                     entry_point='causaveri_neural024_evalfix.compat:EvalActionTwoGateEnv',
                     kwargs={'train': train})
    return [name for name,_ in specs]
