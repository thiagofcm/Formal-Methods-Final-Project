"""P4 - energy-optimal discounted reachability (reward-based): occupancy-measure LP over P1's optimal actions.

Status: VALIDATED (reward-based formulation; see evaluations/planners/P4/README.md).

Formulation
    1. Primary objective (P1). V* is the optimal discounted reachability value
       (reward R = 1 on entering the accepting set, discount 0 < gamma < 1), and
           A*_d(s) = argmax_a [ r(s,a) + gamma sum_s' P(s'|s,a) V*(s') ].
       A*_d is P1's certified optimal-action set (p1_discounted_reachability.
       certified_a_star): computed from the exact value of P1's policy with a
       tolerance that provably drops no optimal action, and reported with its
       separation gap.

    2. Energy LP over the UNDISCOUNTED, unnormalized occupation measure
           d(s,a) = E^pi_mu[ sum_t 1{s_t = s, a_t = a} ],
       with mu the point mass at the initial product state x0:
           min_d   sum_{s,a} d(s,a) c_E(s,a)
           s.t.    sum_a d(s,a) = mu(s) + sum_{s',a'} P(s|s',a') d(s',a')   s nonterminal
                   d(s,a) = 0                                             a not in A*_d(s)
                   d(s,a) >= 0
       c_E(s,a) = sum_o p_o min(cost_o, battery) is the expected energy actually
       drawn (formal/mission.py). Sums run over nonterminal states and their
       actions; flow leaves the system at terminal states. Nonterminal states
       that mu cannot reach with A*_d actions have d = 0, so the LP is solved
       over the states reachable from x0 (solvers/occupancy.solve_occupancy_lp,
       the shared solver, undiscounted: gamma = 1 in its flow rows). gamma
       enters only through V* and A*_d.

       The LP is feasible and bounded: every policy using only A*_d actions
       terminates (P1's optimal set has no end component: a closed nonterminal
       class would earn no reward, forcing V* = 0 there, while V* > 0 on every
       nonterminal state), so every feasible d is the finite occupation measure
       of a terminating policy, and c_E >= 0.

    3. Policy recovery by normalization:
           pi*(a|s) = d*(s,a) / sum_a' d*(s,a')     for s with sum_a d*(s,a) > 0.
       No other objective or tie-break is applied. The shared solver uses HiGHS
       dual simplex, whose basic optimal solutions put the flow of each state on
       a single action, so pi* is deterministic on the occupied states; if a
       solution ever split a state's flow, pi* would be randomized there and this
       planner raises instead of altering it (split states are recorded).
       pi* is undefined on states with no occupation (never visited from x0);
       there the policy keeps P1's action, which is in A*_d, so every state
       still uses an optimal action, and these states do not affect any metric
       from x0.

Checks (RuntimeError if violated)
    pi* uses only A*_d actions and terminates with probability 1 from x0;
    |V^{pi*}(x0) - V^{P1}(x0)| <= A*_d tolerance / (1 - gamma) + solver slack;
    the exact expected energy of pi* from x0 equals the LP optimum;
    it does not exceed the energy of P1's returned policy.

Optimal set from x0 (optimal_set)
    Pi4 = the LP's optimal solutions = the minimum-energy face of P1's pruned
    optimal set (A*_d pairs with zero reduced cost in min E[energy]; by
    complementary slackness a feasible d is optimal iff it uses only those
    pairs). analysis/policy_sets.py computes exact metric ranges over it.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

from ..environment.model import RobotMDP, State
from ..formal.product_mdp import ProductState
from ..solvers.action_masks import MaskInfo, OptimalSet, min_energy_face, prune
from ..solvers.occupancy import (FLOW_TOLERANCE, OccupancySolution, occupancy_policy, solve_occupancy_lp,
                                 values_close)
from . import p1_discounted_reachability as p1
from .base import (
    DEFAULT_MAX_ITER,
    SOLVER_TOLERANCE,
    EnergyReport,
    Plan,
    policy_energy,
    require_feasible,
)

NAME = "P4"
OBJECTIVE = "energy-optimal discounted reachability: min E[total energy] s.t. discounted reachability = V*"
DEFAULT_ACCURACY = p1.DEFAULT_ACCURACY
ENERGY_RTOL = 1e-6        # relative tolerance for energy comparisons


@dataclass(frozen=True)
class OccupancyLP:
    """Summary of P4's occupancy LP from x0 (solved by solvers/occupancy.solve_occupancy_lp)."""
    status: str
    objective: float              # LP* = min expected total energy from x0
    variables: int                # (x, a) pairs with a in A*_d(x), x reachable from x0
    constraints: int              # flow constraints (nonterminal states)
    occupied_states: int          # states with positive total occupation
    split_states: int             # occupied states whose normalized policy is randomized
    duality_gap: float
    occupancy: dict[tuple[ProductState, object], float]  # positive d*(x, a)

    @staticmethod
    def from_solution(c, sol: OccupancySolution) -> "OccupancyLP":
        occ = {(c.states[int(c.pair_state[k])], c.pair_action[k]): float(sol.flow[k])
               for k in np.flatnonzero(sol.flow > FLOW_TOLERANCE)}
        return OccupancyLP(sol.status, sol.objective, sol.variables, sol.constraints, sol.occupied_states,
                           sol.split_states, sol.duality_gap, occ)


