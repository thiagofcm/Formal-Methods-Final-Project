"""Prepare the Monte Carlo experiments: select, extract, verify and save policies.

    python scripts/prepare_montecarlo.py                 # writes evaluations/planners/P1/exp3_montecarlo
    python scripts/prepare_montecarlo.py --planner P2    # writes evaluations/planners/P2/exp3_montecarlo
    python scripts/prepare_montecarlo.py --planner P3    # (also P4)
    python scripts/prepare_montecarlo.py --out DIR

No simulation is run. For each mission (formula, initial location) and initial
battery, this script (reward-based formulation, one planner per run):

  1. computes the exact metric ranges over the planner's optimal policy set
     (robot_env/analysis/policy_sets.py, analyze_optimal_set, infinite horizon);
  2. selects the policies to evaluate later by Monte Carlo:
       P1_minE / P1_maxE   min- / max-expected-energy policies of P1's set
                           (fewest expected actions among each)
       P2_minE             min-expected-energy policy of P2's set (fewest
                           expected actions among those)
       P2_cycle            P2_minE diverted into a repeatable energy-consuming
                           charger cycle, left with probability EPS = 0.1 per
                           visit (terminates almost surely). When no such policy
                           is built, the reason is recorded (cycle_status.csv):
                           none_theoretical     P2's set has no energy-consuming
                                                end component, so no policy of
                                                the set can exploit a cycle;
                           construction_failed  such an end component exists but
                                                find_loop's construction (full
                                                charger -> neighbour -> charger ->
                                                recharge, entered from the base
                                                route) finds none;
       P3_minA             min-expected-actions policy of P3's set (P2's
                           minimum-energy policies)
       P3_loop             P3_minA diverted into a zero-energy loop (recharging
                           at a full charger), repeated w.p. 1 - EPS per visit:
                           same success and energy, more actions. When it is not
                           built, the reason is recorded (loop_status.csv):
                           none_theoretical (P3's set has no zero-energy end
                           component) or construction_failed. Whether P3_minA
                           coincides with P2_minE and with the P3 planner's own
                           policy is recorded there too;
       P4_minA / P4_maxA   min- / max-expected-actions policies of P4's set
                           (fewest expected actions among each). Whether they
                           coincide with each other, with P1_minE (P1's
                           minimum-energy selection) and with the P4 planner's
                           own (normalized occupation-measure) policy is
                           recorded (coincidences.csv);
  3. verifies every policy's membership in each set in two independent ways:
       mask  - on the states it reaches it uses only the set's (pruned) optimal
               actions and terminates with probability 1;
       value - its exact metrics attain the set's defining optimal values
               (P1: D = V*; P2: success = V2; P3: success = V2 and energy =
               P3's minimum; P4: D = V* and energy = P4's minimum; and the
               selected boundary energy and actions);
  4. computes each policy's exact metrics and the exact probability that an
     episode needs more than --max-actions actions (truncation in Monte Carlo);
  5. merges identical policies (same action distribution on every state they
     reach) so that each distinct policy is evaluated once;
  6. writes one folder per mission (see the top-level README it generates).
"""

from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import csv
import hashlib
import json
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
from scipy.sparse import csr_matrix

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from robot_env import RobotMDP, State, load_config  # noqa: E402
from robot_env.environment.model import RECHARGE  # noqa: E402
from robot_env.planners import (p1_discounted_reachability, p2_undiscounted_reachability,  # noqa: E402
                                p3_energy_undiscounted_reachability, p4_energy_discounted_reachability)
from robot_env.policies.deterministic import ProductPolicy  # noqa: E402
from robot_env.solvers.occupancy import FLOW_TOLERANCE, solve_occupancy_lp  # noqa: E402
from robot_env.analysis.policy_sets import (METRICS, CHECK_RTOL, analyze_optimal_set,  # noqa: E402
                                            chain_metrics, format_table, metric_weights)
from robot_env.solvers.action_masks import RC_RTOL, progress_ranking, prune, reachable_states  # noqa: E402
from robot_env.policies.stochastic import StochasticProductPolicy  # noqa: E402

EPS = 0.1                       # exit probability of the randomized loop policies
MAX_ACTIONS = 1000              # Monte Carlo action limit (truncation reported separately)
SETS = ("P1",)   # the planner of this run (set by configure from --planner)
PLANNER = "P1"

# id, folder, formula, initial location, batteries, purpose
MISSIONS = [
    ("M1", "M1_reach-CH2_from-CH", "F at_CH2", "CH", (100,)),
    ("M2", "M2_reach-A_from-E", "F at_A", "E", (100,)),
    ("M3", "M3_reach-F_from-B", "F at_F", "B", (50,)),
    ("M4", "M4_reach-CH2_from-A", "F at_CH2", "A", (100,)),
    ("M5", "M5_A-then-CH_from-CH2", "F(at_A & F at_CH)", "CH2", (25,)),
]

ROLE_DOCS = {
    "P1": {"P1_minE": "P1 set: minimum expected energy (fewest expected actions among those)",
           "P1_maxE": "P1 set: maximum expected energy (fewest expected actions among those)"},
    "P2": {"P2_minE": "P2 set: minimum expected energy (fewest expected actions among those)",
           "P2_cycle": f"P2 set: P2_minE diverted into an energy-consuming charger cycle, left w.p. eps = {EPS} per "
                       "visit (terminates almost surely; a representative of the unbounded part of the set, not "
                       "a bound)"},
    "P3": {"P3_minA": "P3 set: minimum expected actions (fewest expected actions)",
           "P3_loop": f"P3 set: P3_minA diverted into a zero-energy loop (recharging at a full charger), repeated "
                      f"w.p. 1 - eps = {1 - EPS:g} per visit (same success and energy, more actions; a representative "
                      "of the unbounded part of the set, not a bound)"},
    "P4": {"P4_minA": "P4 set: minimum expected actions (fewest expected actions)",
           "P4_maxA": "P4 set: maximum expected actions (fewest expected actions among those)"},
}
ROLE_DOC = ROLE_DOCS["P1"]
ROLES = tuple(ROLE_DOC)
PLANNER_MODULE = {"P1": p1_discounted_reachability, "P2": p2_undiscounted_reachability,
                  "P3": p3_energy_undiscounted_reachability, "P4": p4_energy_discounted_reachability}
FORMULATION = {"P1": "reward-based P1: R = 1 on entering the accepting set, zero terminal values",
               "P2": "reward-based P2: R = 1 on entering the accepting set, zero terminal values, gamma = 1 "
                     "(value = success probability); the discounted metric uses the reporting gamma",
               "P3": "reward-based P3: P2's maximum success probability V2 (R = 1 on entering the accepting set, "
                     "zero terminal values, gamma = 1), then minimum expected total energy over the undiscounted "
                     "occupation measures restricted to P2's optimal actions; the discounted metric uses the "
                     "reporting gamma",
               "P4": "reward-based P4: P1's discounted reachability V* (R = 1 on entering the accepting set, zero "
                     "terminal values), then minimum expected total energy over the undiscounted occupation "
                     "measures restricted to P1's optimal actions"}
