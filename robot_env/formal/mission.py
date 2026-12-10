"""The mission: product MDP M x A of a co-safe LTL task, and its terminal classification.

Planner-independent. Planning (P1, P2, P4, ...), exact policy analysis and Monte
Carlo evaluation all use the same Mission, so they agree by construction on
which product states are terminal and why:

    success     accepting DFA state, no physical failure
    failure     physical FAILURE ("battery"), a DFA trap ("trap"), or a state
                from which success is unreachable ("impossible", decided exactly
                by backward graph reachability, never by thresholding a value).

A Mission can be described (to_dict) by its formula, its DFA and the dynamics of
its environment; the descriptions carry SHA-256 fingerprints, which saved
policies use to check that they are loaded against the same product MDP.
Only what defines the product dynamics and labels enters the environment
fingerprint: rooms (names, chargers), battery capacity and corridor cost
distributions. Drawing positions, the configured initial state and max_steps
do not.
"""

from __future__ import annotations

import hashlib
import json
from collections import deque
from typing import Any, Iterator, Mapping

import numpy as np

from .automaton import TaskDFA
from ..environment.config import EnvConfig
from ..environment.model import Action, RobotMDP, State
from .product_mdp import ProductMDP, ProductState

FAIL_BATTERY = "battery"        # physical FAILURE
FAIL_TRAP = "trap"              # DFA trap
FAIL_IMPOSSIBLE = "impossible"  # success unreachable (zero reachability)


class MissionInfeasibleError(ValueError):
    """The mission cannot be accomplished from the given initial state."""


def is_success(prod: ProductMDP, x: ProductState) -> bool:
    """Mission accomplished: accepting DFA state reached without physical failure."""
    return prod.is_accepting(x) and not prod.is_failure(x)


def is_failed(prod: ProductMDP, x: ProductState) -> bool:
    """Product-level failure: physical failure (any DFA state) or a DFA trap.
    Plan.is_failed additionally covers states where the mission is impossible."""
    return prod.is_failure(x) or prod.is_trap(x)


def expected_energy(prod: ProductMDP, x: ProductState, a: Action) -> float:
    """c(x, a) = sum_o p_o min(cost_o, battery): the energy actually drawn."""
    return sum(o.probability * min(o.cost, x.s.battery) for o in prod.transitions(x, a))


# --------------------------------------------------------------------- compiled form
class CompiledProduct:
    """Index-based arrays for the product MDP.

    pairs   one entry per (decision state, enabled action), grouped by state in
            state order and by action in the MDP's action order;
    entries one entry per (pair, successor) with the aggregated probability,
            grouped by pair.
    Decision states are the nonterminal states (terminal = success, physical
    failure, DFA trap, or mission impossible).
    """

    def __init__(self, prod: ProductMDP) -> None:
        self.states: list[ProductState] = list(prod.states())
        self.index = {x: i for i, x in enumerate(self.states)}
        n = len(self.states)
        self.success = np.array([is_success(prod, x) for x in self.states], dtype=bool)
        absorbing = np.array([prod.is_terminal(x) for x in self.states], dtype=bool)

        # All (state, action) pairs of the non-absorbing states.
        pair_state: list[int] = []
        pair_action: list[Action] = []
        pair_energy: list[float] = []
        pair_succ: list[list[tuple[int, float]]] = []
        for i, x in enumerate(self.states):
            if absorbing[i]:
                continue
            for a in prod.actions(x):
                pair_state.append(i)
                pair_action.append(a)
                pair_energy.append(expected_energy(prod, x, a))
                pair_succ.append([(self.index[y], pr)
                                  for y, pr in prod.successor_distribution(x, a).items()])

        # Exact qualitative reachability: backward BFS from the successful states
        # over positive-probability transitions of any action.
        preds: list[list[int]] = [[] for _ in range(n)]
        for i, succ in zip(pair_state, pair_succ):
            for j, _ in succ:
                preds[j].append(i)
        feasible = self.success.copy()
        queue = deque(np.flatnonzero(feasible).tolist())
        while queue:
            j = queue.popleft()
            for i in preds[j]:
                if not feasible[i]:
                    feasible[i] = True
                    queue.append(i)
        self.feasible = feasible                       # success or success reachable
        self.impossible = ~absorbing & ~feasible       # nonterminal in M x A, but V* = 0
        self.terminal = absorbing | self.impossible

        keep = [p for p, i in enumerate(pair_state) if not self.terminal[i]]
        self.pair_action = [pair_action[p] for p in keep]
        self.pair_state = np.array([pair_state[p] for p in keep], dtype=np.int64)
        self.pair_energy = np.array([pair_energy[p] for p in keep], dtype=float)
        entry_pair, entry_col, entry_prob = [], [], []
        for k, p in enumerate(keep):
            for j, pr in pair_succ[p]:
                entry_pair.append(k)
                entry_col.append(j)
                entry_prob.append(pr)
        self.entry_pair = np.array(entry_pair, dtype=np.int64)
        self.entry_col = np.array(entry_col, dtype=np.int64)
        self.entry_prob = np.array(entry_prob, dtype=float)
        self.num_pairs = len(keep)
        # entries of pair k: entry_start[k] .. entry_end[k]
        self.entry_start = np.searchsorted(self.entry_pair, np.arange(self.num_pairs), side="left")
        self.entry_end = np.searchsorted(self.entry_pair, np.arange(self.num_pairs), side="right")
        # Decision states and their pair ranges: pairs of decision[k] are starts[k] .. ends[k].
        self.decision, self.starts = np.unique(self.pair_state, return_index=True)
        self.ends = np.append(self.starts[1:], self.num_pairs)
        self.decision_pos = np.full(n, -1, dtype=np.int64)
        self.decision_pos[self.decision] = np.arange(len(self.decision))
        # Reward-based formulation: entering the accepting set F (accepting DFA state,
        # no physical failure) from a nonterminal state earns R = 1; every other
        # transition earns 0. Pairs exist only on nonterminal states, so
        # r(x, a) = sum_{x' in F} P(x'|x,a). Every terminal state (success, failure,
        # trap, impossible) has zero continuation value.
        self.reward = (np.bincount(self.entry_pair, weights=self.entry_prob * self.success[self.entry_col],
                                   minlength=self.num_pairs) if self.num_pairs else np.zeros(0))
        self.v0 = np.zeros(n)  # terminal continuation values (all 0)

    def pairs_of(self, i: int) -> range:
        k = self.decision_pos[i]
        return range(0) if k < 0 else range(int(self.starts[k]), int(self.ends[k]))

    def successors(self, p: int) -> Iterator[tuple[int, float]]:
        for e in range(int(self.entry_start[p]), int(self.entry_end[p])):
            yield int(self.entry_col[e]), float(self.entry_prob[e])

    def q_values(self, v: np.ndarray, gamma: float) -> np.ndarray:
        """Q(x, a) = r(x, a) + gamma * sum_x' P(x'|x,a) v(x') for every pair
        (v must be 0 on terminal states)."""
        if self.num_pairs == 0:
            return np.zeros(0)
        w = self.entry_prob * v[self.entry_col]
        return self.reward + gamma * np.bincount(self.entry_pair, weights=w, minlength=self.num_pairs)

    def bellman(self, v: np.ndarray, gamma: float) -> np.ndarray:
        out = self.v0.copy()  # terminal states keep their fixed value
        if self.num_pairs:
            out[self.decision] = np.maximum.reduceat(self.q_values(v, gamma), self.starts)
        return out


