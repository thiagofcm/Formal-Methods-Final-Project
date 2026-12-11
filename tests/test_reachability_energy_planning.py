"""P3: maximum undiscounted reachability, then minimum expected energy."""

import itertools
from pathlib import Path

import numpy as np
import pytest

from robot_env import RECHARGE, Action, RobotMDP, State, load_config

pytest.importorskip("spot")
from robot_env.analysis.monte_carlo import EvaluationConfig, evaluate  # noqa: E402
from robot_env.formal.mission import MissionInfeasibleError  # noqa: E402
from robot_env.solvers.occupancy import lp_states  # noqa: E402
from robot_env.planners.p1_discounted_reachability import plan  # noqa: E402
from robot_env.policies.deterministic import ProductPolicy  # noqa: E402
from robot_env.analysis.exact_metrics import analyze  # noqa: E402
from robot_env.planners.p3_energy_undiscounted_reachability import (  # noqa: E402
    EnergyReachabilityPlan,
    plan_reachability_energy,
    plan_reachability_energy_from,
)
from robot_env.planners.p2_undiscounted_reachability import plan as plan_reachability  # noqa: E402

from test_planning import doomed_config  # noqa: E402
from test_reachability_planning import env, loop_mdp, retry_mdp  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def p3_for(mdp, start, formula="F at_G"):
    return plan_reachability_energy(formula, mdp, start)


def brute_force_mdp():
    """Capacity 6. S-G: 1 action, fails w.p. .2. S-M-G: 2 actions, energy 6.
    S-X-G: 2 actions, energy 4. S-Y-Z-G: 3 actions, energy 3. All but S-G sure.
    From (S, 6): P1 and P2 tie M and X (energies 4..6), P4 takes X (4), P3 Y (3)."""
    return env({"S": {}, "M": {}, "X": {}, "Y": {}, "Z": {}, "G": {}, "CH": {"charger": True}},
               [("S", "G", {1: 0.8, 9: 0.2}), ("S", "M", {3: 1.0}), ("M", "G", {3: 1.0}),
                ("S", "X", {1: 1.0}), ("X", "G", {2: 0.5, 4: 0.5}),
                ("S", "Y", {1: 1.0}), ("Y", "Z", {1: 1.0}), ("Z", "G", {1: 1.0})], capacity=6)


def all_policies(p, x0):
    """Every deterministic policy on the states reachable from x0 with any action
    (other states keep p's action)."""
    c = p._c
    states = lp_states(c, c.index[x0], np.ones(c.num_pairs, dtype=bool))
    base = p.policy()
    for choice in itertools.product(*[list(c.pairs_of(i)) for i in states]):
        acts = dict(base)
        acts.update({c.states[i]: c.pair_action[k] for i, k in zip(states, choice)})
        yield ProductPolicy(p.mission, acts, name="enum")


# ------------------------------------------------------------- objectives
def test_probability_comes_before_energy():
    """The risky shortcut is cheaper (expected energy 2.24 < 6) but fails w.p. .03."""
    mdp = env({"S": {}, "G": {}, "M": {}, "CH": {"charger": True}},
              [("S", "G", {2: 0.97, 20: 0.03}), ("S", "M", {3: 1.0}), ("M", "G", {3: 1.0})])
    p3 = p3_for(mdp, State("S", 10))
    x0 = p3.lift(State("S", 10))
    assert p3.action(x0) == Action.move("M")
    assert p3.policy_value(x0) == pytest.approx(1.0) and p3.expected_energy(x0) == pytest.approx(6.0)
    p1 = plan("F at_G", mdp, 0.95)
    assert p1.action(x0) == Action.move("G")  # the discounted planner takes the shortcut


def test_energy_comes_before_action_count():
    """S-M-G: 2 actions, energy 8. S-X-Y-G: 3 actions, energy 3. Both sure.
    P2 takes the short route; P3 the cheap one (P2's step count is no constraint)."""
    mdp = env({"S": {}, "M": {}, "X": {}, "Y": {}, "G": {}, "CH": {"charger": True}},
              [("S", "M", {4: 1.0}), ("M", "G", {4: 1.0}),
               ("S", "X", {1: 1.0}), ("X", "Y", {1: 1.0}), ("Y", "G", {1: 1.0})])
    p2 = plan_reachability("F at_G", mdp)
    p3 = plan_reachability_energy_from(p2, State("S", 10))
    x0 = p3.lift(State("S", 10))
    assert p2.action(x0) == Action.move("M")
    assert analyze(p2.as_policy(), State("S", 10), 1.0).expected_actions == pytest.approx(2.0)
    assert p3.action(x0) == Action.move("X")
    a2, a3 = analyze(p2.as_policy(), State("S", 10), 1.0), analyze(p3.as_policy(), State("S", 10), 1.0)
    assert (a2.expected_energy, a3.expected_energy) == (pytest.approx(8.0), pytest.approx(3.0))
    assert a3.expected_actions == pytest.approx(3.0) and a3.success_probability == pytest.approx(1.0)
    assert p3.verification(x0)["reference_energy_x0"] == pytest.approx(8.0)


