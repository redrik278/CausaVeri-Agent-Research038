"""Regression contract for managed local Qwen lifecycle, not new scientific experiments."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
from cockpit.qwen_manager import ManagedQwen

class ManagedQwenTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory()
  self.addCleanup(self.tmp.cleanup)
  self.root=Path(self.tmp.name)
  self.manager=ManagedQwen(self.root,self.root/'logs',port=18888)

 def test_model_discovery_uses_previously_confirmed_file_names(self):
  folder=self.root/'models'/'Qwen3-VL-4B-Q4';folder.mkdir(parents=True)
  (folder/'Qwen3VL-4B-Instruct-Q4_K_M.gguf').write_bytes(b'model')
  (folder/'mmproj-Qwen3VL-4B-Instruct-Q8_0.gguf').write_bytes(b'vision')
  a,b=self.manager.find_weights()
  self.assertTrue(a.name.startswith('Qwen3VL-4B-'))
  self.assertTrue(b.name.startswith('mmproj-'))

 def test_missing_model_is_actionable_and_never_spawns(self):
  with patch.object(self.manager,'_probe',return_value=(False,None)),patch.object(self.manager,'_port_open',return_value=False),patch.object(self.manager,'_spawn') as spawn:
   self.manager.tick()
   self.assertEqual(self.manager.status()['state'],'needs_setup')
   self.assertIn('model',self.manager.status()['detail'].lower())
   spawn.assert_not_called()

 def test_existing_compatible_server_is_adopted_without_spawn(self):
  with patch.object(self.manager,'_probe',return_value=(True,'Qwen3VL-4B-Instruct')),patch.object(self.manager,'_spawn') as spawn:
   self.manager.tick()
   s=self.manager.status()
   self.assertTrue(s['connected']);self.assertFalse(s['managed'])
   spawn.assert_not_called()

 def test_non_qwen_listener_is_not_killed_or_replaced(self):
  with patch.object(self.manager,'_probe',return_value=(False,None)),patch.object(self.manager,'_port_open',return_value=True),patch.object(self.manager,'_spawn') as spawn:
   self.manager.tick()
   self.assertEqual(self.manager.status()['state'],'port_conflict')
   spawn.assert_not_called()

 def test_auto_start_and_process_restart(self):
  folder=self.root/'models'/'Qwen3-VL-4B-Q4';folder.mkdir(parents=True)
  for name in ['Qwen3VL-4B-Instruct-Q4_K_M.gguf','mmproj-Qwen3VL-4B-Instruct-Q8_0.gguf']:(folder/name).write_bytes(b'weights')
  exe=self.root/'tools'/'llama-server.exe';exe.parent.mkdir();exe.write_bytes(b'fake')
  proc=MagicMock();proc.poll.return_value=None
  with patch.object(self.manager,'_probe',return_value=(False,None)),patch.object(self.manager,'_port_open',return_value=False),patch.object(self.manager,'find_server',return_value=exe),patch.object(self.manager,'_spawn',return_value=proc) as spawn:
   self.manager.tick()
   self.assertEqual(self.manager.status()['state'],'starting')
   self.assertTrue(self.manager.status()['managed'])
   self.assertEqual(spawn.call_count,1)
   self.manager.tick()
   self.assertEqual(spawn.call_count,1)
   proc.poll.return_value=1
   self.manager.tick()
   self.assertEqual(self.manager.status()['state'],'retrying')
   self.assertEqual(spawn.call_count,1)
   self.manager._next_attempt=0
   self.manager.tick()
   self.assertEqual(spawn.call_count,2)

 def test_healthy_managed_server_is_reported_ready(self):
  proc=MagicMock();proc.poll.return_value=None
  self.manager._process=proc
  with patch.object(self.manager,'_probe',return_value=(True,'Qwen3-VL-4B')):
   self.manager.tick()
   s=self.manager.status()
   self.assertEqual(s['state'],'ready')
   self.assertTrue(s['connected']);self.assertTrue(s['managed'])

 def test_stop_terminates_only_process_it_started(self):
  proc=MagicMock();proc.poll.return_value=None
  self.manager._process=proc
  self.manager.stop()
  proc.terminate.assert_called_once()
  no_process=ManagedQwen(self.root,self.root/'logs')
  no_process.stop()

 def test_bind_is_localhost_only(self):
  with self.assertRaises(ValueError):ManagedQwen(self.root,self.root/'logs',host='0.0.0.0')

if __name__=='__main__':unittest.main()
