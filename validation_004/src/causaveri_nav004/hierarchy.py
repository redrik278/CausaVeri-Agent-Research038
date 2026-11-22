"""Door/key prerequisite planning on public MiniGrid *symbolic partial observations*.

This is an engineering baseline, not an identified causal world model and not
an image-derived VLM policy. No hidden simulator state is used for decisions.
"""
from __future__ import annotations
from collections import Counter
from causaveri_nav.navigation import (BeliefMap, MissionPlanner, Tile, DIR,
    KEY, DOOR, BALL, BOX, UNSEEN, PASSABLE, OBJECTS, COLORS)


class VerifiedBeliefMap(BeliefMap):
    """Check interaction predictions against the next publicly observed view."""
    def __init__(self):
        super().__init__()
        self.pending = None
        self.rejected_pickups = 0
        self.rejected_toggles = 0
        self.history = Counter()

    def on_action(self, action):
        action = int(action)
        self.pending = (action, self.front_pos(), self.front()) if action in (3, 5) else None
        super().on_action(action)

    def observe(self, image, direction):
        super().observe(image, direction)
        if self.pending is None:
            return
        action, at, old = self.pending
        new = self.tiles.get(at)
        # An interaction may have been occluded after the action; do not
        # downgrade belief unless the target is actually observed again.
        if new is not None:
            if action == 3 and old.typ == KEY and new.typ == KEY:
                self.carrying_key = False
                self.rejected_pickups += 1
            elif action == 5 and old.typ == DOOR and new.typ == DOOR and new.state == old.state:
                self.rejected_toggles += 1
        self.pending = None


class PrerequisitePlanner(MissionPlanner):
    """Structured-observation hierarchical baseline with explicit deadlock exit."""
    def __init__(self, model=None):
        super().__init__(model)
        self.reason_counts = Counter()

    @staticmethod
    def _neighbor_stances(target):
        for direction, (dx, dy) in enumerate(DIR):
            yield (target[0] - dx, target[1] - dy, direction)

    def _reach(self, m, dist, paths, tiles, operation, label):
        choices = []
        for pos, tile in tiles:
            for pose in self._neighbor_stances(pos):
                if pose in dist:
                    choices.append((dist[pose], len(paths[pose]), pose, pos, tile))
        if not choices:
            return None
        _, _, pose, pos, tile = min(choices)
        planned = paths[pose]
        if planned:
            return int(planned[0]), 'navigate_' + label
        front = m.front()
        if pos != m.front_pos():
            return None  # Mapping inconsistency; do not blindly interact.
        if operation == 'pickup' and front.typ in (KEY, BALL, BOX):
            return 3, 'pickup_' + label
        if operation == 'toggle' and front.typ == DOOR and front.state != 0:
            return 5, 'toggle_' + label
        if operation == 'goto':
            # Arrival happens automatically when a navigational action
            # satisfies the mission; do not repeatedly emit done.
            return 6, 'goal_stance_without_environment_success'
        return None

    def _frontier(self, m, dist, paths):
        best = None
        for pose, cost in dist.items():
            x, y, direction = pose
            dx, dy = DIR[direction]
            at = (x + dx, y + dy)
            if at in m.tiles:
                continue
            visits = m.visits[(x, y)]
            ranking = (cost + .7 * visits + 3 * m.blocked.get(((x, y), direction), 0),
                       len(paths[pose]), pose)
            if best is None or ranking < best[0]:
                best = (ranking, paths[pose])
        if best is None:
            return None
        if best[1]:
            return int(best[1][0]), 'explore_frontier'
        return 0, 'scan_frontier'

    def _select(self, m, mission):
        if m.current_view is None:
            raise ValueError('Call observe() before planning.')
        dist, paths = self._shortest(m)
        verb, (target_color, target_object) = self.goal(mission)
        wanted_type = OBJECTS.get(target_object)
        wanted_color = COLORS.get(target_color)
        targets = [(p, t) for p, t in m.tiles.items()
                   if t.typ == wanted_type and
                   (wanted_color is None or t.color == wanted_color)]

        # 1. Direct, legally reachable goal completion.
        if verb == 'pickup':
            action = self._reach(m, dist, paths, targets, 'pickup', 'mission_target')
            if action is not None:
                return action
        elif verb == 'goto':
            action = self._reach(m, dist, paths, targets, 'goto', 'mission_target')
            if action is not None:
                return action
        elif verb == 'open':
            # A door's target color is generally the color of that door.
            candidate_doors = [(p,t) for p,t in m.tiles.items() if t.typ == DOOR and
                               t.state != 0 and (wanted_color is None or t.color == wanted_color)]
            unlocked = [(p,t) for p,t in candidate_doors if t.state == 1]
            action = self._reach(m, dist, paths, unlocked, 'toggle', 'goal_door')
            if action is not None:
                return action

        # 2. Find door bottlenecks. If a locked door exists, its matching key
        #    is a prerequisite for any objective beyond that door.
        locked = [(p,t) for p,t in m.tiles.items() if t.typ == DOOR and t.state == 2]
        closed = [(p,t) for p,t in m.tiles.items() if t.typ == DOOR and t.state == 1]
        keys = [(p,t) for p,t in m.tiles.items() if t.typ == KEY]

        if locked:
            if not m.carrying_key:
                door_colors = {t.color for _,t in locked}
                matching_keys = [(p,t) for p,t in keys if t.color in door_colors]
                action = self._reach(m, dist, paths, matching_keys, 'pickup', 'prerequisite_key')
                if action is not None:
                    return action
            else:
                action = self._reach(m, dist, paths, locked, 'toggle', 'prerequisite_door')
                if action is not None:
                    return action

        # 3. Unlocked closed door may hide unobserved rooms or targets.
        action = self._reach(m, dist, paths, closed, 'toggle', 'exploration_door')
        if action is not None:
            return action

        # 4. Systematic reachable frontier exploration.
        action = self._frontier(m, dist, paths)
        if action is not None:
            return action

        # 5. If no frontier is reachable, explicitly report the deadlock.
        #    The runner terminates this attempt; repeated spinning is banned.
        return 6, 'deadlock_no_reachable_prerequisite_or_frontier'

    def act(self, m, mission):
        action, reason = self._select(m, mission)
        self.reason_counts[reason] += 1
        return action, reason
