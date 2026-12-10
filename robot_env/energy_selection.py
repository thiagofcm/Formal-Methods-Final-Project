"""Worst-case energy selection among a planner's optimal policies.

For a unified comparison every planner is represented by ONE deterministic
policy chosen by the same final criterion: among the policies that satisfy
the planner's own objectives, the one with the LARGEST expected total energy
from the initial state x0. This shows how much energy a planner may consume
when energy is not part of its objective.

    P1  max discounted reachability                      -> max expected energy
    P2  max success probability -> min expected actions   -> max expected energy
    P3  max success probability -> min expected energy    (energy fixed: redundant)
    P4  max discounted reachability -> min expected energy (energy fixed: redundant)

P1 and P2: the policies optimal from x0 are exactly the policies that use, at
every state they visit, an action of an "optimal face" F (and terminate):
    P1  F = A* = {a : Q_gamma(x,a)[V] >= V(x) - tau}   (P4's optimal_action_mask)
    P2  F = {a in A2 : 1 + sum_x' P(x'|x,a) h(x') = h(x)}, h = P2's minimum
        expected number of actions (step-optimal actions among A2).
The worst case is the occupancy LP (occupancy.py) from x0 over F:
    max  sum d(x,a) c(x,a)   s.t. flow conservation from x0, d >= 0 on F.
It is bounded because every policy over F terminates:
    P1  a closed class of nonterminal states under A* actions would force
        V* <= tau / (1 - gamma) on it, while V* > 0 is far larger there;
        recharging at full battery has Q = gamma V < V and is not in A*.
    P2  every action costs one step, so a cycle of step-optimal actions would
        make h infinite.
(An unbounded LP is reported as an error, never as a number.) The minimum
over F is solved too: [min, max] is the planner's energy range from x0; for P1
the minimum is P4's energy. The policy is extracted by progress ranking over
the positive-flow face actions (occupancy.support_ranking_pairs); states not
visited from x0 keep the planner's own action.

Checks (RuntimeError if violated):
    P1  the selected policy terminates from x0; its discounted value equals
        P1's within the A* tolerance tau / (1 - gamma) (and V everywhere,
        through Plan.with_policy); its energy equals the LP maximum.
    P2  terminates everywhere; success probability = V2 everywhere; expected
        actions from x0 = P2's minimum; energy = the LP maximum.
P3 and P4 are returned unchanged: their energy is already the minimum, and
the maximum over their optimal policies is that same value.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

from .model import State
from .occupancy import (
    FLOW_TOLERANCE,
    OccupancySolution,
    energy_close,
    expected_totals,
    reachable_decisions,
    solve_occupancy_lp,
    support_ranking_pairs,
    terminates_everywhere,
)
from .planning import SOLVER_TOLERANCE, Plan, policy_energy, require_feasible
from .policy import ProductPolicy
from .product_mdp import ProductState

WORST_CASE = "worst_case_energy"     # max energy among the planner's optimal policies
FIXED = "energy_fixed_by_objective"  # P3, P4: energy already minimized
PLANNER_POLICY = "planner"           # the planner's own policy (tie-breaks by action order)

STEP_RTOL = 1e-9   # step-optimality tolerance (as in P2's shortest-path iteration)


@dataclass(frozen=True)
class EnergySelection:
    planner: str
    rule: str
    initial_state: ProductState
    policy: ProductPolicy
    base_energy: float | None        # the planner's own policy, from x0 (None: no termination)
    selected_energy: float | None    # the selected policy, from x0
    energy_min: float | None         # min over the planner's optimal policies from x0
    energy_max: float | None         # max over the planner's optimal policies from x0
    face_pairs: int | None           # actions in the optimal face (P1, P2)
    visited_states: int | None       # nonterminal states visited by the selected policy
    lp_max: OccupancySolution | None = None
    lp_min: OccupancySolution | None = None
    checks: dict[str, Any] = field(default_factory=dict)

    def verification(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "energy_selection": self.rule,
            "selection_initial_state": str(self.initial_state),
            "base_policy_energy_x0": self.base_energy,
            "selected_policy_energy_x0": self.selected_energy,
            "optimal_energy_min_x0": self.energy_min,
            "optimal_energy_max_x0": self.energy_max,
            "optimal_face_pairs": self.face_pairs,
            "selected_visited_states": self.visited_states,
        }
        if self.lp_max is not None:
            out.update(self.lp_max.summary("worst_lp"))
        if self.lp_min is not None:
            out.update(self.lp_min.summary("best_lp"))
        out.update(self.checks)
        return out


def _policy(plan: Plan, pairs: np.ndarray, rule: str, x0: ProductState) -> ProductPolicy:
    c = plan._c
    actions = {c.states[i]: c.pair_action[pairs[i]] for i in c.decision}
    info = {**plan.policy_info(), "energy_selection": rule, "initial_state": str(x0)}
    return ProductPolicy(plan.mission, actions, name=plan.planner, info=info)


def optimal_face(plan: Plan) -> np.ndarray:
    """Boolean mask over the plan's pairs: actions consistent with its objectives (P1, P2)."""
    c = plan._c
    if plan.planner == "P1":
        from .energy_planning import optimal_action_mask

        return optimal_action_mask(plan)[0]
    if plan.planner == "P2":
        from .reachability_energy_planning import a2_mask

        h = plan.steps.expected_actions  # type: ignore[attr-defined]
        q = 1.0 + np.bincount(c.entry_pair, weights=c.entry_prob * h[c.entry_col], minlength=c.num_pairs)
        hx = h[c.pair_state]
        return a2_mask(plan) & (q <= hx + STEP_RTOL * np.maximum(1.0, hx))
    raise ValueError(f"no optimal face for planner {plan.planner!r}")