CYCLE_STATUS_DOC = {
    "constructed": "an energy-consuming end component exists and the cycle policy was built",
    "none_theoretical": "P2's set has no energy-consuming end component: no policy of the set can exploit a cycle",
    "construction_failed": "an energy-consuming end component exists, but the current construction (full charger -> "
                           "neighbour -> charger -> recharge, entered from the P2_minE route) finds none",
}
LOOP_STATUS_DOC = {
    "constructed": "a zero-energy end component exists and the loop policy was built",
    "none_theoretical": "P3's set has no zero-energy end component: every P3 policy has the same expected actions "
                        "as far as loops are concerned, and no loop policy exists",
    "construction_failed": "a zero-energy end component exists, but the current construction (recharge self-loop "
                           "at a full charger, entered surely from the P3_minA route) finds none",
}


def configure(planner: str) -> None:
    global PLANNER, SETS, ROLE_DOC, ROLES
    PLANNER, SETS = planner, (planner,)
    ROLE_DOC = ROLE_DOCS[planner]
    ROLES = tuple(ROLE_DOC)


# ------------------------------------------------------------------ helpers
def _f(x: Any, d: int = 4) -> str:
    if isinstance(x, float):
        return f"{x:.{d}g}" if abs(x) < 1e6 else f"{x:.3e}"
    return str(x)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pair_of(c, i: int, action) -> int:
    for k in c.pairs_of(i):
        if c.pair_action[k] == action:
            return k
    raise KeyError(f"{action} not enabled in {c.states[i]}")


def pairs_from_policy(c, policy: ProductPolicy) -> np.ndarray:
    pairs = np.full(len(c.states), -1, dtype=np.int64)
    for x, a in policy.items():
        i = c.index[x]
        pairs[i] = pair_of(c, i, a)
    return pairs


def det_pi(c, pairs: np.ndarray) -> np.ndarray:
    pi = np.zeros(c.num_pairs)
    pi[pairs[pairs >= 0]] = 1.0
    return pi


def to_stochastic(c, mission, pi: np.ndarray, name: str, info: dict) -> StochasticProductPolicy:
    dists: dict = {}
    for k in np.flatnonzero(pi > 0):
        x = c.states[int(c.pair_state[k])]
        dists.setdefault(x, {})[c.pair_action[k]] = float(pi[k])
    return StochasticProductPolicy(mission, dists, name=name, info=info)


def reach_states(c, pi: np.ndarray, i0: int) -> np.ndarray:
    return reachable_states(c, pi > 0, i0)


def signature(c, pi: np.ndarray, i0: int) -> tuple:
    """Action distribution on the nonterminal states the policy reaches from i0."""
    reach = reach_states(c, pi, i0)
    ks = [k for k in np.flatnonzero(pi > 0) if reach[c.pair_state[k]]]
    return tuple(sorted((int(k), round(float(pi[k]), 12)) for k in ks))


def truncation_probability(c, pi: np.ndarray, i0: int, max_actions: int) -> float:
    """P(episode still running after max_actions actions) under pi, exactly."""
    reach = reach_states(c, pi, i0)
    idx = np.flatnonzero(reach & ~c.terminal)
    pos = np.full(len(c.states), -1, dtype=np.int64)
    pos[idx] = np.arange(len(idx))
    e = (pi[c.entry_pair] > 0) & (pos[c.pair_state[c.entry_pair]] >= 0) & (pos[c.entry_col] >= 0)
    rows = pos[c.pair_state[c.entry_pair[e]]]
    cols = pos[c.entry_col[e]]
    prob = pi[c.entry_pair[e]] * c.entry_prob[e]
    Q = csr_matrix((prob, (rows, cols)), shape=(len(idx), len(idx)))
    v = np.zeros(len(idx))
    v[pos[i0]] = 1.0
    QT = Q.T.tocsr()
    for _ in range(max_actions):
        v = QT @ v
    return float(v.sum())


def membership(c, pi: np.ndarray, i0: int, masks: dict, metrics: dict, targets: dict) -> dict:
    """For each set: mask check, value check, and whether the two agree."""
    reach = reach_states(c, pi, i0)
    used = (pi > 0) & reach[c.pair_state] & ~c.terminal[c.pair_state]
    out = {}
    close = lambda a, b: abs(a - b) <= CHECK_RTOL * max(1.0, abs(a), abs(b))  # noqa: E731
    for s in SETS:
        by_mask = bool(metrics["terminates"] and not (used & ~masks[s]).any())
        by_value = bool(metrics["terminates"] and all(close(metrics[m], v) for m, v in targets[s].items()))
        out[s] = {"mask": by_mask, "value": by_value}
    return out


def routes(c, mdp, pairs: np.ndarray, i0: int, limit: int = 60) -> list[tuple[str, float]]:
    """Outcome distribution of a deterministic proper policy as readable routes."""
    acc: dict[str, float] = {}

    def walk(i: int, text: str, p: float, depth: int) -> None:
        if c.terminal[i]:
            st = c.states[i]
            end = "OK" if c.success[i] else ("FAIL(battery)" if st.s.failed else "FAIL")
            key = f"{text} [{end}]"
            acc[key] = acc.get(key, 0.0) + p
            return
        if depth > limit:
            acc[text + " ..."] = acc.get(text + " ...", 0.0) + p
            return
        k = int(pairs[i])
        a = c.pair_action[k]
        merged: dict[int, float] = {}
        for j, pr in c.successors(k):
            merged[j] = merged.get(j, 0.0) + pr
        for j, pr in merged.items():
            nxt = c.states[j]
            step = " +R" if a == RECHARGE else (f" > {nxt.s.location}" if not nxt.s.failed else f" > {a.target}")
            walk(j, text + step, p * pr, depth + 1)

    walk(i0, c.states[i0].s.location, 1.0, 0)
    # merge routes that differ only in battery levels
    return sorted(acc.items(), key=lambda kv: -kv[1])


def face_min_actions(c, i0: int, m: np.ndarray, weight: np.ndarray, sense: str, w: dict
                     ) -> tuple[np.ndarray, float, float]:
    """Deterministic policy with the fewest expected actions among the policies of mask m
    that attain the {sense} of `weight` (optimal face by zero reduced cost, as in policy_sets)."""
    sol = solve_occupancy_lp(c, i0, m, weight, sense)
    rc = np.nan_to_num(sol.reduced_costs, nan=np.inf)
    face = prune(c, m & (rc <= RC_RTOL * max(1.0, abs(sol.objective))), i0)
    sol2 = solve_occupancy_lp(c, i0, face, w["actions"], "min")
    pairs = progress_ranking(c, face & (sol2.flow > FLOW_TOLERANCE), face)
    return pairs, float(sol.objective), float(sol2.objective)


