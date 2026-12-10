"""StochasticProductPolicy: validation and JSON round trip."""

import random
from pathlib import Path

import pytest

from robot_env import RobotMDP, State, load_config
from robot_env.environment.model import RECHARGE, Action
from robot_env.planners.p1_discounted_reachability import plan
from robot_env.policies.stochastic import StochasticProductPolicy

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def mission():
    mdp = RobotMDP(load_config(ROOT / "configs" / "grid_onediag.yaml"))
    return plan("F at_CH2", mdp, 0.95).mission


def test_round_trip_and_sampling(mission, tmp_path):
    x = mission.lift(State("CH", 100))
    pol = StochasticProductPolicy(mission, {x: {RECHARGE: 0.9, Action.move("E"): 0.1}}, name="t", info={"eps": 0.1})
    back = StochasticProductPolicy.load(pol.save(tmp_path / "p.json"), mission=mission)
    assert back.distribution(x) == pytest.approx({RECHARGE: 0.9, Action.move("E"): 0.1})
    assert back.info == {"eps": 0.1} and back.randomized_states() == [x] and not back.is_deterministic
    rng = random.Random(0)
    freq = sum(back.sample(x, rng) == RECHARGE for _ in range(4000)) / 4000
    assert freq == pytest.approx(0.9, abs=0.03)


def test_rejects_bad_distributions(mission):
    x = mission.lift(State("CH", 100))
    with pytest.raises(ValueError):
        StochasticProductPolicy(mission, {x: {RECHARGE: 0.5}})
    with pytest.raises(ValueError):
        StochasticProductPolicy(mission, {x: {Action.move("A"): 1.0}})


# ------------------------------------------------------------------ evaluation and exact analysis
def _loop_policy(mission):
    """Deterministic P1 policy, except at (CH, 100): recharge w.p. 0.9 (free loop), else its action."""
    from robot_env.planners.p1_discounted_reachability import plan as _plan
    p1 = _plan("F at_CH2", mission.mdp, 0.95)
    acts = dict(p1.policy())
    x = mission.lift(State("CH", 100))
    dists = {y: {a: 1.0} for y, a in acts.items()}
    base = acts[x]
    dists[x] = {RECHARGE: 0.9, base: 0.1}
    return p1, StochasticProductPolicy(p1.mission, dists, name="loop0.9"), x


def test_deterministic_policy_gives_identical_episodes(mission):
    from robot_env.analysis.monte_carlo import EvaluationConfig, evaluate
    from robot_env.planners.p1_discounted_reachability import plan as _plan
    p1 = _plan("F at_CH2", mission.mdp, 0.95)
    det = p1.as_policy()
    cfg = EvaluationConfig("A", 100, 0.95, episodes=200, seed=3)
    a = evaluate(det, cfg)
    b = evaluate(StochasticProductPolicy.from_deterministic(det), cfg)
    assert a.episodes == b.episodes
    assert b.summary["policy_type"] == "randomized" and a.summary["policy_type"] == "deterministic"


def test_randomized_analysis_and_monte_carlo_agree(mission):
    import math
    import numpy as np
    from robot_env.analysis.monte_carlo import EvaluationConfig, evaluate
    from robot_env.analysis.exact_metrics import analyze
    from robot_env.analysis.policy_sets import chain_metrics, metric_weights
    p1, pol, x = _loop_policy(mission)
    c = p1._c
    pi = np.zeros(c.num_pairs)
    for y, d in pol.items():
        for k in c.pairs_of(c.index[y]):
            pi[k] = d.get(c.pair_action[k], 0.0)
    ex = chain_metrics(c, pi, c.index[x], 0.95, metric_weights(c, 0.95))
    an = analyze(pol, x, 0.95)
    assert an.terminates
    for k, v in (("success", an.success_probability), ("discounted", an.discounted_value),
                 ("energy", an.expected_energy), ("actions", an.expected_actions),
                 ("recharges", an.expected_recharges)):
        assert v == pytest.approx(ex[k], rel=1e-9, abs=1e-12)
    assert ex["recharges"] == pytest.approx(9.0)         # geometric number of extra recharges
    ev = evaluate(pol, EvaluationConfig("CH", 100, 0.95, episodes=4000, seed=1))
    s = ev.summary
    for mc, sd, exact in ((s["recharges_mean_all"], s["recharges_std_all"], ex["recharges"]),
                          (s["actions_mean_all"], s["actions_std_all"], ex["actions"]),
                          (s["empirical_discounted_value"], s["empirical_value_stderr"] * math.sqrt(4000),
                           ex["discounted"])):
        assert abs(mc - exact) <= 4.5 * sd / math.sqrt(4000)
