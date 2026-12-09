"""Monte Carlo evaluation of planned policies (see test_planning.py for the detour layout)."""

import csv
from pathlib import Path

import pytest

from robot_env import RobotMDP, load_config

pytest.importorskip("spot")
from robot_env.evaluation import (  # noqa: E402
    FAILURE,
    SUCCESS,
    TRUNCATED,
    EvaluationConfig,
    evaluate,
    run_name,
    write_csv,
)
from robot_env.planning import MissionInfeasibleError, plan  # noqa: E402

from test_planning import detour_config, doomed_config  # noqa: E402

CONFIG = Path(__file__).resolve().parents[1] / "configs" / "four_rooms.yaml"


@pytest.fixture(scope="module")
def detour():
    return RobotMDP(detour_config())


@pytest.fixture(scope="module")
def four_rooms():
    return RobotMDP(load_config(CONFIG))


def cfg(formula, loc, battery, gamma, **kw):
    return EvaluationConfig(formula=formula, initial_location=loc, initial_battery=battery,
                            gamma=gamma, **kw)


def test_defaults():
    c = cfg("F at_G", "S", 10, 0.9)
    assert c.episodes == 100 and c.max_actions == 1000 and c.seed == 0


def test_risky_policy_statistics(detour):
    """gamma = 0.5: the direct corridor, success w.p. 0.5 in one action."""
    p = plan("F at_G", detour, 0.5)
    ev = evaluate(p, cfg("F at_G", "S", 10, 0.5, episodes=4000, seed=1))
    s = ev.summary
    assert s["predicted_value"] == pytest.approx(0.25)
    assert s["success_rate_pct"] == pytest.approx(50.0, abs=3.0)
    assert s["empirical_discounted_value"] == pytest.approx(0.25, abs=0.015)
    assert s["success_rate_pct"] + s["failure_rate_pct"] == 100.0 and s["truncation_rate_pct"] == 0.0
    for r in ev.episodes:
        assert r.actions == 1 and r.trajectory == "move(G)"
        if r.outcome == SUCCESS:
            assert r.energy == 4 and r.discounted_return == 0.5
        else:
            # sampled cost 20 > battery 10: only the 10 available units are consumed
            assert r.outcome == FAILURE and r.failure_reason == "battery"
            assert r.energy == 10 and r.discounted_return == 0.0 and r.final_location == "FAILURE"
    assert s["energy_mean_success"] == 4 and s["energy_std_success"] == 0
    assert s["actions_mean_all"] == 1 and s["actions_std_all"] == 0


def test_detour_policy_matches_prediction(detour):
    p = plan("F at_G", detour, 0.95)
    s = evaluate(p, cfg("F at_G", "S", 10, 0.95, episodes=4000, seed=2)).summary
    assert s["predicted_value"] == pytest.approx(0.95**2 * 0.9)
    assert s["success_rate_pct"] == pytest.approx(90.0, abs=2.0)
    assert s["empirical_discounted_value"] == pytest.approx(s["predicted_value"], abs=0.02)
    assert s["actions_mean_success"] == 2


def test_truncation_and_undefined_statistics(detour, tmp_path):
    p = plan("F at_G", detour, 0.95)  # needs 2 actions
    ev = evaluate(p, cfg("F at_G", "S", 10, 0.95, episodes=5, max_actions=1))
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
    p = plan("F at_G", mdp, 0.95)
    s = evaluate(p, cfg("F at_G", "S", 10, 0.95, episodes=50, max_actions=5)).summary
    assert s["truncation_rate_pct"] == 0.0 and s["success_rate_pct"] > 0


def test_initial_success_and_trap(four_rooms):
    p = plan("F at_A", four_rooms, 0.9)
    (r,) = evaluate(p, cfg("F at_A", "A", 40, 0.9, episodes=1)).episodes
    assert r.outcome == SUCCESS and r.actions == 0 and r.discounted_return == 1.0

    # Impossible from the start: rejected before execution.
    p = plan("!at_C U at_D", four_rooms, 0.9)
    with pytest.raises(MissionInfeasibleError, match="trap"):
        evaluate(p, cfg("!at_C U at_D", "C", 100, 0.9, episodes=1))
    p = plan("F(at_B & at_D)", four_rooms, 0.9)  # never possible on this map
    with pytest.raises(MissionInfeasibleError):
        evaluate(p, cfg("F(at_B & at_D)", "A", 100, 0.9, episodes=1))


def test_mission_becomes_impossible_mid_episode():
    """S-M costs 9 w.p. 0.5 and leaves (M, 1): the episode ends as a failure
    ("impossible") without waiting for physical depletion."""
    mdp = RobotMDP(doomed_config())
    p = plan("F at_G", mdp, 0.9)
    ev = evaluate(p, cfg("F at_G", "S", 10, 0.9, episodes=400, seed=4))
    with pytest.raises(MissionInfeasibleError, match="impossible"):
        evaluate(p, cfg("F at_G", "M", 1, 0.9))
    reasons = {r.failure_reason for r in ev.episodes if r.outcome == FAILURE}
    assert reasons == {"impossible"}
    for r in ev.episodes:
        if r.outcome == FAILURE:
            assert (r.final_location, r.final_battery, r.actions, r.energy) == ("M", 1, 1, 9)
        else:
            assert r.outcome == SUCCESS and r.actions == 2
    s = ev.summary
    assert s["success_rate_pct"] == pytest.approx(50.0, abs=7.5)
    assert s["truncation_rate_pct"] == 0.0
    assert s["predicted_energy"] == pytest.approx(0.5 * (1 + 2) + 0.5 * 9)


def test_reproducible_and_counts(four_rooms):
    formula = "F(at_B & F(at_D & F at_CH))"
    p = plan(formula, four_rooms, 0.95)
    c = cfg(formula, "A", 100, 0.95, episodes=60, seed=5)
    a, b = evaluate(p, c), evaluate(p, c)
    assert a.episodes == b.episodes
    for r in a.episodes:
        assert r.recharges == r.trajectory.split().count("recharge")
        assert r.actions == len(r.trajectory.split())
        assert r.discounted_return == (0.95 ** r.actions if r.outcome == SUCCESS else 0.0)


def test_gamma_mismatch(detour):
    p = plan("F at_G", detour, 0.9)
    with pytest.raises(ValueError, match="gamma"):
        evaluate(p, cfg("F at_G", "S", 10, 0.8))


def test_csv_output(detour, tmp_path):
    p = plan("F at_G", detour, 0.95)
    c = cfg("F at_G", "S", 10, 0.95, episodes=7)
    assert run_name(c) == "F_at_G__S10__g0.95__seed0"
    episodes_csv, summary_csv = write_csv(evaluate(p, c), tmp_path / run_name(c))
    rows = list(csv.DictReader(episodes_csv.open()))
    assert len(rows) == 7 and rows[0]["episode"] == "0"
    assert {"outcome", "actions", "energy", "recharges", "discounted_return"} <= set(rows[0])
    (summary,) = list(csv.DictReader(summary_csv.open()))
    assert summary["formula"] == "F at_G" and summary["episodes"] == "7"
    assert {"success_rate_pct", "failure_rate_pct", "truncation_rate_pct",
            "empirical_discounted_value", "predicted_value", "vi_error_bound"} <= set(summary)
    assert summary["planner"] == "P1" and summary["policy_terminates"] == "True"
    assert float(summary["predicted_energy"]) == pytest.approx(2.8)
