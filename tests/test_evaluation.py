"""Monte Carlo evaluation of policies (see test_planning.py for the detour layout).

The evaluator receives a ProductPolicy; plans are converted with Plan.as_policy().
Exact predictions are checked against policy_analysis.analyze, not the evaluator."""

import ast
import csv
from pathlib import Path

import pytest

from robot_env import Action, RobotMDP, State, load_config

pytest.importorskip("spot")
import robot_env.analysis.monte_carlo as evaluation_module  # noqa: E402
from robot_env.analysis.monte_carlo import (  # noqa: E402
    FAILURE,
    SUCCESS,
    TRUNCATED,
    EvaluationConfig,
    evaluate,
    run_name,
    write_csv,
)
from robot_env.formal.mission import Mission  # noqa: E402
from robot_env.formal.mission import MissionInfeasibleError  # noqa: E402
from robot_env.planners.p1_discounted_reachability import plan  # noqa: E402
from robot_env.policies.deterministic import ProductPolicy  # noqa: E402
from robot_env.analysis.exact_metrics import analyze  # noqa: E402

from test_planning import detour_config, doomed_config  # noqa: E402

CONFIG = Path(__file__).resolve().parents[1] / "configs" / "four_rooms.yaml"


@pytest.fixture(scope="module")
def detour():
    return RobotMDP(detour_config())


@pytest.fixture(scope="module")
def four_rooms():
    return RobotMDP(load_config(CONFIG))


def cfg(loc, battery, gamma, **kw):
    return EvaluationConfig(initial_location=loc, initial_battery=battery, gamma=gamma, **kw)


def policy_of(formula, mdp, gamma):
    return plan(formula, mdp, gamma).as_policy()


def test_defaults_and_gamma_range():
    c = cfg("S", 10, 0.9)
    assert c.episodes == 100 and c.max_actions == 1000 and c.seed == 0
    cfg("S", 10, 1.0)  # undiscounted reporting is allowed
    for bad in (0.0, -0.5, 1.5):
        with pytest.raises(ValueError, match="gamma"):
            cfg("S", 10, bad)


def test_risky_policy_statistics(detour):
    """gamma = 0.5: the direct corridor, success w.p. 0.5 in one action (return gamma^0 = 1)."""
    pol = policy_of("F at_G", detour, 0.5)
    ev = evaluate(pol, cfg("S", 10, 0.5, episodes=4000, seed=1))
    s = ev.summary
    assert s["policy"] == "P1" and s["formula"] == "F at_G" and s["first_action"] == "move(G)"
    assert s["success_rate_pct"] == pytest.approx(50.0, abs=3.0)
    assert s["empirical_success_probability"] == pytest.approx(0.5, abs=0.03)
    assert s["empirical_discounted_value"] == pytest.approx(0.5, abs=0.03)
    assert s["success_rate_pct"] + s["failure_rate_pct"] == 100.0 and s["truncation_rate_pct"] == 0.0
    assert s["failure_battery_pct"] == s["failure_rate_pct"] and s["failure_trap_pct"] == 0.0
    for r in ev.episodes:
        assert r.actions == 1 and r.trajectory == "move(G)"
        if r.outcome == SUCCESS:
            assert r.energy == 4 and r.discounted_return == 1.0
        else:
            # sampled cost 20 > battery 10: only the 10 available units are consumed
            assert r.outcome == FAILURE and r.failure_reason == "battery"
            assert r.energy == 10 and r.discounted_return == 0.0 and r.final_location == "FAILURE"
    assert s["energy_mean_success"] == 4 and s["energy_std_success"] == 0
    assert s["actions_mean_all"] == 1 and s["actions_std_all"] == 0
    a = analyze(pol, State("S", 10), 0.5)
    assert a.discounted_value == pytest.approx(0.5) and a.success_probability == pytest.approx(0.5)


