"""P3 - energy-optimal undiscounted reachability (reward-based): occupancy-measure LP over P2's optimal actions.

Status: VALIDATED (reward-based formulation; see evaluations/planners/P3/README.md).

Formulation
    1. Primary objective (P2). V* = V2 is the maximum probability of success: the
       least fixed point of the undiscounted (gamma = 1) Bellman operator, certified
       by p2_undiscounted_reachability. The optimal-action set is
           A*_u(s) = argmax_a [ r(s,a) + sum_s' P(s'|s,a) V2(s') ],
       i.e. P2's certified A2 = {a : Q(s,a)[V2] >= V2(s) - OPT_TOL}
       (p2_undiscounted_reachability.a2_mask, with its separation gap).

    2. Energy LP over the UNDISCOUNTED, unnormalized occupation measure
           d(s,a) = E^pi_mu[ sum_t 1{s_t = s, a_t = a} ],
       with mu the point mass at the initial product state x0:
           min_d   sum_{s,a} d(s,a) c_E(s,a)
           s.t.    sum_a d(s,a) = mu(s) + sum_{s',a'} P(s|s',a') d(s',a')   s nonterminal
                   d(s,a) = 0                                             a not in A*_u(s)
                   d(s,a) >= 0
       c_E(s,a) = sum_o p_o min(cost_o, battery) (energy actually drawn). The LP is
       solved by the shared solver (solvers/occupancy.solve_occupancy_lp) over the
       nonterminal states x0 can reach with A*_u actions (d = 0 elsewhere).

    Why the flow constraints matter. Unlike the discounted case, using only A*_u
    actions does not guarantee optimality with gamma = 1: a policy may stay forever
    in a nonterminal cycle of A*_u actions (e.g. recharging at a full charger, whose
    Q equals V2). A finite feasible d excludes this from x0: summing the flow rows
    over a closed class of its normalized policy leaves mu(class) + inflow = 0, so x0
    never reaches such a class, every visited state is transient, and the policy
    terminates with probability 1. A terminating policy that uses only A*_u actions
    attains V2(x0) (unroll V2 = r + P V2 along the run; terminal values are 0).
    Hence the LP's feasible points from x0 are exactly the occupation measures of
    reachability-optimal terminating policies. The LP is feasible (P2's own policy
    terminates and uses A2) and bounded (c_E >= 0).

    3. Policy recovery by normalization (solvers/occupancy.occupancy_policy):
           pi*(a|s) = d*(s,a) / sum_a' d*(s,a')     for s with sum_a d*(s,a) > 0,
       with no other objective or tie-break, exactly as for P4. HiGHS dual simplex
       returns a basic solution, which puts each state's flow on one action, so pi*
       is deterministic on the occupied states; if a solution ever split a state's
       flow, the planner raises instead of altering pi* (split states are recorded).
       States with zero occupation are never visited from x0; any action could be
       chosen there, and the policy keeps P2's action, which is in A2 and
       terminates, so the complete policy is reachability-optimal from every state.

    Cycles among equally optimal policies. Zero-energy end components (recharging
    at a full charger) belong to the optimal set: looping there for a while and
    then leaving keeps both the success probability and the energy. They make the
    expected actions and recharges of P3's set unbounded (analysis/policy_sets.py).
    A vertex solution puts no flow on such a loop, and pi* never loops forever.

Checks (RuntimeError if violated)
    pi* uses only A2 actions; the complete policy terminates with probability 1
    from every nonterminal state and its exact success probability equals V2
    everywhere; its exact expected energy from x0 equals the LP optimum and does
    not exceed the energy of P2's returned policy.

Optimal set from x0 (optimal_set)
    Pi3 = the LP's optimal solutions = the minimum-energy face of P2's pruned
    optimal set (A2 pairs with zero reduced cost in min E[energy]); end components
    are allowed (zero-energy loops only: an energy-consuming loop in the face would
    have zero total cost).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

from ..environment.model import RobotMDP, State
from ..formal.product_mdp import ProductState
from ..solvers.action_masks import MaskInfo, OptimalSet, min_energy_face, prune
from ..solvers.markov_chain import expected_totals, reachable_decisions, success_values, terminates_everywhere
from ..solvers.occupancy import (
    FLOW_TOLERANCE,
    OccupancySolution,
    energy_close,
    occupancy_policy,
    solve_occupancy_lp,
    values_close,
)
from . import p2_undiscounted_reachability as p2
from .base import DEFAULT_MAX_ITER, SOLVER_TOLERANCE, Plan, PolicyCheck, require_feasible

NAME = "P3"
OBJECTIVE = "energy-optimal undiscounted reachability: min E[total energy] s.t. P(success) = V2"
DEFAULT_ACCURACY = p2.DEFAULT_ACCURACY


@dataclass(frozen=True)
class OccupancyLP:
    """Summary of P3's occupancy LP from x0 (solved by solvers/occupancy.solve_occupancy_lp)."""
    status: str
    objective: float              # LP* = min expected total energy from x0
    variables: int                # (x, a) pairs with a in A2(x), x reachable from x0
    constraints: int              # flow constraints (nonterminal states)
    occupied_states: int          # states with positive total occupation
    split_states: int             # occupied states whose normalized policy is randomized
    duality_gap: float
    dual_violation: float
    zero_cost_pairs_in_support: int  # zero-energy pairs with positive occupation (e.g. a needed recharge)
    occupancy: dict[tuple[ProductState, object], float]  # positive d*(x, a)

    @staticmethod
    def from_solution(c, sol: OccupancySolution, split: int) -> "OccupancyLP":
        pos = sol.flow > FLOW_TOLERANCE
        occ = {(c.states[int(c.pair_state[k])], c.pair_action[k]): float(sol.flow[k]) for k in np.flatnonzero(pos)}
        return OccupancyLP(sol.status, sol.objective, sol.variables, sol.constraints, sol.occupied_states,
                           split, sol.duality_gap, sol.dual_violation, int((pos & (c.pair_energy == 0)).sum()), occ)


