"""P4 - energy-aware discounted reachability (occupancy-measure LP).

Status: DRAFT - NOT YET VALIDATED under the reward-based formulation. This is the
original P4 implementation, kept as the starting point; it builds on P1. Notes
for the review: its A* tolerance below ((1 + gamma) * error_bound on the VI
values) differs from the certified A* that P1's optimal set uses, and its
occupancy LP duplicates solvers/occupancy.py. The optimal set (optimal_set /
set_identities, ported from the former joint P1-P4 analysis) is P1's
min-energy face. All of this must be reviewed before use in experiments.

P4 keeps the optimal discounted reachability of P1 and, among the policies that
achieve it, minimizes the expected total energy consumed from the initial state.

1. Optimal actions (from P1's value iteration, V ~ V*):
       A*(x) = { a in A(x) : gamma sum_x' P(x'|x,a) V*(x') = V*(x) }.
   Exact equality cannot be tested in floating point. With ||V - V*|| <= eps
   (eps = vi.error_bound), every truly optimal action satisfies
   Q(x,a) >= V(x) - (1 + gamma) eps, so
       A*(x) = { a : Q(x,a) >= V(x) - tau },   tau = (1 + gamma) eps + 1e-12
   never drops an optimal action. Any policy using only actions with
   Q*(x,a) >= V*(x) - delta has V^pi >= V* - delta / (1 - gamma), so the loss is
   at most tau / (1 - gamma); it is checked exactly afterwards. P1's greedy
   action always belongs to A*.

2. LP over the undiscounted, unnormalized occupancy measure d(x, a), restricted
   to the nonterminal states reachable from x0 with A* actions:
       min   sum_{x,a} d(x,a) c(x,a)
       s.t.  sum_a d(x,a) - sum_{x',a'} P(x|x',a') d(x',a') = mu(x)   x nonterminal
             d(x,a) = 0  for a not in A*(x)          (those variables are omitted)
             d(x,a) >= 0
   with mu = point mass at x0 = lift(s0) and c(x,a) = sum_o p_o min(cost_o, battery),
   the energy actually drawn (as in the evaluation). Terminal states (success,
   physical failure, DFA trap, mission impossible) have no flow constraint: flow
   leaves the system there. A finite solution exists iff some A*-policy
   terminates with probability 1; P1's policy is one (in a closed class of
   nonterminal states using only A* actions, V = gamma E[V] would force V = 0,
   but every nonterminal state has V* > 0), so the LP is feasible and
   LP* <= C^{P1}(x0).

3. Deterministic policy. The LP is solved with HiGHS dual simplex, whose basic
   solutions use at most one action per state. If a state still splits its
   flow, the action with the largest d is kept. Any such choice is optimal:
   by complementary slackness every action with d(x,a) > 0 has zero reduced
   cost w.r.t. the optimal dual values h (the optimal cost-to-go), and a
   positive-flow state's successors also have positive flow, so following
   support actions from x0 stays where h is exact, giving C^pi(x0) = h(x0) = LP*.
   States without flow (never visited by pi from x0) keep P1's action.

4. Checks (RuntimeError if violated): pi_4 terminates with probability 1;
   |V^{pi_4}(x0) - V^{pi_1}(x0)| <= tau / (1 - gamma) + 1e-9;
   C^{pi_4}(x0) equals LP*; C^{pi_4}(x0) <= C^{pi_1}(x0) when P1 terminates.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

from ..environment.model import RobotMDP, State
from ..formal.product_mdp import ProductState
from ..solvers.action_masks import OptimalSet, min_energy_face, prune
from ..solvers.occupancy import values_close
from . import p1_discounted_reachability as p1
from .base import (
    DEFAULT_MAX_ITER,
    SOLVER_TOLERANCE,
    EnergyReport,
    Plan,
    policy_energy,
    require_feasible,
)
from .p1_discounted_reachability import DEFAULT_ACCURACY, plan

NAME = "P4"

A_STAR_SLACK = 1e-12      # floating-point slack of the Q-values
FLOW_TOLERANCE = 1e-12    # occupancy below this counts as zero
ENERGY_RTOL = 1e-6        # relative tolerance for energy comparisons


@dataclass(frozen=True)
class OccupancyLP:
    status: str
    objective: float              # LP* = min expected total energy from x0
    variables: int                # (x, a) pairs with a in A*(x)
    constraints: int              # flow constraints (nonterminal states)
    occupied_states: int          # states with positive flow
    split_states: int             # states whose LP solution used > 1 action
    occupancy: dict[tuple[ProductState, object], float]  # positive d(x, a)


class EnergyPlan(Plan):
    """P4 plan: P1's values with the energy-minimal deterministic A* policy."""

    def __init__(self, plan4: Plan, reference: Plan, initial_state: ProductState, tau: float,
                 lp: OccupancyLP, energy: EnergyReport, reference_energy: EnergyReport) -> None:
        super().__init__(plan4.product, plan4._c, plan4._values, plan4.vi, plan4._policy_pairs,
                         plan4._policy_values, plan4.check, planner="P4")
        self.reference = reference          # the P1 plan whose values define A*
        self.initial_state = initial_state  # x0, support of mu
        self.tau = tau
        self.lp = lp
        self.energy = energy
        self.reference_energy = reference_energy

    def policy_info(self) -> dict[str, Any]:
        # P4's energy optimality refers to this initial state (states without
        # occupancy from x0 keep P1's action).
        return {**super().policy_info(), "initial_state": str(self.initial_state)}

    def verification(self, x0: ProductState | None = None) -> dict[str, Any]:
        """P1's certificate plus the A* tolerance, the occupancy LP and P4's checks (from its x0)."""
        e1 = self.reference_energy
        out = super().verification(x0 if x0 is not None else self.initial_state)
        out.update({
            "objective": "discounted reachability, then minimum expected energy",
            "lp_initial_state": str(self.initial_state),
            "a_star_tolerance": self.tau,
            "lp_status": self.lp.status,
            "lp_objective": self.lp.objective,
            "lp_variables": self.lp.variables,
            "lp_constraints": self.lp.constraints,
            "lp_occupied_states": self.lp.occupied_states,
            "lp_split_states": self.lp.split_states,
            "policy_energy_x0": self.energy.expected_energy,
            "reference_policy_value_x0": self.reference.policy_value(self.initial_state),
            "reference_terminates": e1.terminates,
            "reference_energy_x0": e1.expected_energy,
        })
        return out