def test_detour_policy_matches_analysis(detour):
    pol = policy_of("F at_G", detour, 0.95)
    s = evaluate(pol, cfg("S", 10, 0.95, episodes=4000, seed=2)).summary
    a = analyze(pol, State("S", 10), 0.95)
    assert a.discounted_value == pytest.approx(0.95 * 0.9)  # 2 actions, success 0.9
    assert s["success_rate_pct"] == pytest.approx(90.0, abs=2.0)
    assert s["empirical_discounted_value"] == pytest.approx(a.discounted_value, abs=0.02)
    assert s["empirical_success_probability"] == pytest.approx(a.success_probability, abs=0.02)
    assert s["actions_mean_success"] == 2


def test_reporting_gamma_does_not_affect_execution(detour):
    """Same policy and seed under different reporting discounts: identical episodes;
    only the discounted return changes (gamma = 1 gives the success indicator)."""
    pol = policy_of("F at_G", detour, 0.95)
    evs = {g: evaluate(pol, cfg("S", 10, g, episodes=300, seed=3)) for g in (0.5, 0.95, 1.0)}
    strip = lambda ev: [(r.outcome, r.actions, r.energy, r.trajectory) for r in ev.episodes]
    assert strip(evs[0.5]) == strip(evs[0.95]) == strip(evs[1.0])
    for g, ev in evs.items():
        for r in ev.episodes:
            assert r.discounted_return == (g ** (r.actions - 1) if r.outcome == SUCCESS else 0.0)
    s1 = evs[1.0].summary
    assert s1["empirical_discounted_value"] == s1["empirical_success_probability"]
    assert evs[0.5].summary["success_rate_pct"] == s1["success_rate_pct"]


def test_hand_written_policy_needs_no_planner(detour):
    """A ProductPolicy written by hand (no planner at all) is evaluated like any other,
    and gives exactly the same episodes as the planned policy that takes the same actions."""
    mission = Mission.build("F at_G", detour)
    detour_actions = {x: (Action.move("M") if x.s.location == "S" else Action.move("G"))
                      for x in mission.nonterminal_states() if x.s.location in ("S", "M")}
    hand = ProductPolicy(mission, detour_actions, name="hand")
    c = cfg("S", 10, 0.95, episodes=200, seed=4)
    ev_hand = evaluate(hand, c)
    ev_plan = evaluate(policy_of("F at_G", detour, 0.95), c)
    assert ev_hand.summary["policy"] == "hand"
    assert [r.trajectory for r in ev_hand.episodes] == [r.trajectory for r in ev_plan.episodes]
    assert all(r.trajectory == "move(M) move(G)" for r in ev_hand.episodes)


