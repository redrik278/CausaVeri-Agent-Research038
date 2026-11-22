"""Door intervention that preserves BabyAI verifier object identity.

BabyAI OpenInstr.verify_action checks ``front_cell is door`` for an object
tracked in ObjDesc.obj_set during env reset. Replacing a grid Door with a new
object after reset invalidates this invariant and can produce false failures.

Interventions here affect ONLY the simulator, never observation/controller data.
No existing imported MiniGrid class is monkeypatched globally. An instance's
bound toggle is wrapped in place. Each episode gets newly generated objects.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any


def verifier_objects(world):
    """Collect already-tracked instruction objects without changing the verifier."""
    seen = set()
    found = []

    def walk(inst):
        if inst is None or id(inst) in seen:
            return
        seen.add(id(inst))
        for field in ('desc', 'desc_move', 'desc_fixed'):
            desc = getattr(inst, field, None)
            if desc is not None:
                found.extend(getattr(desc, 'obj_set', []) or [])
        for field in ('instr_a', 'instr_b'):
            walk(getattr(inst, field, None))

    walk(getattr(world, 'instrs', None))
    return found


def grid_doors(world, door_cls):
    return [(x, y, world.grid.get(x, y))
            for x in range(int(world.grid.width))
            for y in range(int(world.grid.height))
            if isinstance(world.grid.get(x, y), door_cls)]


def audit_snapshot(world, door_cls):
    doors = grid_doors(world, door_cls)
    current = {id(o) for _, _, o in doors}
    tracked = [o for o in verifier_objects(world) if isinstance(o, door_cls)]
    return {
        'n_grid_doors': len(doors),
        'n_verifier_doors': len(tracked),
        'n_verifier_doors_still_in_grid': sum(id(o) in current for o in tracked),
        'n_verifier_doors_open': sum(bool(getattr(o, 'is_open', False)) for o in tracked),
        'n_grid_doors_open': sum(bool(getattr(o, 'is_open', False)) for _, _, o in doors),
        'n_injected_toggle_attempts': sum(int(getattr(o, '_cv_011b_attempts', 0)) for _, _, o in doors),
        'n_injected_failures': sum(int(getattr(o, '_cv_011b_rejections', 0)) for _, _, o in doors),
    }


def install_identity_preserving_delay(env, failures=2, door_cls=None):
    """Delay N individual toggle attempts for every existing Door instance.

    *Does not replace doors in the grid*, mutate the verifier, or expose hidden
    state to any controller. Returns number of altered doors (same signature as
    the historical modifier). Install AFTER ``env.reset``.
    """
    if int(failures) < 0:
        raise ValueError('failures must be nonnegative')
    if door_cls is None:
        from minigrid.core.world_object import Door
        door_cls = Door
    world = env.unwrapped
    pairs = grid_doors(world, door_cls)
    before_ids = [id(o) for _, _, o in pairs]
    refs_before = [id(o) for o in verifier_objects(world)]
    for _, _, door in pairs:
        if getattr(door, '_cv_011b_installed', False):
            raise RuntimeError('Delay already installed on this door; refusing double-wrap')
        original = door.toggle  # bound original method; no global class changes
        door._cv_011b_remaining = int(failures)
        door._cv_011b_attempts = 0
        door._cv_011b_rejections = 0
        door._cv_011b_installed = True

        def delayed_toggle(environment, position, _door=door, _original=original):
            _door._cv_011b_attempts += 1
            if _door._cv_011b_remaining > 0:
                _door._cv_011b_remaining -= 1
                _door._cv_011b_rejections += 1
                return False
            return _original(environment, position)

        door.toggle = delayed_toggle  # MiniGrid calls front_cell.toggle(env,pos)
    after = grid_doors(world, door_cls)
    if [id(o) for _, _, o in after] != before_ids:
        raise AssertionError('Door object identity was unexpectedly changed')
    if [id(o) for o in verifier_objects(world)] != refs_before:
        raise AssertionError('Verifier references were unexpectedly changed')
    return len(pairs)


def safe_modifier_from_class(door_cls, failures=2):
    """Testing hook; returns a callable with the same interface as bundle.episode."""
    return lambda env, failures=failures: install_identity_preserving_delay(
        env, failures=failures, door_cls=door_cls)
