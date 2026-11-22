"""Read-only torch-ac + CUDA preflight for an isolated vendor installation."""
import json
import platform
import sys
import traceback
from pathlib import Path


def preflight():
    state = {'python': sys.executable, 'platform': platform.platform(), 'completed': False}
    try:
        import torch
        import torch_ac
        import tensorboardX
        import minigrid
        state.update(
            torch_version=torch.__version__,
            torch_ac_file=str(Path(torch_ac.__file__).resolve()),
            tensorboardX_file=str(Path(tensorboardX.__file__).resolve()),
            cuda_available=bool(torch.cuda.is_available()),
            gpu_name=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
            completed=True,
        )
    except Exception as exc:
        state['error'] = f'{type(exc).__name__}: {exc}'
        state['traceback_tail'] = traceback.format_exc()[-3000:]
    print(json.dumps(state))
    return 0 if state['completed'] else 2


if __name__ == '__main__':
    raise SystemExit(preflight())