def test_evaluator_does_not_import_planners():
    tree = ast.parse(Path(evaluation_module.__file__).read_text())
    imported = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    imported |= {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert not any("planner" in (m or "") or "planning" in (m or "") for m in imported), imported


def test_undefined_action_is_an_error(detour):
    mission = Mission.build("F at_G", detour)
    with pytest.raises(RuntimeError, match="no action"):
        evaluate(ProductPolicy(mission, {}, name="empty"), cfg("S", 10, 0.9, episodes=1))


def test_truncation_and_undefined_statistics(detour, tmp_path):
    pol = policy_of("F at_G", detour, 0.95)  # needs 2 actions
    ev = evaluate(pol, cfg("S", 10, 0.95, episodes=5, max_actions=1))
    s = ev.summary
    assert all(r.outcome == TRUNCATED and r.actions == 1 for r in ev.episodes)
    assert s["truncation_rate_pct"] == 100.0 and s["empirical_discounted_value"] == 0.0
    for name in ("actions", "energy", "recharges"):
        assert s[f"{name}_mean_success"] is None and s[f"{name}_std_success"] is None
        assert s[f"{name}_mean_all"] is not None
    _, summary_csv = write_csv(ev, tmp_path)
    (row,) = csv.DictReader(summary_csv.open())
    assert row["actions_mean_success"] == "" and row["actions_mean_all"] == "1.0"


def test_env_max_steps_is_ignored(detour):
    """Only max_actions truncates evaluation episodes, not the config's max_steps."""
    mdp = RobotMDP(detour_config(max_steps=1))
    pol = policy_of("F at_G", mdp, 0.95)
    s = evaluate(pol, cfg("S", 10, 0.95, episodes=50, max_actions=5)).summary
    assert s["truncation_rate_pct"] == 0.0 and s["success_rate_pct"] > 0


def test_initial_success_and_trap(four_rooms):
    pol = policy_of("F at_A", four_rooms, 0.9)
    (r,) = evaluate(pol, cfg("A", 40, 0.9, episodes=1)).episodes
    assert r.outcome == SUCCESS and r.actions == 0 and r.discounted_return == 0.0  # no transition earned R

    # Impossible from the start: rejected before execution.
    pol = policy_of("!at_C U at_D", four_rooms, 0.9)
    with pytest.raises(MissionInfeasibleError, match="trap"):
        evaluate(pol, cfg("C", 100, 0.9, episodes=1))
    pol = policy_of("F(at_B & at_D)", four_rooms, 0.9)  # never possible on this map
    with pytest.raises(MissionInfeasibleError):
        evaluate(pol, cfg("A", 100, 0.9, episodes=1))


def test_mission_becomes_impossible_mid_episode():
    """S-M costs 9 w.p. 0.5 and leaves (M, 1): the episode ends as a failure
    ("impossible") without waiting for physical depletion."""
    mdp = RobotMDP(doomed_config())
    pol = policy_of("F at_G", mdp, 0.9)
    ev = evaluate(pol, cfg("S", 10, 0.9, episodes=400, seed=4))
    with pytest.raises(MissionInfeasibleError, match="impossible"):
        evaluate(pol, cfg("M", 1, 0.9))
    reasons = {r.failure_reason for r in ev.episodes if r.outcome == FAILURE}
    assert reasons == {"impossible"}
    for r in ev.episodes:
        if r.outcome == FAILURE:
            assert (r.final_location, r.final_battery, r.actions, r.energy) == ("M", 1, 1, 9)
        else:
            assert r.outcome == SUCCESS and r.actions == 2
    s = ev.summary
    assert s["success_rate_pct"] == pytest.approx(50.0, abs=7.5)
    assert s["truncation_rate_pct"] == 0.0 and s["failure_impossible_pct"] == s["failure_rate_pct"]
    assert analyze(pol, State("S", 10), 0.9).expected_energy == pytest.approx(0.5 * (1 + 2) + 0.5 * 9)


def test_reproducible_and_counts(four_rooms):
    formula = "F(at_B & F(at_D & F at_CH))"
    pol = policy_of(formula, four_rooms, 0.95)
    c = cfg("A", 100, 0.95, episodes=60, seed=5)
    a, b = evaluate(pol, c), evaluate(pol, c)
    assert a.episodes == b.episodes
    for r in a.episodes:
        assert r.recharges == r.trajectory.split().count("recharge")
        assert r.actions == len(r.trajectory.split())
        assert r.discounted_return == (0.95 ** (r.actions - 1) if r.outcome == SUCCESS else 0.0)


def test_csv_output(detour, tmp_path):
    pol = policy_of("F at_G", detour, 0.95)
    c = cfg("S", 10, 0.95, episodes=7)
    assert run_name("F at_G", c) == "F_at_G__S10__g0.95__seed0"
    episodes_csv, summary_csv = write_csv(evaluate(pol, c), tmp_path / run_name("F at_G", c))
    rows = list(csv.DictReader(episodes_csv.open()))
    assert len(rows) == 7 and rows[0]["episode"] == "0"
    assert {"outcome", "actions", "energy", "recharges", "discounted_return"} <= set(rows[0])
    (summary,) = list(csv.DictReader(summary_csv.open()))
    assert summary["formula"] == "F at_G" and summary["episodes"] == "7" and summary["policy"] == "P1"
    assert {"success_rate_pct", "failure_rate_pct", "truncation_rate_pct", "empirical_success_probability",
            "empirical_discounted_value"} <= set(summary)
    # no planner-specific or predicted quantities in the Monte Carlo summary
    assert not any(k.startswith(("vi_", "predicted", "policy_value", "policy_max")) for k in summary)
