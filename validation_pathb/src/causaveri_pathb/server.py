"""Scoped local Qwen runtime for a GPU-limited Windows research campaign.

Qwen starts ONLY during the vision stage, after CUDA PPO training/evaluation.
Never terminate a server that predates this package. If startup fails, the
vision stage will record a blocker rather than generating synthetic scores.
"""
from __future__ import annotations
import json,subprocess,time
from pathlib import Path
from urllib.request import urlopen


def is_qwen_model(name):
    value=str(name).casefold()
    return 'qwen' in value and ('vl' in value or 'vision' in value)


def endpoint_model(url):
    models=url.rsplit('/chat/completions',1)[0]+'/models'
    try:
        with urlopen(models,timeout=5) as response:
            obj=json.loads(response.read().decode('utf8'))
        choices=obj.get('data',[])
        if choices and is_qwen_model(choices[0].get('id')):
            return str(choices[0]['id'])
    except (OSError,ValueError,KeyError,IndexError,TypeError):
        pass
    return None


class QwenSession:
    """Own only server processes launched by this instance, never user servers."""
    def __init__(self,root,logs,url,auto_start=True,keep=False):
        self.root=Path(root);self.logs=Path(logs)
        self.url=url;self.auto_start=auto_start;self.keep=keep
        self.process=None;self.owned=False;self._streams=[]
        self.ready_id=None;self.blocker=None

    def __enter__(self):
        self.ready_id=endpoint_model(self.url)
        if self.ready_id:return self
        if not self.auto_start:
            self.blocker='Qwen endpoint unavailable and auto-start disabled'
            return self
        model_dir=self.root/'models'/'Qwen3-VL-4B-Q4'
        llama_dir=self.root/'tools'/'llama'
        weights=sorted(p for p in model_dir.glob('*Q4_K_M.gguf') if not p.name.startswith('mmproj'))
        projectors=sorted(model_dir.glob('mmproj*Q8_0.gguf'))
        executables=sorted(llama_dir.rglob('llama-server.exe')) if llama_dir.is_dir() else []
        if not weights or not projectors or not executables:
            self.blocker='Installed Qwen weights/projector/llama-server.exe not found under G:'
            return self
        self.logs.mkdir(parents=True,exist_ok=True)
        try:
            stdout=(self.logs/'qwen.stdout.log').open('w',encoding='utf8')
            stderr=(self.logs/'qwen.stderr.log').open('w',encoding='utf8')
            self._streams=[stdout,stderr]
            argv=[str(executables[0]),'-m',str(weights[0]),
                  '--mmproj',str(projectors[0]),'--ctx-size','3072',
                  '--n-gpu-layers','99','--parallel','1',
                  '--host','127.0.0.1','--port','18888']
            self.process=subprocess.Popen(argv,cwd=str(executables[0].parent),
                                          stdout=stdout,stderr=stderr,
                                          creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            self.owned=True
            for _ in range(120):
                if self.process.poll() is not None:
                    self.blocker=f'Qwen server exited early with code {self.process.returncode}; see server logs'
                    return self
                self.ready_id=endpoint_model(self.url)
                if self.ready_id:return self
                time.sleep(2)
            self.blocker='Qwen server never became ready; see server logs'
        except (OSError,ValueError,subprocess.SubprocessError) as exc:
            self.blocker=f'{type(exc).__name__}: {exc}'
        return self

    def __exit__(self,exc_type,exc,tb):
        if self.owned and self.process is not None and not self.keep:
            try:
                if self.process.poll() is None:
                    self.process.terminate()
                    try:self.process.wait(timeout=12)
                    except subprocess.TimeoutExpired:
                        self.process.kill();self.process.wait(timeout=8)
            except (OSError,subprocess.SubprocessError):
                pass
        for f in self._streams:
            try:f.close()
            except OSError:pass
