"""Inventory-aware prerequisite planning for public MiniGrid partial observations.

This fixes a proven Patch 004 behavior: after taking a key and unlocking a door,
MiniGrid's one-item inventory prevents pickup of a mission ball/box until the key
is dropped on an empty *visible* tile. No privileged state enters the policy.

This is a structured-observation engineering baseline, NOT an identified SCM,
end-to-end VLM benchmark result, or journal-level causal claim.
"""
from __future__ import annotations
from collections import Counter
from causaveri_nav.navigation import Tile, DIR, KEY, BALL, BOX, EMPTY, DOOR, UNSEEN
from causaveri_nav004.hierarchy import VerifiedBeliefMap, PrerequisitePlanner


class InventoryBeliefMap(VerifiedBeliefMap):
    def __init__(self):
        super().__init__()
        self.held_key_color = None
        self.pending_drop = None
        self.drop_attempts = 0
        self.confirmed_drops = 0
        self.rejected_drops = 0
        self.target_pickup_rejections = 0
        self.pending_target_pickup = None

    def on_action(self, action):
        action = int(action)
        front = self.front()
        front_at = self.front_pos()
        was_carrying = bool(self.carrying_key)
        old_color = self.held_key_color
        if action == 3 and front.typ == KEY and not was_carrying:
            self.held_key_color = int(front.color)
        if action == 3 and front.typ in (BALL, BOX) and not was_carrying:
            self.pending_target_pickup = (front_at, front)
        if action == 4:
            self.drop_attempts += 1
            # MiniGrid's drop requires an empty, unoccupied cell immediately ahead.
            if not was_carrying or front.typ != EMPTY:
                self.rejected_drops += 1
                # Avoid calling the base optimistic action updater for a known
                # illegal drop, but account for the action and preserve inventory.
                self._prev_action = action
                self.steps += 1
                return
            self.pending_drop = (front_at, int(old_color) if old_color is not None else 0)
        super().on_action(action)
        if action == 4 and self.pending_drop is not None:
            at, color = self.pending_drop
            self.tiles[at] = Tile(KEY, color, 0)  # predicted until verified
            self.held_key_color = None

    def observe(self, image, direction):
        # The superclass first verifies pickup-key/toggle attempts.
        old_pending = self.pending
        super().observe(image, direction)
        if old_pending is not None and old_pending[0] == 3:
            _, at, before = old_pending
            if before.typ == KEY and self.tiles.get(at) is not None and self.tiles[at].typ == KEY:
                self.held_key_color = None
        if self.pending_drop is not None:
            at, color = self.pending_drop
            current = self.front() if at == self.front_pos() else None
            if current is not None and current.typ != UNSEEN:
                if current.typ == KEY and current.color == color:
                    self.confirmed_drops += 1
                    self.carrying_key = False
                else:
                    self.rejected_drops += 1
                    self.carrying_key = True
                    self.held_key_color = color
                self.pending_drop = None
        if self.pending_target_pickup is not None:
            at, before = self.pending_target_pickup
            current = self.tiles.get(at)
            if current is not None:
                if current.typ == before.typ and current.color == before.color:
                    self.target_pickup_rejections += 1
                else:
                    self.target_pickup_rejections = 0
                self.pending_target_pickup = None


class InventoryPlanner(PrerequisitePlanner):
    """Drop a held prerequisite key safely *after* the desired target is reachable."""
    def __init__(self, model=None):
        super().__init__(model)
        self.inventory_reasons = Counter()

    def _choose_drop(self, m, dist, paths, targets):
        # Candidate drop cells must be observed public empty tiles, not
        # unknown/unseen cells or occupied cells. All possible stances are
        # reachable with the same orientation-aware graph search as navigation.
        goal_positions = {p for p, _ in targets}
        choices = []
        for pos, tile in m.tiles.items():
            if tile.typ != EMPTY or pos == m.pos or pos in goal_positions:
                continue
            for stance in self._neighbor_stances(pos):
                if stance not in dist:
                    continue
                path = paths[stance]
                # Penalize dropping directly in front of known door bottlenecks.
                near_door = sum(1 for dx,dy in DIR if m.tiles.get((pos[0]+dx,pos[1]+dy),Tile(EMPTY)).typ == DOOR)
                choices.append((dist[stance] + 3 * near_door, len(path), stance, pos))
        if not choices:
            return 6, 'deadlock_no_empty_drop_cell'
        _, _, stance, pos = min(choices)
        path = paths[stance]
        if path:
            return int(path[0]), 'navigate_drop_site'
        if m.front_pos() != pos or m.front().typ != EMPTY:
            return 6, 'deadlock_inconsistent_drop_pose'
        return 4, 'drop_prerequisite_key'

    def _select(self, m, mission):
        if m.current_view is None:
            raise ValueError('Call observe() before planning.')
        verb, (target_color, target_object) = self.goal(mission)
        from causaveri_nav.navigation import OBJECTS, COLORS
        wanted_type = OBJECTS.get(target_object)
        wanted_color = COLORS.get(target_color)
        if verb == 'pickup' and wanted_type in (BALL, BOX, KEY):
            # Never retry an obviously ineffective target pickup forever.
            if m.target_pickup_rejections >= 3:
                return 6, 'deadlock_repeated_failed_pickup'
            targets = [(p,t) for p,t in m.tiles.items()
                       if t.typ == wanted_type and
                       (wanted_color is None or t.color == wanted_color)]
            dist, paths = self._shortest(m)
            reachable = any(stance in dist for pos, _ in targets
                            for stance in self._neighbor_stances(pos))
            # Holding a key is not an obstacle if the mission itself requests
            # that particular key. Only drop it to pick up a *different* object.
            if m.carrying_key and wanted_type != KEY and reachable:
                return self._choose_drop(m, dist, paths, targets)
        return super()._select(m, mission)
