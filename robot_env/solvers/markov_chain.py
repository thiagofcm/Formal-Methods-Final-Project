"""Markov chains induced by a deterministic policy on the compiled product MDP.

A deterministic policy is given as one pair index (state, action) per state
(-1 on terminal states). On the nonterminal ("decision") states it induces the
substochastic matrix P_pi; the probability mass that leaves P_pi enters a
terminal state (success, physical failure, DFA trap, mission impossible).

    policy_chain          P_pi, one-step success probability, one-step exit probability
    chain_terminates      every decision state reaches a terminal state (=> with probability 1)
    solve_absorbing       x = (I - P)^-1 rhs     (P transient)
    success_values        exact P^pi(success) on every state
    expected_totals       exact E[sum of a per-pair quantity until termination]
    reachable_decisions   nonterminal states reachable from i0 under the policy
    first_pair            per state, the first eligible pair in MDP action order

Shared by every planner, the occupancy LPs and the policy-set analysis.
"""

from __future__ import annotations

from collections import deque

import numpy as np
from scipy.sparse import csr_matrix, identity
from scipy.sparse.linalg import spsolve

from ..formal.mission import CompiledProduct


def policy_chain(c: CompiledProduct, pairs: np.ndarray) -> tuple[csr_matrix, np.ndarray, np.ndarray]:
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


def chain_terminates(P: csr_matrix, exit_: np.ndarray) -> bool:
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


def solve_absorbing(P: csr_matrix, rhs: np.ndarray) -> np.ndarray:
    """x = (I - P)^-1 rhs for a transient (substochastic, terminating) P."""
    n = P.shape[0]
    if n == 0:
        return np.zeros(0)
    return np.atleast_1d(spsolve((identity(n, format="csc") - P.tocsc()), rhs))


def terminates_everywhere(c: CompiledProduct, pairs: np.ndarray) -> bool:
    P, _, exit_ = policy_chain(c, pairs)
    return chain_terminates(P, exit_)


def success_values(c: CompiledProduct, pairs: np.ndarray) -> np.ndarray:
    """Exact P^pi(success) on all states (pi must terminate from every decision state)."""
    v = c.v0.copy()
    P, succ, _ = policy_chain(c, pairs)
    v[c.decision] = solve_absorbing(P, succ)
    return v


def expected_totals(c: CompiledProduct, pairs: np.ndarray, per_pair: np.ndarray) -> np.ndarray:
    """E[sum of per_pair(x_t, a_t) until termination] for every state (0 on terminal
    states). The policy must terminate from every nonterminal state."""
    P, _, _ = policy_chain(c, pairs)
    out = np.zeros(len(c.states))
    out[c.decision] = solve_absorbing(P, np.asarray(per_pair, dtype=float)[pairs[c.decision]])
    return out


def reachable_decisions(c: CompiledProduct, pairs: np.ndarray, i0: int) -> np.ndarray:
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


def first_pair(c: CompiledProduct, eligible: np.ndarray) -> np.ndarray:
    """Per decision state, the first eligible pair in action order (-1 if none)."""
    big = np.iinfo(np.int64).max
    key = np.where(eligible, np.arange(c.num_pairs), big)
    first = np.minimum.reduceat(key, c.starts)
    return np.where(first == big, -1, first)
