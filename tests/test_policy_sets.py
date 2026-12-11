"""Ranges over the optimal policy sets (analysis/policy_sets.py), on MDPs with known answers.

P2-P4 use the draft planners (not yet validated under the reward-based formulation)."""

import math
from pathlib import Path

import numpy as np
import pytest

from robot_env import RobotMDP, State, load_config

pytest.importorskip("spot")
from robot_env.solvers.occupancy import OccupancyLPError, solve_occupancy_lp  # noqa: E402
from robot_env.planners.p1_discounted_reachability import plan  # noqa: E402
from robot_env.analysis.exact_metrics import analyze  # noqa: E402
from robot_env.analysis.policy_sets import METRICS, analyze_optimal_set, chain_metrics, metric_weights  # noqa: E402
from robot_env.planners.p2_undiscounted_reachability import a2_mask, plan_product as plan_reachability_product  # noqa: E402
from robot_env.planners.p3_energy_undiscounted_reachability import plan_reachability_energy_from  # noqa: E402
from robot_env.planners.p4_energy_discounted_reachability import plan_energy_from  # noqa: E402
from robot_env.solvers.action_masks import end_components, prune  # noqa: E402

from test_occupancy import two_routes  # noqa: E402
from test_reachability_energy_planning import all_policies, brute_force_mdp  # noqa: E402
from test_reachability_planning import env, loop_mdp, retry_mdp  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
G = 0.95


def sets_for(mdp, start, formula="F at_G", gamma=G):
    p1 = plan(formula, mdp, gamma)
    p2 = plan_reachability_product(p1.product, _compiled=p1._c)
    sets = {}
    for p in (p1, p2, plan_reachability_energy_from(p2, start), plan_energy_from(p1, start)):
        sets.update(analyze_optimal_set(p, start, gamma))
    return p1, p2, sets


def rng(r, lo, hi, lo_att=True, hi_att=True):
    assert r.lower == pytest.approx(lo, abs=1e-9)
    if math.isinf(hi):
        assert r.unbounded and not r.upper_attained
    else:
        assert r.upper == pytest.approx(hi, abs=1e-9) and r.upper_attained == hi_att
    assert r.lower_attained == lo_att


# ------------------------------------------------------------------ analytic maps
def test_two_tied_routes_bounded():
    """S-A-G (energy 2) and S-B-G (energy 8), both sure, no reachable charger.
    P1: both routes (discounting excludes detours). P2: also every detour that
    keeps enough battery to finish surely (S -> A -> S -> ... -> G): bounded by
    the battery (10), since without a charger nothing can repeat forever.
    P3 = P4: the cheap route. No end component anywhere."""
    _, _, s = sets_for(two_routes(), State("S", 10))
    r1, r2 = s["P1"].ranges, s["P2"].ranges
    rng(r1["energy"], 2, 8)
    assert r1["actions"].fixed and r1["actions"].lower == pytest.approx(2)
    assert r1["discounted"].fixed and r1["discounted"].lower == pytest.approx(G)  # 2 actions: gamma^1
    rng(r2["energy"], 2, 10)
    rng(r2["actions"], 2, 10)          # ten unit-cost moves use the whole battery
    rng(r2["discounted"], G ** 9, G)
    for k in ("P1", "P2"):
        r = s[k].ranges
        assert r["recharges"].fixed and r["recharges"].lower == 0
        assert r["success"].fixed and r["success"].lower == pytest.approx(1)
        assert not s[k].end_components
    for k in ("P3", "P4"):
        assert s[k].ranges["energy"].fixed and s[k].ranges["energy"].lower == pytest.approx(2)


@pytest.mark.parametrize("battery,actions,recharges,disc", [(10, 2, 0, G), (1, 3, 1, G ** 2)])
def test_recharge_loop_unbounded_in_undiscounted_sets(battery, actions, recharges, disc):
    """CH (charger) - A - G, unit costs. Discounting forbids delay: P1 = P4, all fixed.
    P2 keeps V2 = 1 under CH <-> A round trips (energy 2 each) and recharges:
    energy, actions, recharges unbounded; stalling at the charger drives D to 0.
    P3: energy fixed at 2, but the free recharge at full battery makes actions and
    recharges unbounded. The lower bound of recharges is the necessary number."""
    _, _, s = sets_for(loop_mdp(), State("CH", battery))
    for k in ("P1", "P4"):
        r = s[k].ranges
        assert all(r[m].fixed for m in METRICS) and not s[k].end_components
        assert (r["energy"].lower, r["actions"].lower, r["recharges"].lower) == pytest.approx((2, actions, recharges))
        assert r["discounted"].lower == pytest.approx(disc)
    r2, r3 = s["P2"].ranges, s["P3"].ranges
    assert r2["success"].fixed and r2["success"].lower == pytest.approx(1)
    rng(r2["discounted"], 0, disc, lo_att=False)
    rng(r2["energy"], 2, math.inf)
    rng(r2["actions"], actions, math.inf)
    rng(r2["recharges"], recharges, math.inf)
    assert any(ec.positive_energy for ec in r2["energy"].unbounded_by)
    assert r3["energy"].fixed and r3["energy"].lower == pytest.approx(2)
    rng(r3["actions"], actions, math.inf)
    rng(r3["recharges"], recharges, math.inf)
    rng(r3["discounted"], 0, disc, lo_att=False)
    # P3's loop is the free recharge at full battery, nothing else
    (ec,) = r3["actions"].unbounded_by
    assert [(x.s, str(a)) for x, a in ec.pairs] == [(State("CH", 10), "recharge")] and not ec.positive_energy
    # the witness pi_eps grows like 1 / eps (exact, no simulation)
    w = dict(r3["recharges"].witness)
    assert w[1e-3] / w[1e-2] == pytest.approx(10, rel=0.05)