# ------------------------------------------------------------------ randomized families
@dataclass
class Loop:
    """pi_eps = base policy, except:
      entries   states on the base route where the robot is diverted toward e w.p. 1-eps
      approach  states off the base route that lead surely to e (deterministic)
      e         full-battery charger state where the loop starts: loop_pair w.p. 1-eps, base w.p. eps
      cycle     other states of the loop (deterministic, back to e)"""
    kind: str
    e: int
    loop_pair: int
    entries: dict[int, int] = field(default_factory=dict)
    approach: dict[int, int] = field(default_factory=dict)
    cycle: dict[int, int] = field(default_factory=dict)
    cycle_energy: float = 0.0

    def describe(self, c) -> str:
        s, parts = c.states, []
        if self.entries:
            acts = sorted({f"{c.pair_action[k]} at {s[i]}" for i, k in self.entries.items()})
            parts.append("divert w.p. 1-eps (else follow the base policy): " + ", ".join(acts))
        if self.approach:
            acts = sorted({f"{c.pair_action[k]} at {s[i]}" for i, k in self.approach.items()})
            parts.append("then surely to the loop: " + ", ".join(acts))
        if self.kind == "free":
            parts.append(f"at {s[self.e]} recharge again w.p. 1-eps (zero energy, same state), "
                         "else follow the base policy")
        else:
            back = sorted({str(c.pair_action[k]) for k in self.cycle.values()})
            parts.append(f"at {s[self.e]} take {c.pair_action[self.loop_pair]} w.p. 1-eps, then "
                         f"{' / '.join(back)} back to {s[self.e].s.location} (expected cycle energy "
                         f"{self.cycle_energy:g}), else follow the base policy")
        return "; ".join(parts)


def _succ(c, k: int) -> dict[int, float]:
    d: dict[int, float] = {}
    for j, p in c.successors(k):
        d[j] = d.get(j, 0.0) + p
    return d


def _depths(c, base: np.ndarray, i0: int) -> dict[int, int]:
    depth, frontier = {i0: 0}, [i0]
    while frontier:
        nxt = []
        for i in frontier:
            if c.terminal[i] or base[i] < 0:
                continue
            for j in _succ(c, int(base[i])):
                if j not in depth:
                    depth[j] = depth[i] + 1
                    nxt.append(j)
        frontier = nxt
    return depth


def find_loop(c, mdp, m: np.ndarray, base: np.ndarray, i0: int, kind: str, max_approach: int = 6) -> Loop | None:
    """Smallest loop of the given kind inside mask m that the base route can be diverted into.
    kind 'free': recharge self-loop at a full charger; 'energy': full charger -> neighbour ->
    charger -> recharge. Loop, approach and base-route states are kept disjoint so that a
    single stationary policy realizes the family."""
    base_mask = det_pi(c, base) > 0
    R = reachable_states(c, base_mask, i0)
    depth = _depths(c, base, i0)
    move = type(c.pair_action[0]).move

    def recharge_into(i: int, target: int) -> int | None:
        for k in c.pairs_of(i):
            if c.pair_action[k] == RECHARGE and m[k] and list(_succ(c, k)) == [target]:
                return k
        return None

    cands = []
    for e in range(len(c.states)):
        st = c.states[e]
        if (c.terminal[e] or st.s.failed or st.s.location not in mdp.chargers or st.s.battery != mdp.capacity
                or base[e] < 0 or not m[base[e]]):
            continue
        Re = R | reachable_states(c, base_mask, e)       # base route from x0 and the exit route from e
        # --- the loop at e
        loops = []
        if kind == "free":
            k = recharge_into(e, e)
            if k is not None:
                loops.append((0.0, k, {}))
        else:
            for k in c.pairs_of(e):
                if not m[k] or c.pair_action[k] == RECHARGE or c.pair_energy[k] <= 0:
                    continue
                cyc, ok, energy = {}, True, float(c.pair_energy[k])
                for s1, p1 in _succ(c, k).items():
                    k1 = None
                    if not (c.terminal[s1] or Re[s1]):
                        try:
                            k1 = pair_of(c, s1, move(st.s.location))
                        except KeyError:
                            k1 = None
                    if k1 is None or not m[k1]:
                        ok = False
                        break
                    cyc[s1] = k1
                    energy += p1 * float(c.pair_energy[k1])
                    for s2 in _succ(c, k1):
                        k2 = None if (c.terminal[s2] or Re[s2]) else recharge_into(s2, e)
                        if k2 is None:
                            ok = False
                            break
                        cyc[s2] = k2
                    if not ok:
                        break
                if ok:
                    loops.append((energy, k, cyc))
        if not loops:
            continue
        energy, loop_pair, cyc = min(loops, key=lambda t: (t[0], t[1]))
        # --- entries: on the base route, the first states from which e can be reached surely
        entries: dict[int, int] = {}
        approach: dict[int, int] = {}
        if not R[e]:
            blocked = Re | np.isin(np.arange(len(c.states)), list(cyc))
            target = {e}
            layers: list[dict[int, int]] = []
            for _ in range(max_approach + 1):
                # entry candidates at this layer
                found = {}
                for s in np.flatnonzero(R & ~c.terminal):
                    s = int(s)
                    if s == e or s not in depth:
                        continue
                    for k in c.pairs_of(s):
                        if m[k] and k != base[s] and set(_succ(c, k)) <= target:
                            found[s] = k
                            break
                if found:
                    dmin = min(depth[s] for s in found)
                    entries = {s: k for s, k in found.items() if depth[s] == dmin}
                    # keep only the approach states the entries actually use
                    need, used = set(), {}
                    stack = [j for k in entries.values() for j in _succ(c, k)]
                    while stack:
                        j = stack.pop()
                        if j == e or j in need:
                            continue
                        need.add(j)
                        k = next(L[j] for L in layers if j in L)
                        used[j] = k
                        stack.extend(_succ(c, k))
                    approach = used
                    break
                # grow the sure-approach set by one layer (states off the base route)
                layer = {}
                for s in range(len(c.states)):
                    if s in target or blocked[s] or c.terminal[s] or s == e:
                        continue
                    for k in c.pairs_of(s):
                        if m[k] and set(_succ(c, k)) <= target:
                            layer[s] = k
                            break
                if not layer:
                    break
                layers.append(layer)
                target |= set(layer)
            if not entries:
                continue
        # preference: loop on the base route; else the shortest diversion (fewest approach states),
        # diverting as late as possible; then the cheapest cycle
        cands.append((0 if R[e] else 1, len(approach), -min([depth[s] for s in entries] or [0]), energy,
                      len(entries), e, Loop(kind, e, loop_pair, entries, approach, cyc, energy)))
    if not cands:
        return None
    cands.sort(key=lambda t: t[:6])
    return cands[0][-1]


