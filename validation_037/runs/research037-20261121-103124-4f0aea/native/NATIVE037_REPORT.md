# Research 037: procedural challenge on native MiniGrid

- Native episodes 1000; modified BabyAI episodes 75.
- Mechanism programs and parameters are withheld from each model, but are **developer-created**, not external independent.
- Identical immutable training-feedback histories; scalar-count matched 42 vs 42 but not identical function classes.
- Map/initial pose remain known; not image-only navigation.

| Mixture minus comparator | Penalized cost delta | 95% exploratory CI |
|---|---:|---|
| generic42 | -1.1150 | [-1.41, -0.82] |
| neural42 | -58.4450 | [-69.555, -46.835] |
| frozen42 | -223.8800 | [-224.365, -223.375] |
| heuristic | -69.9000 | [-70.575, -69.09] |

Scientific conclusions must include heuristic outcome, verification, and external benchmark limitation.
