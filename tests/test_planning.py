"""Discounted reachability value iteration and greedy policy extraction.

The small "detour" layout has a hand-computable answer with a genuinely
stochastic outcome. From (S, 10), mission F at_G:
    direct   S-G costs 4 or 20 (p = 0.5 each): success w.p. 0.5 after 1 action,
             value gamma * 0.5;
    detour   S-M costs 1, then M-G costs 1 (p = 0.9) or 20 (p = 0.1):
             success w.p. 0.9 after 2 actions, value gamma^2 * 0.9.
The detour wins for gamma = 0.95 (0.81225 > 0.475); the risky direct
corridor wins for gamma = 0.5 (0.25 > 0.225).

The "doomed" layout makes a feasible mission impossible mid-run: from (S, 10),
S-M costs 1 or 9 (p = 0.5); M-G costs 2. Arriving at (M, 1) is neither a
physical failure nor a DFA trap, but success is unreachable.
"""

from pathlib import Path

import pytest

from robot_env import FAILURE, Action, EnvConfig, RobotMDP, State, load_config
from robot_env import RECHARGE as RECHARGE_

pytest.importorskip("spot")
from robot_env.formal.mission import MissionInfeasibleError, build_product, is_failed, is_success  # noqa: E402
from robot_env.planners.base import policy_energy, require_feasible  # noqa: E402
from robot_env.planners.p1_discounted_reachability import plan, plan_product, value_iteration  # noqa: E402
from robot_env.formal.product_mdp import ProductState  # noqa: E402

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


def doomed_config() -> EnvConfig:
    return EnvConfig.from_dict({
        "battery": {"capacity": 10},
        "initial": {"location": "S", "battery": 10},
        "rooms": {"S": {}, "M": {}, "G": {}, "CH": {"charger": True}},  # CH is isolated
        "corridors": [
            {"between": ["S", "M"], "cost": {1: 0.5, 9: 0.5}},
            {"between": ["M", "G"], "cost": {2: 1.0}},
        ],
    })


@pytest.fixture(scope="module")
def detour():
    return RobotMDP(detour_config())


@pytest.fixture(scope="module")
def four_rooms():
    return RobotMDP(load_config(CONFIG))


# --------------------------------------------------------------- hand-computed
@pytest.mark.parametrize(
    "gamma, value, action",
    # reward-based: a success after n actions is worth gamma^(n-1)
    # direct S-G: 1 action, success 0.5 -> 0.5; detour S-M-G: 2 actions, success 0.9 -> gamma * 0.9
    [(0.95, 0.95 * 0.9, Action.move("M")), (0.5, 0.5, Action.move("G"))],
)
def test_detour_values_and_policy(detour, gamma, value, action):
    p = plan("F at_G", detour, gamma, accuracy=1e-12)
    x0 = p.lift(State("S", 10))
    assert 0.0 < p.value(x0) < 1.0  # genuinely stochastic reachability
    assert p.value(x0) == pytest.approx(value, abs=1e-10)
    assert p.policy_value(x0) == pytest.approx(value, abs=1e-10)
    assert p.action(x0) == action
    q = p.q_values(x0)
    assert q[Action.move("G")] == pytest.approx(0.5, abs=1e-10)
    assert q[Action.move("M")] == pytest.approx(gamma * 0.9, abs=1e-10)


def test_detour_from_m(detour):
    p = plan("F at_G", detour, 0.95, accuracy=1e-12)
    x = p.lift(State("M", 9))
    assert p.action(x) == Action.move("G")
    assert p.value(x) == pytest.approx(0.9, abs=1e-10)  # one action, success 0.9


# --------------------------------------------------------------- fixed states
def test_fixed_values(detour):
    p = plan("F at_G", detour, 0.9)
    prod = p.product
    q_acc = p.dfa.start({"at_G"})
    q0 = p.dfa.start({"at_S"})
    assert p.value(ProductState(State("G", 3), q_acc)) == 0.0           # success: terminal, no more reward
    assert p.value(ProductState(FAILURE, q0)) == 0.0                    # physical failure
    failed_but_accepting = ProductState(FAILURE, q_acc)
    assert prod.is_accepting(failed_but_accepting)                      # DFA accepts ...
    assert not is_success(prod, failed_but_accepting)                   # ... but it is not success
    assert p.value(failed_but_accepting) == 0.0
    for x in prod.states():
        if p.is_terminal(x):
            assert p.action(x) is None
            assert p.value(x) == 0.0  # every terminal state, success included
        else:
            assert p.value(x) > 0.0 and p.action(x) is not None


def test_trap_states_are_zero(four_rooms):
    p = plan("!at_C U at_D", four_rooms, 0.9)
    x = p.lift(State("C", 100))
    assert p.product.is_trap(x) and is_failed(p.product, x)
    assert p.value(x) == 0.0 and p.action(x) is None
    assert all(p.value(y) == 0.0 for y in p.product.trap_states())


def test_initial_success(four_rooms):
    p = plan("F at_A", four_rooms, 0.9)
    x = p.lift(State("A", 30))
    # trivially satisfied: no transition earns the reward (reported separately in experiments)
    assert is_success(p.product, x) and p.value(x) == 0.0 and p.action(x) is None


