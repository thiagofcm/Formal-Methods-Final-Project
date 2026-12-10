"""P2: undiscounted reachability (reward-based, gamma = 1): maximum success probability only."""

from pathlib import Path

import numpy as np
import pytest

from robot_env import RECHARGE, Action, EnvConfig, RobotMDP, State, load_config

pytest.importorskip("spot")
from robot_env.analysis.monte_carlo import EvaluationConfig, evaluate  # noqa: E402
from robot_env.formal.mission import MissionInfeasibleError  # noqa: E402
from robot_env.planners.p1_discounted_reachability import greedy_pairs, plan  # noqa: E402
from robot_env.policies.deterministic import ProductPolicy  # noqa: E402
from robot_env.analysis.exact_metrics import analyze  # noqa: E402
from robot_env.analysis.policy_sets import analyze_optimal_set  # noqa: E402
from robot_env.solvers.occupancy import solve_occupancy_lp, success_coefficients  # noqa: E402
from robot_env.planners.p2_undiscounted_reachability import (  # noqa: E402
    CERT_TOL,
    ReachabilityPlan,
    a2_mask,
)
from robot_env.planners.p2_undiscounted_reachability import plan as plan_reachability  # noqa: E402
from robot_env.planners.p2_undiscounted_reachability import plan_product as plan_reachability_product  # noqa: E402

from test_planning import doomed_config  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def env(rooms, corridors, capacity=10, start="S"):
    return RobotMDP(EnvConfig.from_dict({
        "battery": {"capacity": capacity},
        "initial": {"location": start, "battery": capacity},
        "rooms": rooms,
        "corridors": [{"between": [a, b], "cost": c} for a, b, c in corridors],
    }))


def risky_mdp():
    """S-G: 1 action, fails w.p. 0.03 (cost 20 > capacity). S-M-G: 2 safe actions."""
    return env({"S": {}, "G": {}, "M": {}, "CH": {"charger": True}},  # CH isolated
               [("S", "G", {2: 0.97, 20: 0.03}), ("S", "M", {1: 1.0}), ("M", "G", {1: 1.0})])


def loop_mdp():
    """CH (charger) - A - G, unit costs. Every state can reach G surely, so
    recharging at full battery and CH<->A round trips are value-preserving loops."""
    return env({"CH": {"charger": True}, "A": {}, "G": {}},
               [("CH", "A", {1: 1.0}), ("A", "G", {1: 1.0})], start="CH")


def retry_mdp():
    """CH-X costs 1 or 9 (p .5 each), X-G costs 5. From (X, 1) the robot must go
    back (failing w.p. .5), recharge and retry: from (CH, 10),
    p = .5 + .25 p = 2/3 and E[T] = 2.25 + .25 E[T] = 3."""
    return env({"CH": {"charger": True}, "X": {}, "G": {}},
               [("CH", "X", {1: 0.5, 9: 0.5}), ("X", "G", {5: 1.0})], start="CH")


def all_starts(p):
    for loc in p.product.mdp.locations:
        for b in range(p.product.mdp.capacity + 1):
            x = p.lift(State(loc, b))
            if not p.is_terminal(x):
                yield x


# ------------------------------------------------------------- objectives
def test_risky_shortcut_vs_safe_route():
    mdp = risky_mdp()
    x0_state = State("S", 10)
    p1 = plan("F at_G", mdp, 0.95)
    p2 = plan_reachability("F at_G", mdp)
    x0 = p1.lift(x0_state)
    # P1 (gamma = .95): .97 * .95 = .9215 > .95^2 = .9025 -> risky shortcut
    assert p1.action(x0) == Action.move("G")
    # P2: the safe route, success probability 1, two actions
    assert p2.action(x0) == Action.move("M") and p2.value(x0) == pytest.approx(1.0)
    assert analyze(p2.as_policy(), x0_state, 1.0).expected_actions == pytest.approx(2.0)
    a1, a2 = (analyze(p.as_policy(), x0_state, 1.0) for p in (p1, p2))
    assert a1.success_probability == pytest.approx(0.97) and a2.success_probability == pytest.approx(1.0)
    # P1 switches to the safe route only when gamma > .97
    assert plan("F at_G", mdp, 0.99).action(x0) == Action.move("M")