def test_zero_cost_recharge_never_loops_and_is_used_when_needed():
    """Recharging costs no energy. P3 never recharges at full battery (a free
    self-loop: the policy would never terminate), recharges at battery 0 and 1
    (moving on would strand it), and always terminates with the minimum energy.
    At battery >= 2 a recharge is optional: with or without it the energy is 2.
    P3 has no tie-break below energy: the normalized LP vertex picks one (the range
    of recharges over P3's optimal set is reported by policy_sets)."""
    p2 = plan_reachability("F at_G", loop_mdp())
    for b in range(11):
        start = State("CH", b)
        p3 = plan_reachability_energy_from(p2, start)
        x0 = p3.lift(start)
        a = analyze(p3.as_policy(), start, 1.0)
        assert a.terminates and a.success_probability == pytest.approx(1.0)
        assert a.expected_energy == pytest.approx(2.0)
        if b <= 1:
            assert p3.action(x0) == RECHARGE and a.expected_recharges == pytest.approx(1.0)
        else:
            assert a.expected_recharges <= 1.0 and a.expected_actions <= 3.0
        for x in p3.policy_reachable(x0):
            assert not (p3.action(x) == RECHARGE and x.s.battery == 10), x


def test_no_needless_cycle():
    """CH <-> A round trips cost energy and keep the success probability: never used."""
    p3 = p3_for(loop_mdp(), State("A", 10))
    a = analyze(p3.as_policy(), State("A", 10), 1.0)
    assert a.expected_actions == pytest.approx(1.0) and a.expected_energy == pytest.approx(1.0)


def test_retry_loop_with_fractional_probability():
    """From (CH, 10) the maximum success probability is 2/3 (see retry_mdp)."""
    start = State("CH", 10)
    p3 = p3_for(retry_mdp(), start)
    x0 = p3.lift(start)
    assert p3.policy_value(x0) == pytest.approx(2 / 3)
    a = analyze(p3.as_policy(), start, 1.0)
    assert a.terminates and a.success_probability == pytest.approx(2 / 3)
    assert a.expected_energy == pytest.approx(p3.lp.objective)
    ev = evaluate(p3.as_policy(), EvaluationConfig("CH", 10, gamma=1.0, episodes=3000, seed=0))
    assert ev.summary["empirical_success_probability"] == pytest.approx(2 / 3, abs=0.03)
    assert ev.summary["energy_mean_all"] == pytest.approx(a.expected_energy, rel=0.05)


@pytest.mark.parametrize("battery", [6, 5])
def test_matches_brute_force(battery):
    """P3's energy is the minimum over ALL deterministic policies attaining V2(x0)."""
    start = State("S", battery)
    p2 = plan_reachability("F at_G", brute_force_mdp())
    p3 = plan_reachability_energy_from(p2, start)
    x0 = p3.lift(start)
    best = min(a.expected_energy for a in (analyze(pol, start, 1.0) for pol in all_policies(p2, x0))
               if a.terminates and a.success_probability >= p2.value(x0) - 1e-9)
    assert p3.expected_energy(x0) == pytest.approx(best)
    assert p3.lp.objective == pytest.approx(best)


@pytest.mark.parametrize("formula", ["F(at_B & F at_D)", "F(at_B & F(at_D & F at_CH))", "!at_C U at_D"])
def test_guarantees_four_rooms(formula):
    mdp = RobotMDP(load_config(ROOT / "configs" / "four_rooms.yaml"))
    p2 = plan_reachability(formula, mdp)
    for start in (State("A", 100), State("A", 40), State("CH", 25)):
        x0 = p2.lift(start)
        if not p2.is_feasible(x0) or p2.is_terminal(x0):
            continue
        p3 = plan_reachability_energy_from(p2, start)
        assert p3.as_policy().is_complete
        a3, a2 = analyze(p3.as_policy(), start, 1.0), analyze(p2.as_policy(), start, 1.0)
        assert a3.terminates and a3.success_probability == pytest.approx(p2.value(x0), abs=1e-9)
        assert a3.expected_energy == pytest.approx(p3.lp.objective, rel=1e-6)
        assert a3.expected_energy <= a2.expected_energy + 1e-6
        v = p3.verification(x0)
        assert v["lp_duality_gap"] < 1e-6 and v["lp_dual_violation"] < 1e-6