def loop_pi(c, base: np.ndarray, loop: Loop, eps: float) -> np.ndarray:
    pi = det_pi(c, base)
    for i, k in loop.entries.items():
        pi[base[i]] = eps
        pi[k] = 1.0 - eps
    for i, k in {**loop.approach, **loop.cycle}.items():
        if base[i] >= 0:
            pi[base[i]] = 0.0
        pi[k] = 1.0
    pi[base[loop.e]] = eps
    pi[loop.loop_pair] = 1.0 - eps
    return pi


# ------------------------------------------------------------------ selections
def select_p1(c, om, i0: int, w: dict, sets, mission_id: str, cond: str):
    # boundary policies; ties inside a boundary are broken by minimum expected actions:
    #   P1_minE := fewest actions among P1's min-energy policies
    #   P1_maxE := fewest actions among P1's max-energy policies
    # A boundary that coincides with the other one (energy fixed over the set) reuses that policy.
    R = {s: sets[s].ranges for s in SETS}
    notes: dict[str, str] = {}
    p1min, e_min, a_min = face_min_actions(c, i0, om.mask, c.pair_energy, "min", w)
    if not abs(e_min - R["P1"]["energy"].lower) <= CHECK_RTOL * max(1.0, e_min):
        raise RuntimeError(f"{mission_id} {cond}: P1 min-energy LP {e_min} != range {R['P1']['energy'].lower}")
    if R["P1"]["energy"].fixed:
        p1max, e_max, a_max = p1min, e_min, a_min
        notes["P1_maxE"] = f"coincides with P1_minE: energy is fixed ({e_max:.6g}) over P1's set"
    else:
        p1max, e_max, a_max = face_min_actions(c, i0, om.mask, c.pair_energy, "max", w)
        if not abs(e_max - R["P1"]["energy"].upper) <= CHECK_RTOL * max(1.0, e_max):
            raise RuntimeError(f"{mission_id} {cond}: P1 max-energy LP {e_max} != range {R['P1']['energy'].upper}")
    expect = {"P1_minE": {"energy": e_min, "actions": a_min},
              "P1_maxE": {"energy": e_max, "actions": a_max}}
    det = {"P1_minE": ("P1", p1min), "P1_maxE": ("P1", p1max)}
    loops: dict = {}
    cands: list[dict] = []
    for role in ROLES:
        s, pairs = det[role]
        cands.append({"role": role, "set": s, "family": role, "eps": None, "pi": det_pi(c, pairs),
                      "pairs": pairs, "loop": None})

    return cands, expect, notes, loops, None


def select_p4(c, p4, om, i0: int, w: dict, sets, mission_id: str, cond: str):
    # P4_minA := fewest expected actions over P4's set; P4_maxA := most expected actions over P4's set
    # (fewest actions among those). If actions are fixed over the set, P4_maxA reuses P4_minA.
    R = sets["P4"].ranges
    notes: dict[str, str] = {}
    pmin, a_min, _ = face_min_actions(c, i0, om.mask, w["actions"], "min", w)
    if not abs(a_min - R["actions"].lower) <= CHECK_RTOL * max(1.0, a_min):
        raise RuntimeError(f"{mission_id} {cond}: P4 min-actions LP {a_min} != range {R['actions'].lower}")
    if R["actions"].fixed:
        pmax, a_max = pmin, a_min
        notes["P4_maxA"] = f"coincides with P4_minA: expected actions are fixed ({a_max:.6g}) over P4's set"
    else:
        pmax, a_max, _ = face_min_actions(c, i0, om.mask, w["actions"], "max", w)
        if not abs(a_max - R["actions"].upper) <= CHECK_RTOL * max(1.0, a_max):
            raise RuntimeError(f"{mission_id} {cond}: P4 max-actions LP {a_max} != range {R['actions'].upper}")
    e4 = R["energy"].lower
    expect = {"P4_minA": {"actions": a_min, "energy": e4}, "P4_maxA": {"actions": a_max, "energy": e4}}
    cands = [{"role": role, "set": "P4", "family": role, "eps": None, "pi": det_pi(c, pr), "pairs": pr, "loop": None}
             for role, pr in (("P4_minA", pmin), ("P4_maxA", pmax))]
    # coincidences: with P1_minE (P1's protocol: fewest actions among P1's min-energy policies) and with the
    # P4 planner's own policy (the normalized optimal occupation measure from x0)
    om1 = PLANNER_MODULE["P1"].optimal_set(p4.reference, c.states[i0])
    p1min, _, _ = face_min_actions(c, i0, om1.mask, c.pair_energy, "min", w)
    sig = {role: signature(c, cd["pi"], i0) for role, cd in zip(("P4_minA", "P4_maxA"), cands)}
    sig_p1 = signature(c, det_pi(c, p1min), i0)
    sig_planner = signature(c, det_pi(c, p4._policy_pairs), i0)
    planner_from_x0 = p4.initial_state == c.states[i0]
    cycle = {"kind": "coincidences", "P4_minA_eq_P4_maxA": sig["P4_minA"] == sig["P4_maxA"],
             "P4_minA_eq_P1_minE": sig["P4_minA"] == sig_p1, "P4_maxA_eq_P1_minE": sig["P4_maxA"] == sig_p1,
             "P4_minA_eq_planner_policy": planner_from_x0 and sig["P4_minA"] == sig_planner,
             "P4_maxA_eq_planner_policy": planner_from_x0 and sig["P4_maxA"] == sig_planner,
             "actions_fixed": R["actions"].fixed, "energy": e4}
    for role in ("P4_minA", "P4_maxA"):
        if cycle[f"{role}_eq_P1_minE"]:
            notes[role] = (notes.get(role, "") + "; " if notes.get(role) else "") + "same policy as P1_minE"
    return cands, expect, notes, {}, cycle


