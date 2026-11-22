# Patch 009B: selective model inference and recovery

**Regression target**: Patch009 performed frequent ensemble calls while path-searching, inserted left/right scans without demonstrated value, and truncated some native 576-step Unlock episodes at 140 actions.

This patch memoizes Patch008 prediction vectors, avoids scanning based solely on uncertain predictions, uses explicit bounded door-interaction retry accounting, and uses *public successive observations* to verify door/pickup/drop effects. The independent benchmark uses increased, matched step caps. Privileged simulator state is for post-hoc metrics and modified test setups only.

An untrained color or unknown held key color is logged as out of support and cannot be used as a risk-based veto. This approach does **not** identify a structural causal model.
