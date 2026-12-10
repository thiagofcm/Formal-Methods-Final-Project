"""P3 - maximum success probability, then minimum expected energy (lexicographic).

Status: DRAFT - NOT YET VALIDATED under the reward-based formulation. This is the
original P3 implementation, kept as the starting point; it builds on the P2 draft.
Its formulation, tolerances, optimal set (optimal_set / set_identities, ported
from the former joint P1-P4 analysis) and results must be reviewed before use
in experiments.

Objectives, in strict lexicographic order (no weighted sum):
    1. maximize  P^pi_x0(reach success)            -> V2(x0), certified by P2
    2. among the policies attaining V2(x0) from x0, minimize E^pi_x0[total energy]
P2's minimum expected number of actions is NOT a constraint: P3 may take more
actions than P2 when that saves energy.

1. V2 comes from P2 (p2_undiscounted_reachability): the certified maximum success
   probability, the least fixed point of the gamma = 1 Bellman operator.

2. Undiscounted occupancy-measure LP from x0 over ALL actions (solvers/occupancy.py):
       min   sum_{x,a} d(x,a) c(x,a)
       s.t.  flow conservation from x0 (nonterminal states reachable from x0)
             sum_{x,a} d(x,a) P(success | x,a) >= V2(x0) - SUCCESS_SLACK
             d >= 0
   c(x,a) = sum_o p_o min(cost_o, battery) is the energy actually drawn (the
   same as P4 and the evaluation; recharging costs 0). The left side of the
   success row is the success probability of the randomized policy of d.
   Feasible: P2's policy terminates and attains V2(x0). Bounded: c >= 0.
   Since V2(x0) is the maximum, the success row holds with equality (up to
   SUCCESS_SLACK): every feasible policy is reachability-optimal from x0, so it
   only uses A2 actions (Q[V2] = V2) at the states it visits.

3. Deterministic policy (occupancy.support_ranking_pairs). The policy is NOT
   extracted from the LP above: its slack lets a vertex put a vanishing flow
   (~ SUCCESS_SLACK) on a cheaper detour that leaves A2, and a state on that
   detour would then be resolved by the fallback policy (this happened in 75 of
   8,820 scenarios of the preliminary search). Instead the same optimum is
   solved without any extra row over the A2 actions only,
       min c.d   s.t. flow conservation from x0, d >= 0 on A2 pairs,
   whose feasible policies are exactly the reachability-optimal terminating
   ones (so its optimum equals the success-row LP's with an exact right-hand
   side; with the slack they agree within |lambda| SUCCESS_SLACK, checked).
   Its vertices are deterministic. Candidates are its positive-flow pairs;
   progress ranking toward the terminal states over candidates chooses one per
   state. Zero-cost recharge self-loops (full battery) and other
   cycles never lower the rank, so they are never chosen and the policy
   terminates with probability 1. Optimality: every candidate has zero reduced
   cost, so for a terminating policy over candidates
       E[energy] = h(x0) + lambda P(success) = h(x0) + lambda V2(x0) = LP*
   (h, lambda: optimal duals; strong duality). States not visited from x0 keep
   P2's action, so the policy is complete and terminates everywhere.
   Among policies of equal energy (e.g. an unnecessary but free recharge),
   the choice is the LP vertex's, then the MDP action order: P3 has no
   tie-break on actions.

4. Checks (RuntimeError if violated): the policy terminates with probability 1
   from every nonterminal state; its exact success probability equals V2 at
   every state (within SOLVER_TOLERANCE); its exact expected energy from x0
   equals LP* (relative 1e-6); it is not above P2's energy from x0.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from ..environment.model import RobotMDP, State
from ..formal.product_mdp import ProductState
from ..solvers.action_masks import OptimalSet, min_energy_face, prune
from ..solvers.markov_chain import (
    expected_totals,
    reachable_decisions,
    success_values,
    terminates_everywhere,
)
from ..solvers.occupancy import (
    FLOW_TOLERANCE,
    ExtraRow,
    OccupancySolution,
    energy_close,
    solve_occupancy_lp,
    success_coefficients,
    support_ranking_pairs,
    values_close,
)
from . import p2_undiscounted_reachability as p2
from .base import DEFAULT_MAX_ITER, SOLVER_TOLERANCE, Plan, PolicyCheck, require_feasible
from .p2_undiscounted_reachability import DEFAULT_ACCURACY as DEFAULT_REACH_ACCURACY
from .p2_undiscounted_reachability import ReachabilityPlan
from .p2_undiscounted_reachability import plan as plan_reachability

NAME = "P3"
SUCCESS_SLACK = 1e-9   # success row: >= V2(x0) - SUCCESS_SLACK


@dataclass(frozen=True)
class P3Selection:
    lp: OccupancySolution | None   # success-row LP over all actions (None if x0 is terminal)
    extraction_lp: OccupancySolution | None  # flow-only LP over A2: the policy is extracted from it
    candidates: int                # A2 pairs with positive flow
    dropped_non_a2: int            # positive-flow pairs outside A2 (from the slack)
    zero_cost_in_support: int      # zero-energy pairs with positive flow (e.g. recharge)
    ranked_states: int             # states ranked by the extraction
    visited_states: int            # nonterminal states reachable from x0 under P3
    expected_energy: np.ndarray    # exact E[energy] of P3 per state
    reference_energy_x0: float     # P2's exact energy from x0


class EnergyReachabilityPlan(Plan):
    """P3: values are V2 (P2's maximum success probability); the policy minimizes
    the expected energy from initial_state among policies attaining V2 there."""

    def __init__(self, reference: ReachabilityPlan, pairs: np.ndarray, policy_values: np.ndarray,
                 check: PolicyCheck, initial_state: ProductState, selection: P3Selection) -> None:
        super().__init__(reference.product, reference._c, reference._values, reference.vi, pairs,
                         policy_values, check, planner="P3")
        self.reference = reference
        self.initial_state = initial_state
        self.selection = selection

    @property
    def lp(self) -> OccupancySolution | None:
        return self.selection.lp

    def expected_energy(self, x: ProductState) -> float:
        """Exact E[total energy] of the P3 policy from x."""
        return float(self.selection.expected_energy[self._c.index[x]])

    def policy_info(self) -> dict[str, Any]:
        return {"planner": self.planner, "gamma": 1.0,
                "objective": "max success probability, then min expected energy",
                "initial_state": str(self.initial_state)}

    def verification(self, x0: ProductState | None = None) -> dict[str, Any]:
        sel = self.selection
        out: dict[str, Any] = {
            "planner": self.planner,
            "objective": "max success probability (undiscounted), then min expected energy",
            "gamma": 1.0,
            "reachability_certified": self.reference.certificate.certified,
            "certificate_rounds": self.reference.certificate.rounds,
            "certificate_max_bellman_violation": self.reference.certificate.max_bellman_violation,
            "lp_initial_state": str(self.initial_state),
            "success_slack": SUCCESS_SLACK,
            "policy_max_gap": self.check.max_gap,
            "terminates_everywhere": True,  # checked; RuntimeError otherwise
            "candidate_pairs": sel.candidates,
            "dropped_non_a2_pairs": sel.dropped_non_a2,
            "zero_cost_pairs_in_support": sel.zero_cost_in_support,
            "ranked_states": sel.ranked_states,
            "visited_states": sel.visited_states,
            "policy_energy_lp_initial_state": self.expected_energy(self.initial_state),
            "reference_energy_x0": sel.reference_energy_x0,
        }
        if sel.lp is not None:
            out.update(sel.lp.summary("lp"))
        if sel.extraction_lp is not None:
            out.update(sel.extraction_lp.summary("a2_lp"))
        if x0 is not None:
            out["initial_product_state"] = str(x0)
            out["max_success_probability_x0"] = self.value(x0)
            out["policy_success_probability_x0"] = self.policy_value(x0)
            out["policy_energy_x0"] = self.expected_energy(x0)
        return out

    def with_policy(self, policy_pairs, planner, allowed_gap):  # type: ignore[override]
        raise NotImplementedError("P3 plans are not re-evaluated with another policy; use as_policy() "
                                  "and analysis.exact_metrics.analyze for arbitrary policies")


def a2_mask(p: ReachabilityPlan) -> np.ndarray:
    """A2(x) = {a : Q(x,a)[V2] >= V2(x) - OPT_TOL} over p's pairs (P2's definition)."""
    return p2.a2_mask(p)[0]


def plan_reachability_energy_from(reference: ReachabilityPlan, initial_state: State | ProductState
                                  ) -> EnergyReachabilityPlan:
    """P3 from an existing P2 plan (its certified V2) and an initial state."""
    if reference.planner != "P2":
        raise ValueError("P3 is built on the P2 plan's certified maximum success probability")
    c = reference._c
    x0 = initial_state if isinstance(initial_state, ProductState) else reference.lift(initial_state)
    require_feasible(reference, x0)
    i0 = c.index[x0]
    v2 = reference._values
    a2 = a2_mask(reference)
    fallback = reference._policy_pairs
    e2 = expected_totals(c, fallback, c.pair_energy)  # P2 terminates everywhere

    if c.terminal[i0]:
        lp = lp_a2 = None
        pairs, ranked, cand, dropped, zero = fallback.copy(), 0, 0, 0, 0
    else:
        succ = ExtraRow("success", success_coefficients(c), ">=", float(v2[i0]) - SUCCESS_SLACK)
        lp = solve_occupancy_lp(c, i0, np.ones(c.num_pairs, dtype=bool), c.pair_energy, "min", [succ])
        lp_a2 = solve_occupancy_lp(c, i0, a2, c.pair_energy, "min")
        # the slack can only lower the success-row optimum, by at most |lambda| * slack
        lam = abs(lp.extra_duals["success"])
        if not (lp.objective <= lp_a2.objective + 1e-9 * max(1.0, lp_a2.objective)
                and lp_a2.objective - lp.objective <= lam * SUCCESS_SLACK
                + 1e-6 * max(1.0, lp_a2.objective)):
            raise RuntimeError(f"P3: success-row LP optimum {lp.objective} and A2 LP optimum "
                               f"{lp_a2.objective} disagree (dual {lam})")
        positive = lp_a2.flow > FLOW_TOLERANCE
        candidate = positive & a2
        pairs, ranked = support_ranking_pairs(c, candidate, fallback)
        cand = int(candidate.sum())
        dropped = int(((lp.flow > FLOW_TOLERANCE) & ~a2).sum())  # slack micro-flows of the success-row LP
        zero = int((positive & (c.pair_energy == 0)).sum())

    # ---- checks on the final policy
    if not terminates_everywhere(c, pairs):
        raise RuntimeError("P3: policy does not terminate from every nonterminal state")
    v_pi = success_values(c, pairs)
    gap = float(np.max(np.abs(v_pi - v2))) if len(v2) else 0.0
    if gap > SOLVER_TOLERANCE:
        raise RuntimeError(f"P3: policy success probability differs from V2 by {gap:.3e}")
    energy = expected_totals(c, pairs, c.pair_energy)
    if lp_a2 is not None and not energy_close(float(energy[i0]), lp_a2.objective):
        raise RuntimeError(f"P3: policy energy {energy[i0]} differs from the LP optimum {lp_a2.objective}")
    if energy[i0] > e2[i0] and not energy_close(float(energy[i0]), float(e2[i0])):
        raise RuntimeError(f"P3: energy {energy[i0]} exceeds P2's energy {e2[i0]} from {x0}")

    visited = int(reachable_decisions(c, pairs, i0).sum())
    sel = P3Selection(lp, lp_a2, cand, dropped, zero, ranked, visited, energy, float(e2[i0]))
    check = PolicyCheck(max_gap=gap, allowed_gap=SOLVER_TOLERANCE,
                        suboptimality_bound=reference.check.suboptimality_bound + gap)
    return EnergyReachabilityPlan(reference, pairs, v_pi, check, x0, sel)


def plan_reachability_energy(formula: str, mdp: RobotMDP, initial_state: State,
                             accuracy: float = DEFAULT_REACH_ACCURACY,
                             max_iter: int = DEFAULT_MAX_ITER) -> EnergyReachabilityPlan:
    """P3 pipeline for an arbitrary co-safe LTL mission given at runtime."""
    return plan_reachability_energy_from(plan_reachability(formula, mdp, accuracy, max_iter), initial_state)


# ------------------------------------------------------------------ optimal set (draft)
def optimal_set(p3: EnergyReachabilityPlan, start: State | ProductState) -> OptimalSet:
    """Pi3 = min-energy members of Pi2: the pruned min-energy face of P2's pruned A2 mask
    (A3 = A2 pairs with zero reduced cost in min E[energy] over Q(A2))."""
    opt2 = p2.optimal_set(p3.reference, start)
    c = p3._c
    a3 = prune(c, opt2.min_energy_face, opt2.i0)
    face, finfo, lp = min_energy_face(c, a3, opt2.i0, "A3_minE")
    return OptimalSet(opt2.x0, opt2.i0, a3, opt2.min_energy_info, prune(c, face, opt2.i0), finfo, lp,
                      end_components_allowed=True)


def set_identities(ranges: dict[str, Any], p3: EnergyReachabilityPlan, opt: OptimalSet) -> list[tuple[str, bool]]:
    r = ranges
    return [
        ("P3 success fixed = V2", r["success"].fixed and values_close(r["success"].lower, p3.value(opt.x0))),
        ("P3 energy fixed", r["energy"].fixed),
    ]