def select_planner_policy(plan: Plan, initial_state: State | ProductState) -> EnergySelection:
    """The planner's own policy, with its energy from x0 (no selection)."""
    x0 = initial_state if isinstance(initial_state, ProductState) else plan.lift(initial_state)
    e = policy_energy(plan, x0)
    return EnergySelection(plan.planner, PLANNER_POLICY, x0, plan.as_policy(), e.expected_energy,
                           e.expected_energy, None, None, None, None)


def select_worst_case_energy(plan: Plan, initial_state: State | ProductState) -> EnergySelection:
    """One deterministic policy per planner: the worst expected energy from x0
    among the policies satisfying the planner's objectives."""
    c = plan._c
    x0 = initial_state if isinstance(initial_state, ProductState) else plan.lift(initial_state)
    require_feasible(plan, x0)
    i0 = c.index[x0]
    base = policy_energy(plan, x0)

    if plan.planner in ("P3", "P4"):
        e = base.expected_energy
        return EnergySelection(plan.planner, FIXED, x0, _policy(plan, plan._policy_pairs, FIXED, x0), e, e, e, e,
                               None, None, checks={"selection_redundant": True})
    face = optimal_face(plan)
    if c.terminal[i0]:  # already successful: nothing to choose
        pol = _policy(plan, plan._policy_pairs, WORST_CASE, x0)
        return EnergySelection(plan.planner, WORST_CASE, x0, pol, 0.0, 0.0, 0.0, 0.0, int(face.sum()), 0)

    lp_max = solve_occupancy_lp(c, i0, face, c.pair_energy, "max")
    lp_min = solve_occupancy_lp(c, i0, face, c.pair_energy, "min")
    candidate = face & (lp_max.flow > FLOW_TOLERANCE)
    pairs, _ = support_ranking_pairs(c, candidate, plan._policy_pairs)
    visited = reachable_decisions(c, pairs, i0)
    if not face[pairs[visited]].all():
        raise RuntimeError(f"{plan.planner}: the selected policy leaves the optimal face from {x0}")
    checks: dict[str, Any] = {}

    if plan.planner == "P1":
        from .energy_planning import optimal_action_mask

        gamma = plan.gamma
        tau = optimal_action_mask(plan)[1]
        reach_tol = tau / (1.0 - gamma) + SOLVER_TOLERANCE
        sel = plan.with_policy(pairs, "P1", allowed_gap=plan.vi.error_bound + reach_tol)
        rep = policy_energy(sel, x0)
        if not rep.terminates:
            raise RuntimeError(f"P1 worst-case policy does not terminate from {x0}")
        gap = abs(sel.policy_value(x0) - plan.policy_value(x0))
        if gap > reach_tol:
            raise RuntimeError(f"P1 worst-case policy changes the discounted value at {x0} by {gap:.3e}")
        energy = float(rep.expected_energy)
        checks.update({"discounted_value_gap_x0": gap, "discounted_value_tolerance": reach_tol,
                       "selected_discounted_value_x0": sel.policy_value(x0)})
    else:  # P2
        from .reachability_planning import _success_values

        if not terminates_everywhere(c, pairs):
            raise RuntimeError("P2 worst-case policy does not terminate from every nonterminal state")
        v2 = plan._values
        gap = float(np.max(np.abs(_success_values(c, pairs) - v2)))
        if gap > SOLVER_TOLERANCE:
            raise RuntimeError(f"P2 worst-case policy success probability differs from V2 by {gap:.3e}")
        steps = expected_totals(c, pairs, np.ones(c.num_pairs))[i0]
        best = float(plan.steps.expected_actions[i0])  # type: ignore[attr-defined]
        if abs(steps - best) > 1e-6 * max(1.0, best):
            raise RuntimeError(f"P2 worst-case policy takes {steps} expected actions, optimum {best}")
        energy = float(expected_totals(c, pairs, c.pair_energy)[i0])
        checks.update({"success_probability_gap": gap, "selected_expected_actions_x0": float(steps),
                       "min_expected_actions_x0": best})

    if not energy_close(energy, lp_max.objective):
        raise RuntimeError(f"{plan.planner}: selected energy {energy} differs from the LP maximum "
                           f"{lp_max.objective}")
    if base.terminates:
        e = float(base.expected_energy)
        if not (lp_min.objective <= e or energy_close(lp_min.objective, e)) or \
                not (e <= lp_max.objective or energy_close(e, lp_max.objective)):
            raise RuntimeError(f"{plan.planner}: own policy energy {e} outside the optimal range "
                               f"[{lp_min.objective}, {lp_max.objective}]")
    return EnergySelection(plan.planner, WORST_CASE, x0, _policy(plan, pairs, WORST_CASE, x0),
                           base.expected_energy, energy, lp_min.objective, lp_max.objective,
                           int(face.sum()), int(visited.sum()), lp_max, lp_min, checks)


def select(plan: Plan, initial_state: State | ProductState, rule: str) -> EnergySelection:
    """rule: 'planner' (own policy) or 'worst-case-energy'."""
    if rule in ("planner", PLANNER_POLICY):
        return select_planner_policy(plan, initial_state)
    if rule in ("worst-case-energy", WORST_CASE):
        return select_worst_case_energy(plan, initial_state)
    raise ValueError(f"unknown selection rule {rule!r}")
