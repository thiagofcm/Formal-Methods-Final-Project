"""Task automata: hand-written TaskDFA checks and Spot-translated co-safe LTL.

Label traces are produced with the MDP's own labeling function, mdp.labels(),
from sequences of rooms ("FAIL" stands for the absorbing FAILURE state).
"""

from pathlib import Path

import pytest

from robot_env import FAILURE, RECHARGE, Action, RobotEnv, RobotMDP, State, load_config
from robot_env.formal.automaton import TaskDFA, letter
from robot_env.environment.rollout import ScriptedPolicy, run_episode

CONFIG = Path(__file__).resolve().parents[1] / "configs" / "four_rooms.yaml"
MISSION = "F(at_B & F at_D)"


@pytest.fixture(scope="module")
def mdp():
    return RobotMDP(load_config(CONFIG))


@pytest.fixture(scope="module")
def alphabet(mdp):
    return {mdp.labels(s) for s in mdp.states()}


def labels(mdp, *rooms):
    return [mdp.labels(FAILURE if r == "FAIL" else State(r, 50)) for r in rooms]


# --------------------------------------------------------------- TaskDFA alone
def manual_mission_dfa(alphabet):
    """The 3-state automaton for F(at_B & F at_D), written by hand."""
    delta = {}
    for a in alphabet:
        delta[(0, a)] = 1 if "at_B" in a else 0
        delta[(1, a)] = 2 if "at_D" in a else 1
        delta[(2, a)] = 2
    return TaskDFA(states=(0, 1, 2), initial=0, accepting={2}, alphabet=tuple(alphabet), delta=delta)


def test_manual_dfa(mdp, alphabet):
    dfa = manual_mission_dfa(alphabet)
    assert dfa.run(labels(mdp, "A", "B", "D")) == [0, 0, 1, 2]
    assert dfa.accepts(labels(mdp, "A", "B", "D"))
    assert not dfa.accepts(labels(mdp, "D", "B"))
    assert dfa.start(mdp.labels(State("B", 10))) == 1  # the initial room counts
    with pytest.raises(ValueError):
        dfa.step(0, letter("at_E"))


def test_manual_dfa_validation(alphabet):
    dfa = manual_mission_dfa(alphabet)
    delta = dict(dfa.delta)
    delta.pop((1, letter("at_D")))
    with pytest.raises(ValueError, match="incomplete"):
        TaskDFA((0, 1, 2), 0, {2}, tuple(alphabet), delta)
    with pytest.raises(ValueError, match="initial"):
        TaskDFA((0, 1, 2), 7, {2}, tuple(alphabet), dfa.delta)
    leaky = dict(dfa.delta)
    leaky[(2, letter("at_A"))] = 0  # accepting state that can be left
    with pytest.raises(ValueError, match="absorbing"):
        TaskDFA((0, 1, 2), 0, {2}, tuple(alphabet), leaky)


def test_minimize_merges_duplicates(alphabet):
    # Two copies of the "waiting for B" state; minimization must merge them.
    delta = {}
    for a in alphabet:
        delta[(0, a)] = 2 if "at_B" in a else 1
        delta[(1, a)] = 2 if "at_B" in a else 0
        delta[(2, a)] = 2
    dfa = TaskDFA((0, 1, 2), 0, {2}, tuple(alphabet), delta).minimized()
    assert dfa.num_states == 2 and dfa.accepting == {1}


# ------------------------------------------------------------- LTL translation
try:
    from robot_env.formal.ltl import NotCoSafeError, is_cosafe, ltl_class, ltl_to_dfa
    HAS_SPOT = True
except ImportError:
    HAS_SPOT = False
needs_spot = pytest.mark.skipif(not HAS_SPOT, reason="Spot is not installed (conda-forge: spot)")


@pytest.fixture(scope="module")
def mission(alphabet):
    return ltl_to_dfa(MISSION, alphabet)


@needs_spot
def test_mission_matches_manual_dfa(mission, alphabet):
    manual = manual_mission_dfa(alphabet).minimized()
    assert mission.num_states == 3
    assert mission.initial == manual.initial and mission.accepting == manual.accepting
    assert dict(mission.delta) == dict(manual.delta)


