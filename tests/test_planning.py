"""Discounted reachability value iteration and greedy policy extraction.

The small "detour" layout has a hand-computable answer with a genuinely
stochastic outcome. From (S, 10), mission F at_G:
    direct   S-G costs 4 or 20 (p = 0.5 each): success w.p. 0.5 after 1 action,
             value gamma * 0.5;
    detour   S-M costs 1, then M-G costs 1 (p = 0.9) or 20 (p = 0.1):
             success w.p. 0.9 after 2 actions, value gamma^2 * 0.9.
The detour wins for gamma = 0.95 (0.81225 > 0.475); the risky direct
corridor wins for gamma = 0.5 (0.25 > 0.225).
"""

from pathlib import Path

import pytest

from robot_env import FAILURE, Action, EnvConfig, RobotMDP, State, load_config

pytest.importorskip("spot")
from robot_env.planning import (  # noqa: E402
    build_product,
    is_failed,
    is_success,
    plan,
    plan_product,
    value_iteration,
)
from robot_env.product_mdp import ProductState  # noqa: E402

CONFIG = Path(__file__).resolve().parents[1] / "configs" / "four_rooms.yaml"
MISSION = "F(at_B & F at_D)"


def detour_config(**extra) -> EnvConfig:
    d = {
        "battery": {"capacity": 10},
        "initial": {"location": "S", "battery": 10},
        "rooms": {"S": {}, "M": {}, "G": {}, "CH": {"charger": True}},
        "corridors": [
            {"between": ["S", "G"], "cost": {4: 0.5, 20: 0.5}},
            {"between": ["S", "M"], "cost": {1: 1.0}},
            {"between": ["M", "G"], "cost": {1: 0.9, 20: 0.1}},
            {"between": ["S", "CH"], "cost": {1: 1.0}},
        ],
    }
    d.update(extra)
    return EnvConfig.from_dict(d)


@pytest.fixture(scope="module")
def detour():
    return RobotMDP(detour_config())


@pytest.fixture(scope="module")
def four_rooms():
    return RobotMDP(load_config(CONFIG))


# --------------------------------------------------------------- hand-computed
@pytest.mark.parametrize(
    "gamma, value, action",
    [(0.95, 0.95**2 * 0.9, Action.move("M")), (0.5, 0.5 * 0.5, Action.move("G"))],
)
def test_detour_values_and_policy(detour, gamma, value, action):
    p = plan("F at_G", detour, gamma, accuracy=1e-12)
    x0 = p.lift(State("S", 10))
    assert 0.0 < p.value(x0) < 1.0  # genuinely stochastic reachability
    assert p.value(x0) == pytest.approx(value, abs=1e-10)
    assert p.policy_value(x0) == pytest.approx(value, abs=1e-10)
    assert p.action(x0) == action
    q = p.q_values(x0)
    assert q[Action.move("G")] == pytest.approx(gamma * 0.5, abs=1e-10)
    assert q[Action.move("M")] == pytest.approx(gamma**2 * 0.9, abs=1e-10)


def test_detour_from_m(detour):
    p = plan("F at_G", detour, 0.95, accuracy=1e-12)
    x = p.lift(State("M", 9))
    assert p.action(x) == Action.move("G")
    assert p.value(x) == pytest.approx(0.95 * 0.9, abs=1e-10)


# --------------------------------------------------------------- fixed states
def test_fixed_values(detour):
    p = plan("F at_G", detour, 0.9)
    prod = p.product
    q_acc = p.dfa.start({"at_G"})
    q0 = p.dfa.start({"at_S"})
    assert p.value(ProductState(State("G", 3), q_acc)) == 1.0           # success
    assert p.value(ProductState(FAILURE, q0)) == 0.0                    # physical failure
    failed_but_accepting = ProductState(FAILURE, q_acc)
    assert prod.is_accepting(failed_but_accepting)                      # DFA accepts ...
    assert not is_success(prod, failed_but_accepting)                   # ... but it is not success
    assert p.value(failed_but_accepting) == 0.0
    for x in prod.states():
        if prod.is_terminal(x):
            assert p.action(x) is None
            assert p.value(x) == (1.0 if is_success(prod, x) else 0.0)


