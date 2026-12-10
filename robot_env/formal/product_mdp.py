"""Product of the labeled MDP and a task DFA:  M x A.

Product states are pairs (s, q): s is the physical state (location, battery)
or FAILURE, and q is the DFA state. The construction is the faithful
Cartesian product:

    states      S x Q
    initial     (s0, delta(q_init, L(s0)))          the starting room counts
    actions     A(s, q) = A(s)                      the MDP's actions, unchanged
    transition  P((s', q') | (s, q), a) = P(s' | s, a)  with  q' = delta(q, L(s'))
                (one product outcome per physical outcome; battery cost preserved)

Nothing is made absorbing beyond what the MDP already does: accepting and
trap states keep their actions, and FAILURE keeps having none. Stopping once
the mission is accomplished is left to the execution logic, which can use
is_terminal(). For a new mission, build a new product from the new DFA and
start it at lift(current physical state).

Three classifications are kept separate:
    is_accepting  q is an accepting DFA state (mission accomplished)
    is_trap       q is a DFA trap (mission can no longer be accomplished)
    is_failure    s is the physical FAILURE state (battery depleted)
"""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Iterator

from .automaton import TaskDFA, format_letter
from ..environment.model import Action, RobotMDP, State


@dataclass(frozen=True, order=True)
class ProductState:
    s: State  # physical state
    q: int    # automaton state

    def __str__(self) -> str:
        return f"<{self.s}, q{self.q}>"


@dataclass(frozen=True)
class ProductOutcome:
    probability: float
    next_state: ProductState
    cost: int  # battery cost of the underlying physical transition


class ProductMDP:
    def __init__(self, mdp: RobotMDP, dfa: TaskDFA) -> None:
        missing = {mdp.labels(s) for s in mdp.states()} - set(dfa.alphabet)
        if missing:
            raise ValueError(
                "the DFA alphabet does not cover the MDP's labels: "
                + ", ".join(sorted(format_letter(a) for a in missing))
            )
        self.mdp = mdp
        self.dfa = dfa

    # ----------------------------------------------------------------- states
    def states(self) -> Iterator[ProductState]:
        """The full Cartesian product S x Q."""
        for s in self.mdp.states():
            for q in self.dfa.states:
                yield ProductState(s, q)

    @property
    def num_states(self) -> int:
        return self.mdp.num_states * self.dfa.num_states

    def lift(self, s: State) -> ProductState:
        """Product state for starting in physical state s (L(s) is consumed)."""
        return ProductState(s, self.dfa.start(self.mdp.labels(s)))

    @property
    def initial_state(self) -> ProductState:
        return self.lift(self.mdp.initial_state)

    def reachable_states(self, start: ProductState | None = None) -> set[ProductState]:
        """States reachable from `start` (default: the initial state) under any actions."""
        start = self.initial_state if start is None else start
        seen, queue = {start}, deque([start])
        while queue:
            x = queue.popleft()
            for a in self.actions(x):
                for o in self.transitions(x, a):
                    if o.next_state not in seen:
                        seen.add(o.next_state)
                        queue.append(o.next_state)
        return seen

    # ---------------------------------------------------------------- actions
    def actions(self, x: ProductState) -> tuple[Action, ...]:
        return self.mdp.actions(x.s)

    # ------------------------------------------------------------ transitions
    def transitions(self, x: ProductState, a: Action) -> tuple[ProductOutcome, ...]:
        """One product outcome per physical outcome, with q' = delta(q, L(s'))."""
        return tuple(
            ProductOutcome(
                o.probability,
                ProductState(o.next_state, self.dfa.step(x.q, self.mdp.labels(o.next_state))),
                o.cost,
            )
            for o in self.mdp.transitions(x.s, a)
        )

    def successor_distribution(self, x: ProductState, a: Action) -> dict[ProductState, float]:
        dist: dict[ProductState, float] = defaultdict(float)
        for o in self.transitions(x, a):
            dist[o.next_state] += o.probability
        return dict(dist)

    # --------------------------------------------------------- classification
    def is_accepting(self, x: ProductState) -> bool:
        return self.dfa.is_accepting(x.q)

    def is_trap(self, x: ProductState) -> bool:
        return self.dfa.is_trap(x.q)

    def is_failure(self, x: ProductState) -> bool:
        return x.s.failed

    def is_terminal(self, x: ProductState) -> bool:
        """Where execution should stop issuing actions (the product itself does not stop)."""
        return self.is_accepting(x) or self.is_trap(x) or self.is_failure(x)

    def accepting_states(self) -> set[ProductState]:
        return {x for x in self.states() if self.is_accepting(x)}

    def trap_states(self) -> set[ProductState]:
        return {x for x in self.states() if self.is_trap(x)}

    def failure_states(self) -> set[ProductState]:
        return {x for x in self.states() if self.is_failure(x)}
