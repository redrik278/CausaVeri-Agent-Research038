"""Local tests require numpy + bundled earlier source; real MiniGrid runs on user PC."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import sys
import types

from causaveri_audit011b.doors import (verifier_objects, grid_doors,
    audit_snapshot, install_identity_preserving_delay)
from causaveri_audit011b.runner import summarize, make_report, run_episode


class FakeDoor:
    def __init__(self, color='yellow', is_open=False, is_locked=True):
        self.type='door'; self.color=color; self.is_open=is_open;self.is_locked=is_locked
        self.real_toggle_calls=0
    def toggle(self, env, pos):
        self.real_toggle_calls += 1
        self.is_locked=False;self.is_open=True
        return True


class Grid:
    width=2;height=1
    def __init__(self,door):self.nodes={(0,0):door}
    def get(self,x,y):return self.nodes.get((x,y))
    def set(self,x,y,value):self.nodes[x,y]=value


class TestValidityFix(unittest.TestCase):
    def make_env(self):
        door=FakeDoor()
        instr=SimpleNamespace(desc=SimpleNamespace(obj_set=[door]))
        world=SimpleNamespace(grid=Grid(door),instrs=instr)
        return SimpleNamespace(unwrapped=world),door

    def test_instance_identity_preserved_and_three_attempts(self):
        env,door=self.make_env()
        n=install_identity_preserving_delay(env,failures=2,door_cls=FakeDoor)
        self.assertEqual(n,1)
        self.assertIs(env.unwrapped.grid.get(0,0),door)
        self.assertIs(env.unwrapped.instrs.desc.obj_set[0],door)
        self.assertFalse(door.toggle(env,(0,0)))
        self.assertFalse(door.toggle(env,(0,0)))
        self.assertFalse(door.is_open)
        self.assertTrue(door.toggle(env,(0,0)))
        self.assertTrue(door.is_open)
        self.assertEqual(door.real_toggle_calls,1)
        snap=audit_snapshot(env.unwrapped,FakeDoor)
        self.assertEqual(snap['n_verifier_doors_still_in_grid'],1)
        self.assertEqual(snap['n_injected_failures'],2)
        self.assertEqual(snap['n_injected_toggle_attempts'],3)

    def test_historic_grid_replacement_breaks_verifier(self):
        env,door=self.make_env()
        replacement=FakeDoor()
        env.unwrapped.grid.set(0,0,replacement)
        replacement.toggle(env,(0,0))
        self.assertTrue(replacement.is_open)
        self.assertIsNot(replacement,env.unwrapped.instrs.desc.obj_set[0])
        snap=audit_snapshot(env.unwrapped,FakeDoor)
        self.assertEqual(snap['n_verifier_doors_still_in_grid'],0)
        self.assertEqual(snap['n_grid_doors_open'],1)
        self.assertEqual(snap['n_verifier_doors_open'],0)

    def test_door_wrapping_is_not_reentrant(self):
        env,_=self.make_env()
        install_identity_preserving_delay(env,2,FakeDoor)
        with self.assertRaisesRegex(RuntimeError,'already installed'):
            install_identity_preserving_delay(env,2,FakeDoor)

    def test_invalid_delay_rejected_without_mutation(self):
        env,door=self.make_env()
        with self.assertRaises(ValueError):
            install_identity_preserving_delay(env,-1,FakeDoor)
        self.assertFalse(hasattr(door,'_cv_011b_installed'))

    def test_multiple_doors_and_verifier_nested_instructions(self):
        env,door=self.make_env()
        second=FakeDoor('blue')
        env.unwrapped.grid.set(1,0,second)
        env.unwrapped.instrs=SimpleNamespace(instr_a=SimpleNamespace(
            desc=SimpleNamespace(obj_set=[door])),instr_b=SimpleNamespace(
            desc=SimpleNamespace(obj_set=[second])))
        self.assertEqual(len(verifier_objects(env.unwrapped)),2)
        self.assertEqual(len(grid_doors(env.unwrapped,FakeDoor)),2)
        self.assertEqual(install_identity_preserving_delay(env,1,FakeDoor),2)
        self.assertEqual(audit_snapshot(env.unwrapped,FakeDoor)['n_verifier_doors_still_in_grid'],2)

    def test_zero_delay_has_original_behavior(self):
        env,door=self.make_env()
        install_identity_preserving_delay(env,0,FakeDoor)
        self.assertTrue(door.toggle(env,(0,0)))
        self.assertEqual(door.real_toggle_calls,1)
        self.assertEqual(door._cv_011b_rejections,0)

    def test_summary_and_report_keep_legacy_separate(self):
        base=dict(environment='BabyAI-Unlock-v0',policy='symbolic_inventory',
                  runtime_seconds=1.,model_calls=0,toggle_actions=3,
                  n_grid_doors_open=1,n_verifier_doors_missing=0,
                  opened_tracked_door_without_success=0,verifier_identity_preserved=True,steps=10)
        rows=[dict(base,regime='valid_delayed_door',success=1,valid_for_delayed_door_benchmark=True),
              dict(base,regime='invalid_legacy_replacement',success=0,
                   n_verifier_doors_missing=1,valid_for_delayed_door_benchmark=False)]
        sums=summarize(rows)
        self.assertEqual(len(sums),2)
        with tempfile.TemporaryDirectory() as td:
            make_report(rows,sums,td,{},[],[])
            report=(Path(td)/'BENCHMARK011B_REPORT.md').read_text()
            self.assertIn('Invalid legacy intervention',report)
            self.assertIn('1',report)
            self.assertIn('Root cause',report)


    def test_live_minigrid_babyai_unlock_identity(self):
        try:
            import gymnasium as gym
            import minigrid  # noqa: F401
            from minigrid.core.world_object import Door
        except ImportError:
            self.skipTest('MiniGrid unavailable in local test container')
        env=gym.make('BabyAI-Unlock-v0')
        try:
            env.reset(seed=3300000)
            before=audit_snapshot(env.unwrapped,Door)
            self.assertGreater(before['n_verifier_doors'],0,
                'MiniGrid 2.5.0 OpenInstr must already track a door after reset')
            self.assertEqual(before['n_verifier_doors_still_in_grid'],before['n_verifier_doors'])
            n=install_identity_preserving_delay(env,2,Door)
            self.assertGreater(n,0)
            after=audit_snapshot(env.unwrapped,Door)
            self.assertEqual(after['n_verifier_doors_still_in_grid'],before['n_verifier_doors'])
        finally:
            env.close()

    def test_runner_valid_delay_reaches_verifier_not_legacy(self):
        env,original=self.make_env()
        from causaveri_bench011 import bundle as old
        fake_mini=types.ModuleType('minigrid')
        fake_core=types.ModuleType('minigrid.core')
        fake_obj=types.ModuleType('minigrid.core.world_object')
        fake_obj.Door=FakeDoor
        real_mods={n:sys.modules.get(n) for n in ('minigrid','minigrid.core','minigrid.core.world_object')}
        def fake_episode(eid, regime, seed, policy, models, decoder, max_steps, max_model_evals):
            fresh,door=self.make_env()
            n=old.modify_delayed_doors(fresh,failures=2)
            self.assertEqual(n,1)
            front=fresh.unwrapped.grid.get(0,0)
            attempts=[]
            for t in range(3):
                before=bool(front.is_open)
                front.toggle(fresh,(0,0))
                attempts.append({'action':5,'actual_effect_scoring_only':int(not before and front.is_open)})
            success=int(front is door and front.is_open)
            return ({'success':success,'steps':3,'runtime_seconds':0.01,
                     'model_calls':0,'environment':eid,'seed':seed,
                     'regime':regime,'policy':policy},
                    {'trajectory':attempts,'summary':{}})
        try:
            sys.modules.update({'minigrid':fake_mini,'minigrid.core':fake_core,
                                'minigrid.core.world_object':fake_obj})
            with patch.object(old,'episode',side_effect=fake_episode):
                valid, _=run_episode('BabyAI-Unlock-v0','valid_delayed_door',7,
                                      'symbolic_inventory',{},None,9,9)
                legacy, _=run_episode('BabyAI-Unlock-v0','invalid_legacy_replacement',7,
                                       'symbolic_inventory',{},None,9,9)
            self.assertEqual(valid['success'],1)
            self.assertEqual(valid['n_verifier_doors_missing'],0)
            self.assertEqual(valid['simulator_injected_failures'],2)
            self.assertEqual(legacy['success'],0)
            self.assertEqual(legacy['n_verifier_doors_missing'],1)
            self.assertFalse(legacy['verifier_identity_preserved'])
        finally:
            for name,val in real_mods.items():
                if val is None:sys.modules.pop(name,None)
                else:sys.modules[name]=val

if __name__=='__main__':unittest.main()