def test_trap_states_are_zero(four_rooms):
    p = plan("!at_C U at_D", four_rooms, 0.9)
    x = p.lift(State("C", 100))
    assert p.product.is_trap(x) and is_failed(p.product, x)
    assert p.value(x) == 0.0 and p.action(x) is None
    assert all(p.value(y) == 0.0 for y in p.product.trap_states())


def test_initial_success(four_rooms):
    p = plan("F at_A", four_rooms, 0.9)
    x = p.lift(State("A", 30))
    assert is_success(p.product, x) and p.value(x) == 1.0 and p.action(x) is None


# --------------------------------------------------------------- four rooms
def test_mission_from_full_battery(four_rooms):
    """A-B (<= 38) then B-D (<= 50) never fails from 100: V = gamma^2."""
    p = plan(MISSION, four_rooms, 0.95)
    x0 = p.lift(State("A", 100))
    assert p.value(x0) == pytest.approx(0.95**2, abs=1e-7)
    assert p.action(x0) == Action.move("B")
    assert p.action(p.lift(State("B", 62))) == Action.move("D")


def test_stochastic_four_rooms_mission(four_rooms):
    p = plan("F(at_B & F(at_D & F at_CH))", four_rooms, 0.95)
    x0 = p.lift(State("A", 100))
    assert 0.0 < p.value(x0) < 0.95**3  # some risk of depletion is unavoidable
    assert p.policy_value(x0) == pytest.approx(p.value(x0), abs=1e-6)


@pytest.mark.parametrize("formula", [MISSION, "F at_B & F at_D", "!at_C U at_D",
                                     "F(at_B & X at_CH)", "F(at_B & F(at_D & F at_CH))"])
def test_bellman_consistency_and_certificate(four_rooms, formula):
    gamma = 0.9
    p = plan(formula, four_rooms, gamma, accuracy=1e-9)
    prod = p.product
    assert p.vi.converged and p.vi.error_bound <= 1e-9
    assert p.vi.error_bound == pytest.approx(p.vi.bellman_residual / (1 - gamma))
    assert p.check.max_gap <= p.check.allowed_gap
    for x in prod.states():
        if prod.is_terminal(x):
            continue
        q = p.q_values(x)
        assert set(q) == set(prod.actions(x))
        assert p.value(x) == pytest.approx(max(q.values()), abs=1e-9)
        assert q[p.action(x)] == max(q.values())  # greedy
        assert 0.0 <= p.value(x) <= gamma


# --------------------------------------------------------------- interface
@pytest.mark.parametrize("gamma", [1.0, 0.0, -0.5, 1.5])
def test_gamma_must_be_discounted(detour, gamma):
    with pytest.raises(ValueError, match="gamma"):
        plan("F at_G", detour, gamma)


def test_accuracy_controls_iterations(detour):
    prod = build_product("F(at_M & F at_G)", detour)
    _, loose = value_iteration(prod, 0.9, accuracy=1e-2)
    _, tight = value_iteration(prod, 0.9, accuracy=1e-12)
    assert loose.converged and tight.converged
    assert loose.error_bound <= 1e-2 and tight.error_bound <= 1e-12
    assert tight.iterations >= loose.iterations


def test_max_iter_failure_reported(four_rooms):
    prod = build_product("F(at_B & F(at_D & F at_CH))", four_rooms)
    _, res = value_iteration(prod, 0.99, accuracy=1e-12, max_iter=2)
    assert not res.converged and res.iterations == 2
    with pytest.raises(RuntimeError, match="did not reach"):
        plan_product(prod, 0.99, accuracy=1e-12, max_iter=2)


def test_policy_is_enabled_everywhere(four_rooms):
    p = plan(MISSION, four_rooms, 0.95)
    pol = p.policy()
    for x in p.product.states():
        if p.product.is_terminal(x):
            assert x not in pol
        else:
            assert pol[x] in p.product.actions(x)
