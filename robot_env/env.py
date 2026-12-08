"""Simulator: executes the MDP by sampling from RobotMDP.transitions().

The interface loosely follows Gymnasium (reset / step returning terminated and
truncated flags) without depending on it. Rewards are not defined here; the
step result reports the realized energy cost, and objectives are left to
future planning code.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any

from .config import EnvConfig
from .model import Action, RobotMDP, State


@dataclass(frozen=True)
class StepRecord:
    step: int
    state: State
    action: Action
    cost: int
    next_state: State


@dataclass(frozen=True)
class StepResult:
    state: State
    cost: int
    terminated: bool  # reached the absorbing FAILURE state
    truncated: bool   # hit max_steps
    info: dict[str, Any] = field(default_factory=dict)


class RobotEnv:
    def __init__(self, model: RobotMDP | EnvConfig, seed: int | None = None) -> None:
        self.model = model if isinstance(model, RobotMDP) else RobotMDP(model)
        self.seed = seed
        self._rng = random.Random(seed)
        self.state: State = self.model.initial_state
        self.steps = 0
        self.history: list[StepRecord] = []

    @property
    def done(self) -> bool:
        max_steps = self.model.config.max_steps
        return self.state.failed or (max_steps is not None and self.steps >= max_steps)

    def reset(
        self, seed: int | None = None, initial_state: State | None = None
    ) -> tuple[State, dict[str, Any]]:
        """Reset to the configured (or given) initial state.

        Passing a seed reseeds the RNG; otherwise the RNG stream continues.
        """
        if seed is not None:
            self.seed = seed
            self._rng = random.Random(seed)
        state = initial_state or self.model.initial_state
        if not self.model.is_valid_state(state):
            raise ValueError(f"invalid initial state {state}")
        self.state = state
        self.steps = 0
        self.history = []
        return self.state, {"labels": self.model.labels(self.state)}

    def available_actions(self) -> tuple[Action, ...]:
        return self.model.actions(self.state)

    def labels(self) -> frozenset[str]:
        return self.model.labels(self.state)

    def step(self, action: Action) -> StepResult:
        if self.done:
            raise RuntimeError("episode is over; call reset()")
        outcomes = self.model.transitions(self.state, action)  # raises if not enabled

        u = self._rng.random()
        acc = 0.0
        chosen = outcomes[-1]  # guards against floating-point round-off
        for o in outcomes:
            acc += o.probability
            if u < acc:
                chosen = o
                break

        record = StepRecord(self.steps, self.state, action, chosen.cost, chosen.next_state)
        self.history.append(record)
        self.state = chosen.next_state
        self.steps += 1

        terminated = self.state.failed
        truncated = not terminated and self.done
        info = {
            "step": self.steps,
            "action": action,
            "previous_state": record.state,
            "realized_cost": chosen.cost,
            "outcome_probability": chosen.probability,
            "labels": self.model.labels(self.state),
        }
        return StepResult(self.state, chosen.cost, terminated, truncated, info)
