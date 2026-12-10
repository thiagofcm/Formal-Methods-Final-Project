"""P1 - discounted reachability on the product MDP: value iteration and policy extraction.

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
    classification (Plan.is_terminal / Plan.failure_reason). A mission whose
    initial state is already successful is trivially satisfied (value 0 by the
    formula: no transition earns the reward); experiments report it separately.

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
    (I - gamma P_pi) v = r_pi over the nonterminal states (r_pi(s) = the
    one-step probability of entering F) and compared with V. Theory guarantees
    ||V^pi - V||_inf <= error_bound (1 + gamma) / (1 - gamma); exceeding that
    (plus a 1e-9 slack for the linear solve) raises an error.
    Since V* <= V + error_bound, the quantity max_s (V(s) + error_bound - V^pi(s))
    certifies how far pi is from optimal.

Energy and termination (policy_energy)
    For any deterministic plan, the expected total energy from x0 is obtained
    exactly from (I - P_pi) C = c_pi on the nonterminal states reachable under
    pi, with c(x, a) = sum_o p_o min(cost_o, battery) (energy actually drawn).
    It is computed only if pi terminates (reaches a terminal state) with
    probability 1; otherwise non-termination is reported and no energy is given.

The planner covers the whole state space S x Q, so a single plan answers for
every initial location and battery level. It knows nothing about evaluation
episode lengths.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Iterator, Mapping

import numpy as np

from .automaton import TaskDFA
# Mission-level definitions (terminal classification, compiled product) live in
# mission.py so that evaluation and analysis do not depend on any planner; they
# are re-exported here unchanged.
from .mission import (  # noqa: F401
    FAIL_BATTERY,
    FAIL_IMPOSSIBLE,
    FAIL_TRAP,
    CompiledProduct as _Compiled,
    Mission,
    MissionInfeasibleError,
    build_product,
    expected_energy,
    is_failed,
    is_success,
)
from .model import Action, RobotMDP, State
from .product_mdp import ProductMDP, ProductState

if TYPE_CHECKING:
    from .policy import ProductPolicy

DEFAULT_ACCURACY = 1e-8
DEFAULT_MAX_ITER = 1_000_000
SOLVER_TOLERANCE = 1e-9  # floating-point slack of the exact linear solves


def _check_gamma(gamma: float) -> None:
    if not 0.0 < gamma < 1.0:
        raise ValueError(f"gamma must satisfy 0 < gamma < 1 (discounted reachability), got {gamma}")

# --------------------------------------------------------------------- results
@dataclass(frozen=True)
class ValueIterationResult:
    gamma: float
    accuracy: float
    iterations: int
    bellman_residual: float   # ||V_{k+1} - V_k||_inf at the last iteration
    error_bound: float        # bellman_residual / (1 - gamma) >= ||V - V*||_inf
    converged: bool           # error_bound <= accuracy


@dataclass(frozen=True)
class PolicyCheck:
    max_gap: float              # max_x |V^pi(x) - V(x)|
    allowed_gap: float | None   # theoretical bound (+ solver slack); None = not enforced
    suboptimality_bound: float  # max_x (V(x) + error_bound - V^pi(x)) >= max_x (V*(x) - V^pi(x))


@dataclass(frozen=True)
class EnergyReport:
    terminates: bool                 # terminal state reached with probability 1 under pi
    expected_energy: float | None    # E[total energy]; None if pi does not terminate
    reachable_states: int            # product states reachable from x0 under pi


class Plan:
    """Values V (value iteration) and a deterministic policy on the product MDP.

    `planner` names the policy ("P1" for the greedy discounted-reachability
    policy); other planners reuse V and replace the policy (with_policy)."""

    def __init__(self, product: ProductMDP, compiled: _Compiled, values: np.ndarray,
                 vi: ValueIterationResult, policy_pairs: np.ndarray, policy_values: np.ndarray,
                 check: PolicyCheck, planner: str = "P1") -> None:
        self.product = product
        self._c = compiled
        self._values = values
        self._policy_pairs = policy_pairs  # pair index per state, -1 on terminal states
        self._policy_values = policy_values
        self.vi = vi
        self.check = check
        self.planner = planner

    # ------------------------------------------------------------------ access
    @property
    def gamma(self) -> float:
        return self.vi.gamma

    @property
    def dfa(self) -> TaskDFA:
        return self.product.dfa

    @property
    def formula(self) -> str:
        return self.product.dfa.formula

    def lift(self, s: State) -> ProductState:
        """Product state for starting the mission in physical state s."""
        return self.product.lift(s)

    def value(self, x: ProductState) -> float:
        """V(x) from value iteration (within vi.error_bound of the optimum)."""
        return float(self._values[self._c.index[x]])

    def policy_value(self, x: ProductState) -> float:
        """Exact value V^pi(x) of this plan's policy."""
        return float(self._policy_values[self._c.index[x]])

    def action(self, x: ProductState) -> Action | None:
        """pi(x); None exactly on terminal states."""
        p = self._policy_pairs[self._c.index[x]]
        return None if p < 0 else self._c.pair_action[p]

    def q_values(self, x: ProductState) -> dict[Action, float]:
        """Q(x, a) under V for every enabled action (empty for terminal states)."""
        q = self._c.q_values(self._values, self.gamma)
        return {self._c.pair_action[p]: float(q[p]) for p in self._c.pairs_of(self._c.index[x])}

    # ---------------------------------------------------------- classification
    def is_success(self, x: ProductState) -> bool:
        return bool(self._c.success[self._c.index[x]])

    def is_terminal(self, x: ProductState) -> bool:
        return bool(self._c.terminal[self._c.index[x]])

    def is_failed(self, x: ProductState) -> bool:
        """Terminal and not successful: physical failure, DFA trap, or mission impossible."""
        return self.is_terminal(x) and not self.is_success(x)

    def is_impossible(self, x: ProductState) -> bool:
        """Neither failed nor trapped, but success is unreachable (V* = 0 exactly)."""
        return bool(self._c.impossible[self._c.index[x]])

    def is_feasible(self, x: ProductState) -> bool:
        """Successful, or success reachable with positive probability (V*(x) > 0)."""
        return bool(self._c.feasible[self._c.index[x]])

    def failure_reason(self, x: ProductState) -> str | None:
        if self.is_success(x) or not self.is_terminal(x):
            return None
        if self.product.is_failure(x):
            return FAIL_BATTERY
        if self.product.is_trap(x):
            return FAIL_TRAP
        return FAIL_IMPOSSIBLE

    # ------------------------------------------------------------------ policy
    def policy(self) -> dict[ProductState, Action]:
        """The stationary deterministic policy on every nonterminal state."""
        return {x: self._c.pair_action[p]
                for x, p in zip(self._c.states, self._policy_pairs) if p >= 0}

    def values(self) -> dict[ProductState, float]:
        return {x: float(v) for x, v in zip(self._c.states, self._values)}

    def policy_reachable(self, start: ProductState) -> Iterator[ProductState]:
        """States reachable from `start` when following the policy (BFS order)."""
        seen, order = {start}, [start]
        for x in order:
            a = self.action(x)
            if a is None:
                continue
            for o in self.product.transitions(x, a):
                if o.next_state not in seen:
                    seen.add(o.next_state)
                    order.append(o.next_state)
        return iter(order)

    # ------------------------------------------- planner-independent interface
    @property
    def mission(self) -> Mission:
        """The mission (product + terminal classification) this plan was computed on.
        One instance per compiled product: plans derived from this one share it."""
        m = getattr(self._c, "mission", None)
        if m is None:
            m = Mission(self.product, self._c)
            self._c.mission = m
        return m

    def policy_info(self) -> dict[str, Any]:
        """Metadata stored with the exported policy (labels only, never used by evaluation)."""
        return {"planner": self.planner, "gamma": self.gamma}

    def as_policy(self) -> "ProductPolicy":
        """The plan's deterministic policy, detached from the planner."""
        from .policy import ProductPolicy

        return ProductPolicy(self.mission, self.policy(), name=self.planner, info=self.policy_info())

    def verification(self, x0: ProductState | None = None) -> dict[str, Any]:
        """Planner-specific optimality checks (P1: value-iteration certificate and policy gap)."""
        out: dict[str, Any] = {
            "planner": self.planner,
            "objective": "discounted reachability (reward-based: R = 1 on entering F)",
            "gamma": self.gamma,
            "vi_accuracy": self.vi.accuracy,
            "vi_iterations": self.vi.iterations,
            "vi_converged": self.vi.converged,
            "vi_bellman_residual": self.vi.bellman_residual,
            "vi_error_bound": self.vi.error_bound,
            "policy_max_gap": self.check.max_gap,
            "policy_allowed_gap": self.check.allowed_gap,
            "policy_suboptimality_bound": self.check.suboptimality_bound,
        }
        if x0 is not None:
            out["initial_product_state"] = str(x0)
            out["value_x0"] = self.value(x0)              # V(x0) from value iteration
            out["policy_value_x0"] = self.policy_value(x0)  # exact V^pi(x0)
        return out

    def with_policy(self, policy_pairs: np.ndarray, planner: str,
                    allowed_gap: float | None) -> "Plan":
        """Same values V, another deterministic policy (pair index per state).
        Its exact value is computed; allowed_gap (if given) is enforced."""
        return _finalize(self.product, self._c, self._values, self.vi, policy_pairs, planner,
                         allowed_gap)

    def with_actions(self, overrides: Mapping[ProductState, Action], planner: str = "custom") -> "Plan":
        """This policy with some states' actions replaced (no optimality check)."""
        pairs = self._policy_pairs.copy()
        for x, a in overrides.items():
            i = self._c.index[x]
            matches = [p for p in self._c.pairs_of(i) if self._c.pair_action[p] == a]
            if not matches:
                raise ValueError(f"{a} is not an action of nonterminal state {x}")
            pairs[i] = matches[0]
        return self.with_policy(pairs, planner, allowed_gap=None)


