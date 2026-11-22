# CausaVeri-Agent Patch 005 — Inventory-aware pickup repair

## Why
The 2026-11-18 Patch 004 trace set shows `BabyAI-UnlockPickup-v0` repeatedly
calling `pickup_mission_target` while still carrying its prerequisite key.
MiniGrid holds one item at a time; a key must be dropped into an adjacent
visible EMPTY tile before the mission object can be picked up.

## Scope
- New `InventoryBeliefMap` records key color, validates successful drops,
  detects unsuccessful target pickup attempts, and prevents speculative
  inventory changes on a known-illegal drop.
- `InventoryPlanner` plans a reachable empty-tile drop site after the final
  target becomes reachable. Existing Stage 003/004 files remain unchanged.
- Matched evaluation compares `prerequisite_map`, `prerequisite_intervention`,
  `inventory_map`, and `inventory_intervention` using the same BabyAI seeds.
- Trace `oracle_carry_before/after` is **offline diagnostics only**, not an
  input to the policy. All agents use MiniGrid public partial symbolic views.
- The native episode truncation limit, e.g. 72 for UnlockPickup, is respected.

## Run
Use `Run-CausaVeri-Nav005.ps1` with the ZIP in `F:\Downloads`. All installed
files, caches, temporary extraction, and run outputs go under
`G:\CausaVeri-Agent\validation_005`.

## Caveats
This repairs an engineering failure. It does not identify a causal structural
model, verify a six-agent transfer, or demonstrate multimodal VLM benefits.
The patch cannot be declared successful until evaluated on the Windows machine.