def select_p3(c, mdp, p3, om, i0: int, w: dict, sets, mission_id: str, cond: str):
    # P3_minA := fewest expected actions over P3's set (deterministic boundary)
    # P3_loop := P3_minA diverted into a zero-energy loop (recharge at a full charger), repeated w.p. 1-EPS
    R = sets["P3"].ranges
    notes: dict[str, str] = {}
    pmin, a_min, _ = face_min_actions(c, i0, om.mask, w["actions"], "min", w)
    if not abs(a_min - R["actions"].lower) <= CHECK_RTOL * max(1.0, a_min):
        raise RuntimeError(f"{mission_id} {cond}: P3 min-actions LP {a_min} != range {R['actions'].lower}")
    e3 = R["energy"].lower
    expect = {"P3_minA": {"actions": a_min, "energy": e3}, "P3_loop": {"energy": e3}}
    cands: list[dict] = [{"role": "P3_minA", "set": "P3", "family": "P3_minA", "eps": None,
                          "pi": det_pi(c, pmin), "pairs": pmin, "loop": None}]
    zero_ecs = [ec for ec in sets["P3"].end_components if not ec.positive_energy]
    # the loop's full charger may lie off P3_minA's route (e.g. reached only by an optional recharge): complete
    # P3_minA on the states it never reaches with a terminating policy of P3's mask (progress ranking), so the
    # loop has an exit; P3_minA itself is unchanged on every state it reaches
    full = np.where(pmin >= 0, pmin, progress_ranking(c, om.mask, om.mask))
    loop = find_loop(c, mdp, om.mask, full, i0, "free") if zero_ecs else None
    status = "constructed" if loop is not None else ("construction_failed" if zero_ecs else "none_theoretical")
    # coincidences: with P2_minE (P2's protocol: fewest actions among P2's min-energy policies) and with the
    # P3 planner's own policy (the normalized optimal occupation measure from x0)
    om2 = PLANNER_MODULE["P2"].optimal_set(p3.reference, c.states[i0])
    p2min, _, _ = face_min_actions(c, i0, om2.mask, c.pair_energy, "min", w)
    sig_min = signature(c, det_pi(c, pmin), i0)
    planner_from_x0 = p3.initial_state == c.states[i0]
    cycle = {"role": "P3_loop", "status": status, "description": LOOP_STATUS_DOC[status],
             "end_components": len(sets["P3"].end_components), "zero_energy_end_components": len(zero_ecs),
             "actions_unbounded": R["actions"].unbounded, "eps": EPS,
             "P3_minA_eq_P2_minE": sig_min == signature(c, det_pi(c, p2min), i0),
             "P3_minA_eq_planner_policy": planner_from_x0 and sig_min == signature(c, det_pi(c, p3._policy_pairs), i0),
             "energy": e3}
    if cycle["P3_minA_eq_P2_minE"]:
        notes["P3_minA"] = "same policy as P2_minE"
    loops: dict = {}
    if loop is not None:
        loops["P3_loop"] = loop
        cycle.update({"charger_state": str(c.states[loop.e]), "construction": loop.describe(c)})
        cands.append({"role": "P3_loop", "set": "P3", "family": "P3_loop", "eps": EPS,
                      "pi": loop_pi(c, full, loop, EPS), "pairs": None, "loop": loop})
    else:
        print(f"  {mission_id} {cond}: no P3_loop ({status}: {LOOP_STATUS_DOC[status]})")
    return cands, expect, notes, loops, cycle


def select_p2(c, mdp, om, i0: int, w: dict, sets, mission_id: str, cond: str):
    # P2_minE := fewest actions among P2's min-energy policies (deterministic boundary)
    # P2_cycle := P2_minE diverted into an energy-consuming charger cycle, left w.p. EPS per visit
    R = sets["P2"].ranges
    notes: dict[str, str] = {}
    p2min, e_min, a_min = face_min_actions(c, i0, om.mask, c.pair_energy, "min", w)
    if not abs(e_min - R["energy"].lower) <= CHECK_RTOL * max(1.0, e_min):
        raise RuntimeError(f"{mission_id} {cond}: P2 min-energy LP {e_min} != range {R['energy'].lower}")
    expect = {"P2_minE": {"energy": e_min, "actions": a_min}}
    cands: list[dict] = [{"role": "P2_minE", "set": "P2", "family": "P2_minE", "eps": None,
                          "pi": det_pi(c, p2min), "pairs": p2min, "loop": None}]
    energy_ecs = [ec for ec in sets["P2"].end_components if ec.positive_energy]
    loop = find_loop(c, mdp, om.mask, p2min, i0, "energy") if energy_ecs else None
    status = "constructed" if loop is not None else ("construction_failed" if energy_ecs else "none_theoretical")
    cycle = {"role": "P2_cycle", "status": status, "description": CYCLE_STATUS_DOC[status],
             "end_components": len(sets["P2"].end_components), "energy_end_components": len(energy_ecs),
             "energy_unbounded": R["energy"].unbounded, "eps": EPS}
    loops: dict = {}
    if loop is not None:
        loops["P2_cycle"] = loop
        cycle.update({"charger_state": str(c.states[loop.e]), "cycle_energy": loop.cycle_energy,
                      "construction": loop.describe(c)})
        cands.append({"role": "P2_cycle", "set": "P2", "family": "P2_cycle", "eps": EPS,
                      "pi": loop_pi(c, p2min, loop, EPS), "pairs": None, "loop": loop})
    else:
        print(f"  {mission_id} {cond}: no P2_cycle ({status}: {CYCLE_STATUS_DOC[status]})")
    return cands, expect, notes, loops, cycle


