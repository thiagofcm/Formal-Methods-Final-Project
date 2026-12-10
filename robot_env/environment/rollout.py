"""Trajectory generation for validating the environment.

Contains only non-planning action sources: a uniformly random policy and a
scripted (open-loop) action sequence. Both are deterministic given a seed.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Callable, Sequence

from .env import RobotEnv, StepRecord
from .model import RECHARGE, Action, RobotMDP, State

# A policy maps (state, enabled actions) to an action, or None to stop.
Policy = Callable[[State, tuple[Action, ...]], "Action | None"]

END_DEPLETED = "battery depleted"
END_MAX_STEPS = "max steps reached"
END_SCRIPT = "action sequence finished"


class RandomPolicy:
    """Chooses uniformly among the enabled actions."""

    def __init__(self, seed: int | None = None) -> None:
        # Separate stream from the environment's RNG (which uses the integer seed).
        self._rng = random.Random(None if seed is None else f"policy-{seed}")

    def __call__(self, state: State, actions: tuple[Action, ...]) -> Action | None:
        return self._rng.choice(actions) if actions else None


class ScriptedPolicy:
    """Replays a fixed action sequence, then stops."""

    def __init__(self, actions: Sequence[Action]) -> None:
        self.actions = list(actions)
        self._i = 0

    def __call__(self, state: State, actions: tuple[Action, ...]) -> Action | None:
        if self._i >= len(self.actions):
            return None
        a = self.actions[self._i]
        self._i += 1
        return a


def parse_action(text: str, model: RobotMDP) -> Action:
    """'recharge' -> RECHARGE; a room name 'B' or 'move(B)' -> Action.move('B')."""
    t = text.strip()
    if t.lower() == "recharge":
        return RECHARGE
    if t.startswith("move(") and t.endswith(")"):
        t = t[5:-1].strip()
    if t not in model.locations:
        raise ValueError(f"cannot parse action {text!r}: expected 'recharge' or a room name")
    return Action.move(t)


@dataclass(frozen=True)
class Trajectory:
    initial_state: State
    records: tuple[StepRecord, ...]
    end_reason: str

    @property
    def final_state(self) -> State:
        return self.records[-1].next_state if self.records else self.initial_state

    @property
    def total_energy(self) -> int:
        return sum(r.cost for r in self.records)


def run_episode(
    env: RobotEnv,
    policy: Policy,
    initial_state: State | None = None,
    seed: int | None = None,
    max_steps: int | None = None,
) -> Trajectory:
    state, _ = env.reset(seed=seed, initial_state=initial_state)
    start = state
    reason = END_MAX_STEPS
    while max_steps is None or env.steps < max_steps:
        action = policy(state, env.available_actions())
        if action is None:
            reason = END_SCRIPT
            break
        res = env.step(action)
        state = res.state
        if res.terminated:
            reason = END_DEPLETED
            break
        if res.truncated:
            break
    return Trajectory(start, tuple(env.history), reason)