def optimal_action_mask(p: Plan) -> tuple[np.ndarray, float]:
    """Boolean mask over p's (state, action) pairs: a in A*(x); and the tolerance tau."""
    c = p._c
    tau = (1.0 + p.gamma) * p.vi.error_bound + A_STAR_SLACK
    q = c.q_values(p._values, p.gamma)
    return q >= p._values[c.pair_state] - tau, tau


def solve_occupancy_lp(p: Plan, x0: ProductState, allowed: np.ndarray) -> tuple[OccupancyLP, np.ndarray]:
    """Minimum-energy occupancy measure from x0 over the allowed pairs.
    Returns the LP summary and d indexed by pair (0 for omitted pairs)."""
    c = p._c
    i0 = c.index[x0]
    # Nonterminal states reachable from x0 using allowed actions.
    rows = {i0: 0}
    order = [i0]
    for i in order:
        for k in c.pairs_of(i):
            if allowed[k]:
                for j, _ in c.successors(k):
                    if not c.terminal[j] and j not in rows:
                        rows[j] = len(order)
                        order.append(j)
    var_pairs = [k for i in order for k in c.pairs_of(i) if allowed[k]]

    r, col, val = [], [], []
    for v, k in enumerate(var_pairs):
        r.append(rows[int(c.pair_state[k])]); col.append(v); val.append(1.0)
        for j, pr in c.successors(k):
            if not c.terminal[j]:
                r.append(rows[j]); col.append(v); val.append(-pr)
    a_eq = coo_matrix((val, (r, col)), shape=(len(order), len(var_pairs))).tocsr()
    b_eq = np.zeros(len(order))
    b_eq[0] = 1.0  # mu = point mass at x0
    cost = c.pair_energy[var_pairs]

    res = linprog(cost, A_eq=a_eq, b_eq=b_eq, bounds=(0, None), method="highs-ds")
    if res.status != 0:
        raise RuntimeError(f"occupancy LP failed ({res.message}): no A*-policy terminates from {x0}?")

    d = np.zeros(c.num_pairs)
    d[var_pairs] = np.maximum(res.x, 0.0)
    occupied = split = 0
    for i in order:
        flows = [d[k] for k in c.pairs_of(i) if d[k] > FLOW_TOLERANCE]
        occupied += bool(flows)
        split += len(flows) > 1
    occ = {(c.states[int(c.pair_state[k])], c.pair_action[k]): float(d[k])
           for k in var_pairs if d[k] > FLOW_TOLERANCE}
    lp = OccupancyLP(status=res.message, objective=float(res.fun), variables=len(var_pairs),
                     constraints=len(order), occupied_states=occupied, split_states=split,
                     occupancy=occ)
    return lp, d


