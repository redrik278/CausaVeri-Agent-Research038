"""Actual local HTTP + supervised process roundtrip using dummy weights, Linux only.

This is a software lifecycle test, NOT a model-quality experiment or Qwen inference.
"""
import os
import socket
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from cockpit.qwen_manager import ManagedQwen

@unittest.skipIf(os.name == 'nt', 'Fake executable is a POSIX script; Windows uses real llama-server.exe')
class LocalSupervisionSmokeTest(unittest.TestCase):
 def test_start_ready_restart_stop_and_no_external_shutdown(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp)
   model_dir=root/'models'/'Qwen3-VL-4B-Q4';model_dir.mkdir(parents=True)
   for name in ('Qwen3VL-4B-Instruct-Q4_K_M.gguf','mmproj-Qwen3VL-4B-Instruct-Q8_0.gguf'):
    (model_dir/name).write_bytes(b'stub')
   exe=root/'llama-server'
   exe.write_text('''#!/usr/bin/env python3
import json,sys
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
port=int(sys.argv[sys.argv.index('--port')+1])
class H(BaseHTTPRequestHandler):
 def do_GET(self):
  body=json.dumps({'data':[{'id':'Qwen3-VL-4B-Instruct'}]}).encode()
  self.send_response(200);self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
 def log_message(self,*args):pass
ThreadingHTTPServer(('127.0.0.1',port),H).serve_forever()
''',encoding='utf8')
   exe.chmod(0o755)
   with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
   manager=ManagedQwen(root,root/'logs',port=port,interval=.08)
   with patch.object(manager,'find_server',return_value=exe):
    manager.start()
    deadline=time.monotonic()+7
    while time.monotonic()<deadline and not manager.status()['connected']:
     time.sleep(.08)
    self.assertEqual(manager.status()['state'],'ready',manager.status())
    self.assertTrue(manager.status()['managed'])
    first=manager._process
    first.kill();first.wait(timeout=2)
    deadline=time.monotonic()+10
    # The backoff is deliberately shortened in this smoke test.
    while time.monotonic()<deadline:
     manager._next_attempt=0
     if manager.status()['state']=='ready' and manager._process is not None and manager._process is not first:break
     time.sleep(.08)
    self.assertEqual(manager.status()['state'],'ready',manager.status())
    self.assertIsNot(manager._process,first)
    owned=manager._process
    manager.stop()
    self.assertIsNotNone(owned.poll())
    self.assertEqual(manager.status()['state'],'stopped')

if __name__=='__main__':unittest.main()
