"""Discounted reachability on the product MDP: value iteration and policy extraction.

Objective
    For a co-safe mission and a discount factor 0 < gamma < 1, the value of a
    policy pi from product state x = (l, b, q) is

        V^pi(x) = E^pi_x[ gamma^T * 1{success} ],

    where T is the number of actions until the run first enters a successful
    state. A product state is *successful* iff its DFA state is accepting AND its
    physical state is not FAILURE. Physical failure (with any DFA state, even an
    accepting one) and DFA traps are absorbing failures worth 0. There are no
    immediate rewards or energy penalties: the discount alone makes earlier
    completion worth more. The optimal value V* = max_pi V^pi is the unique
    fixed point of

        V(x) = 1                                       x successful
        V(x) = 0                                       x failure, trap, or no enabled action
        V(x) = max_a  gamma * sum_x' P(x' | x, a) V(x')  otherwise.

Value iteration
    Synchronous (Jacobi) updates from V_0 = 1 on successful states, 0 elsewhere;
    the fixed states are never updated. The Bellman operator is a
    gamma-contraction in the sup norm, so with the residual
    r_k = ||V_{k+1} - V_k||_inf,

        ||V_{k+1} - V*||_inf  <=  gamma r_k / (1 - gamma)  <=  r_k / (1 - gamma) =: error_bound,

    and iteration stops once error_bound <= accuracy.

Policy extraction
    Greedy: pi(x) = argmax_a gamma * sum_x' P(x'|x,a) V(x'), ties broken by the
    MDP's action order (deterministic). With gamma < 1 a greedy policy cannot
    stall in a cycle that looks optimal: a self-loop at a state worth V > 0 is
    worth only gamma V < V.

Verification
    V^pi is computed exactly by solving the linear system
    (I - gamma P_pi) v = gamma P_pi 1_success over the decision states and
    compared with V. Theory guarantees ||V^pi - V||_inf <= error_bound (1 + gamma) / (1 - gamma);
    exceeding that (plus a 1e-9 slack for the linear solve) raises an error. Since V* <= V + error_bound, the quantity
    max_x (V(x) + error_bound - V^pi(x)) certifies how far pi is from optimal.

The planner covers the whole state space S x Q, so a single plan answers for
every initial location and battery level. It knows nothing about evaluation
episode lengths.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator

import numpy as np

from .automaton import TaskDFA
from .model import Action, RobotMDP, State
from .product_mdp import ProductMDP, ProductState

DEFAULT_ACCURACY = 1e-8
DEFAULT_MAX_ITER = 1_000_000
SOLVER_TOLERANCE = 1e-9  # floating-point slack of the exact linear solve


def is_success(prod: ProductMDP, x: ProductState) -> bool:
    """Mission accomplished: accepting DFA state reached without physical failure."""
    return prod.is_accepting(x) and not prod.is_failure(x)


def is_failed(prod: ProductMDP, x: ProductState) -> bool:
    """Mission lost: physical failure (any DFA state) or a DFA trap."""
    return prod.is_failure(x) or prod.is_trap(x)


def _check_gamma(gamma: float) -> None:
    if not 0.0 < gamma < 1.0:
        raise ValueError(f"gamma must satisfy 0 < gamma < 1 (discounted reachability), got {gamma}")


# --------------------------------------------------------------------- compiled form
class _Compiled:
    """Index-based arrays for the product MDP.

    pairs   one entry per (decision state, enabled action), grouped by state in
            state order and by action in the MDP's action order;
    entries one entry per (pair, successor) with the aggregated probability.
    """

    def __init__(self, prod: ProductMDP) -> None:
        self.states: list[ProductState] = list(prod.states())
        self.index = {x: i for i, x in enumerate(self.states)}
        n = len(self.states)
        self.success = np.array([is_success(prod, x) for x in self.states], dtype=bool)
        self.terminal = np.array([prod.is_terminal(x) for x in self.states], dtype=bool)

        pair_state: list[int] = []
        self.pair_action: list[Action] = []
        entry_pair: list[int] = []
        entry_col: list[int] = []
        entry_prob: list[float] = []
        for i, x in enumerate(self.states):
            if self.terminal[i]:
                continue
            for a in prod.actions(x):
                p = len(pair_state)
                pair_state.append(i)
                self.pair_action.append(a)
                for y, pr in prod.successor_distribution(x, a).items():
                    entry_pair.append(p)
                    entry_col.append(self.index[y])
                    entry_prob.append(pr)

        self.pair_state = np.array(pair_state, dtype=np.int64)
        self.entry_pair = np.array(entry_pair, dtype=np.int64)
        self.entry_col = np.array(entry_col, dtype=np.int64)
        self.entry_prob = np.array(entry_prob, dtype=float)
        self.num_pairs = len(pair_state)
        # Decision states (nonterminal, >= 1 action) and where their pairs start.
        self.decision, self.starts = np.unique(self.pair_state, return_index=True)
        self.ends = np.append(self.starts[1:], self.num_pairs)
        self.v0 = self.success.astype(float)  # fixed values: 1 success, 0 otherwise
        assert n == len(self.v0)

    def q_values(self, v: np.ndarray, gamma: float) -> np.ndarray:
        """Q(x, a) = gamma * sum_x' P(x'|x,a) v(x') for every pair."""
        if self.num_pairs == 0:
            return np.zeros(0)
        w = self.entry_prob * v[self.entry_col]
        return gamma * np.bincount(self.entry_pair, weights=w, minlength=self.num_pairs)

    def bellman(self, v: np.ndarray, gamma: float) -> np.ndarray:
        out = self.v0.copy()  # terminal and action-less states keep their fixed value
        if self.num_pairs:
            out[self.decision] = np.maximum.reduceat(self.q_values(v, gamma), self.starts)
        return out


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
    allowed_gap: float          # error_bound (1 + gamma) / (1 - gamma) + SOLVER_TOLERANCE
    suboptimality_bound: float  # max_x (V(x) + error_bound - V^pi(x)) >= max_x (V*(x) - V^pi(x))


class Plan:
    """Optimal discounted-reachability values and greedy policy for one mission."""

    def __init__(self, product: ProductMDP, compiled: _Compiled, values: np.ndarray,
                 policy_pairs: np.ndarray, policy_values: np.ndarray,
                 vi: ValueIterationResult, check: PolicyCheck) -> None:
        self.product = product
        self._c = compiled
        self._values = values
        self._policy_pairs = policy_pairs  # pair index per state, -1 where no action is taken
        self._policy_values = policy_values
        self.vi = vi
        self.check = check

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
        """Exact value V^pi(x) of the extracted policy."""
        return float(self._policy_values[self._c.index[x]])

    def action(self, x: ProductState) -> Action | None:
        """pi(x); None for terminal states (and states without enabled actions)."""
        p = self._policy_pairs[self._c.index[x]]
        return None if p < 0 else self._c.pair_action[p]

    def q_values(self, x: ProductState) -> dict[Action, float]:
        """Q(x, a) under V for every enabled action (empty for terminal states)."""
        i = self._c.index[x]
        k = np.searchsorted(self._c.decision, i)
        if k >= len(self._c.decision) or self._c.decision[k] != i:
            return {}
        q = self._c.q_values(self._values, self.gamma)
        lo, hi = self._c.starts[k], self._c.ends[k]
        return {self._c.pair_action[p]: float(q[p]) for p in range(lo, hi)}

    def is_success(self, x: ProductState) -> bool:
        return is_success(self.product, x)

    def is_failed(self, x: ProductState) -> bool:
        return is_failed(self.product, x)

    def is_terminal(self, x: ProductState) -> bool:
        return self.product.is_terminal(x)

    def policy(self) -> dict[ProductState, Action]:
        """The stationary deterministic policy on every decision state."""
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


# --------------------------------------------------------------------- algorithms
def value_iteration(
    product: ProductMDP,
    gamma: float,
    accuracy: float = DEFAULT_ACCURACY,
    max_iter: int = DEFAULT_MAX_ITER,
    _compiled: _Compiled | None = None,
) -> tuple[np.ndarray, ValueIterationResult]:
    """Synchronous discounted-reachability value iteration on the product MDP."""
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
    """Exact V^pi: solve (I - gamma P_pi) v = gamma P_pi 1_success on the decision states."""
    v = c.v0.copy()
    n = len(c.decision)
    if n == 0:
        return v
    pos = np.full(len(c.states), -1, dtype=np.int64)
    pos[c.decision] = np.arange(n)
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
    np.add.at(b, rows[~inner], gamma * prob[~inner] * c.v0[cols_state[~inner]])
    v[c.decision] = np.linalg.solve(a, b)
    return v


def plan_product(
    product: ProductMDP,
    gamma: float,
    accuracy: float = DEFAULT_ACCURACY,
    max_iter: int = DEFAULT_MAX_ITER,
) -> Plan:
    """Value iteration + greedy policy + exact verification for a given product MDP."""
    c = _Compiled(product)
    v, vi = value_iteration(product, gamma, accuracy, max_iter, _compiled=c)
    if not vi.converged:
        raise RuntimeError(
            f"value iteration did not reach accuracy {accuracy} within {max_iter} iterations "
            f"(error bound {vi.error_bound:.3e})"
        )
    pairs = _greedy_pairs(c, v, gamma)
    v_pi = _evaluate_policy(c, pairs, gamma)
    gap = float(np.max(np.abs(v_pi - v))) if len(v) else 0.0
    allowed = vi.error_bound * (1.0 + gamma) / (1.0 - gamma) + SOLVER_TOLERANCE
    sub = float(np.max(v + vi.error_bound - v_pi)) if len(v) else 0.0
    check = PolicyCheck(max_gap=gap, allowed_gap=allowed, suboptimality_bound=max(sub, 0.0))
    if gap > allowed:
        raise RuntimeError(
            f"extracted policy does not achieve the computed values: max |V^pi - V| = {gap:.3e} "
            f"> {allowed:.3e}"
        )
    return Plan(product, c, v, pairs, v_pi, vi, check)


def build_product(formula: str, mdp: RobotMDP) -> ProductMDP:
    """Co-safe LTL formula -> DFA over the MDP's label alphabet -> product MDP."""
    from .ltl import ltl_to_dfa  # Spot is only needed here

    alphabet = {mdp.labels(s) for s in mdp.states()}
    return ProductMDP(mdp, ltl_to_dfa(formula, alphabet))


def plan(
    formula: str,
    mdp: RobotMDP,
    gamma: float,
    accuracy: float = DEFAULT_ACCURACY,
    max_iter: int = DEFAULT_MAX_ITER,
) -> Plan:
    """Full pipeline for an arbitrary co-safe LTL mission given at runtime."""
    _check_gamma(gamma)
    return plan_product(build_product(formula, mdp), gamma, accuracy, max_iter)
