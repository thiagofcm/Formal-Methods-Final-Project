"""Stationary randomized policies on a mission's product MDP, with JSON storage.

The randomized counterpart of policy.ProductPolicy (same mission fingerprinting):
a probability distribution over enabled actions for some or all nonterminal
product states. Deterministic policies convert losslessly (from_deterministic).

JSON format (version 1)
    {
      "format": "robot-env/stochastic-product-policy", "version": 1,
      "name": "...", "info": {...},
      "mission": {formula, dfa, dfa_sha256, environment, environment_sha256},
      "policy": [[location, battery, q, {"move(B)": 0.9, "recharge": 0.1}], ...]
    }
Loading checks the mission as ProductPolicy.load does, that every action is
enabled in a nonterminal state, and that every distribution sums to 1.
"""

from __future__ import annotations

import bisect
import json
import random
from pathlib import Path
from typing import Any, Iterator, Mapping

from ..formal.mission import Mission, MissionMismatchError
from ..environment.model import Action, RobotMDP, State
from .deterministic import ProductPolicy, parse_action
from ..formal.product_mdp import ProductState

FORMAT = "robot-env/stochastic-product-policy"
VERSION = 1
SUM_TOL = 1e-12


class StochasticProductPolicy:
    """pi(.|x) for nonterminal product states x of `mission`."""

    def __init__(self, mission: Mission, distributions: Mapping[ProductState, Mapping[Action, float]],
                 name: str = "policy", info: Mapping[str, Any] | None = None) -> None:
        dists: dict[ProductState, dict[Action, float]] = {}
        for x, dist in distributions.items():
            if mission.is_terminal(x):
                raise ValueError(f"policy assigns actions to terminal state {x}")
            enabled = mission.product.actions(x)
            d = {a: float(p) for a, p in dist.items() if p > 0}
            for a, p in d.items():
                if a not in enabled:
                    raise ValueError(f"action {a} is not enabled in {x}")
                if not 0 < p <= 1:
                    raise ValueError(f"probability {p} of {a} in {x} is not in (0, 1]")
            if abs(sum(d.values()) - 1.0) > SUM_TOL:
                raise ValueError(f"distribution in {x} sums to {sum(d.values())}, not 1")
            dists[x] = d
        self.mission = mission
        self.name = name
        self.info: dict[str, Any] = dict(info or {})
        self._dists = dists
        # sampling tables in a fixed action order (reproducible with a seeded RNG)
        self._table: dict[ProductState, tuple[tuple[Action, ...], tuple[float, ...]]] = {}
        for x, d in dists.items():
            items = sorted(d.items(), key=lambda kv: str(kv[0]))
            cum, acc = [], 0.0
            for _, p in items:
                acc += p
                cum.append(acc)
            self._table[x] = (tuple(a for a, _ in items), tuple(cum))

    @classmethod
    def from_deterministic(cls, policy: ProductPolicy, name: str | None = None,
                           info: Mapping[str, Any] | None = None) -> "StochasticProductPolicy":
        return cls(policy.mission, {x: {a: 1.0} for x, a in policy.items()},
                   name=policy.name if name is None else name, info=policy.info if info is None else info)

    # ------------------------------------------------------------------ access
    def distribution(self, x: ProductState) -> dict[Action, float] | None:
        """pi(.|x); None on terminal states and on states the policy does not define."""
        d = self._dists.get(x)
        return None if d is None else dict(d)

    def sample(self, x: ProductState, rng: random.Random) -> Action | None:
        t = self._table.get(x)
        if t is None:
            return None
        actions, cum = t
        if len(actions) == 1:
            return actions[0]          # deterministic state: no random number is drawn
        return actions[min(bisect.bisect_right(cum, rng.random()), len(actions) - 1)]

    def items(self) -> Iterator[tuple[ProductState, dict[Action, float]]]:
        return ((x, dict(d)) for x, d in self._dists.items())

    @property
    def is_deterministic(self) -> bool:
        return all(len(d) == 1 for d in self._dists.values())

    def randomized_states(self) -> list[ProductState]:
        return [x for x, d in self._dists.items() if len(d) > 1]

    def __len__(self) -> int:
        return len(self._dists)

    # --------------------------------------------------------------------- JSON
    def to_dict(self) -> dict[str, Any]:
        rows = sorted([x.s.location, x.s.battery, x.q, {str(a): p for a, p in sorted(d.items(), key=lambda kv: str(kv[0]))}]
                      for x, d in self._dists.items())
        return {"format": FORMAT, "version": VERSION, "name": self.name, "info": self.info,
                "mission": self.mission.to_dict(), "policy": rows}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any], mdp: RobotMDP | None = None,
                  mission: Mission | None = None) -> "StochasticProductPolicy":
        if data.get("format") != FORMAT or data.get("version") != VERSION:
            raise ValueError(f"not a {FORMAT} v{VERSION} file")
        if mission is not None:
            if mdp is not None and mdp is not mission.mdp:
                raise ValueError("give either mdp or mission, not both")
            mission.check_matches(data["mission"])
        else:
            mission = Mission.from_dict(data["mission"], mdp)
        dists = {}
        for loc, battery, q, dist in data["policy"]:
            x = ProductState(State(loc, int(battery)), int(q))
            if not mission.mdp.is_valid_state(x.s) or q not in mission.dfa.states:
                raise MissionMismatchError(f"stored state {x} is not a state of the product MDP")
            dists[x] = {parse_action(a): float(p) for a, p in dist.items()}
        return cls(mission, dists, name=data.get("name", "policy"), info=data.get("info"))

    def save(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(self.to_dict(), fh, separators=(",", ":"))
            fh.write("\n")
        return path

    @classmethod
    def load(cls, path: str | Path, mdp: RobotMDP | None = None,
             mission: Mission | None = None) -> "StochasticProductPolicy":
        with open(path, "r", encoding="utf-8") as fh:
            return cls.from_dict(json.load(fh), mdp=mdp, mission=mission)
