"""Worst-case energy selection among a planner's optimal policies (energy_selection.py)."""

from pathlib import Path

import pytest

from robot_env import Action, RobotMDP, State, load_config

pytest.importorskip("spot")
from robot_env.energy_planning import plan_energy_from  # noqa: E402
from robot_env.energy_selection import (  # noqa: E402
    FIXED,
    WORST_CASE,
    select,
    select_worst_case_energy,
)
from robot_env.planning import plan  # noqa: E402
from robot_env.policy import ProductPolicy  # noqa: E402
from robot_env.policy_analysis import analyze  # noqa: E402
from robot_env.reachability_energy_planning import plan_reachability_energy_from  # noqa: E402
from robot_env.reachability_planning import plan_reachability_product  # noqa: E402

from test_occupancy import two_routes  # noqa: E402
from test_reachability_energy_planning import all_policies, brute_force_mdp  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
GAMMA = 0.95


def four_plans(mdp, start, formula="F at_G", gamma=GAMMA):
    p1 = plan(formula, mdp, gamma)
    p2 = plan_reachability_product(p1.product, _compiled=p1._c)
    return {"P1": p1, "P2": p2, "P3": plan_reachability_energy_from(p2, start),
            "P4": plan_energy_from(p1, start)}


def test_tied_routes_worst_and_best_case():
    """S-A-G (energy 2) and S-B-G (energy 8): both sure, two actions, so tied for
    P1 (discounted) and P2 (probability, then steps). The planners' own policies
    take the first route in action order; the worst case takes the expensive one;
    P3 and P4 the cheap one."""
    start = State("S", 10)
    plans = four_plans(two_routes(), start)
    x0 = plans["P1"].lift(start)
    for name in ("P1", "P2"):
        sel = select_worst_case_energy(plans[name], start)
        assert plans[name].action(x0) == Action.move("A") and sel.base_energy == pytest.approx(2.0)
        assert sel.rule == WORST_CASE and sel.policy.action(x0) == Action.move("B")
        assert (sel.energy_min, sel.energy_max, sel.selected_energy) == (
            pytest.approx(2.0), pytest.approx(8.0), pytest.approx(8.0))
        a = analyze(sel.policy, start, GAMMA)
        assert a.success_probability == pytest.approx(1.0) and a.expected_actions == pytest.approx(2.0)
        assert a.discounted_value == pytest.approx(GAMMA ** 2) and a.expected_energy == pytest.approx(8.0)
    for name in ("P3", "P4"):
        sel = select_worst_case_energy(plans[name], start)
        assert sel.rule == FIXED and sel.selected_energy == pytest.approx(2.0)
        assert sel.policy == plans[name].as_policy()


@pytest.mark.parametrize("battery", [6, 5])
def test_matches_brute_force(battery):
    """Each selected energy equals the extreme over ALL deterministic policies
    satisfying the planner's objectives from x0."""
    start = State("S", battery)
    plans = four_plans(brute_force_mdp(), start)
    p1, p2 = plans["P1"], plans["P2"]
    x0 = p1.lift(start)
    v1, v2, t2 = p1.policy_value(x0), p2.value(x0), p2.expected_actions(x0)
    disc, reach = [], []
    for pol in all_policies(p1, x0):
        a = analyze(pol, start, GAMMA)
        if not a.terminates:
            continue
        if a.discounted_value >= v1 - 1e-9:
            disc.append(a.expected_energy)
        if a.success_probability >= v2 - 1e-9:
            reach.append((a.expected_actions, a.expected_energy))
    steps_opt = [e for t, e in reach if t <= t2 + 1e-9]
    sel = {n: select_worst_case_energy(p, start) for n, p in plans.items()}
    if battery == 6:  # the four planners differ
        assert [sel[n].selected_energy for n in ("P1", "P2", "P3", "P4")] == pytest.approx([6, 6, 3, 4])
    assert sel["P1"].selected_energy == pytest.approx(max(disc))
    assert sel["P1"].energy_min == pytest.approx(min(disc))
    assert sel["P4"].selected_energy == pytest.approx(min(disc))
    assert sel["P2"].selected_energy == pytest.approx(max(steps_opt))
    assert sel["P2"].energy_min == pytest.approx(min(steps_opt))
    assert sel["P3"].selected_energy == pytest.approx(min(e for _, e in reach))


def test_planner_selection_is_the_planners_policy(tmp_path):
    start = State("S", 10)
    plans = four_plans(two_routes(), start)
    for name, p in plans.items():
        assert select(p, start, "planner").policy == p.as_policy()
    sel = select(plans["P1"], start, "worst-case-energy")
    assert sel.policy.name == "P1" and sel.policy.info["energy_selection"] == WORST_CASE
    back = ProductPolicy.load(sel.policy.save(tmp_path / "p1w.json"))
    assert back == sel.policy and back.info["energy_selection"] == WORST_CASE
    v = sel.verification()
    for key in ("optimal_energy_min_x0", "optimal_energy_max_x0", "worst_lp_duality_gap",
                "best_lp_objective", "discounted_value_gap_x0"):
        assert key in v
    with pytest.raises(ValueError):
        select(plans["P1"], start, "best")


def test_grid_twodiag_energy_spread():
    """F(at_A & F at_CH2) from (CH, 100): P2's optimal policies use between 62 and
    83 energy; P3 reaches 62 with the same success probability."""
    mdp = RobotMDP(load_config(ROOT / "configs" / "grid_twodiag.yaml"))
    start = State("CH", 100)
    plans = four_plans(mdp, start, "F(at_A & F at_CH2)")
    sel = {n: select_worst_case_energy(p, start) for n, p in plans.items()}
    assert (sel["P2"].energy_min, sel["P2"].energy_max) == (pytest.approx(62.0), pytest.approx(83.0))
    assert sel["P3"].selected_energy == pytest.approx(62.0)
    assert sel["P4"].selected_energy == pytest.approx(sel["P1"].energy_min)
    s2, s3 = (analyze(sel[n].policy, start, 1.0).success_probability for n in ("P2", "P3"))
    assert s2 == pytest.approx(1.0) and s3 == pytest.approx(1.0)
