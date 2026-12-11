"""Undiscounted occupancy-measure LPs and policy recovery by normalization (occupancy.py)."""

import numpy as np
import pytest

from robot_env import State

pytest.importorskip("spot")
from robot_env.solvers.occupancy import (  # noqa: E402
    ExtraRow,
    OccupancyLPError,
    solve_occupancy_lp,
    occupancy_policy,
    success_coefficients,
)
from robot_env.solvers.markov_chain import expected_totals, terminates_everywhere  # noqa: E402
from robot_env.planners.p2_undiscounted_reachability import plan as plan_reachability  # noqa: E402

from test_reachability_planning import env, loop_mdp  # noqa: E402


def two_routes():
    """S-A-G costs 1+1, S-B-G costs 4+4, both sure."""
    return env({"S": {}, "A": {}, "B": {}, "G": {}, "CH": {"charger": True}},
               [("S", "A", {1: 1.0}), ("A", "G", {1: 1.0}), ("S", "B", {4: 1.0}), ("B", "G", {4: 1.0})])


def test_min_and_max_energy_with_certificate():
    p = plan_reachability("F at_G", two_routes())
    c = p._c
    i0 = c.index[p.lift(State("S", 10))]
    allowed = np.ones(c.num_pairs, dtype=bool)
    lo = solve_occupancy_lp(c, i0, allowed, c.pair_energy, "min")
    assert lo.objective == pytest.approx(2.0)
    assert lo.dual_violation < 1e-9 and lo.slackness_violation < 1e-9 and lo.duality_gap < 1e-9
    # max over the actions that move toward G: the expensive route
    # (without a reachable charger even cycles end: the battery runs out)
    toward = np.array([c.states[s].s.location == "S" or str(a) == "move(G)"
                       for s, a in zip(c.pair_state, c.pair_action)])
    hi = solve_occupancy_lp(c, i0, toward, c.pair_energy, "max")
    assert hi.objective == pytest.approx(8.0)
    assert hi.dual_violation < 1e-9 and hi.duality_gap < 1e-9 and hi.split_states == 0


def test_unbounded_max_is_an_error():
    """With a charger, CH <-> A round trips (energy 2, recharge free) can repeat forever."""
    p = plan_reachability("F at_G", loop_mdp())
    c = p._c
    with pytest.raises(OccupancyLPError, match="unbounded"):
        solve_occupancy_lp(c, c.index[p.lift(State("CH", 10))], np.ones(c.num_pairs, dtype=bool),
                           c.pair_energy, "max")


def test_success_row_is_the_success_probability():
    """S-G: 1 action, fails w.p. .5; S-M-G sure. Requiring success >= 1 forces the long route."""
    mdp = env({"S": {}, "M": {}, "G": {}, "CH": {"charger": True}},
              [("S", "G", {1: 0.5, 20: 0.5}), ("S", "M", {3: 1.0}), ("M", "G", {3: 1.0})])
    p = plan_reachability("F at_G", mdp)
    c = p._c
    i0 = c.index[p.lift(State("S", 10))]
    allowed = np.ones(c.num_pairs, dtype=bool)
    free = solve_occupancy_lp(c, i0, allowed, c.pair_energy, "min")
    assert free.objective == pytest.approx(0.5 * 1 + 0.5 * 10)  # energy drawn = min(cost, battery)
    row = ExtraRow("success", success_coefficients(c), ">=", 1.0 - 1e-9)
    sure = solve_occupancy_lp(c, i0, allowed, c.pair_energy, "min", [row])
    assert sure.objective == pytest.approx(6.0) and sure.extra_values["success"] == pytest.approx(1.0)
    assert sure.extra_duals["success"] < 0  # binding: more success costs energy
    assert sure.duality_gap < 1e-9 and sure.dual_violation < 1e-9


def test_normalized_policy_terminates_despite_zero_cost_self_loops():
    """Recharging at full battery is a self-loop with energy 0. With every action allowed (loops
    included), the min-energy occupation measure is finite, so its normalized policy terminates from x0
    and has the LP's energy; the loop gets no flow at a vertex solution."""
    p = plan_reachability("F at_G", loop_mdp())
    c = p._c
    allowed = np.ones(c.num_pairs, dtype=bool)
    i0 = c.index[p.lift(State("CH", 10))]
    sol = solve_occupancy_lp(c, i0, allowed, c.pair_energy, "min")
    pi, pairs, split = occupancy_policy(c, sol.flow, p._policy_pairs)
    assert split == 0
    occupied = np.flatnonzero(pi > 0)
    for k in occupied:
        x, a = c.states[int(c.pair_state[k])], c.pair_action[k]
        assert not (str(a) == "recharge" and x.s.battery == 10), x
        assert pi[k] == pytest.approx(1.0)
    assert terminates_everywhere(c, pairs)
    energy = expected_totals(c, pairs, c.pair_energy)
    assert energy[i0] == pytest.approx(sol.objective)