def build_product(formula: str, mdp: RobotMDP) -> ProductMDP:
    """Co-safe LTL formula -> DFA over the MDP's label alphabet -> product MDP."""
    from .ltl import ltl_to_dfa  # Spot is only needed here

    alphabet = {mdp.labels(s) for s in mdp.states()}
    return ProductMDP(mdp, ltl_to_dfa(formula, alphabet))


# --------------------------------------------------------------------- mission
class Mission:
    """Product MDP of a co-safe mission plus its exact terminal classification."""

    def __init__(self, product: ProductMDP, compiled: CompiledProduct | None = None) -> None:
        self.product = product
        self._c = compiled if compiled is not None else CompiledProduct(product)

    @classmethod
    def build(cls, formula: str, mdp: RobotMDP) -> "Mission":
        """Translate the formula (Spot) and build the product with mdp."""
        return cls(build_product(formula, mdp))

    # ------------------------------------------------------------------ access
    @property
    def mdp(self) -> RobotMDP:
        return self.product.mdp

    @property
    def dfa(self) -> TaskDFA:
        return self.product.dfa

    @property
    def formula(self) -> str:
        return self.product.dfa.formula

    def lift(self, s: State) -> ProductState:
        return self.product.lift(s)

    def nonterminal_states(self) -> Iterator[ProductState]:
        for x, t in zip(self._c.states, self._c.terminal):
            if not t:
                yield x

    # ---------------------------------------------------------- classification
    def is_success(self, x: ProductState) -> bool:
        return bool(self._c.success[self._c.index[x]])

    def is_terminal(self, x: ProductState) -> bool:
        return bool(self._c.terminal[self._c.index[x]])

    def is_failed(self, x: ProductState) -> bool:
        return self.is_terminal(x) and not self.is_success(x)

    def is_impossible(self, x: ProductState) -> bool:
        return bool(self._c.impossible[self._c.index[x]])

    def is_feasible(self, x: ProductState) -> bool:
        return bool(self._c.feasible[self._c.index[x]])

    def failure_reason(self, x: ProductState) -> str | None:
        if self.is_success(x) or not self.is_terminal(x):
            return None
        if self.product.is_failure(x):
            return FAIL_BATTERY
        if self.product.is_trap(x):
            return FAIL_TRAP
        return FAIL_IMPOSSIBLE

    def require_feasible(self, x0: ProductState) -> None:
        """Reject a mission that is impossible from x0 (before any execution)."""
        if not self.is_feasible(x0):
            raise MissionInfeasibleError(
                f"mission {self.formula!r} is impossible from {x0} ({self.failure_reason(x0)}): "
                "success is unreachable"
            )

    # -------------------------------------------------------------- metadata
    def to_dict(self) -> dict[str, Any]:
        dfa = dfa_to_dict(self.dfa)
        env = env_to_dict(self.mdp.config)
        return {
            "formula": self.formula,
            "dfa": dfa,
            "dfa_sha256": dfa_fingerprint(self.dfa),
            "environment": env,
            "environment_sha256": env_fingerprint(self.mdp.config),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any], mdp: RobotMDP | None = None) -> "Mission":
        """Rebuild a mission from its description, without Spot (the stored DFA is used).
        With mdp given, its dynamics must match the stored environment fingerprint;
        otherwise the environment is rebuilt from the description."""
        dfa = dfa_from_dict(data["dfa"])
        if dfa_fingerprint(dfa) != data["dfa_sha256"]:
            raise MissionMismatchError("stored DFA does not match its fingerprint (corrupted file?)")
        if mdp is None:
            config = env_from_dict(data["environment"])
            if env_fingerprint(config) != data["environment_sha256"]:
                raise MissionMismatchError("stored environment does not match its fingerprint (corrupted file?)")
            mdp = RobotMDP(config)
        elif env_fingerprint(mdp.config) != data["environment_sha256"]:
            raise MissionMismatchError(
                "the environment differs from the one the policy was computed for "
                "(rooms, chargers, battery capacity or corridor costs)"
            )
        return cls(ProductMDP(mdp, dfa))

    def check_matches(self, data: Mapping[str, Any]) -> None:
        """Raise MissionMismatchError unless the description is of this mission's product MDP."""
        if data["environment_sha256"] != env_fingerprint(self.mdp.config):
            raise MissionMismatchError("environment fingerprint differs from this mission's")
        if data["dfa_sha256"] != dfa_fingerprint(self.dfa):
            raise MissionMismatchError("DFA fingerprint differs from this mission's "
                                       f"(stored mission {data.get('formula')!r}, this one {self.formula!r})")


