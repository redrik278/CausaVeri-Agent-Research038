"""Validate existing project environment without touching system-wide installs."""
import importlib
import sys
from pathlib import Path

for module in ('numpy','sklearn','gymnasium','minigrid'):
    try:
        x=importlib.import_module(module)
        print(f'[008/DEPS] {module}: {getattr(x,"__version__","installed")}',flush=True)
    except Exception as exc:
        raise SystemExit(f'[008/STOP] Missing or unusable {module}: {exc}')
print('[008/DEPS] Python:',sys.version.split()[0],flush=True)
print('[008/DEPS] All required modules import successfully.',flush=True)
