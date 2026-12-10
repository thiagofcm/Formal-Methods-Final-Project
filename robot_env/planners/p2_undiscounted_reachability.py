"""P2 - undiscounted reachability (reward-based, gamma = 1): maximize the probability of success.

Status: VALIDATED (reward-based formulation; see evaluations/planners/P2/README.md).

Formulation
    Same product MDP, accepting set F, reward and terminal classification as P1
    (formal/mission.py): R(s, a, s') = 1 if s not in F and s' in F, else 0, so
    r(s, a) = sum_{s' in F} P(s'|s,a); every terminal state (success, physical
    failure, DFA trap, mission impossible) has zero continuation value. With
    gamma = 1 the value of a policy pi is

        V^pi(s) = E^pi_s[ sum_{t>=0} r(s_t, a_t) ] = P^pi_s(reach F),

    the probability of satisfying the mission. P2 maximizes it and nothing else:
    energy and execution length are not part of the objective. The optimal value
    V2 = max_pi V^pi satisfies

        V(s) = 0                                                     s terminal
        V(s) = max_a [ r(s,a) + sum_s' P(s'|s,a) V(s') ]             otherwise.

    With gamma = 1 the Bellman operator T is monotone but NOT a contraction:
    value-preserving cycles (recharging at full battery, charger round trips) give
    it several fixed points, and V2 is the LEAST nonnegative one.

1. Value iteration from V_0 = 0 (from below)
   v_{k+1} = T v_k is nondecreasing and converges to V2. Because T is not a
   contraction, a small residual ||v_{k+1} - v_k|| is only a stopping rule, not an
   error bound: optimality is established by the certificate in step 3.

2. Policy extraction by progress ranking
   Choosing an arbitrary Bellman-optimal action is not enough: an action with
   Q(x,a) = V2(x) may stay in a cycle forever (e.g. recharging at full battery),
   and a policy that cycles forever succeeds with probability 0 from there.
   Among the near-greedy actions A(x) = {a : Q(x,a)[v] >= max_a' Q(x,a')[v] - tol},
   tol = max(OPT_TOL, 10 * residual), states are ranked by attractor layers toward
   success; each state takes the first action (MDP order) with positive
   probability of moving to a lower layer. The policy is proper: it terminates
   with probability 1 from every state. States that cannot be ranked this way
   (only while v is still inaccurate) get an action leading toward any terminal
   state.

3. Exact evaluation and certificate
   V^pi solves (I - P_pi) v = r_pi on the nonterminal states (nonsingular since pi
   terminates everywhere). Certificate: if max_a Q(x,a)[v_pi] <= v_pi(x) + CERT_TOL
   for every nonterminal x, then v_pi is a pre-fixed point of T; V2 is the least
   pre-fixed point (Knaster-Tarski) and v_pi <= V2 (it is attained by pi), hence
   v_pi = V2 and pi is optimal. CERT_TOL is a floating-point tolerance: without a
   contraction a violation of 1e-10 is not converted into an error bound (unlike
   P1); the violation and the separation of the optimal actions are reported.
   Otherwise value iteration restarts from max(v, v_pi) (still a lower bound with
   v <= T v, so the iteration keeps increasing to V2) with a 100x tighter accuracy,
   and steps 2-3 are repeated.

Optimal policy set from x0 (optimal_set)
   Pi2 = {pi : P^pi_x0(success) = V2(x0)}. With
       A2(x) = {a : Q(x,a)[V2] = V2(x)}      (deficit <= OPT_TOL on the certified V2),
   a stationary policy is optimal iff, at every state it reaches from x0, it uses
   A2 actions and it terminates with probability 1: under A2 actions V2(X_t) is a
   bounded martingale (optional stopping gives success probability V2(x0)); a
   non-A2 action or entering a closed nonterminal class (where every state has
   V2 > 0) loses probability. Unlike P1, Pi2 may contain end components (e.g.
   recharging at full battery, charger round trips): policies that repeat them
   and leave with probability eps > 0 are optimal for every eps, so energy, actions
   and recharges can be unbounded over Pi2 (analysis/policy_sets.py). No secondary
   criterion (minimum actions, minimum energy) restricts the set; the planner's
   own policy is just one certified member (the ranking policy).

Tolerances: OPT_TOL = 1e-10 decides which actions count as reachability-optimal;
the largest included and smallest excluded deficits are reported (MaskInfo), and
a set whose gap is not SEPARATION times OPT_TOL is flagged uncertain.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from ..environment.model import RobotMDP, State
from ..formal.mission import CompiledProduct, build_product
from ..formal.product_mdp import ProductMDP, ProductState
from ..solvers.action_masks import MaskInfo, OptimalSet, mask_info, min_energy_face, prune, region_pairs
from ..solvers.markov_chain import first_pair, policy_chain, chain_terminates, success_values
from ..solvers.occupancy import values_close
from .base import (
    DEFAULT_MAX_ITER,
    Plan,
    PolicyCheck,
    ValueIterationResult,
    require_feasible,
)

NAME = "P2"
OBJECTIVE = "undiscounted reachability (reward-based, gamma = 1): max P(success)"
DEFAULT_ACCURACY = 1e-10   # value-iteration stopping residual (not an error bound)
CERT_TOL = 1e-10           # allowed Bellman violation of the certificate
OPT_TOL = 1e-10            # Q(x,a)[V2] >= V2(x) - OPT_TOL  <=>  a reachability-optimal
MAX_ROUNDS = 20            # certificate rounds (value-iteration restarts)


@dataclass(frozen=True)
class ReachabilityCertificate:
    rounds: int                   # extraction/evaluation/certificate rounds
    vi_iterations: int            # value-iteration sweeps over all rounds
    final_residual: float         # residual of the last value-iteration sweep
    max_bellman_violation: float  # max_x (max_a Q(x,a)[v_pi] - v_pi(x)), <= CERT_TOL
    certified: bool


@dataclass(frozen=True)
class OptimalActions:
    optimal_pairs: int              # |A2| summed over nonterminal states
    states_with_alternatives: int   # nonterminal states with |A2(x)| > 1
    max_included_deficit: float     # max over A2 pairs of V2(x) - Q(x,a), <= OPT_TOL
    min_excluded_gap: float | None  # min over non-A2 pairs of V2(x) - Q(x,a) (None if none)


# ------------------------------------------------------------------ algorithm
def _reachability_vi(c: CompiledProduct, v: np.ndarray, accuracy: float, max_iter: int
                     ) -> tuple[np.ndarray, int, float]:
    """Value iteration with gamma = 1 from v (a lower bound), until the residual <= accuracy."""
    residual, k = float("inf"), 0
    while k < max_iter:
        nxt = c.bellman(v, 1.0)
        residual = float(np.max(np.abs(nxt - v))) if len(v) else 0.0
        v = nxt
        k += 1
        if residual <= accuracy:
            break
    return v, k, residual


def ranking_pairs(c: CompiledProduct, allowed: np.ndarray) -> np.ndarray:
    """Progress ranking toward success over allowed pairs; unranked states then
    get an attractor action toward any terminal state (any action)."""
    pairs = np.full(len(c.states), -1, dtype=np.int64)
    for target, usable in ((c.success, allowed), (c.terminal, np.ones(c.num_pairs, dtype=bool))):
        done = target.copy()
        done[pairs >= 0] = True
        while True:
            hit = np.bincount(c.entry_pair, weights=done[c.entry_col].astype(float),
                              minlength=c.num_pairs) > 0
            first = first_pair(c, usable & hit)
            new = (first >= 0) & ~done[c.decision]
            if not new.any():
                break
            states = c.decision[new]
            pairs[states] = first[new]
            done[states] = True  # ranked in this layer; used by the next one
    return pairs


def bellman_violation(c: CompiledProduct, v: np.ndarray) -> float:
    """max over nonterminal x of max_a Q(x,a)[v] - v(x) (<= 0 for a pre-fixed point of T)."""
    if c.num_pairs == 0:
        return 0.0
    best = np.maximum.reduceat(c.q_values(v, 1.0), c.starts)
    return float(np.max(best - v[c.decision]))


# ------------------------------------------------------------------ plan
class ReachabilityPlan(Plan):
    """P2: V2 = the maximum success probability (certified) and a certified optimal,
    proper deterministic policy (the ranking policy). gamma is 1 (undiscounted)."""

    def __init__(self, product: ProductMDP, compiled: CompiledProduct, v2: np.ndarray, vi: ValueIterationResult,
                 pairs: np.ndarray, policy_values: np.ndarray, check: PolicyCheck,
                 certificate: ReachabilityCertificate, actions: OptimalActions) -> None:
        super().__init__(product, compiled, v2, vi, pairs, policy_values, check, NAME, OBJECTIVE)
        self.certificate = certificate
        self.optimal_actions = actions

    def policy_info(self) -> dict[str, Any]:
        return {"planner": self.planner, "gamma": 1.0, "objective": OBJECTIVE}

    def verification(self, x0: ProductState | None = None) -> dict[str, Any]:
        cert, oa = self.certificate, self.optimal_actions
        out: dict[str, Any] = {
            "planner": self.planner,
            "objective": self.objective,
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
            "optimal_pairs": oa.optimal_pairs,
            "states_with_alternatives": oa.states_with_alternatives,
            "max_included_deficit": oa.max_included_deficit,
            "min_excluded_gap": oa.min_excluded_gap,
            "terminates_everywhere": True,  # checked; RuntimeError otherwise
        }
        if x0 is not None:
            out["initial_product_state"] = str(x0)
            out["max_success_probability_x0"] = self.value(x0)
            out["policy_success_probability_x0"] = self.policy_value(x0)
        return out

    def with_policy(self, policy_pairs, planner, allowed_gap):  # type: ignore[override]
        raise NotImplementedError("P2 plans are not re-evaluated with another policy; use as_policy() "
                                  "and analysis.exact_metrics.analyze for arbitrary policies")


def plan_product(product: ProductMDP, accuracy: float = DEFAULT_ACCURACY, max_iter: int = DEFAULT_MAX_ITER,
                 _compiled: CompiledProduct | None = None) -> ReachabilityPlan:
    """P2 for a given product MDP (passing P1's compiled product shares its Mission)."""
    if not accuracy > 0:
        raise ValueError(f"accuracy must be positive, got {accuracy}")
    c = _compiled or CompiledProduct(product)

    # ---- 1-3. value iteration from below, ranking extraction, exact evaluation, certificate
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
        pairs = ranking_pairs(c, near)
        P, _, exit_ = policy_chain(c, pairs)
        if not chain_terminates(P, exit_):  # cannot happen: ranking is proper by construction
            raise RuntimeError("P2: ranking policy does not terminate")
        v_pi = success_values(c, pairs)
        violation = bellman_violation(c, v_pi)
        if violation <= CERT_TOL:
            break
        v = np.maximum(v, v_pi)  # lower bound with v <= T v: restart value iteration from it
        acc = max(acc / 100.0, 1e-15)
    else:
        raise RuntimeError(f"P2: reachability not certified after {MAX_ROUNDS} rounds "
                           f"(Bellman violation {violation:.3e})")
    cert = ReachabilityCertificate(rnd, total_iter, residual, max(violation, 0.0), True)
    v2 = v_pi

    # ---- optimal actions A2 (diagnostics) and checks on the policy
    deficit = v2[c.pair_state] - c.q_values(v2, 1.0)
    a2 = deficit <= OPT_TOL
    if not all(a2[pairs[c.decision]]):
        raise RuntimeError("P2: the certified policy uses an action outside A2")
    counts = np.add.reduceat(a2.astype(np.int64), c.starts) if c.num_pairs else np.zeros(0, int)
    excluded = deficit[~a2]
    actions = OptimalActions(
        optimal_pairs=int(a2.sum()),
        states_with_alternatives=int((counts > 1).sum()),
        max_included_deficit=float(max(deficit[a2].max(initial=0.0), 0.0)),
        min_excluded_gap=float(excluded.min()) if len(excluded) else None,
    )
    vi = ValueIterationResult(gamma=1.0, accuracy=accuracy, iterations=total_iter,
                              bellman_residual=residual, error_bound=max(violation, 0.0), converged=True)
    check = PolicyCheck(max_gap=0.0, allowed_gap=None, suboptimality_bound=max(violation, 0.0))
    return ReachabilityPlan(product, c, v2, vi, pairs, v_pi, check, cert, actions)


def plan(formula: str, mdp: RobotMDP, accuracy: float = DEFAULT_ACCURACY,
         max_iter: int = DEFAULT_MAX_ITER) -> ReachabilityPlan:
    """P2 pipeline for an arbitrary co-safe LTL mission given at runtime."""
    return plan_product(build_product(formula, mdp), accuracy, max_iter)


# ------------------------------------------------------------------ optimal set
def a2_mask(p2: ReachabilityPlan) -> tuple[np.ndarray, MaskInfo]:
    """A2 = {a : Q_1(x,a)[V2] >= V2(x) - OPT_TOL} from P2's certified V2."""
    c = p2._c
    deficit = p2._values[c.pair_state] - c.q_values(p2._values, 1.0)
    mask = deficit <= OPT_TOL
    return mask, mask_info("A2", mask, deficit, OPT_TOL)


def optimal_set(p2: ReachabilityPlan, start: State | ProductState) -> OptimalSet:
    """Pruned A2 mask from x0 (Pi2 = policies attaining V2(x0)); end components are
    allowed (e.g. recharging at full battery keeps V2)."""
    c = p2._c
    x0 = start if isinstance(start, ProductState) else p2.lift(start)
    require_feasible(p2, x0)
    if c.terminal[c.index[x0]]:
        raise ValueError(f"{x0} is terminal: nothing to compare")
    i0 = c.index[x0]
    a2, info2 = a2_mask(p2)
    m2 = prune(c, a2, i0)
    info2 = mask_info("A2", a2, p2._values[c.pair_state] - c.q_values(p2._values, 1.0), info2.tolerance,
                      region=region_pairs(c, m2))
    face, finfo, lp = min_energy_face(c, m2, i0, "A2_minE")
    return OptimalSet(x0, i0, m2, info2, prune(c, face, i0), finfo, lp, end_components_allowed=True)


def set_identities(ranges: dict[str, Any], p2: ReachabilityPlan, opt: OptimalSet) -> list[tuple[str, bool]]:
    """Identities the theory implies for P2's metric ranges (checked by analysis.policy_sets)."""
    r = ranges
    return [
        ("P2 success fixed = V2", r["success"].fixed and values_close(r["success"].lower, p2.value(opt.x0))),
        ("P2 min energy = min-energy face LP", values_close(r["energy"].lower, opt.min_energy_lp.objective)),
        ("P2 discounted <= success", r["discounted"].upper <= r["success"].upper + 1e-9),
    ]