class MissionMismatchError(ValueError):
    """A stored policy or mission description does not match the product MDP."""


def build_mission(formula: str, mdp: RobotMDP) -> Mission:
    return Mission.build(formula, mdp)


# --------------------------------------------------------------- descriptions
def _sha256(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def env_to_dict(config: EnvConfig) -> dict[str, Any]:
    """The full configuration, in the YAML layout accepted by EnvConfig.from_dict."""
    rooms: dict[str, Any] = {}
    for r in config.rooms:
        props: dict[str, Any] = {}
        if r.pos is not None:
            props["pos"] = list(r.pos)
        if r.charger:
            props["charger"] = True
        rooms[r.name] = props
    return {
        "battery": {"capacity": config.battery_capacity},
        "initial": {"location": config.initial_location, "battery": config.initial_battery},
        "max_steps": config.max_steps,
        "rooms": rooms,
        "corridors": [{"between": list(c.endpoints), "cost": [[k, p] for k, p in c.cost_distribution]}
                      for c in config.corridors],
    }


def env_from_dict(data: Mapping[str, Any]) -> EnvConfig:
    d = dict(data)
    d["corridors"] = [{"between": c["between"], "cost": {int(k): float(p) for k, p in c["cost"]}}
                      for c in data["corridors"]]
    return EnvConfig.from_dict(d)


def env_fingerprint(config: EnvConfig) -> str:
    """Hash of what defines the product dynamics and labels (order-insensitive)."""
    return _sha256({
        "capacity": config.battery_capacity,
        "rooms": sorted([r.name, r.charger] for r in config.rooms),
        "corridors": sorted([sorted(c.endpoints), [[k, p] for k, p in c.cost_distribution]]
                            for c in config.corridors),
    })


def _letter(a: frozenset) -> list[str]:
    return sorted(a)


def dfa_to_dict(dfa: TaskDFA) -> dict[str, Any]:
    return {
        "formula": dfa.formula,
        "states": list(dfa.states),
        "initial": dfa.initial,
        "accepting": sorted(dfa.accepting),
        "alphabet": [_letter(a) for a in dfa.alphabet],
        "delta": [[q, _letter(a), dfa.delta[(q, a)]] for q in dfa.states for a in dfa.alphabet],
    }


def dfa_from_dict(data: Mapping[str, Any]) -> TaskDFA:
    return TaskDFA(
        states=tuple(data["states"]),
        initial=data["initial"],
        accepting=frozenset(data["accepting"]),
        alphabet=tuple(frozenset(a) for a in data["alphabet"]),
        delta={(q, frozenset(a)): r for q, a, r in data["delta"]},
        formula=data.get("formula", ""),
    )


def dfa_fingerprint(dfa: TaskDFA) -> str:
    """Hash of the automaton itself (states, initial, accepting, transitions); not of the formula text."""
    d = dfa_to_dict(dfa)
    d.pop("formula")
    d["alphabet"] = sorted(d["alphabet"])
    d["delta"] = sorted(d["delta"])
    return _sha256(d)
