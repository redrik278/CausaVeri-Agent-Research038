"""Read-only PyTorch availability check. Never installs packages or performs training."""
from __future__ import annotations
import json
import os
import sys


def main():
    result = {
        'python': sys.executable,
        'vendor_present': os.path.isdir(os.environ.get('CV024_VENDOR_DIR', '')),
        'torch_available': False,
        'cuda_available': False,
    }
    try:
        import torch
        result['torch_available'] = True
        result['torch_version'] = str(torch.__version__)
        result['cuda_runtime'] = str(torch.version.cuda)
        result['cuda_available'] = bool(torch.cuda.is_available())
        if result['cuda_available']:
            result['device'] = torch.cuda.get_device_name(0)
            result['capability'] = list(torch.cuda.get_device_capability(0))
    except Exception as exc:
        result['error'] = f'{type(exc).__name__}: {exc}'
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result['torch_available'] else 3


if __name__ == '__main__':
    raise SystemExit(main())