# --------------------------------------------------------------------- algorithms
def value_iteration(
    product: ProductMDP,
    gamma: float,
    accuracy: float = DEFAULT_ACCURACY,
    max_iter: int = DEFAULT_MAX_ITER,
    _compiled: _Compiled | None = None,
) -> tuple[np.ndarray, ValueIterationResult]:
    """Synchronous value iteration of the reward-based discounted reachability (V_0 = 0)."""
    _check_gamma(gamma)
    if not accuracy > 0:
        raise ValueError(f"accuracy must be positive, got {accuracy}")
    c = _compiled or _Compiled(product)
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


def _greedy_pairs(c: _Compiled, v: np.ndarray, gamma: float) -> np.ndarray:
    """Greedy action per decision state (first maximizer in action order)."""
    pairs = np.full(len(c.states), -1, dtype=np.int64)
    q = c.q_values(v, gamma)
    for i, lo, hi in zip(c.decision, c.starts, c.ends):
        pairs[i] = lo + int(np.argmax(q[lo:hi]))
    return pairs


def _evaluate_policy(c: _Compiled, pairs: np.ndarray, gamma: float) -> np.ndarray:
    """Exact V^pi: solve (I - gamma P_pi) v = r_pi on the decision states (v = 0 on terminal states)."""
    v = c.v0.copy()
    n = len(c.decision)
    if n == 0:
        return v
    pos = c.decision_pos
    chosen = np.zeros(c.num_pairs, dtype=bool)
    chosen[pairs[c.decision]] = True
    e = chosen[c.entry_pair]
    rows = pos[c.pair_state[c.entry_pair[e]]]
    cols_state = c.entry_col[e]
    cols = pos[cols_state]
    prob = c.entry_prob[e]
    inner = cols >= 0
    a = np.eye(n)
    np.add.at(a, (rows[inner], cols[inner]), -gamma * prob[inner])
    b = np.zeros(n)
    np.add.at(b, rows[~inner], prob[~inner] * c.success[cols_state[~inner]])  # r_pi: one-step entry into F
    v[c.decision] = np.linalg.solve(a, b)
    return v