def plan_energy_from(reference: Plan, initial_state: State) -> EnergyPlan:
    """P4 from an existing P1 plan (same value iteration) and an initial physical state."""
    if reference.planner != "P1":
        raise ValueError("P4 is built on the P1 plan's values and policy")
    c = reference._c
    gamma = reference.gamma
    x0 = reference.lift(initial_state)
    require_feasible(reference, x0)
    allowed, tau = optimal_action_mask(reference)

    pairs = reference._policy_pairs.copy()  # fallback: P1's action (always in A*)
    if reference.is_terminal(x0):  # already successful: nothing to optimize
        lp = OccupancyLP("initial state is successful", 0.0, 0, 0, 0, 0, {})
    else:
        lp, d = solve_occupancy_lp(reference, x0, allowed)
        for i in c.decision:
            ks = list(c.pairs_of(int(i)))
            best = max(ks, key=lambda k: d[k])
            if d[best] > FLOW_TOLERANCE:
                pairs[i] = best  # deterministic recovery: largest occupancy
        if not all(allowed[pairs[i]] for i in c.decision):
            raise RuntimeError("P4 selected an action outside A*")

    reach_tol = tau / (1.0 - gamma) + SOLVER_TOLERANCE
    plan4 = reference.with_policy(pairs, "P4", allowed_gap=reference.vi.error_bound + reach_tol)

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
    return EnergyPlan(plan4, reference, x0, tau, lp, e4, e1)


def plan_energy(
    formula: str,
    mdp: RobotMDP,
    gamma: float,
    initial_state: State,
    accuracy: float = DEFAULT_ACCURACY,
    max_iter: int = DEFAULT_MAX_ITER,
) -> EnergyPlan:
    """P4 pipeline for an arbitrary co-safe LTL mission given at runtime."""
    return plan_energy_from(plan(formula, mdp, gamma, accuracy, max_iter), initial_state)


# ------------------------------------------------------------------ optimal set (draft)
def optimal_set(p4: EnergyPlan, start: State | ProductState) -> OptimalSet:
    """Pi4 = min-energy members of Pi1: the pruned min-energy face of P1's pruned A* mask
    (A4 = A* pairs with zero reduced cost in min E[energy] over Q(A*))."""
    opt1 = p1.optimal_set(p4.reference, start)
    c = p4._c
    a4 = opt1.min_energy_face
    face, finfo, lp = min_energy_face(c, a4, opt1.i0, "A4_minE")
    return OptimalSet(opt1.x0, opt1.i0, a4, opt1.min_energy_info, prune(c, face, opt1.i0), finfo, lp,
                      end_components_allowed=False)


def set_identities(ranges: dict[str, Any], p4: EnergyPlan, opt: OptimalSet) -> list[tuple[str, bool]]:
    r = ranges
    return [
        ("P4 discounted fixed = V*", r["discounted"].fixed and values_close(r["discounted"].lower,
                                                                          p4.reference.policy_value(opt.x0))),
        ("P4 energy fixed", r["energy"].fixed),
    ]
