"""Independent verification of the uncertain (non-separated) optimal sets of P3's scenario search.

    python scripts/verify_uncertain_sets.py      # reads and writes evaluations/planners/P3/exp2_scenario_analysis/

A set is uncertain when some excluded action's reduced cost in the minimum-energy LP
lies within 1,000 times the tolerance (the certification criterion, unchanged). For
every such near-threshold pair k this script does not rely on the reported reduced
cost: it forces a flow d(k) >= delta through k (delta = 0.1, 0.01, 0.001, 1e-4 and the
largest feasible flow, capped at 1), solves the minimum-energy LP over the same base
mask, normalizes the solution into a policy (P3's action on unoccupied states) and
evaluates that policy EXACTLY (linear solve, analysis.policy_sets.chain_metrics).
k is correctly excluded if every forced policy keeps success V2 and has strictly
larger exact energy than P3's optimum. Writes uncertain_sets.csv.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from robot_env import RobotMDP, State, load_config  # noqa: E402
from robot_env.analysis.policy_sets import chain_metrics, metric_weights  # noqa: E402
from robot_env.planners import p2_undiscounted_reachability as p2m  # noqa: E402
from robot_env.planners import p3_energy_undiscounted_reachability as p3m  # noqa: E402
from robot_env.solvers.action_masks import RC_RTOL, min_energy_face, prune  # noqa: E402
from robot_env.solvers.occupancy import ExtraRow, normalize_occupancy, solve_occupancy_lp  # noqa: E402

DIR = ROOT / "evaluations" / "planners" / "P3" / "exp2_scenario_analysis"
GAMMA = 0.95
DELTAS = (1e-1, 1e-2, 1e-3, 1e-4)


def forced_policy_metrics(c, i0, base, k, delta, fallback, w):
    e_k = (np.arange(c.num_pairs) == k).astype(float)
    sol = solve_occupancy_lp(c, i0, base, c.pair_energy, "min", extra=(ExtraRow("force", e_k, ">=", delta),))
    pi = normalize_occupancy(c, sol.flow)
    occ = np.bincount(c.pair_state[pi > 0], minlength=len(c.states)) > 0
    for i in c.decision[~occ[c.decision]]:
        pi[fallback[i]] = 1.0
    return sol.objective, chain_metrics(c, pi, i0, GAMMA, w)


def main() -> None:
    mdp = RobotMDP(load_config(ROOT / "configs" / "grid_onediag.yaml"))
    rows = [r for r in csv.DictReader(open(DIR / "raw_search" / "scenarios.csv"))
            if r["status"] == "comparative" and r["all_certain"] != "True"]
    out = []
    for r in rows:
        p2 = p2m.plan(r["formula"], mdp)
        x0 = p2.lift(State(r["location"], int(r["battery"])))
        p3 = p3m.plan_reachability_energy_from(p2, x0)
        c, i0, w = p3._c, p3._c.index[x0], metric_weights(p3._c, GAMMA)
        opt2 = p2m.optimal_set(p2, x0)
        face, info, lp = min_energy_face(c, opt2.mask, i0, "A2_minE")   # P3's set and its certificate
        if not (prune(c, face, i0) == p3m.optimal_set(p3, x0).mask).all():
            raise RuntimeError("face differs from P3's optimal set")
        tol = RC_RTOL * max(1.0, lp.objective)
        rc = np.nan_to_num(lp.reduced_costs, nan=np.inf)
        e_star, v2 = p3.expected_energy(x0), p2.value(x0)
        for k in np.flatnonzero(opt2.mask & ~face & (rc <= 1000 * tol)):
            e_k = (np.arange(c.num_pairs) == k).astype(float)
            dmax = solve_occupancy_lp(c, i0, opt2.mask, e_k, "max", extra=(ExtraRow("cap", e_k, "<=", 1.0),)).objective
            res = {}
            for d in DELTAS + (dmax,):
                _, m = forced_policy_metrics(c, i0, opt2.mask, k, d, p3._policy_pairs, w)
                res[d] = m
            slopes = [(res[d]["energy"] - e_star) / d for d in DELTAS]
            ok = all(res[d]["terminates"] and abs(res[d]["success"] - v2) <= 1e-9
                     and res[d]["energy"] - e_star > 1e-9 for d in res)
            out.append({"formula": r["formula"], "location": r["location"], "battery": r["battery"],
                        "state": str(c.states[int(c.pair_state[k])]), "action": str(c.pair_action[k]),
                        "reported_reduced_cost": float(rc[k]), "separation_threshold": 1000 * tol,
                        "p3_energy": e_star, "V2": v2,
                        **{f"exact_increase_delta_{d:g}": res[d]["energy"] - e_star for d in DELTAS},
                        "max_forced_flow": dmax, "exact_increase_max_flow": res[dmax]["energy"] - e_star,
                        "exact_marginal_cost_min": min(slopes), "exact_marginal_cost_max": max(slopes),
                        "forced_success_min": min(res[d]["success"] for d in res),
                        "correctly_excluded": ok})
            print(f"{r['formula']} from ({r['location']}, {r['battery']}): {c.pair_action[k]} at "
                  f"{c.states[int(c.pair_state[k])]}: reported rc {rc[k]:.3e}, exact marginal cost "
                  f"{min(slopes):.6g}..{max(slopes):.6g}; correctly excluded: {ok}")
    with open(DIR / "uncertain_sets.csv", "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(out[0]) if out else ["formula"])
        wr.writeheader()
        wr.writerows(out)
    print(f"{len(rows)} uncertain scenario(s), {len(out)} near-threshold pair(s), "
          f"{sum(o['correctly_excluded'] for o in out)} confirmed; wrote {DIR / 'uncertain_sets.csv'}")


if __name__ == "__main__":
    main()