class EnergyPlan(Plan):
    """P4 plan: P1's values, the normalized min-energy occupation measure as policy (from x0)."""

    def __init__(self, plan4: Plan, reference: Plan, initial_state: ProductState, a_star: np.ndarray,
                 a_star_info: MaskInfo, lp: OccupancyLP, pi: np.ndarray, energy: EnergyReport,
                 reference_energy: EnergyReport) -> None:
        super().__init__(plan4.product, plan4._c, plan4._values, plan4.vi, plan4._policy_pairs,
                         plan4._policy_values, plan4.check, planner=NAME, objective=OBJECTIVE)
        self.reference = reference          # the P1 plan whose values define A*_d
        self.initial_state = initial_state  # x0, support of mu
        self.a_star = a_star                # certified A*_d mask over pairs (P1's)
        self.a_star_info = a_star_info
        self.lp = lp
        self.pi = pi                        # pi*(a|s) per pair on occupied states (0 elsewhere)
        self.energy = energy
        self.reference_energy = reference_energy

    def policy_info(self) -> dict[str, Any]:
        # P4's energy optimality refers to this initial state (states without
        # occupation from x0 keep P1's action).
        return {**super().policy_info(), "initial_state": str(self.initial_state)}

    def verification(self, x0: ProductState | None = None) -> dict[str, Any]:
        """P1's certificate plus the A*_d certificate, the occupancy LP and P4's checks (from its x0)."""
        e1 = self.reference_energy
        out = super().verification(x0 if x0 is not None else self.initial_state)
        out.update({
            "objective": OBJECTIVE,
            "lp_initial_state": str(self.initial_state),
            "a_star_tolerance": self.a_star_info.tolerance,
            "a_star_min_excluded_gap": self.a_star_info.min_excluded_gap,
            "a_star_separated": self.a_star_info.separated,
            "lp_status": self.lp.status,
            "lp_objective": self.lp.objective,
            "lp_variables": self.lp.variables,
            "lp_constraints": self.lp.constraints,
            "lp_occupied_states": self.lp.occupied_states,
            "lp_split_states": self.lp.split_states,
            "lp_duality_gap": self.lp.duality_gap,
            "policy_energy_x0": self.energy.expected_energy,
            "reference_policy_value_x0": self.reference.policy_value(self.initial_state),
            "reference_terminates": e1.terminates,
            "reference_energy_x0": e1.expected_energy,
        })
        return out


