"""P4: energy-optimal discounted reachability (undiscounted occupancy LP over P1's certified A*).

Tie layouts (test-only maps): from (S, 20), mission F at_G, two two-step routes
with identical discounted reachability but different energy:
    via X: S-X then X-G, costs 5 each      (listed first: P1's tie-break picks X)
    via Y: S-Y then Y-G, costs 2 each
In the stochastic variant the first corridor of either route costs 30 w.p. 0.5,
which exceeds the battery (20): V = gamma^2 * 0.5 for both routes, and a failed
attempt draws the whole remaining battery (min(30, 20) = 20).
    P1 energy = 0.5 (5 + 5) + 0.5 * 20 = 15,   P4 energy = 0.5 (2 + 2) + 0.5 * 20 = 12.
"""

from pathlib import Path

import numpy as np
import pytest

from robot_env import Action, EnvConfig, RobotMDP, State, load_config

pytest.importorskip("spot")
pytest.importorskip("scipy")
from robot_env.planners.p4_energy_discounted_reachability import (  # noqa: E402
    EnergyPlan,
    plan_energy,
    plan_energy_from,
)
from robot_env.analysis.monte_carlo import EvaluationConfig, evaluate  # noqa: E402
from robot_env.formal.mission import MissionInfeasibleError  # noqa: E402
from robot_env.planners.p1_discounted_reachability import certified_a_star, plan  # noqa: E402
from robot_env.solvers.occupancy import normalize_occupancy as normalize  # noqa: E402
from robot_env.planners.base import policy_energy  # noqa: E402
from robot_env.analysis.exact_metrics import analyze  # noqa: E402

from test_planning import detour_config, doomed_config  # noqa: E402

CONFIG = Path(__file__).resolve().parents[1] / "configs" / "four_rooms.yaml"
GAMMA = 0.95


def tie_config(stochastic: bool) -> EnvConfig:
    first = (lambda c: {c: 0.5, 30: 0.5}) if stochastic else (lambda c: {c: 1.0})
    return EnvConfig.from_dict({
        "battery": {"capacity": 20},
        "initial": {"location": "S", "battery": 20},
        "rooms": {"S": {}, "X": {}, "Y": {}, "G": {}, "CH": {"charger": True}},  # CH isolated
        "corridors": [
            {"between": ["S", "X"], "cost": first(5)},
            {"between": ["X", "G"], "cost": {5: 1.0}},
            {"between": ["S", "Y"], "cost": first(2)},
            {"between": ["Y", "G"], "cost": {2: 1.0}},
        ],
    })


@pytest.fixture(scope="module")
def four_rooms():
    return RobotMDP(load_config(CONFIG))


def both(mdp, formula, start, gamma=GAMMA):
    p1 = plan(formula, mdp, gamma)
    return p1, plan_energy_from(p1, start)


# --------------------------------------------------------------- tie layouts
def test_deterministic_tie_prefers_cheaper_route():
    p1, p4 = both(RobotMDP(tie_config(False)), "F at_G", State("S", 20))
    x0 = p1.lift(State("S", 20))
    assert p1.q_values(x0)[Action.move("X")] == p1.q_values(x0)[Action.move("Y")]
    assert p1.action(x0) == Action.move("X") and p4.action(x0) == Action.move("Y")
    assert p4.policy_value(x0) == p1.policy_value(x0) == pytest.approx(GAMMA)  # 2 actions: gamma^1
    assert policy_energy(p1, x0).expected_energy == 10
    assert p4.energy.expected_energy == pytest.approx(4) and p4.reference_energy.expected_energy == 10
    lp = p4.lp
    assert lp.objective == pytest.approx(4) and lp.split_states == 0 and lp.occupied_states == 2
    assert lp.occupancy == pytest.approx({(x0, Action.move("Y")): 1.0,
                                          (p1.lift(State("Y", 18)), Action.move("G")): 1.0})


