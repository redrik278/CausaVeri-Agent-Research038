"""A reproducible intervenable Key-Door-Goal research testbed.

IMPORTANT: This is an ORIGINAL local synthetic environment, not the MiniGrid benchmark.
The offline state used to fit dynamics is privileged research supervision. The
online agent is restricted to observations/derived beliefs; report the difference.
"""
from __future__ import annotations
import math
import wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ACTIONS = ("up", "down", "left", "right", "pickup", "unlock", "wait")
DOOR = (3, 2)
GOAL = (5, 2)
W, H = 6, 5
KEY_LOCS = ((1, 1), (1, 3), (2, 0), (2, 4))
# State: x,y,keyx,keyy,holding,door_open,at_goal,key_color
STATE_FIELDS = ("x", "y", "key_x", "key_y", "has_key", "door_open", "at_goal", "key_color")

class KeyDoorWorld:
    def __init__(self, seed: int = 1, regime: int | None = None, max_steps: int = 50):
        self.reset(seed, regime, max_steps)

    def reset(self, seed: int, regime: int | None = None, max_steps: int = 50):
        self.seed = int(seed)
        self.rng = np.random.default_rng(seed)
        self.regime = (self.seed % 2) if regime is None else int(regime)
        self.key_pos = KEY_LOCS[self.seed % len(KEY_LOCS)]
        self.key_color = self.regime  # randomized intervention, may be visually red/blue
        self.x, self.y = 0, 2
        self.holding = 0
        self.door_open = 0
        self.goal = 0
        self.steps = 0
        self.max_steps = max_steps
        self.last_event = "start"
        return self.observation()

    def vector(self):
        return np.array((self.x, self.y, self.key_pos[0], self.key_pos[1],
                         self.holding, self.door_open, self.goal, self.key_color), dtype=float)

    def observation(self):
        # Simulator 'feedback' is intentionally non-oracular: only action outcome.
        return {"mission": "Find the colored key, unlock the door, reach the green goal.",
                "last_event": self.last_event, "step": self.steps}

    def step(self, action: int):
        action = int(action)
        if action < 0 or action >= len(ACTIONS):
            raise ValueError("illegal action")
        self.steps += 1
        before = self.vector()
        self.last_event = "nothing"
        delta = ((0, -1), (0, 1), (-1, 0), (1, 0))
        if action < 4:
            dx, dy = delta[action]
            nx, ny = self.x + dx, self.y + dy
            blocked = not (0 <= nx < W and 0 <= ny < H)
            blocked = blocked or (nx == 3 and ny != 2)
            blocked = blocked or ((nx, ny) == DOOR and not self.door_open)
            if not blocked:
                self.x, self.y = nx, ny
                self.last_event = "moved"
            else:
                self.last_event = "blocked"
        elif action == 4:
            if (self.x, self.y) == self.key_pos and not self.holding:
                self.holding = 1
                self.last_event = "key_picked"
        elif action == 5:
            if self.holding and abs(self.x - DOOR[0]) + abs(self.y - DOOR[1]) <= 1:
                self.door_open = 1
                self.last_event = "door_unlocked"
            else:
                self.last_event = "unlock_failed"
        if (self.x, self.y) == GOAL and self.door_open:
            self.goal = 1
            self.last_event = "goal_reached"
        terminated = bool(self.goal or self.steps >= self.max_steps)
        reward = 1.0 if self.goal else -0.01
        return self.observation(), reward, terminated, {"event": self.last_event, "prior": before.tolist()}

    def render(self, path: Path, cell: int = 56) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        im = Image.new("RGB", (W * cell, H * cell), "#ebf0ee")
        d = ImageDraw.Draw(im)
        for y in range(H):
            for x in range(W):
                rect = (x * cell + 2, y * cell + 2, (x + 1) * cell - 2, (y + 1) * cell - 2)
                if x == 3 and y != 2: d.rectangle(rect, fill="#30363c")
                else: d.rectangle(rect, fill="#f8fafc", outline="#a4adb6", width=1)
        d.rectangle((GOAL[0]*cell+10, GOAL[1]*cell+10, (GOAL[0]+1)*cell-10, (GOAL[1]+1)*cell-10), fill="#22aa55")
        color = "#ed333b" if self.key_color == 0 else "#2378e9"
        if not self.holding:
            kx, ky = self.key_pos
            d.ellipse((kx*cell+17, ky*cell+17, kx*cell+35, ky*cell+35), fill=color)
        d.rectangle((DOOR[0]*cell+6, DOOR[1]*cell+6, (DOOR[0]+1)*cell-6, (DOOR[1]+1)*cell-6),
                    fill="#74d6b6" if self.door_open else "#c87f41")
        ax, ay = self.x, self.y
        d.ellipse((ax*cell+11, ay*cell+11, ax*cell+45, ay*cell+45), fill="#6b4de6", outline="#392188", width=3)
        if self.holding:
            d.ellipse((ax*cell+33, ay*cell+5, ax*cell+46, ay*cell+18), fill=color)
        im.save(path)
        return path

    def audio(self, path: Path) -> Path:
        """Produce WAV audio, decoded via FFT by AudioPerception: no metadata shortcut."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        freq = {"key_picked": 520, "door_unlocked": 760, "blocked": 240,
                "unlock_failed": 240, "goal_reached": 950}.get(self.last_event, 0)
        sr = 8000
        n = int(.16*sr)
        t = np.arange(n)/sr
        samples = (np.sin(2*np.pi*freq*t) * 0.28 * (freq > 0)).astype(float)
        with wave.open(str(path), 'wb') as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(sr)
            w.writeframes((samples * 32767).astype('<i2').tobytes())
        return path


def oracle_policy(s):
    """Privileged diagnostic behavior policy for data collection ONLY.
    Never use this as a baseline for claims about the deployed agent.
    """
    x, y, kx, ky, has_key, opened, *_ = [int(round(v)) for v in s]
    if not has_key: target = (kx, ky)
    elif not opened: target = (2, 2)
    else: target = GOAL
    if not has_key and (x, y) == (kx, ky): return 4
    if has_key and not opened and (x, y) == (2,2): return 5
    return shortest_move((x,y), target, bool(opened))


def shortest_move(start, goal, door_open):
    from collections import deque
    q = deque([(start, [])]); seen = {start}
    deltas = ((0,-1),(0,1),(-1,0),(1,0))
    while q:
        (x,y), path = q.popleft()
        if (x,y) == goal: return path[0] if path else 6
        for a,(dx,dy) in enumerate(deltas):
            nx,ny = x+dx, y+dy
            if not (0<=nx<W and 0<=ny<H): continue
            if nx == 3 and ny !=2: continue
            if (nx,ny)==DOOR and not door_open: continue
            if (nx,ny) not in seen:
                seen.add((nx,ny)); q.append(((nx,ny), path+[a]))
    return 6
