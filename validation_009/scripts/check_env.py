from pathlib import Path
import sys
try:
    import gymnasium, minigrid, numpy, sklearn
    from causaveri_nav005.inventory import InventoryBeliefMap, InventoryPlanner
    from causaveri_causal008.simulator import simulator_smoke_test
    from causaveri_causal008.models import DynamicsEnsemble
except Exception as exc:
    print('[009/DEPS] Import error:',repr(exc),file=sys.stderr)
    sys.exit(1)
print('[009/DEPS] gymnasium:',gymnasium.__version__,'minigrid:',minigrid.__version__)
print('[009/DEPS] numpy:',numpy.__version__,'sklearn:',sklearn.__version__)
print('[009/DEPS] Running real MiniGrid step smoke test ...')
try:simulator_smoke_test()
except Exception as exc:
    print('[009/STOP] MiniGrid physics changed:',repr(exc),file=sys.stderr)
    sys.exit(2)
print('[009/DEPS] Real MiniGrid intervention smoke tests passed.')
