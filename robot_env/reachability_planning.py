"""P2 - undiscounted reachability, then fewest expected actions (lexicographic).

Objectives, in strict lexicographic order (no weighted sum):
    1. maximize  P^pi_x(reach success)                     -> V2(x) = max_pi P^pi_x(success)
    2. among the policies attaining V2 from every state, minimize E^pi_x[T],
       T = number of actions until a terminal state (success, physical failure,
       DFA trap, or mission impossible: the same classification as P1, see mission.py).
The secondary objective never trades away success probability.

1. Maximum reachability (gamma = 1). The Bellman operator
       (T v)(x) = max_a sum_x' P(x'|x,a) v(x'),   v = 1 on success, 0 on failure,
   is not a contraction: value-preserving cycles (recharging at full battery,
   charger round trips) give it several fixed points, and V2 is the LEAST one.
   A small residual is therefore not an error bound. Procedure:
   a. Value iteration from below (v0 = 1 on success, 0 elsewhere): monotone,
      v_k <= V2, converging to V2; stopped when the residual is <= accuracy.
   b. Extraction by progress ranking: among near-greedy actions
      A(x) = {a : Q(x,a) >= max_a' Q(x,a') - tol}, states are ranked by attractor
      layers toward success; each state takes the first action (MDP order) with
      positive probability of moving to a lower rank. The policy is proper: it
      can never stall in a cycle. States that cannot be ranked this way (only if
      v is still inaccurate) get an action leading toward any terminal state.
   c. Exact evaluation: P^pi(success) solves (I - P_pi) v_pi = P_pi 1_success
      (nonsingular since pi terminates from every state).
   d. Certificate: if  max_a Q(x,a)[v_pi] <= v_pi(x) + CERT_TOL  for all x, then
      v_pi is a pre-fixed point of T; V2 is the least pre-fixed point
      (Knaster-Tarski) and v_pi <= V2, hence v_pi = V2: pi is optimal (up to
      floating-point tolerance).
   e. Otherwise value iteration restarts from v_pi (a valid lower bound with
      v_pi <= T v_pi, so the iteration still increases monotonically to V2)
      with a 100x tighter accuracy, and b-d are repeated.

2. Fewest expected actions among reachability-optimal policies.
       A2(x) = {a : Q(x,a)[V2] >= V2(x) - OPT_TOL}
   (V2 = the certified, exactly evaluated values). Under A2 actions V2(X_t) is a
   bounded martingale, so by optional stopping EVERY A2-policy that terminates
   almost surely succeeds with probability exactly V2(x). Non-terminating
   A2-policies (e.g. recharging forever at full battery) have E[T] = infinity, so
   minimizing E[T] over A2 excludes them automatically. This is a stochastic
   shortest path problem with unit costs on the A2-restricted MDP, a proper
   policy (the ranking policy of step 1) and infinite cost for improper ones; it
   is solved exactly by policy iteration from the ranking policy: evaluate
   (I - P_pi) h = 1, switch an action only when it is strictly better (by more
   than a relative 1e-9; ties keep the current action, then MDP order). Policies
   stay proper and the iteration ends at the optimum, simultaneously for every
   state: P2 does not depend on the initial state.

3. Checks (RuntimeError if violated): the final policy terminates with
   probability 1 from every nonterminal state; its exact success probability
   equals V2 everywhere (within SOLVER_TOLERANCE); the certificate holds for it;
   its expected number of actions equals the shortest-path optimum.

Tolerances: OPT_TOL = 1e-10 decides which actions count as reachability-optimal.
A genuinely suboptimal action within 1e-10 of optimal would be indistinguishable;
the smallest excluded gap is reported (ReachabilityPlan.steps.min_excluded_gap)
so that this is visible.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Any

import numpy as np
from scipy.sparse import csr_matrix, identity
from scipy.sparse.linalg import spsolve

from .model import RobotMDP
from .planning import (
    DEFAULT_MAX_ITER,
    SOLVER_TOLERANCE,
    Plan,
    PolicyCheck,
    ValueIterationResult,
    _Compiled,
    build_product,
)
from .product_mdp import ProductMDP, ProductState

DEFAULT_REACH_ACCURACY = 1e-10   # value-iteration stopping residual (not an error bound)
CERT_TOL = 1e-10                  # allowed Bellman violation of the certificate
OPT_TOL = 1e-10                   # Q(x,a) >= V2(x) - OPT_TOL  <=>  a reachability-optimal
STEP_RTOL = 1e-9                  # relative improvement needed to switch an action (SSP)
MAX_ROUNDS = 20                   # certificate rounds (value iteration restarts)
MAX_SSP_ITER = 10_000


@dataclass(frozen=True)
class ReachabilityCertificate:
    rounds: int                   # extraction/evaluation/certificate rounds
    vi_iterations: int            # value-iteration sweeps over all rounds
    final_residual: float         # residual of the last value-iteration sweep
    max_bellman_violation: float  # max_x (max_a Q(x,a)[v_pi] - v_pi(x)), <= CERT_TOL
    certified: bool


@dataclass(frozen=True)
class StepOptimization:
    policy_iterations: int        # SSP policy-iteration rounds
    optimal_pairs: int            # |A2| summed over nonterminal states
    states_with_alternatives: int # nonterminal states with |A2(x)| > 1
    max_included_deficit: float   # max over A2 pairs of V2(x) - Q(x,a), <= OPT_TOL
    min_excluded_gap: float | None  # min over non-A2 pairs of V2(x) - Q(x,a) (None if none)
    expected_actions: np.ndarray  # E[T] of the final policy per state (0 on terminal states)


# ------------------------------------------------------------------ linear algebra
def _policy_chain(c: _Compiled, pairs: np.ndarray) -> tuple[csr_matrix, np.ndarray, np.ndarray]:
    """P_pi on the decision states, one-step success probability, one-step exit probability."""
    n = len(c.decision)
    chosen = np.zeros(c.num_pairs, dtype=bool)
    chosen[pairs[c.decision]] = True
    e = chosen[c.entry_pair]
    rows = c.decision_pos[c.pair_state[c.entry_pair[e]]]
    cols_state = c.entry_col[e]
    cols = c.decision_pos[cols_state]
    prob = c.entry_prob[e]
    inner = cols >= 0
    P = csr_matrix((prob[inner], (rows[inner], cols[inner])), shape=(n, n))
    succ = np.bincount(rows[~inner], weights=prob[~inner] * c.success[cols_state[~inner]], minlength=n)
    exit_ = np.bincount(rows[~inner], weights=prob[~inner], minlength=n)
    return P, succ, exit_


def _terminates_everywhere(P: csr_matrix, exit_: np.ndarray) -> bool:
    """Every decision state reaches a terminal state with positive probability (=> a.s.)."""
    ok = exit_ > 0
    preds = P.T.tocsr()  # row j: states i with P[i, j] > 0
    queue = deque(np.flatnonzero(ok).tolist())
    while queue:
        j = queue.popleft()
        for i in preds.indices[preds.indptr[j]:preds.indptr[j + 1]]:
            if not ok[i]:
                ok[i] = True
                queue.append(i)
    return bool(ok.all())


def _solve(P: csr_matrix, rhs: np.ndarray) -> np.ndarray:
    n = P.shape[0]
    if n == 0:
        return np.zeros(0)
    return np.atleast_1d(spsolve((identity(n, format="csc") - P.tocsc()), rhs))


def _success_values(c: _Compiled, pairs: np.ndarray) -> np.ndarray:
    """Exact P^pi(success) on all states (pi must terminate from every decision state)."""
    v = c.v0.copy()
    P, succ, _ = _policy_chain(c, pairs)
    v[c.decision] = _solve(P, succ)
    return v


def _first_pair(c: _Compiled, eligible: np.ndarray) -> np.ndarray:
    """Per decision state, the first eligible pair in action order (-1 if none)."""
    big = np.iinfo(np.int64).max
    key = np.where(eligible, np.arange(c.num_pairs), big)
    first = np.minimum.reduceat(key, c.starts)
    return np.where(first == big, -1, first)


# ------------------------------------------------------------------ step 1
def _reachability_vi(c: _Compiled, v: np.ndarray, accuracy: float, max_iter: int) -> tuple[np.ndarray, int, float]:
    residual, k = float("inf"), 0
    while k < max_iter:
        nxt = c.bellman(v, 1.0)
        residual = float(np.max(np.abs(nxt - v))) if len(v) else 0.0
        v = nxt
        k += 1
        if residual <= accuracy:
            break
    return v, k, residual


def _ranking_pairs(c: _Compiled, allowed: np.ndarray) -> np.ndarray:
    """Progress ranking toward success over allowed pairs; unranked states then
    get an attractor action toward any terminal state (any action)."""
    pairs = np.full(len(c.states), -1, dtype=np.int64)
    for target, usable in ((c.success, allowed), (c.terminal, np.ones(c.num_pairs, dtype=bool))):
        done = target.copy()
        done[pairs >= 0] = True
        while True:
            hit = np.bincount(c.entry_pair, weights=done[c.entry_col].astype(float),
                              minlength=c.num_pairs) > 0
            first = _first_pair(c, usable & hit)
            new = (first >= 0) & ~done[c.decision]
            if not new.any():
                break
            states = c.decision[new]
            pairs[states] = first[new]
            done[states] = True  # ranked in this layer; used by the next one
    return pairs


def _certify(c: _Compiled, v_pi: np.ndarray) -> float:
    if c.num_pairs == 0:
        return 0.0
    best = np.maximum.reduceat(c.q_values(v_pi, 1.0), c.starts)
    return float(np.max(best - v_pi[c.decision]))


# ------------------------------------------------------------------ step 2
def _min_steps(c: _Compiled, pairs: np.ndarray, a2: np.ndarray) -> tuple[np.ndarray, np.ndarray, int]:
    """SSP policy iteration (unit costs) over A2 pairs, from a proper policy."""
    pairs = pairs.copy()
    for it in range(1, MAX_SSP_ITER + 1):
        P, _, exit_ = _policy_chain(c, pairs)
        if not _terminates_everywhere(P, exit_):
            raise RuntimeError("P2: shortest-path policy iteration produced an improper policy")
        h = np.zeros(len(c.states))
        h[c.decision] = _solve(P, np.ones(len(c.decision)))
        q = 1.0 + np.bincount(c.entry_pair, weights=c.entry_prob * h[c.entry_col], minlength=c.num_pairs)
        qa = np.where(a2, q, np.inf)
        best = np.minimum.reduceat(qa, c.starts)
        cur = q[pairs[c.decision]]
        improve = cur > best + STEP_RTOL * np.maximum(1.0, best)
        if not improve.any():
            return pairs, h, it
        # first A2 pair (action order) attaining the minimum, for improving states only
        attain = a2 & (qa <= best[c.decision_pos[c.pair_state]] + STEP_RTOL * np.maximum(1.0, qa))
        first = _first_pair(c, attain)
        pairs[c.decision[improve]] = first[improve]
    raise RuntimeError(f"P2: shortest-path policy iteration did not converge in {MAX_SSP_ITER} rounds")


# ------------------------------------------------------------------ plan
class ReachabilityPlan(Plan):
    """P2: maximum success probability, then fewest expected actions.

    value(x) and policy_value(x) are V2(x) = the maximum success probability
    (certified; the policy attains it exactly). gamma is 1 (undiscounted)."""

    def __init__(self, product: ProductMDP, compiled: _Compiled, v2: np.ndarray, vi: ValueIterationResult,
                 pairs: np.ndarray, policy_values: np.ndarray, check: PolicyCheck,
                 certificate: ReachabilityCertificate, steps: StepOptimization) -> None:
        super().__init__(product, compiled, v2, vi, pairs, policy_values, check, planner="P2")
        self.certificate = certificate
        self.steps = steps

    def expected_actions(self, x: ProductState) -> float:
        """Exact E[number of actions until termination] of the P2 policy from x."""
        return float(self.steps.expected_actions[self._c.index[x]])

    def policy_info(self) -> dict[str, Any]:
        return {"planner": self.planner, "gamma": 1.0,
                "objective": "max success probability, then min expected actions"}

    def verification(self, x0: ProductState | None = None) -> dict[str, Any]:
        cert, st = self.certificate, self.steps
        out: dict[str, Any] = {
            "planner": self.planner,
            "objective": "max success probability (undiscounted), then min expected actions",
            "gamma": 1.0,
            "vi_accuracy": self.vi.accuracy,
            "vi_iterations": cert.vi_iterations,
            "vi_final_residual": cert.final_residual,
            "certificate_rounds": cert.rounds,
            "certificate_max_bellman_violation": cert.max_bellman_violation,
            "certificate_tolerance": CERT_TOL,
            "certified_optimal": cert.certified,
            "policy_max_gap": self.check.max_gap,
            "optimal_action_tolerance": OPT_TOL,
            "optimal_pairs": st.optimal_pairs,
            "states_with_alternatives": st.states_with_alternatives,
            "max_included_deficit": st.max_included_deficit,
            "min_excluded_gap": st.min_excluded_gap,
            "ssp_policy_iterations": st.policy_iterations,
            "terminates_everywhere": True,  # checked; RuntimeError otherwise
        }
        if x0 is not None:
            out["initial_product_state"] = str(x0)
            out["max_success_probability_x0"] = self.value(x0)
            out["policy_success_probability_x0"] = self.policy_value(x0)
            out["expected_actions_x0"] = self.expected_actions(x0)
        return out

    def with_policy(self, policy_pairs, planner, allowed_gap):  # type: ignore[override]
        raise NotImplementedError("P2 plans are not re-evaluated with another policy; use as_policy() "
                                  "and policy_analysis.analyze for arbitrary policies")


def plan_reachability_product(product: ProductMDP, accuracy: float = DEFAULT_REACH_ACCURACY,
                              max_iter: int = DEFAULT_MAX_ITER,
                              _compiled: _Compiled | None = None) -> ReachabilityPlan:
    """P2 for a given product MDP (passing P1's compiled product shares its Mission)."""
    if not accuracy > 0:
        raise ValueError(f"accuracy must be positive, got {accuracy}")
    c = _compiled or _Compiled(product)

    # ---- 1. maximum reachability, certified
    v = c.v0.copy()
    total_iter, acc = 0, accuracy
    for rnd in range(1, MAX_ROUNDS + 1):
        v, k, residual = _reachability_vi(c, v, acc, max_iter)
        total_iter += k
        if c.num_pairs:
            q = c.q_values(v, 1.0)
            best = np.maximum.reduceat(q, c.starts)[c.decision_pos[c.pair_state]]
            near = q >= best - max(OPT_TOL, 10.0 * residual)
        else:
            near = np.zeros(0, dtype=bool)
        pairs = _ranking_pairs(c, near)
        P, _, exit_ = _policy_chain(c, pairs)
        if not _terminates_everywhere(P, exit_):  # cannot happen: ranking is proper by construction
            raise RuntimeError("P2: ranking policy does not terminate")
        v_pi = _success_values(c, pairs)
        violation = _certify(c, v_pi)
        if violation <= CERT_TOL:
            break
        v = np.maximum(v, v_pi)  # lower bound with v <= T v: restart value iteration from it
        acc = max(acc / 100.0, 1e-15)
    else:
        raise RuntimeError(f"P2: reachability not certified after {MAX_ROUNDS} rounds "
                           f"(Bellman violation {violation:.3e})")
    cert = ReachabilityCertificate(rnd, total_iter, residual, max(violation, 0.0), True)
    v2 = v_pi

    # ---- 2. fewest expected actions among reachability-optimal actions
    q2 = c.q_values(v2, 1.0)
    deficit = v2[c.pair_state] - q2
    a2 = deficit <= OPT_TOL
    if not all(a2[pairs[c.decision]]):
        raise RuntimeError("P2: the certified policy uses an action outside A2")
    pairs, h, iters = _min_steps(c, pairs, a2)
    counts = np.add.reduceat(a2.astype(np.int64), c.starts) if c.num_pairs else np.zeros(0, int)
    excluded = deficit[~a2]
    steps = StepOptimization(
        policy_iterations=iters,
        optimal_pairs=int(a2.sum()),
        states_with_alternatives=int((counts > 1).sum()),
        max_included_deficit=float(max(deficit[a2].max(initial=0.0), 0.0)),
        min_excluded_gap=float(excluded.min()) if len(excluded) else None,
        expected_actions=h,
    )

    # ---- 3. checks on the final policy
    P, _, exit_ = _policy_chain(c, pairs)
    if not _terminates_everywhere(P, exit_):
        raise RuntimeError("P2: final policy does not terminate from every nonterminal state")
    v_final = _success_values(c, pairs)
    gap = float(np.max(np.abs(v_final - v2))) if len(v2) else 0.0
    if gap > SOLVER_TOLERANCE:
        raise RuntimeError(f"P2: final policy success probability differs from V2 by {gap:.3e}")
    final_violation = _certify(c, v_final)
    if final_violation > CERT_TOL:
        raise RuntimeError(f"P2: certificate fails for the final policy ({final_violation:.3e})")
    h_check = np.zeros(len(c.states))
    h_check[c.decision] = _solve(P, np.ones(len(c.decision)))
    if np.max(np.abs(h_check - h), initial=0.0) > 1e-6 * max(1.0, float(np.max(h, initial=0.0))):
        raise RuntimeError("P2: expected actions of the final policy differ from the SSP optimum")

    vi = ValueIterationResult(gamma=1.0, accuracy=accuracy, iterations=total_iter,
                              bellman_residual=residual, error_bound=max(final_violation, 0.0),
                              converged=True)
    check = PolicyCheck(max_gap=gap, allowed_gap=SOLVER_TOLERANCE,
                        suboptimality_bound=max(final_violation, 0.0))
    return ReachabilityPlan(product, c, v2, vi, pairs, v_final, check, cert, steps)


def plan_reachability(formula: str, mdp: RobotMDP, accuracy: float = DEFAULT_REACH_ACCURACY,
                      max_iter: int = DEFAULT_MAX_ITER) -> ReachabilityPlan:
    """P2 pipeline for an arbitrary co-safe LTL mission given at runtime."""
    return plan_reachability_product(build_product(formula, mdp), accuracy, max_iter)
