"""Performance ranges over a planner's optimal policy set (exact, infinite horizon).

Policy class: stationary randomized policies (deterministic ones included).
For the linear metrics below this class gives the same ranges as all
history-dependent policies (every terminating policy has the occupancy measure
of a stationary randomized one). Metrics from the initial state x0:

    success     S = P(reach success)
    discounted  D = E[sum_t gamma^t r_t] = E[gamma^(tau-1) 1{success}]
                (reward-based: R = 1 on entering success; tau = number of actions)
    energy      C = E[sum of energy drawn]
    actions     T = E[tau]
    recharges   R = E[number of recharges]

Optimal sets (all relative to x0):
    P1  Pi1 = {pi : D(pi) = V*_gamma(x0)}
    P2  Pi2 = {pi : S(pi) = V2(x0)}
    P3  Pi3 = argmin_{pi in Pi2} C(pi)
    P4  Pi4 = argmin_{pi in Pi1} C(pi)

Characterization. Each set is the set of policies that, at every state they
reach, use only actions of a mask A_k, and that terminate with probability 1.
The masks are defined by each planner (planners/pK_*.py: optimal_set), built
with the generic tools of solvers/action_masks.py:
    A1 = A*  = {a : Q_gamma(x,a) = V*(x)}             (certified, below)
    A2 = {a : Q_1(x,a)[V2] = V2(x)}                     (P2's certified V2)
    A3 = {a in A2 : reduced cost of a = 0}  in  min C over Q(A2)
    A4 = {a in A1 : reduced cost of a = 0}  in  min C over Q(A1)
  * Pi1: a stationary pi attains V*(x0) iff it uses A* where it goes (with
    gamma < 1 every reached state has positive weight). Every such policy
    terminates: a closed nonterminal class C under A* actions earns no reward
    inside C (no transition leaves C, so none enters success), hence
    V* = gamma E[V*] on C, so max_C V* <= gamma max_C V*, V* = 0 on C; but every
    nonterminal state has V* > 0. Hence P1's set has no end component.
  * Pi2: if pi entered a closed nonterminal class with probability p > 0,
    following pi until then and an optimal policy afterwards would succeed with
    probability S(pi) + p E[V2 at entry] > S(pi), and nothing exceeds V2(x0), so
    S(pi) < V2(x0): optimal stationary policies terminate. A non-A2 action at a
    reached state loses probability the same way. Conversely, under A2 actions
    V2(X_t) is a bounded martingale, so a terminating A2-policy succeeds with
    probability V2(x0) (optional stopping).
  * Pi3, Pi4: for ANY optimal dual of the min-energy LP, complementary slackness
    says a feasible occupancy measure is optimal iff it vanishes on pairs of
    positive reduced cost. So the optimal face is Q(A3) (Q(A4)).
  Q(A) = {d >= 0 on A pairs: flow conservation from x0} (solvers/occupancy.py) is the set
  of occupancy measures of the terminating policies over A; S, C, T, R are
  linear in d (weights P(success|x,a), c(x,a), 1, 1{recharge}).

Pruning. States of the masked MDP that cannot reach a terminal state, and
actions that may lead to them, are removed (iterated to a fixed point: the
almost-sure termination region). No policy of the set visits them. Without this
step the LP polyhedron also contains circulations on loops without exit, which
no policy from x0 realizes (phantom circulations: false unboundedness).

Unboundedness (exact, combinatorial). The recession cone of Q(A) consists of
nonnegative circulations; the support of a circulation is a union of end
components (sets of states and actions that can be repeated forever), and every
end component carries one. Hence, for a weight w >= 0,
    sup_{Q(A)} w.d = +inf  iff  some end component of the pruned masked MDP
                              contains a pair with w > 0,
and otherwise the maximum is finite and attained by a deterministic policy (an
LP vertex). Actions: any end component; recharges: one containing a recharge;
energy: one containing a positive-energy action; success: never (success
actions leave the nonterminal states). An unbounded supremum is not attained;
it is approached by terminating randomized policies pi_eps that stay in the
end component with probability 1 - eps (metric ~ const / eps). Each end
component state can exit (pruning), so pi_eps terminates for every eps > 0.
The growth of pi_eps is computed exactly as a constructive check.

Discounted reachability is linear in the discounted occupancy measure
(occupancy LP with gamma < 1, finite for every policy): D = sum d_gamma(x,a) r(x,a),
with r(x,a) = P(success | x,a) the expected immediate reward. Its maximum over a
masked MDP is attained by a terminating deterministic policy; its minimum is
taken over all policies of the pruned masked MDP, terminating or not, because
D is continuous in the policy and every policy over the mask is the limit of
terminating ones ((1 - eps) pi + eps * ranking policy). The infimum is attained
iff a terminating policy lies in the optimal face (x0 survives pruning of the
face); otherwise it is only approached by stalling longer and longer.

Minima of S, C, T, R are always attained by deterministic policies (LP vertices
of a polyhedron whose recession directions have nonnegative weight).

Numerical safety. Masks are computed from exactly evaluated values: P1's exact
policy value v with Bellman residual rho certifies ||V* - v|| <= rho / (1 - gamma);
an action is kept iff its deficit is at most gamma * rho / (1 - gamma) + 1e-10,
so no optimal action is dropped, and the smallest excluded deficit is reported.
Every mask reports its largest included and smallest excluded deficit; when
they are not separated by a factor SEPARATION the set is flagged as uncertain
(a false optimal action, hence possibly a false end component, cannot be ruled
out). For P1 and P4 an end component contradicts the theory and raises an
error. Every finite bound is reproduced by an extracted deterministic policy
whose exact metrics are recomputed; every unbounded claim is cross-checked with
the LP's unbounded status and with the exact pi_eps growth. Finally the
planner's own identities (planner.set_identities, e.g. P1: discounted fixed =
V*) are checked; a violation raises an error.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from scipy.sparse import csr_matrix, identity
from scipy.sparse.linalg import spsolve

from ..environment.model import RECHARGE, State
from ..formal.mission import CompiledProduct as _Compiled
from ..formal.product_mdp import ProductState
from ..planners import get_planner
from ..planners.base import Plan
from ..policies.deterministic import ProductPolicy
from ..solvers.action_masks import (
    RC_RTOL,
    EndComponent,
    MaskInfo,
    describe_end_component,
    end_components,
    progress_ranking,
    prune,
    reachable_states,
)
from ..solvers.occupancy import (
    CHECK_RTOL,
    FLOW_TOLERANCE,
    OccupancyLPError,
    OccupancySolution,
    solve_occupancy_lp,
    success_coefficients,
    values_close,
)

METRICS = ("success", "discounted", "energy", "actions", "recharges")
FIXED_RTOL = 1e-9      # lower == upper within this -> fixed value
WITNESS_EPS = (1e-1, 1e-2, 1e-3)


# ------------------------------------------------------------------ results
@dataclass(frozen=True)
class MetricRange:
    metric: str
    lower: float
    upper: float                      # math.inf if unbounded
    lower_attained: bool
    upper_attained: bool
    certain: bool = True              # False: mask separation failed (see MaskInfo)
    unbounded_by: tuple[EndComponent, ...] = ()
    lower_policy: ProductPolicy | None = None
    upper_policy: ProductPolicy | None = None
    witness: tuple[tuple[float, float], ...] = ()  # (eps, exact metric of pi_eps) for unbounded sup

    @property
    def fixed(self) -> bool:
        return math.isfinite(self.upper) and abs(self.upper - self.lower) <= FIXED_RTOL * max(1.0, abs(self.upper))

    @property
    def unbounded(self) -> bool:
        return math.isinf(self.upper)

    def text(self, digits: int = 4) -> str:
        f = lambda v: f"{v:.{digits}g}"  # noqa: E731
        if self.fixed:
            return f(self.lower)
        lo = ("[" if self.lower_attained else "(") + f(self.lower)
        hi = ("∞)" if self.unbounded else f(self.upper) + ("]" if self.upper_attained else ")"))
        return f"{lo}, {hi}" + ("" if self.certain else " ?")


@dataclass
class PolicySet:
    name: str
    initial_state: ProductState
    mask: MaskInfo
    region_states: int                # nonterminal states of the pruned region
    region_pairs: int
    end_components: list[EndComponent]
    ranges: dict[str, MetricRange]
    checks: dict[str, Any] = field(default_factory=dict)

    def row(self) -> dict[str, Any]:
        out: dict[str, Any] = {"set": self.name, "region_states": self.region_states,
                               "region_pairs": self.region_pairs, "end_components": len(self.end_components),
                               "mask_tolerance": self.mask.tolerance,
                               "mask_max_included_deficit": self.mask.max_included_deficit,
                               "mask_min_excluded_gap": self.mask.min_excluded_gap,
                               "mask_separated": self.mask.separated}
        for m, r in self.ranges.items():
            out.update({f"{m}": r.text(), f"{m}_lower": r.lower, f"{m}_upper": r.upper,
                        f"{m}_lower_attained": r.lower_attained, f"{m}_upper_attained": r.upper_attained,
                        f"{m}_unbounded_by": "; ".join(e.describe() for e in r.unbounded_by[:2])})
        out.update(self.checks)
        return out


# ------------------------------------------------------------------ weights
def metric_weights(c: _Compiled, gamma: float) -> dict[str, np.ndarray]:
    """Per-pair weights; 'discounted' (the expected immediate reward r = P(success | x,a))
    is used with the discounted occupancy measure."""
    s = success_coefficients(c)
    return {"success": s, "discounted": s, "energy": c.pair_energy,
            "actions": np.ones(c.num_pairs),
            "recharges": np.array([a == RECHARGE for a in c.pair_action], dtype=float)}


# ------------------------------------------------------------------ exact chain metrics
def chain_metrics(c: _Compiled, pi: np.ndarray, i0: int, gamma: float, weights: dict[str, np.ndarray]
                  ) -> dict[str, Any]:
    """Exact metrics from i0 of the stationary randomized policy pi (probability per
    pair; rows sum to 1 on the states it reaches). Expectations are None if the
    policy does not terminate with probability 1 (as analysis.exact_metrics.analyze)."""
    if c.terminal[i0]:  # no transition taken: no reward (trivially satisfied or failed at i0)
        ok = float(c.success[i0])
        return {"terminates": True, "success": ok, "discounted": 0.0, **{k: 0.0 for k in ("energy", "actions",
                                                                                          "recharges")}}
    active = pi > 0
    reach = reachable_states(c, active, i0)
    idx = np.flatnonzero(reach)
    pos = np.full(len(c.states), -1, dtype=np.int64)
    pos[idx] = np.arange(len(idx))
    n = len(idx)
    e = active[c.entry_pair] & reach[c.pair_state[c.entry_pair]]
    rows = pos[c.pair_state[c.entry_pair[e]]]
    cols_state = c.entry_col[e]
    prob = pi[c.entry_pair[e]] * c.entry_prob[e]
    inner = ~c.terminal[cols_state]
    P = csr_matrix((prob[inner], (rows[inner], pos[cols_state[inner]])), shape=(n, n))
    to_succ = np.bincount(rows[~inner], weights=prob[~inner] * c.success[cols_state[~inner]], minlength=n)
    to_term = np.bincount(rows[~inner], weights=prob[~inner], minlength=n)
    # states that can reach a terminal state
    can = to_term > 0
    pred = P.T.tocsr()
    stack = list(np.flatnonzero(can))
    while stack:
        j = stack.pop()
        for i in pred.indices[pred.indptr[j]:pred.indptr[j + 1]]:
            if not can[i]:
                can[i] = True
                stack.append(i)
    B = np.flatnonzero(can)
    k0 = int(pos[i0])

    def solve(A, b):
        return np.atleast_1d(spsolve(A.tocsc(), b)) if A.shape[0] > 1 else b / A.toarray()[0, 0]

    succ = np.zeros(n)
    disc = np.zeros(n)
    if len(B):
        PBB = P[B][:, B]
        I_B = identity(len(B), format="csr")
        succ[B] = solve(I_B - PBB, to_succ[B])
        disc[B] = solve(I_B - gamma * PBB, to_succ[B])
    out: dict[str, Any] = {"terminates": bool(can.all()), "success": float(succ[k0]), "discounted": float(disc[k0])}
    for name in ("energy", "actions", "recharges"):
        if out["terminates"]:
            r = np.bincount(pos[c.pair_state[active & reach[c.pair_state]]],
                            weights=(pi * weights[name])[active & reach[c.pair_state]], minlength=n)
            out[name] = float(solve(identity(n, format="csr") - P, r)[k0])
        else:
            out[name] = None
    return out


def _deterministic(c: _Compiled, pairs: np.ndarray) -> np.ndarray:
    pi = np.zeros(c.num_pairs)
    pi[pairs[c.decision][pairs[c.decision] >= 0]] = 1.0
    return pi


# ------------------------------------------------------------------ one set
_close = values_close


class _SetAnalyzer:
    def __init__(self, name: str, plan: Plan, m_pruned: np.ndarray, mask_info: MaskInfo, i0: int, gamma: float,
                 weights: dict[str, np.ndarray], allow_end_components: bool) -> None:
        self.name, self.plan, self.c = name, plan, plan._c
        self.m, self.info, self.i0, self.gamma, self.w = m_pruned, mask_info, i0, gamma, weights
        c = self.c
        if not m_pruned[list(c.pairs_of(i0))].any():
            raise RuntimeError(f"{name}: no terminating policy from {c.states[i0]} within its optimal actions")
        self.region = np.zeros(len(c.states), dtype=bool)
        self.region[c.pair_state[m_pruned]] = True
        self.base = progress_ranking(c, m_pruned, m_pruned)  # a terminating member of the set
        self.ecs = end_components(c, m_pruned)
        if self.ecs and not allow_end_components:
            raise RuntimeError(f"{name}: end component inside the optimal actions, which the theory excludes "
                               f"(tolerance problem?): {describe_end_component(c, self.ecs[0]).describe()}")

    # policies -----------------------------------------------------------
    def _extract(self, sol: OccupancySolution, mask: np.ndarray) -> np.ndarray:
        support = mask & (sol.flow > FLOW_TOLERANCE)
        pairs = progress_ranking(self.c, support, mask)
        return np.where(pairs >= 0, pairs, self.plan._policy_pairs)

    def _vertex(self, sol: OccupancySolution) -> np.ndarray:
        """The deterministic policy of an LP vertex: largest-flow pair per state."""
        c = self.c
        pairs = np.where(self.base >= 0, self.base, self.plan._policy_pairs).copy()
        for i in np.flatnonzero(self.region):
            ks = list(c.pairs_of(int(i)))
            k = max(ks, key=lambda k: sol.flow[k])
            if sol.flow[k] > FLOW_TOLERANCE:
                pairs[i] = k
        return pairs

    def _product_policy(self, pairs: np.ndarray, label: str) -> ProductPolicy:
        c = self.c
        acts = {c.states[i]: c.pair_action[pairs[i]] for i in c.decision if pairs[i] >= 0}
        return ProductPolicy(self.plan.mission, acts, name=f"{self.name}:{label}",
                             info={"policy_set": self.name, "boundary": label,
                                   "initial_state": str(c.states[self.i0])})

    def _exact(self, pairs: np.ndarray) -> dict[str, Any]:
        return chain_metrics(self.c, _deterministic(self.c, pairs), self.i0, self.gamma, self.w)

    def _witness(self, ec: np.ndarray, metric: str) -> tuple[tuple[float, float], ...]:
        """Exact metric of pi_eps: in the end component (1-eps) uniform over its actions
        + eps * ranking policy; elsewhere 1/2 uniform over the mask + 1/2 ranking."""
        c = self.c
        in_ec = np.zeros(len(c.states), dtype=bool)
        in_ec[c.pair_state[ec]] = True
        ec_pair = np.zeros(c.num_pairs, dtype=bool)
        ec_pair[ec] = True
        n_mask = np.bincount(c.pair_state[self.m], minlength=len(c.states)).astype(float)
        n_ec = np.bincount(c.pair_state[ec], minlength=len(c.states)).astype(float)
        out = []
        for eps in WITNESS_EPS:
            pi = np.zeros(c.num_pairs)
            st = c.pair_state
            out_ec = self.m & ~in_ec[st]
            pi[out_ec] = 0.5 / n_mask[st[out_ec]]
            pi[ec_pair] = (1.0 - eps) / n_ec[st[ec_pair]]
            for i in np.flatnonzero(self.region):
                k = self.base[i]
                if k < 0:
                    raise RuntimeError(f"{self.name}: pruned state {c.states[i]} has no ranking action")
                pi[k] += 0.5 if not in_ec[i] else eps
            r = chain_metrics(c, pi, self.i0, self.gamma, self.w)
            if not r["terminates"]:
                raise RuntimeError(f"{self.name}: witness policy does not terminate (eps={eps})")
            out.append((eps, float(r[metric])))
        return tuple(out)

    # bounds -------------------------------------------------------------
    def linear(self, metric: str) -> MetricRange:
        c, w = self.c, self.w[metric]
        lo = solve_occupancy_lp(c, self.i0, self.m, w, "min")
        lo_pairs = self._extract(lo, self.m)
        ex = self._exact(lo_pairs)
        if not ex["terminates"] or not _close(ex[metric], lo.objective):
            raise RuntimeError(f"{self.name}: min {metric} {lo.objective} not reproduced by its vertex "
                               f"policy ({ex[metric]}, terminates={ex['terminates']})")
        positive = [ec for ec in self.ecs if (w[ec] > 0).any()]
        if positive:
            try:  # cross-check: the LP must be unbounded too
                solve_occupancy_lp(c, self.i0, self.m, w, "max")
                raise RuntimeError(f"{self.name}: end component with positive {metric} but bounded LP")
            except OccupancyLPError as exc:
                if "unbounded" not in str(exc):
                    raise
            wit = self._witness(positive[0], metric)
            # pi_eps's metric behaves like a + b/eps (b > 0): with eps shrinking 10x per step the
            # increments must grow ~10x, whatever the offset a (an absolute-ratio test fails for large a)
            inc = [b[1] - a[1] for a, b in zip(wit, wit[1:])]
            if not (inc[0] > 0 and all(y > 5 * x for x, y in zip(inc, inc[1:]))):
                raise RuntimeError(f"{self.name}: {metric} witness does not grow: {wit}")
            return MetricRange(metric, lo.objective, math.inf, True, False, self.info.separated,
                               tuple(describe_end_component(c, ec) for ec in positive),
                               self._product_policy(lo_pairs, f"min_{metric}"), None, wit)
        hi = solve_occupancy_lp(c, self.i0, self.m, w, "max")
        hi_pairs = self._extract(hi, self.m)
        ex = self._exact(hi_pairs)
        if not ex["terminates"] or not _close(ex[metric], hi.objective):
            raise RuntimeError(f"{self.name}: max {metric} {hi.objective} not reproduced by its vertex "
                               f"policy ({ex[metric]}, terminates={ex['terminates']})")
        return MetricRange(metric, lo.objective, hi.objective, True, True, self.info.separated, (),
                           self._product_policy(lo_pairs, f"min_{metric}"),
                           self._product_policy(hi_pairs, f"max_{metric}"))

    def discounted(self) -> MetricRange:
        """Range of D: discounted occupancy LPs (all policies of the pruned masked MDP)."""
        c, w = self.c, self.w["discounted"]
        res = {}
        for sense in ("min", "max"):
            sol = solve_occupancy_lp(c, self.i0, self.m, w, sense, gamma=self.gamma)
            rc = sol.reduced_costs
            tol = RC_RTOL * max(1.0, abs(sol.objective))
            face = self.m & (np.nan_to_num(rc, nan=np.inf) <= tol)
            face = prune(c, face, self.i0)   # rank only over pairs that cannot leave the terminating face
            attained = bool(face[list(c.pairs_of(self.i0))].any())
            if attained:  # any terminating policy over the face is optimal (complementary slackness)
                pairs = np.where((p := progress_ranking(c, face, face)) >= 0, p, self.plan._policy_pairs)
            else:         # the vertex itself: a non-terminating policy (stalls in an end component)
                pairs = self._vertex(sol)
            ex = self._exact(pairs)
            if not _close(ex["discounted"], sol.objective) or (attained and not ex["terminates"]):
                raise RuntimeError(f"{self.name}: {sense} D {sol.objective} not reproduced ({ex})")
            res[sense] = (sol.objective, attained, pairs)
        (lo, la, lp_), (hi, ha, hp) = res["min"], res["max"]
        if not ha:
            raise RuntimeError(f"{self.name}: max D not attained by a terminating policy (theory says it is)")
        return MetricRange("discounted", lo, hi, la, ha, self.info.separated, (),
                           self._product_policy(lp_, "min_discounted") if la else None,
                           self._product_policy(hp, "max_discounted"))

    def run(self, x0: ProductState) -> PolicySet:
        ranges = {"success": self.linear("success"), "discounted": self.discounted()}
        for metric in ("energy", "actions", "recharges"):
            ranges[metric] = self.linear(metric)
        return PolicySet(self.name, x0, self.info, int(self.region.sum()), int(self.m.sum()),
                         [describe_end_component(self.c, ec) for ec in self.ecs], ranges)


# ------------------------------------------------------------------ one planner
def analyze_optimal_set(plan: Plan, start: State | ProductState, gamma: float | None = None
                        ) -> dict[str, PolicySet]:
    """Ranges of the five metrics over the optimal policy set of plan's planner from
    `start`, returned as {planner name: PolicySet}. The set is the planner's
    optimal_set (planners/); its identities (planner.set_identities) are checked."""
    if gamma is None and plan.gamma >= 1.0:
        raise ValueError(f"{plan.planner} is undiscounted: pass the reporting discount gamma < 1 explicitly "
                         "(the 'discounted' metric of the ranges)")
    planner = get_planner(plan.planner)
    opt = planner.optimal_set(plan, start)
    c, x0, i0 = plan._c, opt.x0, opt.i0
    gamma = plan.gamma if gamma is None else gamma
    w = metric_weights(c, gamma)
    s = _SetAnalyzer(plan.planner, plan, opt.mask, opt.info, i0, gamma, w, opt.end_components_allowed).run(x0)
    s.checks["min_energy_lp"] = opt.min_energy_lp.objective
    # Lexicographic trade-off probes over the min-energy face (exact LPs): can the set's
    # minimum energy be reached together with its minimum actions / maximum success?
    s.checks["minE_actions_min"] = solve_occupancy_lp(c, i0, opt.min_energy_face, w["actions"], "min").objective
    s.checks["minE_success_max"] = solve_occupancy_lp(c, i0, opt.min_energy_face, w["success"], "max").objective
    checks = planner.set_identities(s.ranges, plan, opt)
    for name, ok in checks:
        if not ok:
            raise RuntimeError(f"{plan.planner} policy-set consistency check failed: {name}")
    s.checks["consistency_checks"] = len(checks)
    return {plan.planner: s}


def format_table(sets: dict[str, PolicySet], digits: int = 4) -> str:
    """Markdown table: one row per set, one column per metric (single value if fixed)."""
    head = "| set | " + " | ".join(METRICS) + " |\n|---|" + "---|" * len(METRICS) + "\n"
    return head + "".join(f"| {k} | " + " | ".join(s.ranges[m].text(digits) for m in METRICS) + " |\n"
                          for k, s in sets.items())