def test_probability_comes_before_speed():
    """The one-action route is never taken by P2, even though it is the fastest."""
    p2 = plan_reachability("F at_G", risky_mdp())
    for x in all_starts(p2):
        if x.s.location == "S" and x.s.battery >= 2:
            assert p2.action(x) == Action.move("M"), x


def test_equal_probability_routes_are_both_optimal():
    """Both routes succeed surely: P2 has no secondary objective, so both first moves are
    reachability-optimal (A2). The optimal set also contains every detour that keeps enough
    battery to finish surely (S -> X -> S -> ...): expected actions range from 2 to 10 (the
    battery, no reachable charger). The planner's own policy is one certified member."""
    mdp = env({"S": {}, "X": {}, "Y": {}, "M": {}, "G": {}, "CH": {"charger": True}},
              [("S", "X", {1: 1.0}), ("X", "Y", {1: 1.0}), ("Y", "G", {1: 1.0}),
               ("S", "M", {1: 1.0}), ("M", "G", {1: 1.0})])
    p2 = plan_reachability("F at_G", mdp)
    x0 = p2.lift(State("S", 10))
    assert mdp.actions(State("S", 10))[0] == Action.move("X")
    a2, _ = a2_mask(p2)
    c = p2._c
    optimal = {str(c.pair_action[k]) for k in c.pairs_of(c.index[x0]) if a2[k]}
    assert {"move(X)", "move(M)"} <= optimal
    assert p2.value(x0) == pytest.approx(1.0) and p2.action(x0) in (Action.move("X"), Action.move("M"))
    (s,) = analyze_optimal_set(p2, State("S", 10), 0.95).values()
    assert (s.ranges["actions"].lower, s.ranges["actions"].upper) == pytest.approx((2.0, 10.0))


def test_naive_greedy_on_v2_can_loop_forever():
    """Why a ranking extraction is needed: a greedy argmax over V2
    (first maximizer) cycles CH -> A -> CH ... -> recharge -> ..., never reaching G."""
    p2 = plan_reachability("F at_G", loop_mdp())
    c = p2._c
    greedy = greedy_pairs(c, p2._values, 1.0)
    acts = {c.states[i]: c.pair_action[greedy[i]] for i in c.decision}
    a = analyze(ProductPolicy(p2.mission, acts, name="greedy-V2"), State("CH", 10), 1.0)
    assert not a.terminates and a.success_probability == 0.0
    b = analyze(p2.as_policy(), State("CH", 10), 1.0)
    assert b.terminates and b.success_probability == pytest.approx(1.0) and b.expected_actions == 2.0


def test_no_unnecessary_recharge():
    p2 = plan_reachability("F at_G", loop_mdp())
    for x in all_starts(p2):
        if x.s.location == "CH" and x.s.battery >= 2:
            assert p2.action(x) == Action.move("A"), x  # never recharge when not needed
    # (CH, 1) -> A would leave (A, 0), from which G is unreachable: recharging is needed
    for b in (0, 1):
        x = p2.lift(State("CH", b))
        assert p2.action(x) == RECHARGE
        assert analyze(p2.as_policy(), State("CH", b), 1.0).expected_actions == pytest.approx(3.0)
    assert p2.action(p2.lift(State("A", 9))) == Action.move("G")
    a = analyze(p2.as_policy(), State("CH", 10), 1.0)
    assert a.expected_recharges == 0.0