def test_stochastic_tie_preserves_reachability_and_saves_energy():
    mdp = RobotMDP(tie_config(True))
    p1, p4 = both(mdp, "F at_G", State("S", 20))
    x0 = p1.lift(State("S", 20))
    v = GAMMA * 0.5
    assert 0.0 < v < 1.0
    assert p1.policy_value(x0) == pytest.approx(v) and p4.policy_value(x0) == pytest.approx(v)
    assert p1.action(x0) == Action.move("X") and p4.action(x0) == Action.move("Y")
    assert p4.reference_energy.expected_energy == pytest.approx(15)
    assert p4.energy.expected_energy == pytest.approx(12) == p4.lp.objective

    # Monte Carlo with the same seed: both policies draw the same random numbers
    # (same first-corridor outcome per episode), so successes coincide exactly.
    cfg = dict(initial_location="S", initial_battery=20, gamma=GAMMA, episodes=2000, seed=7)
    e1 = evaluate(p1.as_policy(), EvaluationConfig(**cfg))
    e4 = evaluate(p4.as_policy(), EvaluationConfig(**cfg))
    assert [r.outcome for r in e1.episodes] == [r.outcome for r in e4.episodes]
    s1, s4 = e1.summary, e4.summary
    assert s1["policy"] == "P1" and s4["policy"] == "P4"
    assert s1["empirical_discounted_value"] == s4["empirical_discounted_value"]
    assert s1["empirical_discounted_value"] == pytest.approx(v, abs=0.03)
    assert s1["energy_mean_all"] == pytest.approx(15, abs=0.6)
    assert s4["energy_mean_all"] == pytest.approx(12, abs=0.6)
    assert s4["energy_mean_success"] == 4 and s1["energy_mean_success"] == 10
    # exact predictions come from the planner-independent analysis, not the evaluator
    a1, a4 = (analyze(p.as_policy(), State("S", 20), GAMMA) for p in (p1, p4))
    assert a4.expected_energy == pytest.approx(12) and a1.expected_energy == pytest.approx(15)
    assert a1.discounted_value == pytest.approx(v) and a4.discounted_value == pytest.approx(v)


# --------------------------------------------------------------- A* and policy
def test_a_star_excludes_suboptimal_actions():
    """Detour layout, gamma = 0.95: only move(M) is optimal at (S, 10)."""
    p1, p4 = both(RobotMDP(detour_config()), "F at_G", State("S", 10))
    x0 = p1.lift(State("S", 10))
    mask, info = certified_a_star(p1)
    assert (mask == p4.a_star).all()          # P4 uses P1's certified A*, unchanged
    c = p1._c
    a_star = {c.pair_action[k] for k in c.pairs_of(c.index[x0]) if mask[k]}
    assert a_star == {Action.move("M")} and info.tolerance < 1e-9 and info.separated
    assert p4.action(x0) == p1.action(x0) == Action.move("M")
    assert p4.energy.expected_energy == pytest.approx(2.8)


def test_policy_is_deterministic_and_in_a_star(four_rooms):
    p1, p4 = both(four_rooms, "F(at_B & F(at_D & F at_CH))", State("A", 100))
    mask, _ = certified_a_star(p1)
    c = p1._c
    pol = p4.policy()
    nonterminal = [x for x in p4.product.states() if not p4.is_terminal(x)]
    assert set(pol) == set(nonterminal)  # exactly one action per nonterminal state
    for x in nonterminal:
        (k,) = [k for k in c.pairs_of(c.index[x]) if c.pair_action[k] == pol[x]]
        assert mask[k]
    assert p4.check.max_gap <= p4.check.allowed_gap