def test_discounted_tie_with_different_success():
    """S-G succeeds w.p. .95 = gamma in one action, S-M-G surely in two: the
    discounted values tie (.95 * gamma^0 = 1 * gamma^1), so P1's set contains both routes."""
    mdp = env({"S": {}, "M": {}, "G": {}, "CH": {"charger": True}},
              [("S", "G", {1: 0.95, 20: 0.05}), ("S", "M", {3: 1.0}), ("M", "G", {3: 1.0})])
    _, _, s = sets_for(mdp, State("S", 10))
    r1 = s["P1"].ranges
    rng(r1["success"], 0.95, 1.0)
    rng(r1["actions"], 1, 2)
    rng(r1["energy"], 0.95 * 1 + 0.05 * 10, 6)
    assert r1["discounted"].fixed and r1["discounted"].lower == pytest.approx(G)
    r4 = s["P4"].ranges  # min energy within P1's set: the risky route
    assert r4["energy"].lower == pytest.approx(1.45) and r4["success"].lower == pytest.approx(0.95)
    for k in ("P2", "P3"):  # the risky route loses probability: only the safe one
        r = s[k].ranges
        assert all(r[m].fixed for m in METRICS)
        assert (r["success"].lower, r["energy"].lower, r["actions"].lower) == pytest.approx((1, 6, 2))
    assert s["P1"].mask.separated and s["P1"].mask.max_included_deficit < 1e-12


def test_retry_loop_is_not_an_end_component():
    """From (CH, 10) success is 2/3 with retries; retrying risks failure, so it is not
    an end component. The only end component of P2's set is recharging at full battery."""
    _, p2, s = sets_for(retry_mdp(), State("CH", 10))
    r2 = s["P2"].ranges
    assert r2["success"].fixed and r2["success"].lower == pytest.approx(2 / 3)
    rng(r2["actions"], 3, math.inf)
    for ec in s["P2"].end_components:
        assert all(str(a) == "recharge" and x.s.battery == 10 for x, a in ec.pairs)
    assert not s["P2"].ranges["energy"].unbounded  # the only loop is free


@pytest.mark.parametrize("battery", [6, 5])
def test_bounded_ranges_match_brute_force(battery):
    """Without end components every bound is attained by a deterministic policy:
    the ranges equal the extremes over ALL deterministic policies of each set."""
    start = State("S", battery)
    p1, p2, s = sets_for(brute_force_mdp(), start)
    x0 = p1.lift(start)
    v1, v2 = p1.policy_value(x0), p2.value(x0)
    vals = {"P1": [], "P2": []}
    for pol in all_policies(p1, x0):
        a = analyze(pol, start, G)
        if not a.terminates:
            continue
        m = {"success": a.success_probability, "discounted": a.discounted_value, "energy": a.expected_energy,
             "actions": a.expected_actions, "recharges": a.expected_recharges}
        if a.discounted_value >= v1 - 1e-9:
            vals["P1"].append(m)
        if a.success_probability >= v2 - 1e-9:
            vals["P2"].append(m)
    for k, members in vals.items():
        for metric in METRICS:
            r = s[k].ranges[metric]
            assert r.lower == pytest.approx(min(v[metric] for v in members), abs=1e-9), (k, metric)
            assert r.upper == pytest.approx(max(v[metric] for v in members), abs=1e-9), (k, metric)
    for k, ref in (("P3", "P2"), ("P4", "P1")):
        emin = min(v["energy"] for v in vals[ref])
        members = [v for v in vals[ref] if v["energy"] <= emin + 1e-9]
        for metric in METRICS:
            r = s[k].ranges[metric]
            assert r.lower == pytest.approx(min(v[metric] for v in members), abs=1e-9), (k, metric)
            assert r.upper == pytest.approx(max(v[metric] for v in members), abs=1e-9), (k, metric)


