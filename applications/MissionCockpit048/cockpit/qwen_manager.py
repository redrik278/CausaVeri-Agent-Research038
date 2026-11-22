"""Supervise only an owned, loopback llama.cpp Qwen3-VL server.

No third-party dependencies; existing model weights are reused unchanged.
The ownership boundary is deliberate: an adopted external process is never killed.
"""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

DEFAULT_MODEL = 'Qwen3VL-4B-Instruct-Q4_K_M.gguf'
DEFAULT_MMPROJ = 'mmproj-Qwen3VL-4B-Instruct-Q8_0.gguf'
BAD_DIRS = {'.git','.venv','venv','node_modules','__pycache__','runs','logs','patches','applications',
            'validation_003','validation_004'}

class ManagedQwen:
    """Starts Qwen on app startup, polls readiness, and restarts managed crashes.

    Public `status()` is fast and never performs a network request.
    Call `tick()` directly in tests or use `start()` for the production watchdog.
    """
    def __init__(self, project_root, log_dir, *, host='127.0.0.1', port=18888, interval=4):
        if host != '127.0.0.1':
            raise ValueError('Qwen supervisor must connect only to 127.0.0.1')
        if not 1025 <= int(port) <= 65535:
            raise ValueError('Invalid Qwen TCP port')
        self.root=Path(project_root).resolve()
        self.logs=Path(log_dir).resolve()
        self.host=host
        self.port=int(port)
        self.interval=float(interval)
        self._stop=threading.Event()
        self._thread=None
        self._process=None
        self._files=[]
        self._next_attempt=0
        self._attempts=0
        self._failures=0
        self._lock=threading.RLock()
        self._state='starting'
        self._detail='Automatic Qwen3-VL startup is being prepared.'
        self._model_id=None
        self._connected=False
        self._server_cache=None

    def status(self):
        with self._lock:
            return {'connected':self._connected,'model':self._model_id,
                    'endpoint':f'http://{self.host}:{self.port}/v1/chat/completions',
                    'state':self._state,'detail':self._detail,'managed':self._process is not None,
                    'attempts':self._attempts,'automatic':True}

    def _set(self,state,detail,*,connected=False,model=None):
        with self._lock:
            self._state=state
            self._detail=str(detail)[:330]
            self._connected=bool(connected)
            self._model_id=model

    def _probe(self):
        try:
            with urllib.request.urlopen(f'http://{self.host}:{self.port}/v1/models',timeout=2) as response:
                result=json.loads(response.read(180000))
            data=result.get('data',[])
            model=str(data[0].get('id','')) if data and isinstance(data[0],dict) else ''
            if model and ('qwen' in model.lower() and ('vl' in model.lower() or 'vision' in model.lower())):
                return (True,model)
        except (OSError,ValueError,KeyError,IndexError,TypeError):
            pass
        return (False,None)

    def _port_open(self):
        try:
            with socket.create_connection((self.host,self.port),timeout=0.5):return True
        except OSError:return False

    def find_weights(self):
        folder=self.root/'models'/'Qwen3-VL-4B-Q4'
        model_override=os.environ.get('CAUSAVERI_QWEN_MODEL','').strip()
        vision_override=os.environ.get('CAUSAVERI_QWEN_MMPROJ','').strip()
        model=Path(model_override) if model_override else folder/DEFAULT_MODEL
        vision=Path(vision_override) if vision_override else folder/DEFAULT_MMPROJ
        if not model.is_file():
            candidates=list((self.root/'models').glob('**/*Qwen*VL*4B*.gguf')) if (self.root/'models').is_dir() else []
            model=next((x for x in candidates if 'mmproj' not in x.name.lower()),model)
        if not vision.is_file():
            candidates=list((self.root/'models').glob('**/*mmproj*Qwen*VL*.gguf')) if (self.root/'models').is_dir() else []
            vision=next(iter(candidates),vision)
        return model,vision

    def find_server(self):
        override=os.environ.get('CAUSAVERI_LLAMA_SERVER','').strip() or os.environ.get('LLAMA_SERVER_PATH','').strip()
        if override:
            p=Path(override)
            if p.is_file():return p.resolve()
            raise FileNotFoundError('Configured llama-server executable not found: '+str(p))
        if self._server_cache is not None and self._server_cache.is_file():return self._server_cache
        names=['llama-server.exe','llama-server']
        for n in names:
            cmd=shutil.which(n)
            if cmd:
                self._server_cache=Path(cmd).resolve()
                return self._server_cache
        guesses=[]
        for stem in ('tools','llama.cpp','llama-cpp','llama_cpp','bin','vendor','third_party','llama-server'):
            base=self.root/stem
            for tail in ('','build/bin/Release','build/bin','bin/Release','bin','Release'):
                for n in names:guesses.append(base/tail/n)
        for d in (self.root.parent/'llama.cpp',self.root.parent/'llama-cpp',Path.home()/'llama.cpp'):
            for tail in ('build/bin/Release','build/bin','bin'):
                for n in names:guesses.append(d/tail/n)
        for p in guesses:
            if p.is_file():
                self._server_cache=p.resolve()
                return self._server_cache
        # Search the project once, excluding environments, experiment outputs, and model weights.
        # Bounded tree search avoids repeatedly scanning a large research installation.
        seen=0
        for base,dirs,files in os.walk(self.root):
            dirs[:]=[x for x in dirs if x not in BAD_DIRS and not x.startswith('validation_')
                     and not x.startswith('research0') and x != 'models']
            seen+=1
            if seen>15000:break
            for name in names:
                if name in files:
                    self._server_cache=(Path(base)/name).resolve()
                    return self._server_cache
        return None

    def _tail_error(self):
        p=self.logs/'qwen.stderr.log'
        try:
            if not p.exists():return 'Review Qwen startup log for details.'
            with p.open('rb') as f:
                f.seek(max(0,p.stat().st_size-2500))
                tail=f.read().decode('utf-8',errors='replace')
            lines=[x.strip() for x in tail.splitlines() if x.strip()]
            return (' '.join(lines[-2:]) or 'No error details in log.')[:225]
        except OSError:return 'Cannot read Qwen startup log.'

    def _spawn(self,exe,model,vision):
        self.logs.mkdir(parents=True,exist_ok=True)
        out=(self.logs/'qwen.stdout.log').open('ab',buffering=0)
        err=(self.logs/'qwen.stderr.log').open('ab',buffering=0)
        self._files=[out,err]
        # Same multimodal server flags used by the successful research model server.
        cmd=[str(exe),'--model',str(model),'--mmproj',str(vision),
             '--host',self.host,'--port',str(self.port),'--ctx-size',
             os.environ.get('CAUSAVERI_QWEN_CONTEXT','3072'),
             '--n-gpu-layers',os.environ.get('CAUSAVERI_QWEN_GPU_LAYERS','99'),
             '--parallel','1']
        flags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0
        try:
            return subprocess.Popen(cmd,stdout=out,stderr=err,cwd=str(exe.parent),creationflags=flags)
        except Exception:
            for f in self._files:
                try:f.close()
                except OSError:pass
            self._files=[]
            raise

    def _clean_process(self):
        self._process=None
        for file in self._files:
            try:file.close()
            except OSError:pass
        self._files=[]

    def tick(self):
        """One supervision cycle (network calls are bounded to 2.5 seconds)."""
        if self._stop.is_set():return
        ok,model_id=self._probe()
        if ok:
            self._failures=0
            self._next_attempt=0
            label='Qwen3-VL is online and monitored.' if self._process else 'Compatible existing Qwen3-VL server adopted; monitoring continues.'
            self._set('ready',label,connected=True,model=model_id)
            return
        # A server we own may still be loading weights; do not race it.
        if self._process is not None:
            if self._process.poll() is None:
                self._set('warming','Loading Qwen3-VL multimodal weights; this can take a while.')
                return
            code=self._process.returncode
            self._clean_process()
            self._failures+=1
            self._next_attempt=time.monotonic()+min(60,5*2**min(self._failures-1,4))
            self._set('retrying',f'Qwen server exited (code {code}). Automatic restart scheduled. {self._tail_error()}')
            return
        if self._port_open():
            self._set('port_conflict','Port 18888 is used by a service that is not reporting Qwen3-VL. No unrelated process will be stopped.')
            return
        if time.monotonic()<self._next_attempt:
            return
        model,vision=self.find_weights()
        if not model.is_file():
            self._set('needs_setup',f'Qwen model missing: {model}. Existing weights are required; no download is attempted.')
            return
        if not vision.is_file():
            self._set('needs_setup',f'Qwen vision projector missing: {vision}. No download is attempted.')
            return
        try:
            exe=self.find_server()
        except FileNotFoundError as ex:
            self._set('needs_setup',str(ex));return
        if exe is None:
            self._set('needs_setup','Could not locate llama-server.exe. Set CAUSAVERI_LLAMA_SERVER to the existing executable path; see startup diagnostics.')
            return
        self._attempts+=1
        try:
            self._process=self._spawn(exe,model,vision)
            self._set('starting',f'Automatically launched Qwen3-VL (attempt {self._attempts}). Waiting for model readiness.')
        except (OSError,ValueError) as ex:
            self._failures+=1
            self._next_attempt=time.monotonic()+min(60,5*2**min(self._failures-1,4))
            self._set('retrying',f'Automatic Qwen launch failed: {type(ex).__name__}: {ex}')

    def _loop(self):
        while not self._stop.is_set():
            try:self.tick()
            except Exception as ex:
                self._set('retrying',f'Qwen watchdog error ({type(ex).__name__}): {str(ex)[:160]}')
            self._stop.wait(self.interval)

    def start(self):
        if self._thread is not None:return
        self._thread=threading.Thread(target=self._loop,name='CausaVeri-Qwen-Watchdog',daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread is not None:self._thread.join(timeout=5)
        if self._process is not None:
            try:
                if self._process.poll() is None:
                    self._process.terminate()
                    self._process.wait(timeout=7)
            except (OSError,subprocess.TimeoutExpired):
                try:self._process.kill()
                except OSError:pass
            self._clean_process()
        self._set('stopped','Cockpit closed; only its own managed Qwen process was stopped.')