# --------------------------------------------------------------- four rooms
def test_mission_from_full_battery(four_rooms):
    """A-B (<= 38) then B-D (<= 50) never fails from 100: two actions, V = gamma."""
    p = plan(MISSION, four_rooms, 0.95)
    x0 = p.lift(State("A", 100))
    assert p.value(x0) == pytest.approx(0.95, abs=1e-7)
    assert p.action(x0) == Action.move("B")
    assert p.action(p.lift(State("B", 62))) == Action.move("D")


def test_stochastic_four_rooms_mission(four_rooms):
    p = plan("F(at_B & F(at_D & F at_CH))", four_rooms, 0.95)
    x0 = p.lift(State("A", 100))
    assert 0.0 < p.value(x0) < 0.95**2  # three actions at least; some risk of depletion is unavoidable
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
        if p.is_terminal(x):
            assert p.q_values(x) == {}
            continue
        q = p.q_values(x)
        assert set(q) == set(prod.actions(x))
        assert p.value(x) == pytest.approx(max(q.values()), abs=1e-9)
        assert q[p.action(x)] == max(q.values())  # greedy
        assert 0.0 <= p.value(x) <= 1.0  # E[gamma^(T-1) 1{success}]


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
        if p.is_terminal(x):
            assert x not in pol
        else:
            assert pol[x] in p.product.actions(x)


# --------------------------------------------------------------- impossible missions
def test_impossible_states_are_terminal_failures():
    p = plan("F at_G", RobotMDP(doomed_config()), 0.9)
    x0 = p.lift(State("S", 10))
    assert p.value(x0) == pytest.approx(0.9 * 0.5) and p.is_feasible(x0)  # S-M-G: 2 actions, success 0.5
    doomed = p.lift(State("M", 1))  # M-G costs 2 > 1; going back cannot help
    assert not p.product.is_terminal(doomed)          # the product MDP itself goes on ...
    assert p.is_terminal(doomed) and p.is_impossible(doomed) and p.is_failed(doomed)
    assert p.failure_reason(doomed) == "impossible"
    assert p.value(doomed) == 0.0 and p.action(doomed) is None
    assert [o.next_state for o in p.product.transitions(x0, Action.move("M"))] == [p.lift(State("M", 9)), doomed]
    with pytest.raises(MissionInfeasibleError):
        require_feasible(p, doomed)


def test_tiny_positive_value_is_not_impossible(four_rooms):
    """Zero reachability is decided on the graph, not by thresholding V: with
    gamma = 0.01 many states have 0 < V* < accuracy, so value iteration leaves
    V = 0.0 there, yet the mission is still possible and the episode goes on."""
    p = plan("F(at_B & F(at_D & F at_CH))", four_rooms, 0.01)
    x0 = p.lift(State("A", 100))
    assert 0.0 < p.value(x0) < 1e-5 and p.is_feasible(x0) and not p.is_terminal(x0)
    below_accuracy = [x for x in p.product.states() if not p.is_terminal(x) and p.value(x) == 0.0]
    assert below_accuracy
    for x in below_accuracy:
        assert p.is_feasible(x) and not p.is_impossible(x) and p.action(x) is not None
    for x in p.product.states():
        if p.is_impossible(x):
            assert p.value(x) == 0.0 and p.action(x) is None


def test_failure_reasons(four_rooms):
    p = plan("!at_C U at_D", four_rooms, 0.9)
    assert p.failure_reason(p.lift(State("C", 50))) == "trap"
    assert p.failure_reason(p.lift(FAILURE)) == "battery"
    assert p.failure_reason(p.lift(State("D", 50))) is None  # success
    assert p.failure_reason(p.lift(State("A", 50))) is None  # still running


# --------------------------------------------------------------- energy / termination
def test_policy_energy_detour(detour):
    """S-M (1), then M-G: 1 w.p. 0.9, else fails drawing the remaining 9 units."""
    p = plan("F at_G", detour, 0.95)
    rep = policy_energy(p, p.lift(State("S", 10)))
    assert rep.terminates
    assert rep.expected_energy == pytest.approx(1 + 0.9 * 1 + 0.1 * 9)


def test_policy_energy_initial_success(four_rooms):
    p = plan("F at_A", four_rooms, 0.9)
    rep = policy_energy(p, p.lift(State("A", 3)))
    assert rep.terminates and rep.expected_energy == 0.0 and rep.reachable_states == 1


def test_nontermination_reported_separately(detour):
    """Recharging forever never terminates but consumes no energy: report
    non-termination instead of an (infinite) energy."""
    p = plan("F at_G", detour, 0.95)
    q = p.lift(State("S", 10)).q
    loop = p.with_actions({ProductState(State("CH", 9), q): RECHARGE_,
                           ProductState(State("CH", 10), q): RECHARGE_})
    rep = policy_energy(loop, ProductState(State("CH", 9), q))
    assert not rep.terminates and rep.expected_energy is None
    assert loop.check.allowed_gap is None and loop.planner == "custom"
