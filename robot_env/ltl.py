"""Co-safe LTL -> TaskDFA, using Spot (https://spot.lre.epita.fr).

This is the only module that imports Spot. Procedure:

1. Parse the formula and check its atomic propositions against the alphabet.
2. Check co-safety: Spot's Manna-Pnueli class must be 'G' (guarantee) or
   'B' (bottom: both safety and guarantee). Anything else (safety such as
   G !failed, recurrence such as G F at_B, ...) is rejected.
3. Translate to a deterministic, complete automaton with state-based Buchi
   acceptance. For guarantee formulas Spot returns a terminal automaton:
   once a run enters an accepting SCC it can never leave it, so the states
   of the accepting SCCs are exactly the "good prefix" states of a DFA.
   (Buchi marks on transient states are ignored.) Both facts are checked.
4. Restrict to the given alphabet: Spot's edges carry Boolean conditions over
   the propositions; each condition is evaluated on every letter that can
   actually occur (e.g. the 6 label sets of the robot MDP).
5. Minimize over that alphabet (mutually exclusive labels can make states
   unreachable or equivalent) and renumber states 0..n-1.
"""

from __future__ import annotations

from typing import Iterable

import buddy
import spot

from .automaton import Letter, TaskDFA

COSAFE_CLASSES = {"G": "guarantee", "B": "bottom (safety and guarantee)"}
CLASS_NAMES = {
    "B": "bottom", "G": "guarantee", "S": "safety", "O": "obligation",
    "P": "persistence", "R": "recurrence", "T": "reactivity",
}


class NotCoSafeError(ValueError):
    """The formula is not co-safe, so no DFA of good prefixes exists."""


def parse(formula: str) -> spot.formula:
    try:
        return spot.formula(formula)
    except Exception as exc:  # Spot raises spot.parse_error
        raise ValueError(f"cannot parse LTL formula {formula!r}:\n{exc}") from None


def propositions(formula: str) -> set[str]:
    return {str(ap) for ap in spot.atomic_prop_collect(parse(formula))}


def ltl_class(formula: str) -> str:
    """Manna-Pnueli class of the formula, e.g. 'guarantee', 'safety', 'recurrence'."""
    return CLASS_NAMES[spot.mp_class(parse(formula))]


def is_cosafe(formula: str) -> bool:
    return spot.mp_class(parse(formula)) in COSAFE_CLASSES


def ltl_to_dfa(formula: str, alphabet: Iterable[Iterable[str]]) -> TaskDFA:
    """Translate a co-safe LTL formula into a minimal TaskDFA over `alphabet`.

    `alphabet` is the set of letters (label sets) that can occur, e.g.
    {mdp.labels(s) for s in mdp.states()}.
    """
    f = parse(formula)
    letters: list[Letter] = sorted({frozenset(a) for a in alphabet}, key=lambda a: (len(a), sorted(a)))
    known = set().union(*letters) if letters else set()

    unknown = {str(ap) for ap in spot.atomic_prop_collect(f)} - known
    if unknown:
        raise ValueError(f"unknown atomic proposition(s) {sorted(unknown)}; known: {sorted(known)}")

    cls = spot.mp_class(f)
    if cls not in COSAFE_CLASSES:
        raise NotCoSafeError(
            f"{formula!r} is a {CLASS_NAMES[cls]} formula, not co-safe (guarantee); "
            "it cannot be represented by a DFA of good prefixes"
        )

    aut = spot.translate(f, "deterministic", "complete", "sbacc", "Buchi")
    if not (spot.is_deterministic(aut) and spot.is_complete(aut)):
        raise RuntimeError("Spot did not return a deterministic complete automaton")
    # Good-prefix states = states in accepting SCCs. Buchi marks on transient
    # states (visited at most once) are irrelevant and must be ignored: e.g.
    # for "at_A" Spot marks the initial state, which is not yet a good prefix.
    if not spot.is_terminal_automaton(aut):
        raise RuntimeError("Spot's automaton is not terminal; cannot read it as a DFA")
    si = spot.scc_info(aut)
    accepting = {q for q in range(aut.num_states()) if si.is_accepting_scc(si.scc_of(q))}
    for q in accepting:
        if any(e.dst not in accepting for e in aut.out(q)):
            raise RuntimeError("accepting states are not absorbing; cannot read it as a DFA")

    # Evaluate every edge condition (a BDD) on every letter.
    bdd_dict = aut.get_dict()
    var = {str(ap): bdd_dict.varnum(ap) for ap in aut.ap()}

    def as_bdd(a: Letter):
        b = buddy.bddtrue
        for ap, v in var.items():
            b &= buddy.bdd_ithvar(v) if ap in a else buddy.bdd_nithvar(v)
        return b

    delta = {}
    for q in range(aut.num_states()):
        for a in letters:
            a_bdd = as_bdd(a)
            succ = [e.dst for e in aut.out(q) if (e.cond & a_bdd) != buddy.bddfalse]
            if len(succ) != 1:
                raise RuntimeError(f"state {q} has {len(succ)} successors on {sorted(a)}")
            delta[(q, a)] = succ[0]

    dfa = TaskDFA(
        states=tuple(range(aut.num_states())),
        initial=aut.get_init_state_number(),
        accepting=frozenset(accepting),
        alphabet=tuple(letters),
        delta=delta,
        formula=formula.strip(),  # as written by the user
    )
    return dfa.minimized()
