"""The original (labeled) MDP  M = (S, A, P, s0, AP, L).

This module is a pure, side-effect-free description of the model. It holds no
current state and no random number generator, so planners can query it freely.
The simulator (env.py) samples from exactly these transitions.

States
    (location, battery) with battery in {0, ..., capacity}, plus a single
    absorbing FAILURE state (battery depleted while traversing a corridor).
Actions
    move(v) for each neighbor v of the current location; recharge at chargers.
    The FAILURE state has no enabled actions (it is absorbing).
Transitions
    move(v) from (u, b): for each cost c with probability p in the corridor's
    distribution, go to (v, b - c) if c <= b, otherwise to FAILURE.
    recharge at a charger: deterministically go to (u, capacity).
Labels
    at_<room> for the current location, and 'failed' for FAILURE.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Iterator

from .config import EnvConfig

FAILED_PROP = "failed"


def at_prop(room: str) -> str:
    return f"at_{room}"


@dataclass(frozen=True, order=True)
class State:
    location: str | None  # None only for the FAILURE state
    battery: int

    @property
    def failed(self) -> bool:
        return self.location is None

    def __str__(self) -> str:
        return "FAILURE" if self.failed else f"({self.location}, {self.battery})"


FAILURE = State(None, 0)


@dataclass(frozen=True, order=True)
class Action:
    kind: str  # "move" or "recharge"
    target: str | None = None

    @staticmethod
    def move(target: str) -> "Action":
        return Action("move", target)

    def __str__(self) -> str:
        return f"move({self.target})" if self.kind == "move" else "recharge"


RECHARGE = Action("recharge")


@dataclass(frozen=True)
class Outcome:
    probability: float
    next_state: State
    cost: int  # energy drawn by the action (realized corridor cost; 0 for recharge)


class RobotMDP:
    def __init__(self, config: EnvConfig) -> None:
        self.config = config
        self.capacity: int = config.battery_capacity
        self.locations: tuple[str, ...] = config.room_names
        self.chargers: frozenset[str] = frozenset(r.name for r in config.rooms if r.charger)

        neighbors: dict[str, list[str]] = defaultdict(list)
        self._cost_dist: dict[tuple[str, str], tuple[tuple[int, float], ...]] = {}
        for c in config.corridors:
            a, b = c.endpoints
            neighbors[a].append(b)
            neighbors[b].append(a)
            self._cost_dist[(a, b)] = c.cost_distribution  # symmetric
            self._cost_dist[(b, a)] = c.cost_distribution
        order = {name: i for i, name in enumerate(self.locations)}
        self._neighbors = {
            loc: tuple(sorted(neighbors[loc], key=order.__getitem__)) for loc in self.locations
        }

    # ----------------------------------------------------------------- structure
    @property
    def initial_state(self) -> State:
        return State(self.config.initial_location, self.config.initial_battery)

    def states(self) -> Iterator[State]:
        """All states: every (location, battery) pair, then FAILURE."""
        for loc in self.locations:
            for b in range(self.capacity + 1):
                yield State(loc, b)
        yield FAILURE

    @property
    def num_states(self) -> int:
        return len(self.locations) * (self.capacity + 1) + 1

    def is_absorbing(self, state: State) -> bool:
        return state.failed

    def neighbors(self, location: str) -> tuple[str, ...]:
        return self._neighbors[location]

    def cost_distribution(self, u: str, v: str) -> tuple[tuple[int, float], ...]:
        """Energy-cost distribution ((cost, prob), ...) of the corridor u-v."""
        return self._cost_dist[(u, v)]

    def is_valid_state(self, state: State) -> bool:
        return state == FAILURE or (
            state.location in self._neighbors and 0 <= state.battery <= self.capacity
        )

    # ------------------------------------------------------------------- actions
    def actions(self, state: State) -> tuple[Action, ...]:
        """Enabled actions A(s). Empty for the absorbing FAILURE state."""
        if state.failed:
            return ()
        acts = [Action.move(v) for v in self._neighbors[state.location]]
        if state.location in self.chargers:
            acts.append(RECHARGE)
        return tuple(acts)

    def is_enabled(self, state: State, action: Action) -> bool:
        return action in self.actions(state)

    # --------------------------------------------------------------- transitions
    def transitions(self, state: State, action: Action) -> tuple[Outcome, ...]:
        """P(. | s, a) as a tuple of outcomes; one outcome per possible cost.

        Several costs may lead to the same next state (e.g. FAILURE); use
        successor_distribution() for the aggregated distribution over states.
        """
        if not self.is_enabled(state, action):
            raise ValueError(f"action {action} is not enabled in state {state}")
        if action.kind == "recharge":
            return (Outcome(1.0, State(state.location, self.capacity), 0),)
        outcomes = []
        for cost, prob in self._cost_dist[(state.location, action.target)]:
            nxt = State(action.target, state.battery - cost) if cost <= state.battery else FAILURE
            outcomes.append(Outcome(prob, nxt, cost))
        return tuple(outcomes)

    def successor_distribution(self, state: State, action: Action) -> dict[State, float]:
        dist: dict[State, float] = defaultdict(float)
        for o in self.transitions(state, action):
            dist[o.next_state] += o.probability
        return dict(dist)

    # -------------------------------------------------------------------- labels
    @property
    def atomic_propositions(self) -> tuple[str, ...]:
        return tuple(at_prop(loc) for loc in self.locations) + (FAILED_PROP,)

    def labels(self, state: State) -> frozenset[str]:
        """L(s): the atomic propositions true in s."""
        if state.failed:
            return frozenset({FAILED_PROP})
        return frozenset({at_prop(state.location)})
