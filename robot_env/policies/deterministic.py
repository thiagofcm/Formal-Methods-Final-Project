"""Stationary deterministic policies on a mission's product MDP, with JSON storage.

A ProductPolicy is what evaluation and exact analysis consume: a Mission and an
action for (some or all of) its nonterminal product states. It carries no
information about how it was computed; `name` (e.g. "P1") and `info` (e.g. the
planning discount) are labels and metadata only.

JSON format (version 1)
    {
      "format": "robot-env/product-policy", "version": 1,
      "name": "P1", "info": {...},
      "mission": {formula, dfa, dfa_sha256, environment, environment_sha256},
      "policy": [[location, battery, q, "move(B)" | "recharge"], ...]
    }
The DFA is stored explicitly, so loading needs neither Spot nor a re-translation
(whose state numbering could differ between versions). Loading checks the
fingerprints: against a given RobotMDP (its dynamics must match), against a
given Mission (environment and DFA must match), or, with neither, rebuilds the
environment from the stored configuration. Every stored action is checked to be
enabled in a nonterminal state of the product.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterator, Mapping

from ..formal.mission import Mission, MissionMismatchError
from ..environment.model import RECHARGE, Action, RobotMDP, State
from ..formal.product_mdp import ProductState

FORMAT = "robot-env/product-policy"
VERSION = 1


def parse_action(text: str) -> Action:
    if text == str(RECHARGE):
        return RECHARGE
    if text.startswith("move(") and text.endswith(")") and len(text) > 6:
        return Action.move(text[5:-1])
    raise ValueError(f"unknown action {text!r}")


class ProductPolicy:
    """pi(x) for nonterminal product states x of `mission`; None on terminal states."""

    def __init__(self, mission: Mission, actions: Mapping[ProductState, Action], name: str = "policy",
                 info: Mapping[str, Any] | None = None) -> None:
        for x, a in actions.items():
            if mission.is_terminal(x):
                raise ValueError(f"policy assigns {a} to terminal state {x}")
            if a not in mission.product.actions(x):
                raise ValueError(f"action {a} is not enabled in {x}")
        self.mission = mission
        self.name = name
        self.info: dict[str, Any] = dict(info or {})
        self._actions: dict[ProductState, Action] = dict(actions)

    # ------------------------------------------------------------------ access
    def action(self, x: ProductState) -> Action | None:
        """pi(x); None on terminal states and on states the policy does not define."""
        return self._actions.get(x)

    def items(self) -> Iterator[tuple[ProductState, Action]]:
        return iter(self._actions.items())

    def __len__(self) -> int:
        return len(self._actions)

    @property
    def is_complete(self) -> bool:
        """Defined on every nonterminal state of the mission."""
        return all(x in self._actions for x in self.mission.nonterminal_states())

    def __eq__(self, other: object) -> bool:
        return (isinstance(other, ProductPolicy) and self._actions == other._actions
                and self.mission.to_dict() == other.mission.to_dict())

    # --------------------------------------------------------------------- JSON
    def to_dict(self) -> dict[str, Any]:
        rows = sorted([x.s.location, x.s.battery, x.q, str(a)] for x, a in self._actions.items())
        return {"format": FORMAT, "version": VERSION, "name": self.name, "info": self.info,
                "mission": self.mission.to_dict(), "policy": rows}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any], mdp: RobotMDP | None = None,
                  mission: Mission | None = None) -> "ProductPolicy":
        if data.get("format") != FORMAT or data.get("version") != VERSION:
            raise ValueError(f"not a {FORMAT} v{VERSION} file")
        if mission is not None:
            if mdp is not None and mdp is not mission.mdp:
                raise ValueError("give either mdp or mission, not both")
            mission.check_matches(data["mission"])
        else:
            mission = Mission.from_dict(data["mission"], mdp)
        actions = {}
        for loc, battery, q, a in data["policy"]:
            x = ProductState(State(loc, int(battery)), int(q))
            if not mission.mdp.is_valid_state(x.s) or q not in mission.dfa.states:
                raise MissionMismatchError(f"stored state {x} is not a state of the product MDP")
            actions[x] = parse_action(a)
        return cls(mission, actions, name=data.get("name", "policy"), info=data.get("info"))

    def save(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(self.to_dict(), fh, separators=(",", ":"))
            fh.write("\n")
        return path

    @classmethod
    def load(cls, path: str | Path, mdp: RobotMDP | None = None,
             mission: Mission | None = None) -> "ProductPolicy":
        with open(path, "r", encoding="utf-8") as fh:
            return cls.from_dict(json.load(fh), mdp=mdp, mission=mission)
