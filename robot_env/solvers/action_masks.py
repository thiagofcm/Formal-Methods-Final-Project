"""Action masks: the (state, action) pairs that define a planner's optimal policy set.

A mask m is a boolean vector over the pairs of the compiled product. Every
planner characterizes its optimal set from x0 the same way: a stationary
policy is optimal iff, on the states it reaches from x0, it uses only pairs of
the planner's pruned mask and terminates with probability 1. This module holds
the planner-independent tools to build and describe such masks:

    reachable_states   nonterminal states reachable from i0 with mask pairs
    prune              mask restricted to what is reachable from i0 and can still
                       terminate almost surely (iterated removal)
    end_components     maximal end components of the masked sub-MDP
    progress_ranking   a terminating deterministic policy over mask pairs
    min_energy_face    the pairs with zero reduced cost in min E[energy] over the mask
                       (occupancy LP): its terminating policies are exactly the
                       minimum-energy members of the set
    MaskInfo           diagnostics: tolerance, largest included deficit, smallest
                       excluded gap (separation)
    OptimalSet         a planner's pruned mask from x0 with its min-energy face

Which actions enter the mask (A* for P1, A2 for P2, ...) is planner-specific and
defined in planners/.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

from ..environment.model import RECHARGE
from ..formal.mission import CompiledProduct
from ..formal.product_mdp import ProductState
from .markov_chain import first_pair
from .occupancy import OccupancySolution, solve_occupancy_lp

RC_RTOL = 1e-9         # reduced-cost tolerance of the min-energy face, relative to max(1, LP*)
SEPARATION = 1e3       # excluded gaps must exceed SEPARATION x the tolerance


# ------------------------------------------------------------------ results
@dataclass(frozen=True)
class MaskInfo:
    name: str
    tolerance: float
    pairs: int                         # mask pairs in the pruned region
    max_included_deficit: float
    min_excluded_gap: float | None     # None: nothing excluded
    certified_value_error: float = 0.0  # P1: bound on ||V* - v||

    @property
    def separated(self) -> bool:
        return self.min_excluded_gap is None or self.min_excluded_gap > SEPARATION * self.tolerance


@dataclass(frozen=True)
class EndComponent:
    states: tuple[ProductState, ...]
    pairs: tuple[tuple[ProductState, Any], ...]
    positive_energy: bool
    recharge: bool

    def describe(self, limit: int = 4) -> str:
        acts = ", ".join(f"{a} at {x}" for x, a in self.pairs[:limit])
        more = f", ... ({len(self.pairs)} actions on {len(self.states)} states)" if len(self.pairs) > limit else ""
        return "{" + acts + more + "}"


@dataclass(frozen=True)
class OptimalSet:
    """A planner's optimal policy set from x0: its pruned mask, with diagnostics, and
    the pruned min-energy face of that mask (its minimum-energy members)."""
    x0: ProductState
    i0: int
    mask: np.ndarray
    info: MaskInfo
    min_energy_face: np.ndarray
    min_energy_info: MaskInfo
    min_energy_lp: OccupancySolution
    end_components_allowed: bool = False  # True if the theory allows end components inside the mask


def mask_info(name: str, mask: np.ndarray, deficit: np.ndarray, tol: float, err: float = 0.0,
              region: np.ndarray | None = None) -> MaskInfo:
    sel = np.ones(len(mask), dtype=bool) if region is None else region
    inc = deficit[mask & sel]
    exc = deficit[~mask & sel]
    return MaskInfo(name, tol, int((mask & sel).sum()), float(max(inc.max(initial=0.0), 0.0)),
                    float(exc.min()) if len(exc) else None, err)


def region_pairs(c: CompiledProduct, m: np.ndarray) -> np.ndarray:
    """All pairs of the states that have at least one pair in m."""
    region = np.zeros(len(c.states), dtype=bool)
    region[c.pair_state[m]] = True
    return region[c.pair_state]


# ------------------------------------------------------------------ graph tools
def reachable_states(c: CompiledProduct, m: np.ndarray, i0: int) -> np.ndarray:
    """Nonterminal states reachable from i0 using pairs of m (boolean per state)."""
    seen = np.zeros(len(c.states), dtype=bool)
    if c.terminal[i0]:
        return seen
    seen[i0] = True
    stack = [i0]
    while stack:
        i = stack.pop()
        for k in c.pairs_of(i):
            if m[k]:
                for j, _ in c.successors(k):
                    if not c.terminal[j] and not seen[j]:
                        seen[j] = True
                        stack.append(j)
    return seen


def prune(c: CompiledProduct, mask: np.ndarray, i0: int) -> np.ndarray:
    """Mask restricted to the states reachable from i0 from which a terminal state
    can still be reached almost surely (iterated removal)."""
    m = mask.copy()
    while True:
        m &= reachable_states(c, m, i0)[c.pair_state]
        ok = c.terminal.copy()                  # can reach a terminal state with m pairs
        while True:
            hit = np.bincount(c.entry_pair, weights=(m[c.entry_pair] & ok[c.entry_col]).astype(float),
                              minlength=c.num_pairs) > 0
            new = ok.copy()
            new[c.pair_state[hit & m]] = True
            if (new == ok).all():
                break
            ok = new
        bad = m[c.entry_pair] & ~ok[c.entry_col]  # pair may lead to a dead state
        nm = m & ok[c.pair_state]
        nm[np.unique(c.entry_pair[bad])] = False
        if (nm == m).all():
            return m
        m = nm


def end_components(c: CompiledProduct, m: np.ndarray) -> list[np.ndarray]:
    """Maximal end components of the sub-MDP with pairs m (lists of pair indices)."""
    n = len(c.states)
    leaves = np.bincount(c.entry_pair, weights=c.terminal[c.entry_col].astype(float), minlength=c.num_pairs) > 0
    E = m & ~leaves
    while True:
        e = E[c.entry_pair]
        g = csr_matrix((np.ones(int(e.sum())), (c.pair_state[c.entry_pair[e]], c.entry_col[e])), shape=(n, n))
        _, lab = connected_components(g, directed=True, connection="strong")
        same = lab[c.pair_state[c.entry_pair]] == lab[c.entry_col]
        bad = np.bincount(c.entry_pair, weights=(~same).astype(float), minlength=c.num_pairs) > 0
        nE = E & ~bad
        if (nE == E).all():
            break
        E = nE
    groups: dict[int, list[int]] = {}
    for k in np.flatnonzero(E):
        groups.setdefault(int(lab[c.pair_state[k]]), []).append(int(k))
    return [np.array(v, dtype=np.int64) for v in groups.values()]


def describe_end_component(c: CompiledProduct, ks: np.ndarray) -> EndComponent:
    states = tuple(dict.fromkeys(c.states[int(c.pair_state[k])] for k in ks))
    pairs = tuple((c.states[int(c.pair_state[k])], c.pair_action[k]) for k in ks)
    return EndComponent(states, pairs, bool((c.pair_energy[ks] > 0).any()),
                        any(c.pair_action[k] == RECHARGE for k in ks))


def progress_ranking(c: CompiledProduct, primary: np.ndarray, secondary: np.ndarray) -> np.ndarray:
    """Pair per state by progress ranking toward the terminal states: first over
    primary pairs, then (continuing the same layers) over secondary pairs. A
    state's pair always reaches a lower layer with positive probability, so the
    policy terminates from every ranked state. -1 for unranked states."""
    pairs = np.full(len(c.states), -1, dtype=np.int64)
    done = c.terminal.copy()
    for usable in (primary, secondary):
        while c.num_pairs:
            hit = np.bincount(c.entry_pair, weights=done[c.entry_col].astype(float), minlength=c.num_pairs) > 0
            first = first_pair(c, usable & hit)
            new = (first >= 0) & ~done[c.decision]
            if not new.any():
                break
            pairs[c.decision[new]] = first[new]
            done[c.decision[new]] = True
    return pairs


# ------------------------------------------------------------------ min-energy face
def min_energy_face(c: CompiledProduct, base: np.ndarray, i0: int, name: str
                    ) -> tuple[np.ndarray, MaskInfo, OccupancySolution]:
    """Min-energy optimal face of Q(base): base pairs with zero reduced cost."""
    sol = solve_occupancy_lp(c, i0, base, c.pair_energy, "min")
    tol = RC_RTOL * max(1.0, abs(sol.objective))
    rc = np.nan_to_num(sol.reduced_costs, nan=np.inf)
    mask = base & (rc <= tol)
    return mask, mask_info(name, mask, rc, tol, region=base), sol