class EnergyReachabilityPlan(Plan):
    """P3 plan: values are V2 (P2's maximum success probability); the policy is the normalized
    min-energy occupation measure from initial_state (P2's action on unoccupied states)."""

    def __init__(self, reference: p2.ReachabilityPlan, pairs: np.ndarray, policy_values: np.ndarray,
                 check: PolicyCheck, initial_state: ProductState, a2: np.ndarray, a2_info: MaskInfo,
                 lp: OccupancyLP, pi: np.ndarray, energy: np.ndarray, reference_energy: np.ndarray) -> None:
        super().__init__(reference.product, reference._c, reference._values, reference.vi, pairs,
                         policy_values, check, planner=NAME, objective=OBJECTIVE)
        self.reference = reference          # the P2 plan whose V2 defines A*_u
        self.initial_state = initial_state  # x0, support of mu
        self.a2 = a2                        # A*_u mask over pairs (P2's certified A2)
        self.a2_info = a2_info
        self.lp = lp
        self.pi = pi                        # pi*(a|s) per pair on occupied states (0 elsewhere)
        self._energy = energy               # exact E[energy] of the P3 policy per state
        self._reference_energy = reference_energy

    def expected_energy(self, x: ProductState) -> float:
        """Exact E[total energy] of the P3 policy from x."""
        return float(self._energy[self._c.index[x]])

    @property
    def reference_energy_x0(self) -> float:
        """Exact E[total energy] of P2's returned policy from the LP's initial state."""
        return float(self._reference_energy[self._c.index[self.initial_state]])

    def policy_info(self) -> dict[str, Any]:
        return {"planner": self.planner, "gamma": 1.0, "objective": OBJECTIVE,
                "initial_state": str(self.initial_state)}

    def verification(self, x0: ProductState | None = None) -> dict[str, Any]:
        cert = self.reference.certificate
        out: dict[str, Any] = {
            "planner": self.planner, "objective": OBJECTIVE, "gamma": 1.0,
            "reachability_certified": cert.certified, "certificate_rounds": cert.rounds,
            "certificate_max_bellman_violation": cert.max_bellman_violation,
            "a2_tolerance": self.a2_info.tolerance, "a2_min_excluded_gap": self.a2_info.min_excluded_gap,
            "a2_separated": self.a2_info.separated,
            "lp_initial_state": str(self.initial_state), "lp_status": self.lp.status,
            "lp_objective": self.lp.objective, "lp_variables": self.lp.variables,
            "lp_constraints": self.lp.constraints, "lp_occupied_states": self.lp.occupied_states,
            "lp_split_states": self.lp.split_states, "lp_duality_gap": self.lp.duality_gap,
            "lp_dual_violation": self.lp.dual_violation,
            "lp_zero_cost_pairs_in_support": self.lp.zero_cost_pairs_in_support,
            "policy_max_gap": self.check.max_gap, "terminates_everywhere": True,  # checked
            "policy_energy_lp_initial_state": self.expected_energy(self.initial_state),
            "reference_energy_x0": self.reference_energy_x0,
        }
        if x0 is not None:
            out.update({"initial_product_state": str(x0), "max_success_probability_x0": self.value(x0),
                        "policy_success_probability_x0": self.policy_value(x0),
                        "policy_energy_x0": self.expected_energy(x0)})
        return out

    def with_policy(self, policy_pairs, planner, allowed_gap):  # type: ignore[override]
        raise NotImplementedError("P3 plans are not re-evaluated with another policy; use as_policy() "
                                  "and analysis.exact_metrics.analyze for arbitrary policies")


