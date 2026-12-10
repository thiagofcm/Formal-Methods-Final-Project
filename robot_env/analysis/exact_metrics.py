"""Exact analysis of a policy from an initial state (planner-independent).

Given any ProductPolicy or StochasticProductPolicy (stationary randomized), an initial state x0 and a discount 0 < gamma <= 1, the
policy induces a Markov chain on the product states it can reach from x0. With
the mission's terminal classification (the same one Monte Carlo evaluation
uses), this module computes exactly:

    terminates            a terminal state is reached with probability 1 (exact, by graph analysis)
    termination_probability  P(reach a terminal state); 1 iff terminates
    success_probability   P(reach success)
    failure_probability   P(reach a failure state) = termination - success
    nontermination_probability  1 - termination_probability: runs that never stop
    discounted_value      E[sum_t gamma^t r_t] = E[gamma^(T-1) 1{success}]  (reward-based:
                          R = 1 on entering success; = success_probability for gamma = 1;
                          0 when x0 is already terminal: no transition earns the reward)
    expected_actions      E[T]                     (None if the policy may not terminate)
    expected_energy       E[sum min(cost, battery)] (None if ...)
    expected_recharges    E[number of recharges]    (None if ...)

T is the number of actions until a terminal state. Energy per action is the
energy actually drawn, sum_o p_o min(cost_o, battery), as in the evaluation.

Non-termination and zero reachability are different things. A policy that
does not terminate almost surely can still succeed with positive probability:
e.g. from x0 it may reach success w.p. 0.5 and, w.p. 0.5, enter a recharge loop
that it never leaves. Only the runs that enter a closed nonterminal class are
lost; the others are counted.

Method: let B be the reachable nonterminal states that can reach a terminal
state under the policy. States outside B lie in, or lead only to, closed
classes of nonterminal states: from them success and termination have
probability 0. On B, the probabilities solve (I - P_BB) p = P_B,target
(nonsingular: every state of B can leave B, so B is transient), with target =
success or terminal, and the discounted value solves
(I - gamma P_BB) v = P_B,success (the expected one-step reward); states outside
B are 0, not excluded.
The policy terminates a.s. iff B contains every reachable nonterminal state
(then termination_probability = 1). Expectations are finite only then and solve
(I - P) y = r with r = 1, c or 1{recharge}; otherwise they are infinite and
reported as None. Sparse direct solves; no planner, no value iteration.

The analysis is of the infinite-horizon process: evaluation's max_actions
truncation is not modeled.
"""

from __future__ import annotations

from collections import deque
from dataclasses import asdict, dataclass
from typing import Any

import numpy as np
from scipy.sparse import csr_matrix, identity
from scipy.sparse.linalg import spsolve

from ..formal.mission import expected_energy
from ..environment.model import RECHARGE, State
from ..policies.deterministic import ProductPolicy
from ..formal.product_mdp import ProductState
from ..policies.stochastic import StochasticProductPolicy

AnyPolicy = ProductPolicy | StochasticProductPolicy


def action_distribution(policy: AnyPolicy, x: ProductState) -> dict | None:
    """pi(.|x) as {action: probability}; None where the policy is undefined."""
    if isinstance(policy, StochasticProductPolicy):
        return policy.distribution(x)
    a = policy.action(x)
    return None if a is None else {a: 1.0}


@dataclass(frozen=True)
class PolicyAnalysis:
    policy: str
    initial_product_state: str
    gamma: float
    reachable_states: int          # product states reachable from x0 (terminal included)
    terminates: bool               # termination with probability 1 (qualitative, exact)
    termination_probability: float
    success_probability: float     # may be > 0 even if the policy does not terminate a.s.
    failure_probability: float
    nontermination_probability: float
    discounted_value: float
    expected_actions: float | None
    expected_energy: float | None
    expected_recharges: float | None

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def _solve(a: csr_matrix, b: np.ndarray) -> np.ndarray:
    if a.shape[0] == 1:
        return b / a.toarray()[0, 0]
    return np.atleast_1d(spsolve(a.tocsc(), b))


def analyze(policy: AnyPolicy, start: State | ProductState, gamma: float) -> PolicyAnalysis:
    if not 0.0 < gamma <= 1.0:
        raise ValueError(f"gamma must satisfy 0 < gamma <= 1, got {gamma}")
    mission = policy.mission
    prod = mission.product
    x0 = start if isinstance(start, ProductState) else mission.lift(start)

    # Reachable states under the policy.
    seen, order = {x0}, [x0]
    for x in order:
        if mission.is_terminal(x):
            continue
        dist = action_distribution(policy, x)
        if dist is None:
            raise ValueError(f"policy {policy.name!r} has no action at reachable nonterminal state {x}")
        for a in dist:
            for o in prod.transitions(x, a):
                if o.next_state not in seen:
                    seen.add(o.next_state)
                    order.append(o.next_state)
    inner = [x for x in order if not mission.is_terminal(x)]
    if not inner:  # x0 is terminal
        ok = float(mission.is_success(x0))
        # trivially satisfied (or failed) at x0: no transition is taken, so no reward
        return PolicyAnalysis(policy.name, str(x0), gamma, len(order), True, 1.0, ok, 1.0 - ok, 0.0, 0.0,
                              0.0, 0.0, 0.0)

    n = len(inner)
    pos = {x: k for k, x in enumerate(inner)}
    rows, cols, vals = [], [], []
    to_success = np.zeros(n)
    to_terminal = np.zeros(n)
    exits = np.zeros(n, dtype=bool)
    cost = np.zeros(n)
    rech = np.zeros(n)
    preds: list[list[int]] = [[] for _ in range(n)]
    for k, x in enumerate(inner):
        for a, pa in action_distribution(policy, x).items():
            cost[k] += pa * expected_energy(prod, x, a)
            rech[k] += pa * float(a == RECHARGE)
            for y, p in prod.successor_distribution(x, a).items():
                if y in pos:
                    rows.append(k); cols.append(pos[y]); vals.append(pa * p)
                    preds[pos[y]].append(k)
                else:
                    exits[k] = True
                    to_terminal[k] += pa * p
                    if mission.is_success(y):
                        to_success[k] += pa * p
    P = csr_matrix((vals, (rows, cols)), shape=(n, n))

    # B: nonterminal states that can reach a terminal state.
    can = exits.copy()
    queue = deque(np.flatnonzero(can).tolist())
    while queue:
        j = queue.popleft()
        for k in preds[j]:
            if not can[k]:
                can[k] = True
                queue.append(k)
    terminates = bool(can.all())

    B = np.flatnonzero(can)
    success = np.zeros(n)
    finish = np.zeros(n)
    value = np.zeros(n)
    if len(B):
        P_BB = P[B][:, B]
        I_B = identity(len(B), format="csr")
        success[B] = _solve(I_B - P_BB, to_success[B])
        finish[B] = _solve(I_B - P_BB, to_terminal[B])
        value[B] = success[B] if gamma == 1.0 else _solve(I_B - gamma * P_BB, to_success[B])

    k0 = pos[x0]
    term_p = 1.0 if terminates else min(1.0, float(finish[k0]))
    succ_p = min(float(success[k0]), term_p)
    actions = energy = recharges = None
    if terminates:
        A = identity(n, format="csr") - P
        y = [_solve(A, r) for r in (np.ones(n), cost, rech)]
        actions, energy, recharges = (float(v[k0]) for v in y)
    return PolicyAnalysis(policy.name, str(x0), gamma, len(order), terminates, term_p, succ_p,
                          max(term_p - succ_p, 0.0), 1.0 - term_p, float(value[k0]),
                          actions, energy, recharges)