def test_necessary_recharge_is_kept():
    """S-G costs 8: from (S, 5) the only sure way is S -> CH -> recharge -> S -> G."""
    mdp = env({"S": {}, "CH": {"charger": True}, "G": {}},
              [("S", "G", {8: 1.0}), ("S", "CH", {1: 1.0})])
    p2 = plan_reachability("F at_G", mdp)
    x0 = p2.lift(State("S", 5))
    assert p2.value(x0) == pytest.approx(1.0) and p2.action(x0) == Action.move("CH")
    assert p2.action(p2.lift(State("CH", 4))) == RECHARGE
    a = analyze(p2.as_policy(), State("S", 5), 1.0)
    assert a.success_probability == pytest.approx(1.0)
    assert a.expected_actions == pytest.approx(4.0) and a.expected_recharges == pytest.approx(1.0)
    assert p2.action(p2.lift(State("S", 9))) == Action.move("G")


def test_retry_loop_with_fractional_probability():
    p2 = plan_reachability("F at_G", retry_mdp())
    x0 = p2.lift(State("CH", 10))
    assert p2.value(x0) == pytest.approx(2 / 3, abs=1e-12)
    assert p2.action(x0) == Action.move("X")  # recharging at full battery is value-preserving, not chosen
    assert p2.action(p2.lift(State("X", 1))) == Action.move("CH")
    assert p2.action(p2.lift(State("CH", 0))) == RECHARGE
    a = analyze(p2.as_policy(), State("CH", 10), 0.9)
    assert a.terminates and a.success_probability == pytest.approx(2 / 3)
    assert a.expected_actions == pytest.approx(3.0)


@pytest.mark.parametrize("accuracy", [0.3, 1e-3, 1e-10])
def test_certificate_gives_exact_values_for_any_accuracy(accuracy):
    """Value iteration from below stopped early is not an error bound; the
    certificate (with restarts) still yields the exact optimum."""
    p2 = plan_reachability("F at_G", retry_mdp(), accuracy=accuracy)
    assert p2.certificate.certified and p2.certificate.max_bellman_violation <= CERT_TOL
    assert p2.value(p2.lift(State("CH", 10))) == pytest.approx(2 / 3, abs=1e-12)
    assert analyze(p2.as_policy(), State("CH", 10), 1.0).success_probability == pytest.approx(2 / 3, abs=1e-12)
    if accuracy == 0.3:  # stopped far from V2: the first certificate fails, VI restarts
        assert p2.certificate.rounds >= 2


# ------------------------------------------------------------- global properties
@pytest.mark.parametrize("formula", ["F(at_B & F at_D)", "F(at_B & F(at_D & F at_CH))", "!at_C U at_D",
                                     "F at_A & F at_D"])
def test_global_guarantees_four_rooms(formula):
    mdp = RobotMDP(load_config(ROOT / "configs" / "four_rooms.yaml"))
    p1 = plan(formula, mdp, 0.95)
    p2 = plan_reachability_product(p1.product, _compiled=p1._c)
    assert isinstance(p2, ReachabilityPlan) and p2.mission is p1.mission
    pol = p2.as_policy()
    assert pol.is_complete and pol.info["planner"] == "P2"
    # deterministic and reproducible
    again = plan_reachability(formula, mdp)
    assert all(again.action(x) == p2.action(x) for x in p2.policy())
    v = p2._values
    assert np.all((v >= -1e-12) & (v <= 1 + 1e-12))
    for loc in mdp.locations:
        for b in (100, 70, 40, 15):
            x0 = p2.lift(State(loc, b))
            if p2.is_terminal(x0):
                continue
            a = analyze(pol, x0, 1.0)
            assert a.terminates
            assert a.success_probability == pytest.approx(p2.value(x0), abs=1e-9)
            # P2 maximizes the success probability: P1's policy can never do better
            assert analyze(p1.as_policy(), x0, 1.0).success_probability <= p2.value(x0) + 1e-9


