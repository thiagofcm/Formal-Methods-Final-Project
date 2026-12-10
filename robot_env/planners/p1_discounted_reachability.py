"""P1 - discounted reachability (reward-based): value iteration, policy extraction, optimal set.

Status: VALIDATED (reward-based formulation; see evaluations/reward_based/P1/README.md).

Reward-based formulation
    Product states s = (l, b, q). The accepting set F contains the states with an
    accepting DFA state and no physical failure. The transition reward is

        R(s, a, s') = 1  if s not in F and s' in F,   0 otherwise,

    so physical failure, a DFA trap or an impossible state earn nothing. The
    expected immediate reward is r(s, a) = sum_{s' in F} P(s'|s,a) (actions are
    only defined on nonterminal states, so s is never in F). For 0 < gamma < 1
    the value of a policy pi is

        V^pi(s) = E^pi_s[ sum_{t>=0} gamma^t r(s_t, a_t) ] = E^pi_s[ gamma^(T-1) 1{success} ],

    where T is the number of actions until the run first enters a terminal state:
    a success after n actions is worth gamma^(n-1) (one deterministic step: 1).

Terminal states (zero continuation value, no action)
    success     accepting DFA state, no physical failure
    failure     physical FAILURE (any DFA state, even accepting), a DFA trap, or a
                state from which the mission is *impossible*: no sequence of
                positive-probability transitions leads to success.
    Impossibility is decided exactly, by backward graph reachability from the
    successful states, not by thresholding V: for gamma < 1, V*(s) = 0 iff
    success is unreachable in the graph. Planning and evaluation use the same
    classification (formal/mission.py). A mission whose initial state is already
    successful is trivially satisfied (value 0 by the formula: no transition
    earns the reward); experiments report it separately.

    The optimal value V* = max_pi V^pi is the unique fixed point of
        V(s) = 0                                                     s terminal
        V(s) = max_a [ r(s,a) + gamma * sum_s' P(s' | s, a) V(s') ]   otherwise.

Value iteration
    Synchronous (Jacobi) updates from V_0 = 0. The Bellman operator is a
    gamma-contraction in the sup norm, so with the residual r_k = ||V_{k+1} - V_k||_inf,

        ||V_{k+1} - V*||_inf  <=  gamma r_k / (1 - gamma)  <=  r_k / (1 - gamma) =: error_bound,

    and iteration stops once error_bound <= accuracy.

Policy extraction
    Greedy: pi(s) = argmax_a [ r(s,a) + gamma * sum_s' P(s'|s,a) V(s') ], ties
    broken by the MDP's action order (deterministic). With gamma < 1 a greedy
    policy cannot stall in a cycle that looks optimal: a self-loop (reward 0) at
    a state worth V > 0 is worth only gamma V < V.

Verification
    V^pi is computed exactly by solving the linear system
    (I - gamma P_pi) v = r_pi over the nonterminal states (planners/base.py) and
    compared with V. Theory guarantees ||V^pi - V||_inf <= error_bound (1 + gamma) / (1 - gamma);
    exceeding that (plus a 1e-9 slack for the linear solve) raises an error.
    Since V* <= V + error_bound, the quantity max_s (V(s) + error_bound - V^pi(s))
    certifies how far pi is from optimal.

Optimal policy set from x0 (optimal_set)
    Pi1 = {pi : V^pi(x0) = V*(x0)}. A stationary policy attains V*(x0) iff it uses,
    at every state it reaches, an action of
        A*(x) = {a : r(x,a) + gamma sum_x' P(x'|x,a) V*(x') = V*(x)}
    (with gamma < 1 every reached state has positive weight). Every such policy
    terminates: a closed nonterminal class C under A* actions earns no reward
    inside C, hence V* = gamma E[V*] on C, so V* = 0 on C; but every nonterminal
    state has V* > 0. So Pi1 has no end component.
    Certification: A* is computed from the EXACT policy value v of the greedy
    policy, whose Bellman residual rho certifies ||V* - v|| <= rho / (1 - gamma);
    an action is kept iff its deficit v(x) - Q(x,a)[v] is at most
    gamma * rho / (1 - gamma) + VALUE_TOL, so no optimal action is dropped. The
    largest included and smallest excluded deficits are reported (MaskInfo);
    sets whose gap is not SEPARATION times the tolerance are flagged uncertain.
    The mask is pruned from x0 (solvers/action_masks.prune), and its min-energy
    face (zero reduced cost in min E[energy] over the mask) gives the
    minimum-energy members of Pi1.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from ..environment.model import RobotMDP, State
from ..formal.mission import CompiledProduct, build_product
from ..formal.product_mdp import ProductMDP, ProductState
from ..solvers.action_masks import MaskInfo, OptimalSet, mask_info, min_energy_face, prune, region_pairs
from ..solvers.occupancy import values_close
from .base import (
    DEFAULT_MAX_ITER,
    SOLVER_TOLERANCE,
    Plan,
    ValueIterationResult,
    finalize,
    require_feasible,
)

NAME = "P1"
OBJECTIVE = "discounted reachability (reward-based: R = 1 on entering F)"
DEFAULT_ACCURACY = 1e-8
VALUE_TOL = 1e-10      # deficit tolerance of A*, on top of the certified bound


def _check_gamma(gamma: float) -> None:
    if not 0.0 < gamma < 1.0:
        raise ValueError(f"gamma must satisfy 0 < gamma < 1 (discounted reachability), got {gamma}")


# --------------------------------------------------------------------- algorithm
def value_iteration(
    product: ProductMDP,
    gamma: float,
    accuracy: float = DEFAULT_ACCURACY,
    max_iter: int = DEFAULT_MAX_ITER,
    _compiled: CompiledProduct | None = None,
) -> tuple[np.ndarray, ValueIterationResult]:
    """Synchronous value iteration of the reward-based discounted reachability (V_0 = 0)."""
    _check_gamma(gamma)
    if not accuracy > 0:
        raise ValueError(f"accuracy must be positive, got {accuracy}")
    c = _compiled or CompiledProduct(product)
    v = c.v0.copy()
    residual, k, converged = float("inf"), 0, False
    while k < max_iter:
        nxt = c.bellman(v, gamma)
        residual = float(np.max(np.abs(nxt - v))) if len(v) else 0.0
        v = nxt
        k += 1
        if residual / (1.0 - gamma) <= accuracy:
            converged = True
            break
    res = ValueIterationResult(
        gamma=gamma, accuracy=accuracy, iterations=k, bellman_residual=residual,
        error_bound=residual / (1.0 - gamma), converged=converged,
    )
    return v, res


def greedy_pairs(c: CompiledProduct, v: np.ndarray, gamma: float) -> np.ndarray:
    """Greedy action per decision state (first maximizer in action order)."""
    pairs = np.full(len(c.states), -1, dtype=np.int64)
    q = c.q_values(v, gamma)
    for i, lo, hi in zip(c.decision, c.starts, c.ends):
        pairs[i] = lo + int(np.argmax(q[lo:hi]))
    return pairs


def plan_product(
    product: ProductMDP,
    gamma: float,
    accuracy: float = DEFAULT_ACCURACY,
    max_iter: int = DEFAULT_MAX_ITER,
) -> Plan:
    """P1: value iteration + greedy policy + exact verification for a given product MDP."""
    c = CompiledProduct(product)
    v, vi = value_iteration(product, gamma, accuracy, max_iter, _compiled=c)
    if not vi.converged:
        raise RuntimeError(
            f"value iteration did not reach accuracy {accuracy} within {max_iter} iterations "
            f"(error bound {vi.error_bound:.3e})"
        )
    allowed = vi.error_bound * (1.0 + gamma) / (1.0 - gamma) + SOLVER_TOLERANCE
    return finalize(product, c, v, vi, greedy_pairs(c, v, gamma), NAME, allowed, OBJECTIVE)


def plan(
    formula: str,
    mdp: RobotMDP,
    gamma: float,
    accuracy: float = DEFAULT_ACCURACY,
    max_iter: int = DEFAULT_MAX_ITER,
) -> Plan:
    """P1 pipeline for an arbitrary co-safe LTL mission given at runtime."""
    _check_gamma(gamma)
    return plan_product(build_product(formula, mdp), gamma, accuracy, max_iter)


# --------------------------------------------------------------------- optimal set
def certified_a_star(p1: Plan) -> tuple[np.ndarray, MaskInfo]:
    """A* from P1's EXACT policy value v: ||V* - v|| <= rho / (1 - gamma), rho the
    Bellman residual of v; keeps every action whose deficit is <= gamma * that
    bound + VALUE_TOL (no optimal action can be dropped)."""
    c, g = p1._c, p1.gamma
    v = p1._policy_values
    q = c.q_values(v, g)
    best = np.maximum.reduceat(q, c.starts) if c.num_pairs else np.zeros(0)
    rho = max(0.0, float(np.max(best - v[c.decision], initial=0.0)))
    err = rho / (1.0 - g)
    tol = g * err + VALUE_TOL
    deficit = v[c.pair_state] - q
    mask = deficit <= tol
    return mask, mask_info("A*", mask, deficit, tol, err)


def optimal_set(p1: Plan, start: State | ProductState) -> OptimalSet:
    """Pruned mask of P1's optimal set: a stationary policy belongs to it iff, on the
    states it reaches from x0, it uses only mask pairs and terminates with probability 1."""
    c = p1._c
    x0 = start if isinstance(start, ProductState) else p1.lift(start)
    require_feasible(p1, x0)
    if c.terminal[c.index[x0]]:
        raise ValueError(f"{x0} is terminal: nothing to compare")
    i0 = c.index[x0]
    a1, info1 = certified_a_star(p1)
    m1 = prune(c, a1, i0)
    info1 = mask_info("A*", a1, p1._policy_values[c.pair_state] - c.q_values(p1._policy_values, p1.gamma),
                      info1.tolerance, info1.certified_value_error, region=region_pairs(c, m1))
    face, finfo, lp = min_energy_face(c, m1, i0, "A*_minE")
    return OptimalSet(x0, i0, m1, info1, prune(c, face, i0), finfo, lp, end_components_allowed=False)


def set_identities(ranges: dict[str, Any], p1: Plan, opt: OptimalSet) -> list[tuple[str, bool]]:
    """Identities the theory implies for P1's metric ranges (checked by analysis.policy_sets)."""
    r = ranges
    return [
        ("P1 discounted fixed = V*", r["discounted"].fixed and values_close(r["discounted"].lower,
                                                                          p1.policy_value(opt.x0))),
        ("P1 min energy = min-energy face LP", values_close(r["energy"].lower, opt.min_energy_lp.objective)),
        ("P1 bounded in every metric", all(math.isfinite(x.upper) for x in r.values())),
        ("P1 discounted <= success", r["discounted"].upper <= r["success"].upper + 1e-9),
    ]