def _finalize(product: ProductMDP, c: _Compiled, v: np.ndarray, vi: ValueIterationResult,
              pairs: np.ndarray, planner: str, allowed_gap: float | None) -> Plan:
    """Exact policy value + check against V; raises if allowed_gap is exceeded."""
    if any(pairs[i] < 0 or c.pair_state[pairs[i]] != i for i in c.decision):
        raise ValueError("the policy must assign one of its own actions to every nonterminal state")
    v_pi = _evaluate_policy(c, pairs, vi.gamma)
    gap = float(np.max(np.abs(v_pi - v))) if len(v) else 0.0
    sub = float(np.max(v + vi.error_bound - v_pi)) if len(v) else 0.0
    check = PolicyCheck(max_gap=gap, allowed_gap=allowed_gap, suboptimality_bound=max(sub, 0.0))
    if allowed_gap is not None and gap > allowed_gap:
        raise RuntimeError(
            f"{planner}: the policy does not achieve the computed values: max |V^pi - V| = {gap:.3e} "
            f"> {allowed_gap:.3e}"
        )
    return Plan(product, c, v, vi, pairs, v_pi, check, planner)


def plan_product(
    product: ProductMDP,
    gamma: float,
    accuracy: float = DEFAULT_ACCURACY,
    max_iter: int = DEFAULT_MAX_ITER,
) -> Plan:
    """P1: value iteration + greedy policy + exact verification for a given product MDP."""
    c = _Compiled(product)
    v, vi = value_iteration(product, gamma, accuracy, max_iter, _compiled=c)
    if not vi.converged:
        raise RuntimeError(
            f"value iteration did not reach accuracy {accuracy} within {max_iter} iterations "
            f"(error bound {vi.error_bound:.3e})"
        )
    allowed = vi.error_bound * (1.0 + gamma) / (1.0 - gamma) + SOLVER_TOLERANCE
    return _finalize(product, c, v, vi, _greedy_pairs(c, v, gamma), "P1", allowed)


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