# ------------------------------------------------------------------ one condition
def prepare_condition(mdp, p1, mission_id: str, loc: str, battery: int, gamma: float, folder: Path,
                      max_actions: int) -> dict:
    if PLANNER == "P4":   # P4's plan is solved from x0, on top of the P1 plan passed in
        p1 = PLANNER_MODULE["P4"].plan_energy_from(p1, State(loc, battery))
    elif PLANNER == "P3":   # P3's plan is solved from x0, on top of the P2 plan passed in
        p1 = PLANNER_MODULE["P3"].plan_reachability_energy_from(p1, State(loc, battery))
    c = p1._c
    mission = p1.mission
    x0 = p1.lift(State(loc, battery))
    i0 = c.index[x0]
    sets = analyze_optimal_set(p1, x0, gamma)
    om = PLANNER_MODULE[PLANNER].optimal_set(p1, x0)
    masks = {PLANNER: om.mask}
    w = metric_weights(c, gamma)
    R0 = sets[PLANNER].ranges   # the set's defining optimal values (membership by value)
    targets = {PLANNER: {"P1": lambda: {"discounted": R0["discounted"].lower},
                         "P2": lambda: {"success": R0["success"].lower},
                         "P3": lambda: {"success": R0["success"].lower, "energy": R0["energy"].lower},
                         "P4": lambda: {"discounted": R0["discounted"].lower, "energy": R0["energy"].lower}}[PLANNER]()}
    cond = f"b{battery:03d}"
    cdir = folder / cond
    for sub in ("theory", "policies", "results", "plots"):
        (cdir / sub).mkdir(parents=True, exist_ok=True)

    if PLANNER == "P1":
        cands, expect, notes, loops, cycle = select_p1(c, om, i0, w, sets, mission_id, cond)
    elif PLANNER == "P4":
        cands, expect, notes, loops, cycle = select_p4(c, p1, om, i0, w, sets, mission_id, cond)
    elif PLANNER == "P3":
        cands, expect, notes, loops, cycle = select_p3(c, mdp, p1, om, i0, w, sets, mission_id, cond)
    else:
        cands, expect, notes, loops, cycle = select_p2(c, mdp, om, i0, w, sets, mission_id, cond)

    # metrics, membership, dedup
    seen: dict[tuple, str] = {}
    rows = []
    for cd in cands:
        pi = cd["pi"]
        met = chain_metrics(c, pi, i0, gamma, w)
        if not met["terminates"]:
            raise RuntimeError(f"{mission_id} {cond} {cd['role']}: policy does not terminate")
        mem = membership(c, pi, i0, masks, met, targets)
        for mname, val in expect.get(cd["role"], {}).items():   # the boundary value it was selected for
            if not abs(met[mname] - val) <= CHECK_RTOL * max(1.0, abs(val)):
                raise RuntimeError(f"{mission_id} {cond} {cd['role']}: {mname} {met[mname]} != boundary {val}")
        own = mem[cd["set"]]
        if not (own["mask"] and own["value"]):
            raise RuntimeError(f"{mission_id} {cond} {cd['role']}: not a member of {cd['set']} ({mem})")
        for s, r in mem.items():
            if r["mask"] != r["value"]:
                raise RuntimeError(f"{mission_id} {cond} {cd['role']}: mask/value membership disagree for {s}")
        sig = signature(c, pi, i0)
        same_as = seen.get(sig)
        if same_as is None:
            seen[sig] = cd["role"]
        trunc = truncation_probability(c, pi, i0, max_actions)
        exp_id = f"{mission_id}-{cond}-{same_as or cd['role']}"
        row = {"experiment_id": exp_id, "mission": mission_id, "condition": cond, "role": cd["role"],
               "family": cd["family"], "set": cd["set"], "eps": cd["eps"], "same_as": same_as or "",
               "evaluate": same_as is None,
               "members_of": "/".join(s for s in SETS if mem[s]["value"]),
               **{m: float(met[m]) for m in METRICS},
               f"p_truncated_{max_actions}": trunc,
               "randomized_states": int((np.bincount(c.pair_state[pi > 0], minlength=len(c.states)) > 1).sum()),
               "policy_file": f"policies/{same_as or cd['role']}.json",
               "note": notes.get(cd["role"]) or (f"identical to {same_as}" if same_as else ""),
               "description": ROLE_DOC[cd["family"]]}
        if cd["loop"] is not None:
            row["description"] += f". {cd['loop'].describe(c)}"
        rows.append(row)
        cd["row"] = row
        if same_as is None:
            info = {"experiment_id": exp_id, "role": cd["role"], "set": cd["set"], "eps": cd["eps"],
                    "initial_state": str(x0), "gamma": gamma, "exact_metrics": {m: float(met[m]) for m in METRICS},
                    "members_of": row["members_of"]}
            path = cdir / "policies" / f"{cd['role']}.json"
            if cd["pairs"] is not None:
                acts = {c.states[i]: c.pair_action[cd["pairs"][i]] for i in c.decision if cd["pairs"][i] >= 0}
                ProductPolicy(mission, acts, name=exp_id, info=info).save(path)
            else:
                to_stochastic(c, mission, pi, exp_id, info).save(path)
    for r in rows:   # aliases point to the evaluated experiment id
        r["aliases"] = ", ".join(x["role"] for x in rows if x["same_as"] == r["role"])
    by = {r["role"]: r for r in rows}
    if "P2_cycle" in by and not by["P2_cycle"]["energy"] > by["P2_minE"]["energy"] + CHECK_RTOL:
        raise RuntimeError(f"{mission_id} {cond}: P2_cycle does not consume more energy than P2_minE")
    if "P3_loop" in by and not by["P3_loop"]["actions"] > by["P3_minA"]["actions"] + CHECK_RTOL:
        raise RuntimeError(f"{mission_id} {cond}: P3_loop does not take more actions than P3_minA")

    # route descriptions of deterministic policies
    route_md = []
    for cd in cands:
        if cd["pairs"] is not None and not cd["row"]["same_as"]:
            route_md.append(f"**{cd['role']}**" + (f" (= {cd['row']['aliases']})" if cd["row"]["aliases"] else ""))
            route_md.append("")
            for text, p in routes(c, mdp, cd["pairs"], i0):
                route_md.append(f"- p = {p:.4g}: `{text}`")
            route_md.append("")
    for role, loop in loops.items():
        route_md.append(f"**{role}** (eps = {EPS}): " + loop.describe(c))
        route_md.append("")

    # theory files
    table = format_table(sets)
    with open(cdir / "theory" / "ranges.csv", "w", newline="") as fh:
        rr = [s.row() for s in sets.values()]
        keys = list(dict.fromkeys(k for r in rr for k in r))
        wr = csv.DictWriter(fh, fieldnames=keys)
        wr.writeheader()
        wr.writerows(rr)
    with open(cdir / "theory" / "selected_policies.csv", "w", newline="") as fh:
        keys = list(rows[0].keys())
        wr = csv.DictWriter(fh, fieldnames=keys)
        wr.writeheader()
        wr.writerows(rows)
    (cdir / "theory" / "ranges.md").write_text(
        f"# {mission_id} {cond}: optimal policy-set ranges from {x0}\n\n{table}\n"
        "Notation: single value = fixed over the set; [a, b] attained bounds; (a, ... infimum not "
        "attained; ..., ∞) unbounded.\n")
    (cdir / "theory" / "routes.md").write_text(f"# {mission_id} {cond}: routes of the selected policies\n\n"
                                               + "\n".join(route_md) + "\n")
    for sub, text in (("results", "Monte Carlo results for this condition go here (one subfolder per "
                                  "experiment id / evaluation run). Empty until Monte Carlo is run.\n"),
                      ("plots", "Plots for this condition go here. Empty until Monte Carlo is run.\n")):
        (cdir / sub / "README.md").write_text(f"# {mission_id} {cond}: {sub}\n\n{text}")
    if cycle is not None:
        name = {"P4": "coincidences.json", "P3": "loop_status.json"}.get(PLANNER, "cycle_status.json")
        (cdir / "theory" / name).write_text(json.dumps(cycle, indent=1) + "\n")
    return {"condition": cond, "x0": str(x0), "sets": sets, "rows": rows, "table": table, "routes": route_md,
            "cycle": cycle}


# ------------------------------------------------------------------ markdown
def metric_table(sets) -> str:
    names = {"success": "Success probability", "discounted": "Discounted value",
             "energy": "Expected energy", "actions": "Expected actions", "recharges": "Expected recharges"}
    out = ["| Metric | " + " | ".join(SETS) + " |", "|---|" + "---|" * len(SETS)]
    for m in METRICS:
        out.append(f"| {names[m]} | " + " | ".join(sets[s].ranges[m].text(4) for s in SETS) + " |")
    return "\n".join(out)