# ------------------------------------------------------------- interfaces
def test_verification_report_and_policy_io(tmp_path):
    start = State("CH", 10)
    p3 = p3_for(retry_mdp(), start)
    assert isinstance(p3, EnergyReachabilityPlan) and p3.planner == "P3"
    v = p3.verification(p3.lift(start))
    for key in ("lp_objective", "lp_duality_gap", "lp_dual_violation", "lp_split_states", "a2_separated",
                "lp_zero_cost_pairs_in_support", "policy_energy_x0", "reference_energy_x0"):
        assert key in v
    assert v["terminates_everywhere"] and v["reachability_certified"]
    pol = p3.as_policy()
    assert pol.info["planner"] == "P3" and pol.info["initial_state"] == str(p3.lift(start))
    back = ProductPolicy.load(pol.save(tmp_path / "p3.json"))
    assert back == pol
    with pytest.raises(NotImplementedError):
        p3.with_policy(p3._policy_pairs, "x", None)


def test_infeasible_start_rejected():
    mdp = RobotMDP(doomed_config())
    p2 = plan_reachability("F at_G", mdp)
    with pytest.raises(MissionInfeasibleError):
        plan_reachability_energy_from(p2, State("S", 1))


def test_validation_map_grid_onediag():
    """F at_CH2 from (CH, 100): P3 takes a safe two-action route (energy 30), like P2."""
    mdp = RobotMDP(load_config(ROOT / "configs" / "grid_onediag.yaml"))
    start = State("CH", 100)
    p3 = p3_for(mdp, start, "F at_CH2")
    a = analyze(p3.as_policy(), start, 0.95)
    assert p3.action(p3.lift(start)) != Action.move("CH2")
    assert a.success_probability == pytest.approx(1.0) and a.expected_energy == pytest.approx(30.0)
    assert a.discounted_value == pytest.approx(0.95)  # 2 actions: gamma^1


def test_preliminary_regression_g75():
    """Regression (preliminary scenario search): F(at_D & F at_A) from (G, 75). A
    success-constrained LP over all actions once let slack micro-flow leave A2 and
    gave energy 65.5. The LP is now restricted to A2 (no slack): energy 58."""
    mdp = RobotMDP(load_config(ROOT / "configs" / "grid_onediag.yaml"))
    start = State("G", 75)
    p3 = p3_for(mdp, start, "F(at_D & F at_A)")
    assert p3.expected_energy(p3.initial_state) == pytest.approx(58.0)
    assert p3.lp.objective == pytest.approx(58.0)


# ------------------------------------------------------------- policy recovery
@pytest.mark.parametrize("formula", ["F(at_B & F at_D)", "F(at_B & F(at_D & F at_CH))"])
def test_policy_is_the_normalized_occupation_measure(formula):
    """pi*(a|s) = d*(s,a) / sum_a' d*(s,a') on occupied states: a distribution, deterministic
    (dual simplex vertex), followed by the returned policy; P2's action on unoccupied states."""
    mdp = RobotMDP(load_config(ROOT / "configs" / "four_rooms.yaml"))
    p2 = plan_reachability(formula, mdp)
    p3 = plan_reachability_energy_from(p2, State("A", 100))
    c = p3._c
    occ = np.bincount(c.pair_state[p3.pi > 0], minlength=len(c.states)) > 0
    sums = np.add.reduceat(p3.pi, c.starts)
    assert np.allclose(sums[occ[c.decision]], 1.0) and np.all(sums[~occ[c.decision]] == 0)
    assert set(np.unique(p3.pi)) <= {0.0, 1.0} and p3.lp.split_states == 0
    for i in np.flatnonzero(occ):
        assert p3.pi[p3._policy_pairs[i]] == 1.0
    for i in c.decision[~occ[c.decision]]:
        assert p3._policy_pairs[i] == p2._policy_pairs[i]
    assert occ.sum() == p3.lp.occupied_states
    assert p3.a2[p3._policy_pairs[c.decision]].all()