def test_verification_report():
    p2 = plan_reachability("F at_G", retry_mdp())
    x0 = p2.lift(State("CH", 10))
    v = p2.verification(x0)
    assert v["planner"] == "P2" and v["certified_optimal"] and v["terminates_everywhere"]
    assert v["max_success_probability_x0"] == pytest.approx(2 / 3)
    assert v["objective"].startswith("undiscounted reachability")
    assert v["max_included_deficit"] <= 1e-10 and v["min_excluded_gap"] > 1e-10
    assert v["states_with_alternatives"] > 0  # e.g. recharging at full battery


# ------------------------------------------------------------- evaluation integration
def test_monte_carlo_and_saved_policy(tmp_path):
    p2 = plan_reachability("F at_G", retry_mdp())
    path = p2.as_policy().save(tmp_path / "p2.json")
    pol = ProductPolicy.load(path)  # no planner
    assert pol == p2.as_policy() and pol.info["gamma"] == 1.0
    s = evaluate(pol, EvaluationConfig("CH", 10, 0.9, episodes=4000, seed=12)).summary
    assert s["policy"] == "P2" and s["truncation_rate_pct"] == 0.0
    assert s["empirical_success_probability"] == pytest.approx(2 / 3, abs=0.025)
    assert s["actions_mean_all"] == pytest.approx(3.0, abs=0.1)
    assert s["empirical_discounted_value"] == pytest.approx(analyze(pol, State("CH", 10), 0.9).discounted_value,
                                                            abs=0.025)


def test_infeasible_start_rejected():
    mdp = RobotMDP(doomed_config())
    p2 = plan_reachability("F at_G", mdp)
    assert p2.value(p2.lift(State("S", 10))) == pytest.approx(0.5)
    with pytest.raises(MissionInfeasibleError, match="impossible"):
        evaluate(p2.as_policy(), EvaluationConfig("M", 1, 1.0, episodes=1))


def test_validation_map_grid_onediag():
    """F at_CH2 from (CH, 100): P1 (gamma .95) takes the risky CH-CH2 diagonal,
    P2 a safe two-action route."""
    mdp = RobotMDP(load_config(ROOT / "configs" / "grid_onediag.yaml"))
    p1 = plan("F at_CH2", mdp, 0.95)
    p2 = plan_reachability_product(p1.product, _compiled=p1._c)
    s = State("CH", 100)
    x0 = p1.lift(s)
    assert p1.action(x0) == Action.move("CH2")
    assert p2.action(x0) in (Action.move("E"), Action.move("G"))
    a1, a2 = analyze(p1.as_policy(), s, 0.95), analyze(p2.as_policy(), s, 0.95)
    assert a1.success_probability == pytest.approx(0.97) and a1.expected_actions == pytest.approx(1.0)
    assert a2.success_probability == pytest.approx(1.0) and a2.expected_actions == pytest.approx(2.0)
    assert a1.discounted_value == pytest.approx(0.97) and a2.discounted_value == pytest.approx(0.95)


@pytest.mark.parametrize("formula,starts", [("F at_CH2", [("CH", 100), ("A", 75), ("B", 25)]),
                                            ("F(at_A & F at_CH)", [("CH2", 25), ("E", 50)])])
def test_v2_matches_independent_occupancy_lp(formula, starts):
    """Independent check (no value iteration): max P(success) over the occupancy measures
    of all terminating policies from x0 (every action allowed) equals the certified V2(x0)."""
    mdp = RobotMDP(load_config(ROOT / "configs" / "grid_onediag.yaml"))
    p2 = plan_reachability(formula, mdp)
    c = p2._c
    for loc, b in starts:
        i0 = c.index[p2.lift(State(loc, b))]
        lp = solve_occupancy_lp(c, i0, np.ones(c.num_pairs, dtype=bool), success_coefficients(c), "max")
        assert lp.objective == pytest.approx(p2._values[i0], abs=1e-9)