def plan_reachability_energy_from(reference: p2.ReachabilityPlan, initial_state: State | ProductState
                                  ) -> EnergyReachabilityPlan:
    """P3 from an existing P2 plan (its certified V2 and A2) and an initial state."""
    if reference.planner != "P2":
        raise ValueError("P3 is built on the P2 plan's certified maximum success probability")
    c = reference._c
    x0 = initial_state if isinstance(initial_state, ProductState) else reference.lift(initial_state)
    require_feasible(reference, x0)
    i0 = c.index[x0]
    v2 = reference._values
    a2, info = p2.a2_mask(reference)
    fallback = reference._policy_pairs            # P2's policy: in A2, terminates everywhere
    e2 = expected_totals(c, fallback, c.pair_energy)

    pairs, pi = fallback.copy(), np.zeros(c.num_pairs)
    if c.terminal[i0]:                            # already successful: nothing to optimize
        lp = OccupancyLP("initial state is successful", 0.0, 0, 0, 0, 0, 0.0, 0.0, 0, {})
    else:
        sol = solve_occupancy_lp(c, i0, a2, c.pair_energy, "min")
        pi, pairs, split = occupancy_policy(c, sol.flow, fallback)   # pi*(a|s) = d*(s,a) / sum_a' d*(s,a')
        lp = OccupancyLP.from_solution(c, sol, split)
        if split:
            raise RuntimeError(f"P3: the optimal occupation measure from {x0} randomizes at {split} "
                               "state(s); its normalized policy is not deterministic")
        if not a2[pairs[c.decision]].all():
            raise RuntimeError("P3 selected an action outside A2")

    # ---- checks on the complete policy
    if not terminates_everywhere(c, pairs):
        raise RuntimeError("P3: policy does not terminate from every nonterminal state")
    v_pi = success_values(c, pairs)
    gap = float(np.max(np.abs(v_pi - v2))) if len(v2) else 0.0
    if gap > SOLVER_TOLERANCE:
        raise RuntimeError(f"P3: policy success probability differs from V2 by {gap:.3e}")
    energy = expected_totals(c, pairs, c.pair_energy)
    if not c.terminal[i0] and not energy_close(float(energy[i0]), lp.objective):
        raise RuntimeError(f"P3: policy energy {energy[i0]} differs from the LP optimum {lp.objective}")
    if energy[i0] > e2[i0] and not energy_close(float(energy[i0]), float(e2[i0])):
        raise RuntimeError(f"P3: energy {energy[i0]} exceeds P2's energy {e2[i0]} from {x0}")
    check = PolicyCheck(max_gap=gap, allowed_gap=SOLVER_TOLERANCE,
                        suboptimality_bound=reference.check.suboptimality_bound + gap)
    return EnergyReachabilityPlan(reference, pairs, v_pi, check, x0, a2, info, lp, pi, energy, e2)


def plan_reachability_energy(formula: str, mdp: RobotMDP, initial_state: State,
                             accuracy: float = DEFAULT_ACCURACY,
                             max_iter: int = DEFAULT_MAX_ITER) -> EnergyReachabilityPlan:
    """P3 pipeline for an arbitrary co-safe LTL mission given at runtime."""
    return plan_reachability_energy_from(p2.plan(formula, mdp, accuracy, max_iter), initial_state)


def visited_states(p3: EnergyReachabilityPlan) -> int:
    """Nonterminal states reachable from the LP's initial state under the P3 policy."""
    c = p3._c
    return int(reachable_decisions(c, p3._policy_pairs, c.index[p3.initial_state]).sum())


# ------------------------------------------------------------------ optimal set
def optimal_set(p3: EnergyReachabilityPlan, start: State | ProductState) -> OptimalSet:
    """Pi3 = min-energy members of Pi2: the pruned min-energy face of P2's pruned A2 mask
    (A3 = A2 pairs with zero reduced cost in min E[energy] over Pi2's occupation measures)."""
    opt2 = p2.optimal_set(p3.reference, start)
    c = p3._c
    a3 = prune(c, opt2.min_energy_face, opt2.i0)
    face, finfo, lp = min_energy_face(c, a3, opt2.i0, "A3_minE")
    return OptimalSet(opt2.x0, opt2.i0, a3, opt2.min_energy_info, prune(c, face, opt2.i0), finfo, lp,
                      end_components_allowed=True)


def set_identities(ranges: dict[str, Any], p3: EnergyReachabilityPlan, opt: OptimalSet) -> list[tuple[str, bool]]:
    """Identities the theory implies for P3's metric ranges (checked by analysis.policy_sets)."""
    r = ranges
    out = [
        ("P3 success fixed = V2", r["success"].fixed and values_close(r["success"].lower, p3.value(opt.x0))),
        ("P3 energy fixed and bounded", r["energy"].fixed and math.isfinite(r["energy"].upper)),
        ("P3 min energy = min-energy face LP", values_close(r["energy"].lower, opt.min_energy_lp.objective)),
        ("P3 discounted <= success", r["discounted"].upper <= r["success"].upper + 1e-9),
    ]
    if opt.x0 == p3.initial_state:   # the plan's own LP and policy refer to this x0
        out += [("P3 min energy = planner LP", values_close(r["energy"].lower, p3.lp.objective)),
                ("P3 min energy = planner policy energy", values_close(r["energy"].lower,
                                                                      p3.expected_energy(opt.x0)))]
    return out
