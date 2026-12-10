"""Product MDP M x A: structure, dynamics, and classification.

Automaton numbering for the mission F(at_B & F at_D) (checked in
test_automaton.py): q0 = not collected, q1 = collected, q2 = delivered (accepting).
"""

from pathlib import Path

import pytest

from robot_env import FAILURE, RECHARGE, Action, RobotMDP, State, load_config
from robot_env.formal.automaton import TaskDFA, letter
from robot_env.formal.product_mdp import ProductMDP, ProductOutcome, ProductState

pytest.importorskip("spot")
from robot_env.formal.ltl import ltl_to_dfa  # noqa: E402

CONFIG = Path(__file__).resolve().parents[1] / "configs" / "four_rooms.yaml"
MISSION = "F(at_B & F at_D)"
FORMULAS = [
    MISSION,
    "F at_B & F at_D",
    "!at_C U at_D",
    "F(at_B & X at_CH)",
    "!failed U at_D",
    "F(at_B & at_D)",
]


@pytest.fixture(scope="module")
def mdp():
    return RobotMDP(load_config(CONFIG))


@pytest.fixture(scope="module")
def alphabet(mdp):
    return {mdp.labels(s) for s in mdp.states()}


@pytest.fixture(scope="module")
def build(mdp, alphabet):
    cache = {}

    def _build(formula):
        if formula not in cache:
            cache[formula] = ProductMDP(mdp, ltl_to_dfa(formula, alphabet))
        return cache[formula]

    return _build


@pytest.fixture(scope="module")
def mission(build):
    return build(MISSION)


def P(loc, battery, q):
    return ProductState(State(loc, battery), q)


# ------------------------------------------------------------ hand-computed
def test_hand_computed_move_progress(mission):
    """<(A,100), q0> --move(B)-->  A-B costs {13: 0.6, 38: 0.4}; at_B advances q0 -> q1."""
    assert mission.transitions(P("A", 100, 0), Action.move("B")) == (
        ProductOutcome(0.6, P("B", 87, 1), 13),
        ProductOutcome(0.4, P("B", 62, 1), 38),
    )


def test_hand_computed_accept_or_fail(mission):
    """<(B,30), q1> --move(D)-->  B-D costs {25: 0.5, 50: 0.5}.
    cost 25: arrive at D with 5, at_D advances q1 -> q2 (accepting);
    cost 50 > 30: FAILURE, the DFA reads {failed} and stays in q1."""
    outs = mission.transitions(P("B", 30, 1), Action.move("D"))
    assert outs == (
        ProductOutcome(0.5, P("D", 5, 2), 25),
        ProductOutcome(0.5, ProductState(FAILURE, 1), 50),
    )
    assert mission.is_accepting(outs[0].next_state) and not mission.is_failure(outs[0].next_state)
    assert mission.is_failure(outs[1].next_state) and not mission.is_accepting(outs[1].next_state)


def test_hand_computed_recharge(mission):
    """<(CH,10), q1> --recharge--> <(CH,100), q1> with probability 1, cost 0."""
    assert mission.transitions(P("CH", 10, 1), RECHARGE) == (ProductOutcome(1.0, P("CH", 100, 1), 0),)


def test_exact_zero_arrival(mission):
    """<(A,13), q0> --move(B)-->  cost 13 = battery: arrive with 0 (allowed); cost 38: FAILURE."""
    assert mission.successor_distribution(P("A", 13, 0), Action.move("B")) == pytest.approx(
        {P("B", 0, 1): 0.6, ProductState(FAILURE, 0): 0.4}
    )


# ------------------------------------------------------------ state space
@pytest.mark.parametrize("formula", FORMULAS)
def test_state_space(build, mdp, formula):
    prod = build(formula)
    states = list(prod.states())
    assert len(states) == len(set(states)) == prod.num_states == mdp.num_states * prod.dfa.num_states
    reachable = prod.reachable_states()
    assert prod.initial_state in reachable and reachable <= set(states)


def test_state_space_sizes(build):
    assert build(MISSION).num_states == 506 * 3
    assert build("F at_B & F at_D").num_states == 506 * 4


# ------------------------------------------------------------ initial states
def test_initial_state(build, mission):
    assert mission.initial_state == P("A", 100, 0)          # config start: A, full battery
    assert mission.lift(State("B", 50)) == P("B", 50, 1)    # starting in B counts as collected
    assert mission.lift(State("D", 50)) == P("D", 50, 0)    # D before B does not count


def test_initial_state_can_be_accepting(mdp, alphabet):
    prod = ProductMDP(mdp, ltl_to_dfa("F at_B | F at_C", alphabet))
    assert prod.is_accepting(prod.lift(State("C", 40)))


def test_new_mission_from_current_state(mdp, alphabet, mission):
    """After delivery the robot stays where it is; a new mission is a new product
    lifted from the current physical state."""
    done = P("D", 5, 2)
    assert mission.is_accepting(done)
    current = done.s
    nxt = ProductMDP(mdp, ltl_to_dfa("F at_CH", alphabet))
    x0 = nxt.lift(current)
    assert x0.s == current and not nxt.is_accepting(x0)