def plan_energy_from(reference: Plan, initial_state: State | ProductState) -> EnergyPlan:
    """P4 from an existing P1 plan (same value iteration) and an initial state."""
    if reference.planner != "P1":
        raise ValueError("P4 is built on the P1 plan's values and optimal actions")
    c = reference._c
    gamma = reference.gamma
    x0 = initial_state if isinstance(initial_state, ProductState) else reference.lift(initial_state)
    require_feasible(reference, x0)
    a_star, info = p1.certified_a_star(reference)

    pairs = reference._policy_pairs.copy()      # unoccupied states: P1's action (in A*_d)
    pi = np.zeros(c.num_pairs)
    if reference.is_terminal(x0):                # already successful: nothing to optimize
        lp = OccupancyLP("initial state is successful", 0.0, 0, 0, 0, 0, 0.0, {})
    else:
        sol = solve_occupancy_lp(c, c.index[x0], a_star, c.pair_energy, "min")
        lp = OccupancyLP.from_solution(c, sol)
        pi, pairs, split = occupancy_policy(c, sol.flow, pairs)   # pi*(a|s) = d*(s,a) / sum_a' d*(s,a')
        if split:
            raise RuntimeError(f"P4: the optimal occupation measure from {x0} randomizes at {split} "
                               "state(s); its normalized policy is not deterministic")
        if not (a_star[pairs[c.decision]]).all():
            raise RuntimeError("P4 selected an action outside A*_d")

    reach_tol = info.tolerance / (1.0 - gamma) + SOLVER_TOLERANCE
    plan4 = reference.with_policy(pairs, NAME, allowed_gap=reference.vi.error_bound + reach_tol)

    e4 = policy_energy(plan4, x0)
    e1 = policy_energy(reference, x0)
    if not e4.terminates:
        raise RuntimeError(f"P4 policy does not terminate from {x0}")
    gap = abs(plan4.policy_value(x0) - reference.policy_value(x0))
    if gap > reach_tol:
        raise RuntimeError(f"P4 changes the discounted reachability at {x0} by {gap:.3e} > {reach_tol:.3e}")
    if abs(e4.expected_energy - lp.objective) > ENERGY_RTOL * max(1.0, abs(lp.objective)):
        raise RuntimeError(f"P4 policy energy {e4.expected_energy} differs from the LP optimum {lp.objective}")
    if e1.terminates and e4.expected_energy > e1.expected_energy + ENERGY_RTOL * max(1.0, e1.expected_energy):
        raise RuntimeError(f"P4 energy {e4.expected_energy} exceeds P1 energy {e1.expected_energy}")
    return EnergyPlan(plan4, reference, x0, a_star, info, lp, pi, e4, e1)


def plan_energy(
    formula: str,
    mdp: RobotMDP,
    gamma: float,
    initial_state: State,
    accuracy: float = DEFAULT_ACCURACY,
    max_iter: int = DEFAULT_MAX_ITER,
) -> EnergyPlan:
    """P4 pipeline for an arbitrary co-safe LTL mission given at runtime."""
    return plan_energy_from(p1.plan(formula, mdp, gamma, accuracy, max_iter), initial_state)


# ------------------------------------------------------------------ optimal set
def optimal_set(p4: EnergyPlan, start: State | ProductState) -> OptimalSet:
    """Pi4 = min-energy members of Pi1: the pruned min-energy face of P1's pruned A*_d mask
    (A4 = A*_d pairs with zero reduced cost in min E[energy] over Pi1's occupation measures)."""
    opt1 = p1.optimal_set(p4.reference, start)
    c = p4._c
    a4 = opt1.min_energy_face
    face, finfo, lp = min_energy_face(c, a4, opt1.i0, "A4_minE")
    return OptimalSet(opt1.x0, opt1.i0, a4, opt1.min_energy_info, prune(c, face, opt1.i0), finfo, lp,
                      end_components_allowed=False)


def set_identities(ranges: dict[str, Any], p4: EnergyPlan, opt: OptimalSet) -> list[tuple[str, bool]]:
    """Identities the theory implies for P4's metric ranges (checked by analysis.policy_sets)."""
    r = ranges
    out = [
        ("P4 discounted fixed = V*", r["discounted"].fixed and values_close(r["discounted"].lower,
                                                                          p4.reference.policy_value(opt.x0))),
        ("P4 energy fixed", r["energy"].fixed),
        ("P4 min energy = min-energy face LP", values_close(r["energy"].lower, opt.min_energy_lp.objective)),
        ("P4 bounded in every metric", all(math.isfinite(x.upper) for x in r.values())),
        ("P4 discounted <= success", r["discounted"].upper <= r["success"].upper + 1e-9),
    ]
    if opt.x0 == p4.initial_state:   # the plan's own LP and policy refer to this x0
        out += [("P4 min energy = planner LP", values_close(r["energy"].lower, p4.lp.objective)),
                ("P4 min energy = planner policy energy", values_close(r["energy"].lower,
                                                                      p4.energy.expected_energy))]
    return out
