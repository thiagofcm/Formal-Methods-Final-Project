"""Undiscounted occupancy-measure LPs and policy recovery by normalization.

Shared by the planners (P3 and P4: minimum energy over occupation measures
restricted to optimal actions) and the policy-set analysis (metric ranges and the min-energy
optimal face, solvers/action_masks.py).

LP from an initial state x0 over a set of allowed (state, action) pairs:

    min / max  sum_{x,a} d(x,a) cost(x,a)
    s.t.       sum_a d(x,a) - sum_{x',a'} P(x|x',a') d(x',a') = 1{x = x0}   x nonterminal
               extra rows   sum_{x,a} coef(x,a) d(x,a)  >= / <=  bound
               d(x,a) >= 0, only for allowed pairs

restricted to the nonterminal states reachable from x0 with allowed actions.
d(x,a) is the expected number of times action a is taken in x. A finite d
means the randomized policy pi(a|x) = d(x,a) / sum_a' d(x,a') terminates with
probability 1 from x0 (its expected number of visits is finite); every
terminating policy over allowed pairs gives a feasible d. The flow into
success is sum d(x,a) P(success | x,a) = P(success).

Optimality certificate (independent of the solver's status message): with the
dual values y (flow rows) and z (extra rows) of the minimization form, the
reduced costs r = cost - A_eq^T y - A_ub^T z must be >= 0 (dual feasibility)
and = 0 wherever d > 0 (complementary slackness), and the primal and dual
objectives must agree. The violations are reported.

Policy recovery (occupancy_policy): the policy of an occupation measure d is
its normalization pi(a|x) = d(x,a) / sum_a' d(x,a') on the states with positive
total occupation, with no other tie-break. Every state visited by pi from x0
has positive occupation (flow conservation), and no closed class of pi can
receive flow from x0 (summing the flow rows over the class leaves
mu(class) + inflow = 0), so pi terminates with probability 1 from x0 and its
occupation measure is d on the states it visits. Basic (vertex) solutions,
which HiGHS dual simplex returns, put each state's flow on one action, so pi is
deterministic there; occupancy_policy reports how many states split their flow.
States without occupation keep a caller-supplied fallback action.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

from ..formal.mission import CompiledProduct as _Compiled

FLOW_TOLERANCE = 1e-12     # occupancy below this counts as zero
ENERGY_RTOL = 1e-6         # relative tolerance for energy comparisons
CHECK_RTOL = 1e-6          # LP optimum vs exact metric of an extracted policy


class OccupancyLPError(RuntimeError):
    """The occupancy LP is infeasible or unbounded (or the solver failed)."""


@dataclass(frozen=True)
class ExtraRow:
    """sum_k coef[k] d[k]  (>= or <=)  bound, coef indexed by pair."""
    name: str
    coef: np.ndarray
    sense: str   # ">=" or "<="
    bound: float


@dataclass(frozen=True)
class OccupancySolution:
    sense: str                      # "min" or "max"
    status: str
    objective: float                # optimal sum d * cost
    variables: int                  # allowed pairs of the LP states
    constraints: int                # flow constraints (LP states)
    occupied_states: int            # states with positive flow
    split_states: int               # states whose flow uses > 1 action
    flow: np.ndarray                # d per pair (0 outside the LP)
    extra_values: dict[str, float]  # sum coef * d per extra row
    extra_duals: dict[str, float]   # dual value per extra row (minimization form)
    dual_violation: float           # max(0, -min reduced cost)
    slackness_violation: float      # max |reduced cost| over pairs with positive flow
    duality_gap: float              # |primal - dual objective|
    reduced_costs: np.ndarray | None = None  # per pair, minimization form; nan outside the LP
    gamma: float = 1.0              # discount of the flow rows (1: undiscounted occupancy)

    def summary(self, prefix: str) -> dict[str, object]:
        out: dict[str, object] = {
            f"{prefix}_status": self.status,
            f"{prefix}_objective": self.objective,
            f"{prefix}_variables": self.variables,
            f"{prefix}_constraints": self.constraints,
            f"{prefix}_occupied_states": self.occupied_states,
            f"{prefix}_split_states": self.split_states,
            f"{prefix}_dual_violation": self.dual_violation,
            f"{prefix}_slackness_violation": self.slackness_violation,
            f"{prefix}_duality_gap": self.duality_gap,
        }
        for k, v in self.extra_values.items():
            out[f"{prefix}_{k}"] = v
            out[f"{prefix}_{k}_dual"] = self.extra_duals[k]
        return out


def lp_states(c: _Compiled, i0: int, allowed: np.ndarray) -> list[int]:
    """Nonterminal states reachable from i0 using allowed pairs (BFS order, i0 first)."""
    seen = {i0}
    order = [i0]
    for i in order:
        for k in c.pairs_of(i):
            if allowed[k]:
                for j, _ in c.successors(k):
                    if not c.terminal[j] and j not in seen:
                        seen.add(j)
                        order.append(j)
    return order


def success_coefficients(c: _Compiled) -> np.ndarray:
    """P(next state is successful | x, a) per pair."""
    if c.num_pairs == 0:
        return np.zeros(0)
    return np.bincount(c.entry_pair, weights=c.entry_prob * c.success[c.entry_col], minlength=c.num_pairs)


def solve_occupancy_lp(c: _Compiled, i0: int, allowed: np.ndarray, cost: np.ndarray, sense: str = "min",
                       extra: Sequence[ExtraRow] = (), gamma: float = 1.0) -> OccupancySolution:
    """Optimal occupancy measure from state index i0 (nonterminal) over allowed pairs.

    gamma < 1 gives the discounted occupancy d_gamma(x,a) = sum_t gamma^t P(X_t=x, A_t=a)
    (flow rows sum_a d(x,a) - gamma sum P(x|x',a') d(x',a') = 1{x = x0}); it is
    finite for every policy, terminating or not, so the LP is always bounded."""
    if not 0.0 < gamma <= 1.0:
        raise ValueError(f"gamma must satisfy 0 < gamma <= 1, got {gamma}")
    if sense not in ("min", "max"):
        raise ValueError(f"sense must be 'min' or 'max', got {sense!r}")
    if c.terminal[i0]:
        raise ValueError("the initial state of an occupancy LP must be nonterminal")
    order = lp_states(c, i0, allowed)
    rows = {i: r for r, i in enumerate(order)}
    var_pairs = np.array([k for i in order for k in c.pairs_of(i) if allowed[k]], dtype=np.int64)
    if len(var_pairs) == 0:
        raise OccupancyLPError("no allowed action at the initial state")

    r, col, val = [], [], []
    for v, k in enumerate(var_pairs):
        r.append(rows[int(c.pair_state[k])]); col.append(v); val.append(1.0)
        for j, pr in c.successors(int(k)):
            if not c.terminal[j]:
                r.append(rows[j]); col.append(v); val.append(-gamma * pr)
    a_eq = coo_matrix((val, (r, col)), shape=(len(order), len(var_pairs))).tocsr()
    b_eq = np.zeros(len(order))
    b_eq[0] = 1.0
    sign = 1.0 if sense == "min" else -1.0
    obj = sign * np.asarray(cost, dtype=float)[var_pairs]
    a_ub = b_ub = None
    if extra:
        a_ub = np.array([(-1.0 if e.sense == ">=" else 1.0) * np.asarray(e.coef, dtype=float)[var_pairs]
                         for e in extra])
        b_ub = np.array([(-1.0 if e.sense == ">=" else 1.0) * e.bound for e in extra])
        if any(e.sense not in (">=", "<=") for e in extra):
            raise ValueError("extra row sense must be '>=' or '<='")

    res = linprog(obj, A_ub=a_ub, b_ub=b_ub, A_eq=a_eq, b_eq=b_eq, bounds=(0, None), method="highs-ds")
    if res.status == 3:
        raise OccupancyLPError(f"occupancy LP ({sense}) is unbounded: some allowed policy cycles forever "
                               f"with positive cost ({res.message})")
    if res.status != 0:
        raise OccupancyLPError(f"occupancy LP ({sense}) failed: {res.message}")

    x = np.maximum(res.x, 0.0)
    y = np.asarray(res.eqlin.marginals, dtype=float)
    reduced = obj - a_eq.T @ y
    dual_obj = float(b_eq @ y)
    z = np.zeros(0)
    if extra:
        z = np.asarray(res.ineqlin.marginals, dtype=float)
        reduced = reduced - a_ub.T @ z
        dual_obj += float(b_ub @ z)
    pos = x > FLOW_TOLERANCE
    d = np.zeros(c.num_pairs)
    d[var_pairs] = x
    rc = np.full(c.num_pairs, np.nan)
    rc[var_pairs] = reduced
    occupied = split = 0
    for i in order:
        n = sum(1 for k in c.pairs_of(i) if d[k] > FLOW_TOLERANCE)
        occupied += n > 0
        split += n > 1
    return OccupancySolution(
        sense=sense, status=res.message, objective=sign * float(res.fun), variables=len(var_pairs),
        constraints=len(order), occupied_states=occupied, split_states=split, flow=d,
        extra_values={e.name: float(np.asarray(e.coef, dtype=float) @ d) for e in extra},
        extra_duals={e.name: float(zi) for e, zi in zip(extra, z)},
        dual_violation=float(max(0.0, -reduced.min())),
        slackness_violation=float(np.abs(reduced[pos]).max(initial=0.0)),
        duality_gap=abs(float(res.fun) - dual_obj),
        reduced_costs=rc,
        gamma=gamma,
    )


def normalize_occupancy(c: _Compiled, flow: np.ndarray) -> np.ndarray:
    """pi(a|x) = d(x,a) / sum_a' d(x,a') per pair, on states with positive total occupation (0 elsewhere)."""
    d = np.where(flow > FLOW_TOLERANCE, flow, 0.0)
    total = np.add.reduceat(d, c.starts) if c.num_pairs else np.zeros(0)
    per_pair = np.repeat(total, c.ends - c.starts)
    return np.divide(d, per_pair, out=np.zeros_like(d), where=per_pair > 0)


def occupancy_policy(c: _Compiled, flow: np.ndarray, fallback: np.ndarray) -> tuple[np.ndarray, np.ndarray, int]:
    """Policy recovered from an occupation measure by normalization.
    Returns (pi per pair, deterministic pair per state, number of split states). On occupied states
    whose pi is deterministic the pair is pi's action; every other state keeps `fallback` (callers
    must reject split states if they need a deterministic policy)."""
    pi = normalize_occupancy(c, flow)
    support = np.bincount(c.pair_state[pi > 0], minlength=len(c.states))
    pairs = fallback.copy()
    for k in np.flatnonzero(pi > 0):
        i = int(c.pair_state[k])
        if support[i] == 1:
            pairs[i] = k
    return pi, pairs, int((support > 1).sum())


def energy_close(a: float, b: float) -> bool:
    return abs(a - b) <= ENERGY_RTOL * max(1.0, abs(a), abs(b))


def values_close(a: float, b: float) -> bool:
    """LP optimum and exact metric agree (relative CHECK_RTOL)."""
    return abs(a - b) <= CHECK_RTOL * max(1.0, abs(a), abs(b))
