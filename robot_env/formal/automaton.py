"""Deterministic finite automata over label sets (task automata).

A TaskDFA reads one letter per time step, where a letter is the set of atomic
propositions true in the current state: L(s) as returned by a labeling
function. It does not depend on the MDP or on Spot; ltl.py builds TaskDFAs
from co-safe LTL formulas, but they can also be written by hand.

Conventions
    * The alphabet is the explicit, finite set of letters that can occur
      (for the robot: {at_A}, ..., {at_CH}, {failed}); delta is complete over it.
    * The initial label counts: the trace L(s0) L(s1) ... is read starting
      with L(s0), so the automaton state at time t is delta*(q_init, L(s0..t)).
    * Acceptance (co-safe): a finite trace is accepted iff it ends in an
      accepting state. Accepting states are absorbing, so once a prefix is
      accepted every extension is too.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Iterable, Mapping

Letter = frozenset  # frozenset[str]


def letter(*props: str) -> Letter:
    return frozenset(props)


def format_letter(a: Letter) -> str:
    if not a:
        return "∅"
    if len(a) == 1:
        return next(iter(a))
    return "{" + ", ".join(sorted(a)) + "}"


def _sort_key(a: Letter) -> tuple:
    return (len(a), sorted(a))


@dataclass(frozen=True)
class TaskDFA:
    states: tuple[int, ...]
    initial: int
    accepting: frozenset[int]
    alphabet: tuple[Letter, ...]
    delta: Mapping[tuple[int, Letter], int]
    formula: str = ""  # source specification (documentation only)
    _traps: frozenset[int] = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        alphabet = tuple(sorted({frozenset(a) for a in self.alphabet}, key=_sort_key))
        object.__setattr__(self, "alphabet", alphabet)
        object.__setattr__(self, "accepting", frozenset(self.accepting))
        states = set(self.states)
        if self.initial not in states:
            raise ValueError(f"initial state {self.initial} is not a state")
        if not self.accepting <= states:
            raise ValueError("accepting states must be states")
        for q in self.states:
            for a in alphabet:
                if (q, a) not in self.delta:
                    raise ValueError(f"delta is incomplete: no transition from {q} on {format_letter(a)}")
                if self.delta[(q, a)] not in states:
                    raise ValueError(f"delta({q}, {format_letter(a)}) is not a state")
        for q in self.accepting:
            if any(self.delta[(q, a)] not in self.accepting for a in alphabet):
                raise ValueError(f"accepting state {q} is not absorbing (not a co-safe DFA)")
        object.__setattr__(self, "_traps", self._compute_traps())

    # ---------------------------------------------------------------- running
    def step(self, q: int, label: Iterable[str]) -> int:
        a = frozenset(label)
        try:
            return self.delta[(q, a)]
        except KeyError:
            raise ValueError(f"letter {format_letter(a)} is not in the alphabet") from None

    def start(self, first_label: Iterable[str]) -> int:
        """Automaton state after reading L(s0): the initial room counts."""
        return self.step(self.initial, first_label)

    def run(self, labels: Iterable[Iterable[str]]) -> list[int]:
        """[q_init, q after L(s0), q after L(s1), ...]  (length = len(labels) + 1)."""
        qs = [self.initial]
        for label in labels:
            qs.append(self.step(qs[-1], label))
        return qs

    def accepts(self, labels: Iterable[Iterable[str]]) -> bool:
        return self.run(labels)[-1] in self.accepting

    def is_accepting(self, q: int) -> bool:
        return q in self.accepting

    def is_trap(self, q: int) -> bool:
        """Non-accepting state from which acceptance is unreachable."""
        return q in self._traps

    @property
    def traps(self) -> frozenset[int]:
        return self._traps

    @property
    def num_states(self) -> int:
        return len(self.states)

    # -------------------------------------------------------------- structure
    def _compute_traps(self) -> frozenset[int]:
        # backward reachability from the accepting states
        good = set(self.accepting)
        changed = True
        while changed:
            changed = False
            for q in self.states:
                if q not in good and any(self.delta[(q, a)] in good for a in self.alphabet):
                    good.add(q)
                    changed = True
        return frozenset(q for q in self.states if q not in good)

    def edges(self) -> dict[tuple[int, int], list[Letter]]:
        """Transitions grouped by (source, target), with the letters that take them."""
        out: dict[tuple[int, int], list[Letter]] = {}
        for q in self.states:
            for a in self.alphabet:
                out.setdefault((q, self.delta[(q, a)]), []).append(a)
        return out

    def minimized(self) -> "TaskDFA":
        """Equivalent DFA with unreachable states removed and equivalent states
        merged (Moore partition refinement); states renumbered 0..n-1 in BFS order.
        """
        # 1. reachable states, BFS order (deterministic given the sorted alphabet)
        order, seen, queue = [], {self.initial}, deque([self.initial])
        while queue:
            q = queue.popleft()
            order.append(q)
            for a in self.alphabet:
                r = self.delta[(q, a)]
                if r not in seen:
                    seen.add(r)
                    queue.append(r)

        # 2. Moore refinement: start from {accepting, non-accepting}
        block = {q: int(q in self.accepting) for q in order}
        while True:
            signature = {q: (block[q],) + tuple(block[self.delta[(q, a)]] for a in self.alphabet)
                         for q in order}
            ids: dict[tuple, int] = {}
            new_block = {q: ids.setdefault(signature[q], len(ids)) for q in order}
            if len(ids) == len(set(block.values())):
                break
            block = new_block

        # 3. renumber blocks in BFS order of their first member
        rename: dict[int, int] = {}
        for q in order:
            rename.setdefault(block[q], len(rename))
        new = {q: rename[block[q]] for q in order}
        delta = {(new[q], a): new[self.delta[(q, a)]] for q in order for a in self.alphabet}
        return TaskDFA(
            states=tuple(range(len(rename))),
            initial=new[self.initial],
            accepting=frozenset(new[q] for q in order if q in self.accepting),
            alphabet=self.alphabet,
            delta=delta,
            formula=self.formula,
        )

    # ---------------------------------------------------------------- display
    def edge_labels(self) -> dict[tuple[int, int], str]:
        """Compact, human-readable edge labels:
        'true'  the edge is taken on every letter;
        'else'  the state's largest group, if it covers more than half the alphabet;
        otherwise the letters joined by ' | '."""
        edges = self.edges()
        labels = {}
        for q in self.states:
            out = {r: ls for (src, r), ls in edges.items() if src == q}
            largest = max(out, key=lambda r: len(out[r]))
            for r, letters in out.items():
                if len(letters) == len(self.alphabet):
                    labels[(q, r)] = "true"
                elif r == largest and len(letters) > len(self.alphabet) / 2:
                    labels[(q, r)] = "else"
                else:
                    labels[(q, r)] = " | ".join(format_letter(a) for a in letters)
        return labels

    def to_dot(self, title: str | None = None) -> str:
        title = self.formula if title is None else title
        lines = [
            "digraph DFA {",
            '  rankdir=LR; bgcolor="white"; pad=0.3; nodesep=0.5; ranksep=0.8;',
            '  node [shape=circle, style=filled, fillcolor="#e9eaee", color="#1c1c1f", '
            'fontname="Helvetica", fontsize=14, width=0.6, fixedsize=true];',
            '  edge [fontname="Helvetica", fontsize=11, color="#555555", arrowsize=0.8];',
        ]
        if title:
            esc = title.replace('"', r"\"")
            lines.append(f'  labelloc="t"; fontname="Helvetica"; fontsize=16; label="{esc}\\n ";')
        lines.append('  __start [shape=none, label="", width=0, height=0];')
        for q in self.states:
            attrs = []
            if q in self.accepting:
                attrs += ["shape=doublecircle", 'fillcolor="#ddf2ec"', 'color="#159a76"']
            elif q in self._traps:
                attrs += ['fillcolor="#f6dcd9"', 'color="#cd463c"']
            lines.append(f'  {q} [label="q{q}"{", " if attrs else ""}{", ".join(attrs)}];')
        lines.append(f"  __start -> {self.initial};")
        for (q, r), label in self.edge_labels().items():
            label = label.replace('"', r"\"")
            lines.append(f'  {q} -> {r} [label=" {label} "];')
        lines.append("}")
        return "\n".join(lines)