# ------------------------------------------------------------ actions
@pytest.mark.parametrize("formula", FORMULAS)
def test_actions_are_the_mdps(build, mdp, formula):
    prod = build(formula)
    for x in prod.states():
        assert prod.actions(x) == mdp.actions(x.s)
    for x in prod.failure_states():
        assert prod.actions(x) == ()


def test_actions_kept_after_acceptance(mission):
    x = P("D", 60, 2)
    assert mission.is_accepting(x)
    assert set(mission.actions(x)) == {Action.move("B"), Action.move("C")}


# ------------------------------------------------------------ transitions
@pytest.mark.parametrize("formula", FORMULAS)
def test_transitions_match_mdp_and_dfa(build, mdp, formula):
    """Every product outcome = one physical outcome (same probability, next
    physical state and cost) with q' = delta(q, L(s'))."""
    prod = build(formula)
    for x in prod.states():
        for a in prod.actions(x):
            outs = prod.transitions(x, a)
            phys = mdp.transitions(x.s, a)
            assert len(outs) == len(phys)
            assert sum(o.probability for o in outs) == pytest.approx(1.0)
            for o, p in zip(outs, phys):
                assert o.probability == p.probability and o.cost == p.cost
                assert o.next_state.s == p.next_state
                assert o.next_state.q == prod.dfa.step(x.q, mdp.labels(p.next_state))


@pytest.mark.parametrize("formula", FORMULAS)
def test_recharge_keeps_q(build, formula):
    """Recharging fills the battery; the DFA reads at_CH again (the robot stays
    at CH), which can only advance q when the formula is about CH itself."""
    prod = build(formula)
    for q in prod.dfa.states:
        (o,) = prod.transitions(P("CH", 17, q), RECHARGE)
        assert o.next_state.s == State("CH", 100) and o.probability == 1.0 and o.cost == 0
        assert o.next_state.q == prod.dfa.step(q, {"at_CH"})
        if "at_CH" not in formula:
            assert o.next_state.q == q


def test_next_operator_progression(build):
    prod = build("F(at_B & X at_CH)")
    x = prod.lift(State("B", 50))
    assert all(prod.is_accepting(o.next_state) for o in prod.transitions(x, Action.move("CH")))
    assert all(o.next_state.q == prod.dfa.initial for o in prod.transitions(x, Action.move("A")))


def test_automaton_progression_along_a_path(mission):
    x = mission.initial_state  # <(A,100), q0>
    qs = [x.q]
    for a in [Action.move("C"), Action.move("CH"), Action.move("B"), Action.move("D")]:
        x = mission.transitions(x, a)[0].next_state  # follow the first (cheapest) outcome
        qs.append(x.q)
    assert qs == [0, 0, 0, 1, 2]
    assert x.s == State("D", 100 - 20 - 13 - 10 - 25)


# ------------------------------------------------------------ failure
def test_failure_keeps_progress(mission):
    out = mission.successor_distribution(P("D", 5, 1), Action.move("C"))
    assert out == {ProductState(FAILURE, 1): 1.0}  # costs 15 / 63 both exceed 5


def test_failure_can_trap_when_formula_mentions_it(build):
    prod = build("!failed U at_D")
    x = prod.lift(State("A", 5))
    (y,) = prod.successor_distribution(x, Action.move("B"))
    assert prod.is_failure(y) and prod.is_trap(y) and not prod.is_accepting(y)


def test_failure_after_acceptance(mission):
    """Faithful product: acting after delivery can still fail. The state is both
    a failure and accepting; execution would have stopped at acceptance."""
    x = P("D", 5, 2)
    (y,) = mission.successor_distribution(x, Action.move("B"))
    assert y == ProductState(FAILURE, 2)
    assert mission.is_failure(y) and mission.is_accepting(y) and mission.is_terminal(y)
    assert y in mission.reachable_states()


# ------------------------------------------------------------ classification
def test_classification_mission(mission, mdp):
    acc, traps, fails = mission.accepting_states(), mission.trap_states(), mission.failure_states()
    assert acc == {ProductState(s, 2) for s in mdp.states()}
    assert traps == set()
    assert fails == {ProductState(FAILURE, q) for q in (0, 1, 2)}
    assert not mission.is_terminal(P("B", 50, 1))


def test_classification_with_traps(build, mdp):
    prod = build("!at_C U at_D")
    trap_q = prod.dfa.run([mdp.labels(State("C", 1))])[-1]
    assert prod.dfa.is_trap(trap_q)
    assert prod.trap_states() == {ProductState(s, trap_q) for s in mdp.states()}
    # entering C traps the mission but is not a physical failure
    x = prod.lift(State("A", 100))
    y = prod.transitions(x, Action.move("C"))[0].next_state
    assert prod.is_trap(y) and not prod.is_failure(y) and prod.is_terminal(y)


def test_impossible_task(build):
    prod = build("F(at_B & at_D)")  # at_B and at_D never hold together
    assert prod.dfa.num_states == 1
    assert not prod.accepting_states() and prod.is_trap(prod.initial_state)


def test_incompatible_dfa_rejected(mdp):
    small = [letter("at_A"), letter("at_B")]
    delta = {(0, a): 0 for a in small}
    with pytest.raises(ValueError, match="does not cover"):
        ProductMDP(mdp, TaskDFA((0,), 0, set(), tuple(small), delta))