@needs_spot
@pytest.mark.parametrize(
    "rooms, final_q, accepted",
    [
        (["A", "B", "D"], 2, True),                    # direct success
        (["A", "D", "C", "A"], 0, False),              # D only, never B
        (["D", "B", "CH"], 1, False),                  # D before B does not count
        (["D", "B", "D"], 2, True),                    # ... but D after B does
        (["B", "A", "B", "CH", "B", "D"], 2, True),    # repeated B visits
        (["A", "B", "CH", "CH", "C", "D"], 2, True),   # charging-station detours
        (["B", "D", "A", "CH", "C"], 2, True),         # accepting state is absorbing
        (["B", "D"], 2, True),                         # initial room counts
        (["B"], 1, False),                             # collected, not delivered
        ([], 0, False),                                # empty trace
        (["A", "B", "FAIL", "FAIL"], 1, False),        # failure before delivery
        (["B", "D", "FAIL"], 2, True),                 # failure after delivery
    ],
)
@needs_spot
def test_mission_traces(mdp, mission, rooms, final_q, accepted):
    trace = labels(mdp, *rooms)
    assert mission.run(trace)[-1] == final_q
    assert mission.accepts(trace) is accepted


# (formula, number of states, accepted room sequences, rejected room sequences)
FORMULAS = [
    ("F at_B & F at_D", 4,                       # conjunction, either order
     [["B", "D"], ["D", "CH", "B"]], [["B", "A"], ["D", "C"]]),
    ("F at_B | F at_C", 2,                       # disjunction
     [["A", "B"], ["C"]], [["A", "CH", "D"]]),
    ("!at_C U at_D", 3,                          # reach D while avoiding C
     [["A", "B", "D"], ["D", "C"]], [["A", "C", "D"], ["A", "B"]]),
    ("(!at_D U at_B) & F at_D", 4,               # no D before B
     [["A", "B", "D"]], [["D", "B", "D"], ["A", "B"]]),
    ("F(at_B & F(at_D & F at_CH))", 4,           # three-step sequence
     [["B", "D", "CH"], ["B", "CH", "D", "B", "CH"]], [["B", "CH", "D"], ["D", "B", "CH"]]),
    ("F(at_B & X at_CH)", 3,                     # B immediately followed by CH
     [["B", "CH"], ["B", "A", "B", "CH"]], [["B", "A", "CH"], ["B"]]),
    ("at_A & X at_B", 4,                         # constraint on the first two labels
     [["A", "B", "C"]], [["B", "A"], ["A", "C", "B"]]),
]


@needs_spot
@pytest.mark.parametrize("formula, n_states, good, bad", FORMULAS)
@needs_spot
def test_formulas(mdp, alphabet, formula, n_states, good, bad):
    dfa = ltl_to_dfa(formula, alphabet)
    assert dfa.num_states == n_states
    for rooms in good:
        assert dfa.accepts(labels(mdp, *rooms)), rooms
    for rooms in bad:
        assert not dfa.accepts(labels(mdp, *rooms)), rooms


@needs_spot
def test_trap_states(mdp, alphabet):
    dfa = ltl_to_dfa("!at_C U at_D", alphabet)
    q = dfa.run(labels(mdp, "A", "C"))[-1]
    assert dfa.is_trap(q)
    assert dfa.run(labels(mdp, "A", "C", "D"))[-1] == q  # cannot recover


@needs_spot
def test_alphabet_restriction(alphabet):
    # at_B and at_D never hold together in this MDP: the task is impossible,
    # and the minimized DFA is a single rejecting trap.
    dfa = ltl_to_dfa("F(at_B & at_D)", alphabet)
    assert dfa.num_states == 1 and not dfa.accepting and dfa.is_trap(dfa.initial)


@needs_spot
@pytest.mark.parametrize(
    "formula, cls",
    [("G !failed", "safety"), ("G F at_B", "recurrence"),
     ("F G at_D", "persistence"), ("G(at_A -> F at_B)", "recurrence")],
)
@needs_spot
def test_rejects_non_cosafe(alphabet, formula, cls):
    assert not is_cosafe(formula) and ltl_class(formula) == cls
    with pytest.raises(NotCoSafeError):
        ltl_to_dfa(formula, alphabet)


@needs_spot
def test_rejects_bad_input(alphabet):
    with pytest.raises(ValueError, match="unknown atomic proposition"):
        ltl_to_dfa("F at_E", alphabet)
    with pytest.raises(ValueError, match="cannot parse"):
        ltl_to_dfa("F(at_B &", alphabet)


@needs_spot
def test_with_simulated_trajectory(mdp, mission):
    """Labels of a real env trajectory drive the automaton (no product MDP)."""
    env = RobotEnv(mdp, seed=0)
    path = [Action.move("B"), Action.move("CH"), RECHARGE, Action.move("B"), Action.move("D")]
    traj = run_episode(env, ScriptedPolicy(path), initial_state=State("A", 100), seed=0)
    states = [traj.initial_state] + [r.next_state for r in traj.records]
    qs = mission.run(mdp.labels(s) for s in states)
    assert qs == [0, 0, 1, 1, 1, 1, 2]
