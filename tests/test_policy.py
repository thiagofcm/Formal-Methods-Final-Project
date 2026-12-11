"""Mission, ProductPolicy (JSON save/load with fingerprints) and exact policy analysis."""

import json
from pathlib import Path

import pytest

from robot_env import RECHARGE, Action, EnvConfig, RobotMDP, State, load_config

pytest.importorskip("spot")
from robot_env.planners.p4_energy_discounted_reachability import plan_energy_from  # noqa: E402
from robot_env.analysis.monte_carlo import EvaluationConfig, evaluate  # noqa: E402
from robot_env.formal.mission import (  # noqa: E402
    Mission,
    MissionMismatchError,
    env_fingerprint,
    env_from_dict,
    env_to_dict,
)
from robot_env.planners.p1_discounted_reachability import plan  # noqa: E402
from robot_env.planners.base import policy_energy  # noqa: E402
from robot_env.policies.deterministic import ProductPolicy, parse_action  # noqa: E402
from robot_env.analysis.exact_metrics import analyze  # noqa: E402

from test_planning import detour_config  # noqa: E402

CONFIG = Path(__file__).resolve().parents[1] / "configs" / "four_rooms.yaml"
MISSION = "F(at_B & F at_D)"


@pytest.fixture(scope="module")
def four_rooms():
    return RobotMDP(load_config(CONFIG))


@pytest.fixture(scope="module")
def p1(four_rooms):
    return plan(MISSION, four_rooms, 0.95)


# ------------------------------------------------------------------ mission
def test_mission_classification_matches_plan(p1):
    m = p1.mission
    assert m is p1.mission and m.product is p1.product
    for x in p1.product.states():
        assert (m.is_success(x), m.is_terminal(x), m.is_feasible(x), m.failure_reason(x)) == \
            (p1.is_success(x), p1.is_terminal(x), p1.is_feasible(x), p1.failure_reason(x))
    assert {x for x in m.nonterminal_states()} == set(p1.policy())


def test_p4_shares_the_mission(p1):
    p4 = plan_energy_from(p1, State("A", 100))
    assert p4.mission is p1.mission
    assert p4.as_policy().info == {"planner": "P4", "gamma": 0.95, "initial_state": "<(A, 100), q0>"}


def test_environment_description_roundtrip(four_rooms):
    cfg = four_rooms.config
    back = env_from_dict(json.loads(json.dumps(env_to_dict(cfg))))
    assert back == cfg and env_fingerprint(back) == env_fingerprint(cfg)
    # drawing positions, initial state and max_steps do not define the dynamics
    assert env_fingerprint(cfg.with_initial("C", 7)) == env_fingerprint(cfg)
    # costs do
    d = env_to_dict(cfg)
    d["corridors"][0]["cost"] = [[13, 0.5], [38, 0.5]]
    assert env_fingerprint(env_from_dict(d)) != env_fingerprint(cfg)


# ------------------------------------------------------------- ProductPolicy
def test_policy_validation(p1):
    m = p1.mission
    x = p1.lift(State("A", 100))
    with pytest.raises(ValueError, match="not enabled"):
        ProductPolicy(m, {x: RECHARGE})  # A has no charger
    success = next(y for y in p1.product.states() if m.is_success(y))
    with pytest.raises(ValueError, match="terminal"):
        ProductPolicy(m, {success: Action.move("B")})
    assert parse_action("move(CH)") == Action.move("CH") and parse_action("recharge") == RECHARGE
    with pytest.raises(ValueError):
        parse_action("fly(B)")


