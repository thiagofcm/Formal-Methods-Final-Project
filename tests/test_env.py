from collections import Counter
from pathlib import Path

import pytest

from robot_env import (
    FAILURE,
    RECHARGE,
    Action,
    ConfigError,
    EnvConfig,
    RobotEnv,
    RobotMDP,
    State,
    load_config,
)

CONFIG = Path(__file__).resolve().parents[1] / "configs" / "four_rooms.yaml"


@pytest.fixture
def cfg() -> EnvConfig:
    return load_config(CONFIG)


@pytest.fixture
def mdp(cfg) -> RobotMDP:
    return RobotMDP(cfg)


def base_dict():
    return {
        "battery": {"capacity": 10},
        "initial": {"location": "X", "battery": 10},
        "rooms": {"X": {}, "CH": {"charger": True}},
        "corridors": [{"between": ["X", "CH"], "cost": {2: 0.5, 4: 0.5}}],
    }


# ----------------------------------------------------------------------- config
def test_layout(mdp):
    assert set(mdp.locations) == {"A", "B", "C", "D", "CH"}
    assert mdp.chargers == {"CH"}
    assert set(mdp.neighbors("B")) == {"A", "D", "CH"}
    assert set(mdp.neighbors("CH")) == {"B", "C"}
    assert mdp.initial_state == State("A", 100)


@pytest.mark.parametrize(
    "mutate",
    [
        lambda d: d["corridors"][0].update(cost={2: 0.5, 4: 0.4}),  # does not sum to 1
        lambda d: d["corridors"][0].update(cost={-1: 1.0}),  # negative cost
        lambda d: d["corridors"][0].update(between=["X", "Z"]),  # unknown room
        lambda d: d["corridors"].append({"between": ["CH", "X"], "cost": {1: 1.0}}),  # duplicate
        lambda d: d["initial"].update(battery=11),  # above capacity
        lambda d: d["rooms"]["CH"].update(charger=False),  # no charger
    ],
)
def test_invalid_configs(mutate):
    d = base_dict()
    mutate(d)
    with pytest.raises(ConfigError):
        EnvConfig.from_dict(d)


def test_symmetric_costs(mdp):
    for c in mdp.config.corridors:
        a, b = c.endpoints
        assert mdp.cost_distribution(a, b) == mdp.cost_distribution(b, a)


# ------------------------------------------------------------------------ model
def test_state_space(mdp):
    states = list(mdp.states())
    assert len(states) == mdp.num_states == 5 * 101 + 1
    assert len(set(states)) == len(states)


def test_actions(mdp):
    assert set(mdp.actions(State("A", 10))) == {Action.move("B"), Action.move("C")}
    assert RECHARGE in mdp.actions(State("CH", 10))
    assert RECHARGE not in mdp.actions(State("B", 10))
    assert mdp.actions(FAILURE) == ()
    assert mdp.is_absorbing(FAILURE)


def test_transitions_are_distributions(mdp):
    for s in mdp.states():
        for a in mdp.actions(s):
            outs = mdp.transitions(s, a)
            assert sum(o.probability for o in outs) == pytest.approx(1.0)
            for o in outs:
                assert mdp.is_valid_state(o.next_state)


def test_move_transitions(mdp):
    # A-B: 13 w.p. 0.6, 38 w.p. 0.4
    assert mdp.successor_distribution(State("A", 50), Action.move("B")) == pytest.approx(
        {State("B", 37): 0.6, State("B", 12): 0.4}
    )
    # exactly enough battery is allowed (arrive with 0); more than available fails
    assert mdp.successor_distribution(State("A", 13), Action.move("B")) == pytest.approx(
        {State("B", 0): 0.6, FAILURE: 0.4}
    )
    assert mdp.successor_distribution(State("A", 12), Action.move("B")) == {FAILURE: 1.0}


def test_recharge(mdp):
    (o,) = mdp.transitions(State("CH", 3), RECHARGE)
    assert o.next_state == State("CH", 100) and o.probability == 1.0 and o.cost == 0
    with pytest.raises(ValueError):
        mdp.transitions(State("A", 3), RECHARGE)


def test_labels(mdp):
    assert mdp.labels(State("B", 7)) == {"at_B"}
    assert mdp.labels(FAILURE) == {"failed"}
    assert set(mdp.atomic_propositions) == {"at_A", "at_B", "at_C", "at_D", "at_CH", "failed"}


# -------------------------------------------------------------------------- env
def test_step_and_history(cfg):
    env = RobotEnv(cfg, seed=0)
    s, info = env.reset()
    assert s == State("A", 100) and info["labels"] == {"at_A"}
    r = env.step(Action.move("B"))
    assert r.state.location == "B" and r.cost in (13, 38)
    assert r.state.battery == 100 - r.cost
    assert not r.terminated and not r.truncated
    assert len(env.history) == 1 and env.steps == 1
    with pytest.raises(ValueError):
        env.step(Action.move("C"))  # B-C not connected


def test_seed_reproducibility(cfg):
    def rollout(seed):
        env = RobotEnv(cfg, seed=seed)
        costs = []
        for _ in range(20):
            env.reset(initial_state=State("A", 100))
            costs.append(env.step(Action.move("B")).cost)
        return costs

    assert rollout(123) == rollout(123)


def test_empirical_frequencies(cfg):
    env = RobotEnv(cfg, seed=7)
    counts = Counter()
    n = 20000
    for _ in range(n):
        env.reset(initial_state=State("A", 100))
        counts[env.step(Action.move("B")).cost] += 1
    assert counts[13] / n == pytest.approx(0.6, abs=0.015)
    assert counts[38] / n == pytest.approx(0.4, abs=0.015)


def test_failure_terminates(cfg):
    env = RobotEnv(cfg, seed=0)
    env.reset(initial_state=State("A", 12))
    r = env.step(Action.move("B"))
    assert r.state == FAILURE and r.terminated
    assert r.info["labels"] == {"failed"}
    with pytest.raises(RuntimeError):
        env.step(Action.move("A"))


def test_truncation():
    d = base_dict()
    d["max_steps"] = 2
    env = RobotEnv(EnvConfig.from_dict(d), seed=0)
    env.reset(initial_state=State("CH", 10))
    assert not env.step(RECHARGE).truncated
    assert env.step(RECHARGE).truncated