def policy_table(rows, max_actions) -> str:
    out = [f"| Policy | Set | ε | Success | Discounted | Energy | Actions | Recharges | P(T>{max_actions}) | "
           "Members of | Evaluated as | Note |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        out.append(f"| {r['role']} | {r['set']} | {'' if r['eps'] is None else r['eps']} | {_f(r['success'])} | "
                   f"{_f(r['discounted'])} | {_f(r['energy'])} | {_f(r['actions'])} | {_f(r['recharges'])} | "
                   f"{r[f'p_truncated_{max_actions}']:.2g} | {r['members_of']} | "
                   f"{'own run' if r['evaluate'] else 'same run as ' + r['same_as']} | {r['note']} |")
    return "\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--planner", choices=tuple(PLANNER_MODULE), default="P1")
    ap.add_argument("--config", default=str(ROOT / "configs" / "grid_onediag.yaml"))
    ap.add_argument("--gamma", type=float, default=0.95, help="discount (P1, P4) / reporting discount (P2, P3)")
    ap.add_argument("--max-actions", type=int, default=MAX_ACTIONS)
    ap.add_argument("--notes", default=None,
                    help="hand-written mission explanations (JSON; default <out>/notes.json if present)")
    ap.add_argument("--out", default=None, help="default: evaluations/planners/<planner>/exp3_montecarlo")
    args = ap.parse_args()
    configure(args.planner)
    args.out = args.out or str(ROOT / "evaluations" / "planners" / PLANNER / "exp3_montecarlo")
    disc = (f"undiscounted (γ = 1); discounted metric reported at γ = {args.gamma}" if PLANNER in ("P2", "P3") else
            f"discount γ = {args.gamma}")

    cfg_path = Path(args.config)
    mdp = RobotMDP(load_config(cfg_path))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    notes_path = Path(args.notes) if args.notes else out / "notes.json"
    notes = json.loads(notes_path.read_text()) if notes_path.exists() else {}
    all_rows, overview, cycles = [], [], []

    for mid, fname, formula, loc, batteries in MISSIONS:
        folder = out / fname
        folder.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(cfg_path, folder / "environment.yaml")
        p1 = (PLANNER_MODULE["P2"].plan(formula, mdp) if PLANNER in ("P2", "P3")   # P3: solved per x0 from P2's plan
              else PLANNER_MODULE["P1"].plan(formula, mdp, args.gamma))   # P4: solved per x0 from P1's plan
        conds = [prepare_condition(mdp, p1, mid, loc, b, args.gamma, folder, args.max_actions)
                 for b in batteries]
        spec = {"mission_id": mid, "folder": fname, "formula": formula, "initial_location": loc,
                "initial_batteries": list(batteries), "conditions": [cd["condition"] for cd in conds],
                "gamma": args.gamma, "environment_file": "environment.yaml",
                "environment_source": str(cfg_path.relative_to(ROOT)) if cfg_path.is_relative_to(ROOT)
                else str(cfg_path), "environment_sha256_file": sha256(cfg_path),
                "formulation": FORMULATION[PLANNER],
                "monte_carlo": {"max_actions": args.max_actions, "status": "not run"},
                "product_mission": p1.mission.to_dict()}
        (folder / "mission.json").write_text(json.dumps(spec, indent=1) + "\n")

        n = notes.get(mid, {})
        md = [f"# {mid}: `{formula}` from {loc}", "",
              f"Environment: `environment.yaml` (copy of `{spec['environment_source']}`), {disc}. Initial batteries: {', '.join(map(str, batteries))} "
              f"(folders {', '.join(cd['condition'] for cd in conds)}). Monte Carlo: not run yet.", ""]
        if n.get("purpose"):
            md += ["## Purpose", "", n["purpose"], ""]
        if n.get("navigation"):
            md += ["## Navigation behaviour", "", n["navigation"], ""]
        md += ["## Selected policies", "",
               "Deterministic boundary policies are stored in the `robot-env/product-policy` format "
               "(`robot_env/policies/deterministic.py`); randomized ones in `robot-env/stochastic-product-policy` "
               "(`robot_env/policies/stochastic.py`). Identical policies (same action distribution on every "
               "reachable state) are stored and evaluated once; the others point to them (`same_as`).", ""]
        for r, d in ROLE_DOC.items():
            md.append(f"- **{r}**: {d}")
        md += ["", f"P(T>{args.max_actions}) is the exact "
               f"probability that an episode is still running after {args.max_actions} actions "
               "(it will be reported as truncated, not as a failure).", ""]
        for cd in conds:
            md += [f"## Condition {cd['condition']}: initial state {cd['x0']}", ""]
            if n.get(cd["condition"]):
                md += [n[cd["condition"]], ""]
            md += ["### Optimal policy-set ranges (exact)", "", metric_table(cd["sets"]), "",
                   "### Selected policies (exact metrics)", "", policy_table(cd["rows"], args.max_actions), ""]
            if cd["cycle"] is not None and PLANNER == "P4":
                cy = cd["cycle"]
                same = [k.replace("_eq_", " = ") for k, v in cy.items() if k.endswith(("P4_maxA", "P1_minE",
                                                                                         "planner_policy")) and v]
                md += ["**Coincidences.** " + ("; ".join(same) if same else "none") + " (same action distribution "
                       "on every state reached from x₀).", ""]
                cycles.append({"mission": mid, "condition": cd["condition"], "initial_state": cd["x0"],
                               **{k: v for k, v in cy.items() if k != "kind"}})
            elif cd["cycle"] is not None and PLANNER == "P3":
                cy = cd["cycle"]
                md += [f"**P3_loop: {cy['status']}.** {cy['description'][0].upper() + cy['description'][1:]} "
                       f"({cy['zero_energy_end_components']} zero-energy end component(s) of "
                       f"{cy['end_components']} in P3's set).",
                       f"**Coincidences.** P3_minA = P2_minE: {cy['P3_minA_eq_P2_minE']}; P3_minA = planner policy: "
                       f"{cy['P3_minA_eq_planner_policy']} (same action distribution on every state reached from "
                       "x₀).", ""]
                cycles.append({"mission": mid, "condition": cd["condition"], "initial_state": cd["x0"],
                               **{k: v for k, v in cy.items() if k != "description"},
                               "description": cy["description"]})
            elif cd["cycle"] is not None:
                cy = cd["cycle"]
                md += [f"**P2_cycle: {cy['status']}.** {cy['description'][0].upper() + cy['description'][1:]} "
                       f"({cy['energy_end_components']} energy-consuming end component(s) of "
                       f"{cy['end_components']} in P2's set).", ""]
                cycles.append({"mission": mid, "condition": cd["condition"], "initial_state": cd["x0"],
                               **{k: v for k, v in cy.items() if k != "description"},
                               "description": cy["description"]})
            md += ["### Routes", ""] + cd["routes"]
            evaluated = [r for r in cd["rows"] if r["evaluate"]]
            overview.append((mid, formula, loc, cd["condition"], len(cd["rows"]), len(evaluated), fname))
            all_rows += cd["rows"]
        md += ["## Layout", "", "```",
               "mission.json        mission, initial conditions, discount, environment hash, product DFA",
               "environment.yaml    environment configuration used",
               f"bXXX/theory/        ranges.md/.csv ({PLANNER} ranges), selected_policies.csv, routes.md"
               + {"P2": ", cycle_status.json", "P3": ", loop_status.json", "P4": ", coincidences.json"}.get(PLANNER, ""),
               "bXXX/policies/      saved policies (one JSON per evaluated policy)",
               "bXXX/results/       Monte Carlo results (empty)",
               "bXXX/plots/         plots (empty)", "```", ""]
        (folder / "README.md").write_text("\n".join(md))

    keys = list(dict.fromkeys(k for r in all_rows for k in r))
    with open(out / "experiments.csv", "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=keys)
        wr.writeheader()
        wr.writerows(all_rows)
    ev = [r for r in all_rows if r["evaluate"]]
    if cycles:
        keys = list(dict.fromkeys(k for r in cycles for k in r))
        name = {"P4": "coincidences.csv", "P3": "loop_status.csv"}.get(PLANNER, "cycle_status.csv")
        with open(out / name, "w", newline="") as fh:
            wr = csv.DictWriter(fh, fieldnames=keys)
            wr.writeheader()
            wr.writerows(cycles)
    head_g = f"γ = 1 (discounted metric at γ = {args.gamma})" if PLANNER in ("P2", "P3") else f"γ = {args.gamma}"
    top = [f"# Monte Carlo experiments ({PLANNER}, reward-based formulation): {cfg_path.name}, {head_g}", "",
           "Prepared (policies selected, extracted and verified); **Monte Carlo not run yet**.",
           f"Action limit {args.max_actions}. Reward R = 1 on entering the accepting set (accepting DFA state, no "
           "physical failure), zero terminal values: discounted return γ^(n−1) for a success after n actions.", "",
           f"Experiment id = `<mission>-<condition>-<policy>`, e.g. `M1-b100-{ROLES[-1]}`. "
           "`experiments.csv` lists every selected policy role with its exact metrics, set memberships, "
           "truncation probability and the experiment it is evaluated in (`same_as` for duplicates).", "",
           "| Mission | Formula | Start | Condition | Selected roles | Distinct policies to evaluate | Folder |",
           "|---|---|---|---|---|---|---|"]
    top += [f"| {a} | `{b}` | {c_} | {d} | {e} | {f} | [{g}]({g}/README.md) |" for a, b, c_, d, e, f, g in overview]
    roles = list(ROLES)
    top += ["", f"Total: {len(all_rows)} policy selections, {len(ev)} distinct policies to evaluate.", "",
            "## Selections per mission", "",
            "Each cell: exact expected energy / expected actions of the selection; `run` = evaluated in its own "
            "run, `= X` = identical to selection X (evaluated once, reported under both).", "",
            "| Mission | " + " | ".join(roles) + " |", "|---|" + "---|" * len(roles)]
    by = {(r["mission"], r["condition"], r["role"]): r for r in all_rows}
    for a, _, _, d, _, _, _ in overview:
        cells = []
        for ro in roles:
            r = by.get((a, d, ro))
            if r is None:
                cy = next(x for x in cycles if x["mission"] == a and x["condition"] == d)
                cells.append(f"none ({cy['status']})")
                continue
            cells.append(f"{_f(r['energy'])} / {_f(r['actions'])} ({'run' if r['evaluate'] else '= ' + r['same_as']})")
        top.append(f"| {a}-{d} | " + " | ".join(cells) + " |")
    top += ["",
            "## Policy roles", ""] + [f"- **{r}**: {d}" for r, d in ROLE_DOC.items()] + [
            "", "Every policy was verified to belong to its set twice: by its support (only optimal actions "
            "of the set's pruned mask on the states it reaches, terminating with probability 1) and by its "
            "exact values (it attains the set's defining optimal values). `members_of` lists every set the "
            "policy belongs to.", ""]
    if cycles and PLANNER == "P4":
        top += ["## Coincidences", "",
                "`coincidences.csv` records, per condition, whether the selections are the same policy (same "
                "action distribution on every state reached from x₀) as each other, as P1_minE (P1's "
                "minimum-energy selection, fewest actions among those) and as the P4 planner's own policy (the "
                "normalized optimal occupation measure from x₀).", "",
                "| Mission | Condition | P4_minA = P4_maxA | P4_minA = P1_minE | P4_minA = planner policy | "
                "Actions fixed over P4's set |", "|---|---|---|---|---|---|"]
        top += [f"| {x['mission']} | {x['condition']} | {x['P4_minA_eq_P4_maxA']} | {x['P4_minA_eq_P1_minE']} | "
                f"{x['P4_minA_eq_planner_policy']} | {x['actions_fixed']} |" for x in cycles]
        top += [""]
    elif cycles and PLANNER == "P3":
        top += ["## P3_loop availability and coincidences", "",
                "`loop_status.csv` records, per condition, whether P3_loop was built, distinguishing the two "
                "reasons it may be missing, and whether P3_minA is the same policy (same action distribution on "
                "every state reached from x₀) as P2_minE (P2's minimum-energy selection, fewest actions among "
                "those) and as the P3 planner's own policy (the normalized optimal occupation measure from x₀).", ""]
        top += [f"- `{k}`: {v}." for k, v in LOOP_STATUS_DOC.items()]
        top += ["", "| Mission | Condition | Status | Zero-energy end components | P3_minA = P2_minE | "
                "P3_minA = planner policy | Loop |", "|---|---|---|---|---|---|---|"]
        top += [f"| {x['mission']} | {x['condition']} | {x['status']} | {x['zero_energy_end_components']} | "
                f"{x['P3_minA_eq_P2_minE']} | {x['P3_minA_eq_planner_policy']} | {x.get('construction', '–')} |"
                for x in cycles]
        top += [""]
    elif cycles:
        top += ["## P2_cycle availability", "",
                "`cycle_status.csv` records, per condition, whether P2_cycle was built, distinguishing the two "
                "reasons it may be missing:", ""]
        top += [f"- `{k}`: {v}." for k, v in CYCLE_STATUS_DOC.items()]
        top += ["", "| Mission | Condition | Status | Energy-consuming end components | Cycle |", "|---|---|---|---|---|"]
        top += [f"| {x['mission']} | {x['condition']} | {x['status']} | {x['energy_end_components']} | "
                f"{x.get('construction', '–')} |" for x in cycles]
        top += [""]
    (out / "README.md").write_text("\n".join(top))
    print(f"wrote {out}: {len(MISSIONS)} missions, {len(overview)} conditions, {len(all_rows)} roles, "
          f"{len(ev)} distinct policies")


if __name__ == "__main__":
    main()