@pytest.mark.parametrize("planner", ["P1", "P4"])
def test_save_load_roundtrip(p1, four_rooms, planner, tmp_path):
    p = p1 if planner == "P1" else plan_energy_from(p1, State("A", 100))
    pol = p.as_policy()
    assert pol.is_complete and len(pol) == len(p.policy())
    path = pol.save(tmp_path / "policy.json")
    data = json.loads(path.read_text())
    assert data["format"] == "robot-env/product-policy" and data["name"] == planner
    assert data["mission"]["formula"] == MISSION and data["info"]["gamma"] == 0.95

    for kwargs in ({}, {"mdp": four_rooms}, {"mission": p1.mission}):
        q = ProductPolicy.load(path, **kwargs)
        assert q == pol and q.name == planner and q.info == pol.info
        assert all(q.action(x) == p.action(x) for x in p.policy())
    # loaded without the planner (and without Spot): same episodes as the original
    q = ProductPolicy.load(path)
    c = EvaluationConfig("A", 100, 0.95, episodes=50, seed=3)
    assert evaluate(q, c).episodes == evaluate(pol, c).episodes
    assert analyze(q, State("A", 100), 0.95) == analyze(pol, State("A", 100), 0.95)


def test_load_rejects_mismatches(p1, four_rooms, tmp_path):
    path = p1.as_policy().save(tmp_path / "policy.json")
    # different corridor costs
    d = env_to_dict(four_rooms.config)
    d["corridors"][0]["cost"] = [[13, 0.5], [38, 0.5]]
    with pytest.raises(MissionMismatchError, match="environment"):
        ProductPolicy.load(path, mdp=RobotMDP(env_from_dict(d)))
    # another mission's product
    with pytest.raises(MissionMismatchError, match="DFA"):
        ProductPolicy.load(path, mission=Mission.build("F at_C", four_rooms))
    # tampered DFA
    data = json.loads(path.read_text())
    data["mission"]["dfa"]["accepting"] = []
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps(data))
    with pytest.raises(MissionMismatchError, match="fingerprint"):
        ProductPolicy.load(bad)
    # an action that is not enabled
    data = json.loads(path.read_text())
    data["policy"][0][3] = "move(NOWHERE)"
    bad.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="not enabled"):
        ProductPolicy.load(bad)
    with pytest.raises(ValueError, match="product-policy"):
        bad.write_text(json.dumps({"format": "other"}))
        ProductPolicy.load(bad)


# ----------------------------------------------------------------- analysis
@pytest.mark.parametrize("formula,gamma", [(MISSION, 0.95), ("F(at_B & F(at_D & F at_CH))", 0.9),
                                           ("!at_C U at_D", 0.8)])
def test_analysis_agrees_with_planner_values(four_rooms, formula, gamma):
    """The planner-independent analysis reproduces P1's exact V^pi and policy_energy
    from every feasible start."""
    p = plan(formula, four_rooms, gamma)
    pol = p.as_policy()
    for loc in four_rooms.locations:
        for b in (100, 60, 30):
            x0 = p.lift(State(loc, b))
            a = analyze(pol, x0, gamma)
            assert a.discounted_value == pytest.approx(p.policy_value(x0), abs=1e-10)
            e = policy_energy(p, x0)
            assert a.terminates == e.terminates
            assert a.termination_probability == pytest.approx(
                a.success_probability + a.failure_probability + 0.0) == 1.0 - a.nontermination_probability
            if e.terminates:
                assert a.expected_energy == pytest.approx(e.expected_energy, rel=1e-9, abs=1e-9)


def test_analysis_agrees_with_p4_lp(p1):
    for start in (State("A", 100), State("C", 70)):
        p4 = plan_energy_from(p1, start)
        a = analyze(p4.as_policy(), start, p1.gamma)
        assert a.expected_energy == pytest.approx(p4.lp.objective, rel=1e-6)


def test_analysis_undiscounted_and_monte_carlo():
    """Detour, gamma = 0.95 policy: S -> M (cost 1) -> G (fails w.p. 0.1)."""
    mdp = RobotMDP(detour_config())
    pol = plan("F at_G", mdp, 0.95).as_policy()
    a1 = analyze(pol, State("S", 10), 1.0)
    assert a1.success_probability == pytest.approx(0.9) == a1.discounted_value
    assert a1.expected_actions == pytest.approx(2.0) and a1.expected_recharges == 0.0
    assert a1.expected_energy == pytest.approx(1 + 0.9 * 1 + 0.1 * 9)
    s = evaluate(pol, EvaluationConfig("S", 10, 1.0, episodes=4000, seed=8)).summary
    assert s["empirical_success_probability"] == pytest.approx(a1.success_probability, abs=0.015)
    assert s["energy_mean_all"] == pytest.approx(a1.expected_energy, abs=0.1)


