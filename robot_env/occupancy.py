"""Undiscounted occupancy-measure LPs and deterministic policy extraction.

Shared by P3 (minimum energy subject to maximum success probability) and the
worst-case energy selection (maximum energy among a planner's optimal
policies). P4 keeps its own LP (energy_planning.solve_occupancy_lp).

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

Deterministic extraction (support_ranking_pairs): candidate actions are the
allowed actions with positive flow. Their states are ranked by attractor layers
toward the terminal states using candidate actions only; each state takes the
first candidate (MDP action order) with positive probability of moving to a
lower rank. A self-loop (e.g. recharging at full battery, energy 0) never
lowers the rank, so it is never selected, and the extracted policy terminates
with probability 1 on the ranked states by construction. Unranked states keep a
fallback policy. Every candidate has zero reduced cost, so a terminating policy
built from candidates attains the LP optimum when it also satisfies the extra
rows; this is checked exactly by the callers.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

from .planning import _Compiled
from .reachability_planning import _first_pair, _policy_chain, _solve, _terminates_everywhere

FLOW_TOLERANCE = 1e-12     # occupancy below this counts as zero
ENERGY_RTOL = 1e-6         # relative tolerance for energy comparisons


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


def support_ranking_pairs(c: _Compiled, candidate: np.ndarray, fallback: np.ndarray) -> tuple[np.ndarray, int]:
    """Deterministic policy from candidate pairs by progress ranking toward the
    terminal states; states without a ranked candidate keep `fallback`.
    Returns (pair per state, number of states ranked)."""
    pairs = fallback.copy()
    done = c.terminal.copy()
    ranked = 0
    while c.num_pairs:
        hit = np.bincount(c.entry_pair, weights=done[c.entry_col].astype(float), minlength=c.num_pairs) > 0
        first = _first_pair(c, candidate & hit)
        new = (first >= 0) & ~done[c.decision]
        if not new.any():
            break
        states = c.decision[new]
        pairs[states] = first[new]
        done[states] = True
        ranked += int(new.sum())
    return pairs, ranked


def terminates_everywhere(c: _Compiled, pairs: np.ndarray) -> bool:
    P, _, exit_ = _policy_chain(c, pairs)
    return _terminates_everywhere(P, exit_)


def expected_totals(c: _Compiled, pairs: np.ndarray, per_pair: np.ndarray) -> np.ndarray:
    """E[sum of per_pair(x_t, a_t) until termination] for every state (0 on terminal
    states). The policy must terminate from every nonterminal state."""
    P, _, _ = _policy_chain(c, pairs)
    out = np.zeros(len(c.states))
    out[c.decision] = _solve(P, np.asarray(per_pair, dtype=float)[pairs[c.decision]])
    return out


def reachable_decisions(c: _Compiled, pairs: np.ndarray, i0: int) -> np.ndarray:
    """Boolean mask of the nonterminal states reachable from i0 under the policy."""
    mask = np.zeros(len(c.states), dtype=bool)
    if c.terminal[i0]:
        return mask
    mask[i0] = True
    stack = [i0]
    while stack:
        i = stack.pop()
        for j, _ in c.successors(int(pairs[i])):
            if not c.terminal[j] and not mask[j]:
                mask[j] = True
                stack.append(j)
    return mask


def energy_close(a: float, b: float) -> bool:
    return abs(a - b) <= ENERGY_RTOL * max(1.0, abs(a), abs(b))