def require_feasible(p: Plan, x0: ProductState) -> None:
    """Reject a mission that is impossible from x0 (before any execution)."""
    if not p.is_feasible(x0):
        reason = p.failure_reason(x0)
        raise MissionInfeasibleError(
            f"mission {p.formula!r} is impossible from {x0} ({reason}): success is unreachable"
        )


# --------------------------------------------------------------------- energy
def policy_energy(p: Plan, x0: ProductState) -> EnergyReport:
    """Termination check and exact expected total energy of p's policy from x0."""
    reach = list(p.policy_reachable(x0))
    inner = [x for x in reach if not p.is_terminal(x)]
    if not inner:
        return EnergyReport(True, 0.0, len(reach))
    pos = {x: k for k, x in enumerate(inner)}
    n = len(inner)
    a = np.eye(n)
    b = np.zeros(n)
    preds: list[list[int]] = [[] for _ in range(n)]
    exits = np.zeros(n, dtype=bool)  # reaches a terminal state in one step
    for k, x in enumerate(inner):
        act = p.action(x)
        b[k] = expected_energy(p.product, x, act)
        for o in p.product.transitions(x, act):
            y = o.next_state
            if p.is_terminal(y):
                exits[k] = True
            else:
                a[k, pos[y]] -= o.probability
                preds[pos[y]].append(k)
    # Terminates a.s. iff every reachable nonterminal state can reach a terminal one.
    ok = exits.copy()
    queue = deque(np.flatnonzero(ok).tolist())
    while queue:
        j = queue.popleft()
        for k in preds[j]:
            if not ok[k]:
                ok[k] = True
                queue.append(k)
    if not ok.all():
        return EnergyReport(False, None, len(reach))
    energy = np.linalg.solve(a, b)
    return EnergyReport(True, float(energy[pos[x0]]), len(reach))