def test_analysis_non_terminating_policy():
    """Recharging forever at a charger, entered surely: never terminates and never succeeds."""
    mdp = RobotMDP(detour_config())
    m = Mission.build("F at_G", mdp)
    acts = {x: (RECHARGE if x.s.location == "CH" else Action.move("CH"))
            for x in m.nonterminal_states() if x.s.location in ("S", "CH")}
    a = analyze(ProductPolicy(m, acts, name="loop"), State("S", 10), 0.9)
    assert not a.terminates and a.success_probability == 0.0 and a.discounted_value == 0.0
    assert a.termination_probability == 0.0 and a.nontermination_probability == 1.0
    assert a.failure_probability == 0.0
    assert a.expected_actions is None and a.expected_energy is None and a.expected_recharges is None


def branch_config() -> EnvConfig:
    """S-X costs 2 (p .5), 4 (p .3) or 12 (p .2, > capacity: physical failure)."""
    return EnvConfig.from_dict({
        "battery": {"capacity": 10},
        "initial": {"location": "S", "battery": 10},
        "rooms": {"S": {}, "X": {}, "G": {}, "CH": {"charger": True}},
        "corridors": [
            {"between": ["S", "X"], "cost": {2: 0.5, 4: 0.3, 12: 0.2}},
            {"between": ["X", "G"], "cost": {1: 1.0}},
            {"between": ["X", "CH"], "cost": {1: 1.0}},
        ],
    })


def test_non_termination_is_not_zero_reachability():
    """From (X, 8) the policy goes to G (success); from (X, 6) it goes to CH and
    recharges forever. The policy does not terminate almost surely, yet succeeds
    with probability 0.5: success 0.5, failure 0.2, never terminates 0.3."""
    gamma = 0.9
    mdp = RobotMDP(branch_config())
    m = Mission.build("F at_G", mdp)
    acts = {}
    for x in m.nonterminal_states():
        loc, b = x.s.location, x.s.battery
        if loc == "S":
            acts[x] = Action.move("X")
        elif loc == "X":
            acts[x] = Action.move("G") if b == 8 else Action.move("CH")
        elif loc == "CH":
            acts[x] = RECHARGE
    pol = ProductPolicy(m, acts, name="partly-looping")
    a = analyze(pol, State("S", 10), gamma)
    assert not a.terminates
    assert a.success_probability == pytest.approx(0.5)
    assert a.failure_probability == pytest.approx(0.2)
    assert a.termination_probability == pytest.approx(0.7)
    assert a.nontermination_probability == pytest.approx(0.3)
    assert a.discounted_value == pytest.approx(0.5 * gamma)  # S-X-G: 2 actions
    assert a.expected_actions is None and a.expected_energy is None  # infinite
    assert analyze(pol, State("S", 10), 1.0).discounted_value == pytest.approx(0.5)

    # Monte Carlo agrees: the looping runs are the truncated episodes.
    s = evaluate(pol, EvaluationConfig("S", 10, gamma, episodes=4000, max_actions=30, seed=11)).summary
    assert s["empirical_success_probability"] == pytest.approx(0.5, abs=0.03)
    assert s["failure_rate_pct"] == pytest.approx(20.0, abs=2.5)
    assert s["truncation_rate_pct"] == pytest.approx(30.0, abs=2.5)
    assert s["empirical_discounted_value"] == pytest.approx(a.discounted_value, abs=0.03)


def test_analysis_partial_policy_and_terminal_start():
    mdp = RobotMDP(detour_config())
    m = Mission.build("F at_G", mdp)
    with pytest.raises(ValueError, match="no action"):
        analyze(ProductPolicy(m, {}), State("S", 10), 0.9)
    a = analyze(ProductPolicy(m, {}), State("G", 5), 0.9)  # already successful
    assert a.terminates and a.success_probability == 1.0 and a.expected_actions == 0.0
    assert a.termination_probability == 1.0 and a.nontermination_probability == 0.0
    with pytest.raises(ValueError, match="gamma"):
        analyze(ProductPolicy(m, {}), State("G", 5), 0.0)