def test_policy_is_the_normalized_occupation_measure():
    """pi*(a|s) = d*(s,a) / sum_a' d*(s,a') on occupied states; the plan follows it there."""
    mdp = RobotMDP(tie_config(True))
    p1, p4 = both(mdp, "F at_G", State("S", 20))
    c = p4._c
    occupied = {x for x, _ in p4.lp.occupancy}
    totals = {x: sum(d for (y, _), d in p4.lp.occupancy.items() if y == x) for x in occupied}
    for (x, a), d in p4.lp.occupancy.items():
        k = next(k for k in c.pairs_of(c.index[x]) if c.pair_action[k] == a)
        assert p4.pi[k] == pytest.approx(d / totals[x])
        assert p4.action(x) == a                           # deterministic: one action per occupied state
    assert set(np.flatnonzero(p4.pi > 0)) <= set(np.flatnonzero(p4.a_star))
    for x in occupied:
        assert sum(p4.pi[k] for k in c.pairs_of(c.index[x])) == pytest.approx(1.0)
    # normalize: a split flow gives a randomized distribution, an empty state none
    flow = np.zeros(c.num_pairs)
    i0 = c.index[p1.lift(State("S", 20))]
    ks = list(c.pairs_of(i0))
    flow[ks[0]], flow[ks[1]] = 0.25, 0.75
    pi = normalize(c, flow)
    assert pi[ks[0]] == pytest.approx(0.25) and pi[ks[1]] == pytest.approx(0.75) and pi.sum() == pytest.approx(1)


@pytest.mark.parametrize("formula", ["F(at_B & F at_D)", "F(at_B & F(at_D & F at_CH))"])
def test_four_rooms_p4_matches_p1(four_rooms, formula):
    """No A* ties on this map: P4 reproduces P1 (expected, see README)."""
    p1, p4 = both(four_rooms, formula, State("A", 100))
    x0 = p1.lift(State("A", 100))
    assert p4.policy_value(x0) == pytest.approx(p1.policy_value(x0), abs=1e-12)
    assert p4.energy.terminates and p4.reference_energy.terminates
    assert p4.energy.expected_energy == pytest.approx(p4.reference_energy.expected_energy)
    assert p4.lp.objective == pytest.approx(p4.energy.expected_energy)
    for x in p1.policy_reachable(x0):
        assert p4.action(x) == p1.action(x)


def test_values_are_p1s(four_rooms):
    p1, p4 = both(four_rooms, "F(at_B & F at_D)", State("C", 60))
    assert isinstance(p4, EnergyPlan) and p4.reference is p1
    assert p4.values() == p1.values() and p4.vi is p1.vi
    assert p4.initial_state == p1.lift(State("C", 60))


# --------------------------------------------------------------- edge cases
def test_infeasible_initial_state_rejected(four_rooms):
    with pytest.raises(MissionInfeasibleError, match="impossible"):
        plan_energy("F at_G", RobotMDP(doomed_config()), GAMMA, State("M", 1))
    with pytest.raises(MissionInfeasibleError, match="trap"):
        plan_energy("!at_C U at_D", four_rooms, GAMMA, State("C", 100))


def test_initially_successful(four_rooms):
    p4 = plan_energy("F at_A", four_rooms, GAMMA, State("A", 30))
    assert p4.energy.expected_energy == 0.0 and p4.lp.variables == 0
    assert p4.action(p4.lift(State("A", 30))) is None


def test_mission_impossible_mid_run_has_no_flow():
    """States where the mission became impossible are terminal: no LP row."""
    p1, p4 = both(RobotMDP(doomed_config()), "F at_G", State("S", 10), gamma=0.9)
    doomed = p1.lift(State("M", 1))
    assert all(x != doomed for x, _ in p4.lp.occupancy)
    assert p4.energy.expected_energy == pytest.approx(0.5 * 3 + 0.5 * 9)


def test_reference_must_be_p1(four_rooms):
    p1, p4 = both(four_rooms, "F(at_B & F at_D)", State("A", 100))
    with pytest.raises(ValueError, match="P1"):
        plan_energy_from(p4, State("A", 100))