# ------------------------------------------------------------------ building blocks
def test_pruning_removes_phantom_unboundedness():
    """Restrict the full-battery charger state to 'recharge' only: a loop without
    exit. The raw LP is unbounded in actions (a circulation no policy from x0 can
    realize: entering the loop means never terminating); after pruning it is not."""
    p1 = plan("F at_G", loop_mdp(), G)
    p2 = plan_reachability_product(p1.product, _compiled=p1._c)
    c = p2._c
    a2, _ = a2_mask(p2)
    trap = a2.copy()
    i_full = c.index[p2.lift(State("CH", 10))]
    for k in c.pairs_of(i_full):
        trap[k] = str(c.pair_action[k]) == "recharge"
    i0 = c.index[p2.lift(State("CH", 5))]
    ones = np.ones(c.num_pairs)
    with pytest.raises(OccupancyLPError, match="unbounded"):
        solve_occupancy_lp(c, i0, trap & ~_cycles_except_trap(c, p2), ones, "max")
    m = prune(c, trap & ~_cycles_except_trap(c, p2), i0)
    assert not m[list(c.pairs_of(i_full))].any()
    assert not end_components(c, m)
    assert solve_occupancy_lp(c, i0, m, ones, "max").objective < 10


def _cycles_except_trap(c, p2):
    """Moves back to CH (they would create genuine loops), removed to isolate the
    phantom loop: (CH, 5) -recharge-> (CH, 10), which can then only recharge."""
    out = np.zeros(c.num_pairs, dtype=bool)
    for k in range(c.num_pairs):
        x, a = c.states[int(c.pair_state[k])], str(c.pair_action[k])
        out[k] = a == "move(CH)"
    return out


def test_chain_metrics_match_policy_analysis():
    p1 = plan("F at_G", retry_mdp(), G)
    c = p1._c
    pol = p1.as_policy()
    pi = np.zeros(c.num_pairs)
    pi[p1._policy_pairs[c.decision]] = 1.0
    for b in (10, 5, 1):
        start = State("CH", b)
        a = analyze(pol, start, G)
        m = chain_metrics(c, pi, c.index[p1.lift(start)], G, metric_weights(c, G))
        assert m["success"] == pytest.approx(a.success_probability)
        assert m["discounted"] == pytest.approx(a.discounted_value)
        assert (m["energy"], m["actions"], m["recharges"]) == pytest.approx(
            (a.expected_energy, a.expected_actions, a.expected_recharges))


def test_boundary_policies_are_exact():
    """Every attained bound comes with a deterministic policy that reproduces it."""
    _, _, s = sets_for(two_routes(), State("S", 10))
    for k, ps in s.items():
        for metric, r in ps.ranges.items():
            for val, pol in ((r.lower, r.lower_policy), (r.upper, r.upper_policy)):
                if pol is None:
                    continue
                a = analyze(pol, State("S", 10), G)
                got = {"success": a.success_probability, "discounted": a.discounted_value,
                       "energy": a.expected_energy, "actions": a.expected_actions,
                       "recharges": a.expected_recharges}[metric]
                assert a.terminates and got == pytest.approx(val), (k, metric)


def test_grid_onediag_sets():
    """F at_CH2 from (CH, 100): P1's set is the risky diagonal only; P2's success-optimal
    set can loop through chargers (unbounded actions and recharges)."""
    mdp = RobotMDP(load_config(ROOT / "configs" / "grid_onediag.yaml"))
    _, _, s = sets_for(mdp, State("CH", 100), "F at_CH2")
    assert not s["P1"].end_components and not s["P4"].end_components
    assert s["P1"].ranges["success"].lower == pytest.approx(0.97)
    assert s["P2"].ranges["success"].lower == pytest.approx(1.0)
    assert s["P2"].ranges["actions"].unbounded and s["P2"].ranges["actions"].lower == pytest.approx(2)
    assert s["P3"].ranges["energy"].fixed and s["P3"].ranges["energy"].lower == pytest.approx(30)
    for ps in s.values():
        assert ps.mask.separated


def test_max_discounted_extraction_stays_in_terminating_face():
    """Regression: ranking over the unpruned optimal D-face could pick pairs leading to
    states where the face cannot terminate, falling back to non-optimal actions there.
    F at_CH2 from (A, 75): P2's max D (0.95^3, 4 actions) must be reproduced by its boundary policy."""
    mdp = RobotMDP(load_config(ROOT / "configs" / "grid_onediag.yaml"))
    _, _, s = sets_for(mdp, State("A", 75), "F at_CH2")
    d = s["P2"].ranges["discounted"]
    assert d.upper == pytest.approx(0.95 ** 3) and d.upper_attained
