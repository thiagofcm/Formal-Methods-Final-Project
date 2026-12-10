"""Scenario search over optimal POLICY SETS (exact ranges; no Monte Carlo).

    python scripts/explore_policy_sets.py                  # P1, full search (8,820 scenarios)
    python scripts/explore_policy_sets.py --planner P2     # P2
    python scripts/explore_policy_sets.py --pilot          # one formula per family
    python scripts/explore_policy_sets.py --workers 8

Same scenario space as explore_scenarios.py (245 formulas of five families x 9
initial locations x batteries 25/50/75/100 on --config, discount --gamma).
Reward-based formulation (R = 1 on entering the accepting set, zero terminal
values), one planner per run (--planner). For every feasible scenario
robot_env.analysis.policy_sets.analyze_optimal_set computes, for the planner's full
set of optimal stationary randomized policies, the ranges of
success probability, discounted reachability, expected energy, actions and
recharges, distinguishing attained bounds, unattained infima / suprema and
unbounded quantities (with the end components responsible), and runs its
mathematical consistency checks (a failure is recorded as an error). The
discounted metric always uses the reporting discount --gamma (P2 itself is
undiscounted). P2 adds an independent optimality check per scenario: the
maximum success probability over the occupancy measures of all terminating
policies from x0 (every action allowed, no value iteration) must equal the
certified V2(x0); a mismatch is recorded as an error.

End components (loops a set can repeat with any probability while staying
optimal) are classified as
    free_self_loop   recharging at a full-battery charger (a zero-energy self-loop)
    zero_energy      any other zero-energy loop
    energy_cycle     a loop consuming energy (e.g. a charger round trip)
An unbounded metric is attributed to the classes of the end components that
carry positive weight for it.

Outputs in --out: scenarios.csv (one row per scenario), frequencies.csv,
distributions.csv, representatives.csv, summary.md, progress.log (via stdout).
"""

from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import math
import statistics
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from explore_scenarios import BATTERIES, FAMILIES, missions, progress, write_csv  # noqa: E402

SETS = ("P1",)   # the planner of this run (set by main from --planner)
METRICS = ("success", "discounted", "energy", "actions", "recharges")
TOL = 1e-9
E_MAT_ABS, E_MAT_REL = 1.0, 0.02
STATUSES = ["comparative", "initially_satisfied", "initially_violated", "infeasible", "error"]


def ec_kind(ec, capacity: int) -> str:
    if (len(ec.states) == 1 and all(str(a) == "recharge" for _, a in ec.pairs)
            and ec.states[0].s.battery == capacity):
        return "free_self_loop"
    return "energy_cycle" if ec.positive_energy else "zero_energy"


LP_TOL = 1e-9    # P2: |max-success occupancy LP - V2(x0)|


def run_job(job) -> list[dict]:
    family, formula, label, config, gamma, loc, planner = job
    import numpy as np
    from robot_env import RobotMDP, State, load_config
    from robot_env.formal.mission import FAIL_TRAP
    from robot_env.analysis.policy_sets import analyze_optimal_set

    mdp = RobotMDP(load_config(config))
    if planner == "P1":
        from robot_env.planners.p1_discounted_reachability import plan
        p1 = plan(formula, mdp, gamma)
    else:
        from robot_env.planners.p2_undiscounted_reachability import plan
        from robot_env.solvers.occupancy import solve_occupancy_lp, success_coefficients
        p1 = plan(formula, mdp)   # the planner's plan (named p1 for brevity of the shared code)
    rows = []
    for b in BATTERIES:
        t = time.perf_counter()
        x0 = p1.lift(State(loc, b))
        row = {"family": family, "formula": formula, "rooms": label, "location": loc, "battery": b,
               "product_states": p1.product.num_states}
        if p1.is_success(x0):
            row["status"] = "initially_satisfied"
        elif p1.is_terminal(x0) and p1.failure_reason(x0) == FAIL_TRAP:
            row["status"] = "initially_violated"
        elif not p1.is_feasible(x0):
            row["status"] = "infeasible"
        else:
            try:
                sets = analyze_optimal_set(p1, State(loc, b), gamma)
                row["status"] = "comparative"
                if planner == "P1":
                    row["V_star"] = p1.policy_value(x0)
                else:
                    c = p1._c
                    lp = solve_occupancy_lp(c, c.index[x0], np.ones(c.num_pairs, dtype=bool),
                                            success_coefficients(c), "max")
                    row["V2"] = p1.policy_value(x0)
                    row["V2_lp"] = lp.objective
                    row["V2_lp_gap"] = abs(lp.objective - row["V2"])
                    if row["V2_lp_gap"] > LP_TOL:
                        raise RuntimeError(f"P2: max-success LP {lp.objective} != certified V2 {row['V2']}")
                for k, s in sets.items():
                    kinds = Counter(ec_kind(ec, mdp.capacity) for ec in s.end_components)
                    row.update({f"{k}_mask_separated": s.mask.separated,
                                f"{k}_mask_min_excluded_gap": s.mask.min_excluded_gap,
                                f"{k}_mask_max_included_deficit": s.mask.max_included_deficit,
                                f"{k}_region_states": s.region_states,
                                f"{k}_end_components": len(s.end_components),
                                **{f"{k}_ec_{kind}": kinds.get(kind, 0)
                                   for kind in ("free_self_loop", "zero_energy", "energy_cycle")},
                                f"{k}_minE_actions_min": s.checks["minE_actions_min"],
                                f"{k}_minE_success_max": s.checks["minE_success_max"]})
                    for m in METRICS:
                        r = s.ranges[m]
                        mech = sorted({ec_kind(ec, mdp.capacity) for ec in r.unbounded_by})
                        row.update({f"{k}_{m}": r.text(), f"{k}_{m}_lo": r.lower,
                                    f"{k}_{m}_hi": r.upper, f"{k}_{m}_lo_att": r.lower_attained,
                                    f"{k}_{m}_hi_att": r.upper_attained, f"{k}_{m}_fixed": r.fixed,
                                    f"{k}_{m}_unbounded": r.unbounded, f"{k}_{m}_certain": r.certain,
                                    f"{k}_{m}_mechanism": "+".join(mech)})
            except Exception as exc:  # recorded, never hidden
                row["status"] = "error"
                row["error"] = f"{type(exc).__name__}: {exc}"
        row["seconds"] = time.perf_counter() - t
        rows.append(row)
    return rows


# ------------------------------------------------------------------ flags: P1
def add_flags_p1(r: dict) -> None:
    """Trade-offs among discounted-reachability-optimal policies (P1's set)."""
    r["p1_success_variable"] = not r["P1_success_fixed"]
    r["p1_success_spread"] = r["P1_success_hi"] - r["P1_success_lo"]
    r["p1_success_below_one"] = r["P1_success_hi"] < 1.0 - TOL
    r["p1_energy_variable"] = not r["P1_energy_fixed"]
    r["p1_energy_spread"] = r["P1_energy_hi"] - r["P1_energy_lo"]
    r["p1_energy_spread_rel"] = r["p1_energy_spread"] / r["P1_energy_hi"] if r["P1_energy_hi"] > 0 else 0.0
    r["p1_energy_spread_material"] = r["p1_energy_spread"] >= E_MAT_ABS and r["p1_energy_spread_rel"] >= E_MAT_REL
    r["p1_actions_variable"] = not r["P1_actions_fixed"]
    r["p1_actions_spread"] = r["P1_actions_hi"] - r["P1_actions_lo"]
    r["p1_recharges_variable"] = not r["P1_recharges_fixed"]
    r["p1_recharges"] = r["P1_recharges_hi"] > TOL
    r["p1_necessary_recharges"] = r["P1_recharges_lo"] > TOL
    # lexicographic probes over P1's min-energy face
    r["p1_energy_actions_gap"] = max(0.0, r["P1_minE_actions_min"] - r["P1_actions_lo"])
    r["p1_energy_actions_tradeoff"] = r["p1_energy_actions_gap"] > TOL * max(1.0, r["P1_actions_lo"])
    r["p1_energy_success_gap"] = max(0.0, r["P1_success_hi"] - r["P1_minE_success_max"])
    r["p1_energy_success_tradeoff"] = r["p1_energy_success_gap"] > TOL
    r["p1_bounded"] = not any(r[f"P1_{m}_unbounded"] for m in METRICS)
    r["all_certain"] = all(r[f"{k}_{m}_certain"] for k in SETS for m in METRICS)


FLAGS_P1 = ["p1_success_variable", "p1_success_below_one", "p1_energy_variable", "p1_energy_spread_material",
            "p1_actions_variable", "p1_recharges_variable", "p1_recharges", "p1_necessary_recharges",
            "p1_energy_actions_tradeoff", "p1_energy_success_tradeoff", "p1_bounded", "all_certain"]


# ------------------------------------------------------------------ flags: P2
def add_flags_p2(r: dict) -> None:
    """Variability among reachability-optimal policies (P2's set), incl. unbounded metrics."""
    inf = math.inf
    r["p2_success_below_one"] = r["P2_success_hi"] < 1.0 - TOL
    for m in ("energy", "actions", "recharges"):
        r[f"p2_{m}_variable"] = not r[f"P2_{m}_fixed"]
        r[f"p2_{m}_unbounded"] = bool(r[f"P2_{m}_unbounded"])
    r["p2_all_unbounded"] = all(r[f"p2_{m}_unbounded"] for m in ("energy", "actions", "recharges"))
    r["p2_bounded"] = not any(r[f"P2_{m}_unbounded"] for m in METRICS)
    # energy-consuming cycles: the theoretical condition for P2_cycle (positive-energy end component)
    r["p2_energy_cycle_exists"] = r["P2_ec_energy_cycle"] > 0
    r["p2_energy_unbounded_by_energy_cycle"] = "energy_cycle" in r["P2_energy_mechanism"]
    r["p2_only_free_loops"] = r["P2_end_components"] > 0 and r["P2_ec_energy_cycle"] == 0
    # spread where the range is bounded
    hi = r["P2_energy_hi"]
    r["p2_energy_variable_bounded"] = r["p2_energy_variable"] and hi < inf
    r["p2_energy_spread"] = hi - r["P2_energy_lo"] if hi < inf else None
    r["p2_energy_spread_rel"] = (r["p2_energy_spread"] / hi if hi > 0 else 0.0) if hi < inf else None
    r["p2_energy_spread_material"] = (hi == inf) or (r["p2_energy_spread"] >= E_MAT_ABS
                                                     and r["p2_energy_spread_rel"] >= E_MAT_REL)
    r["p2_actions_variable_bounded"] = r["p2_actions_variable"] and r["P2_actions_hi"] < inf
    r["p2_actions_spread"] = r["P2_actions_hi"] - r["P2_actions_lo"] if r["P2_actions_hi"] < inf else None
    r["p2_recharges"] = r["P2_recharges_hi"] > TOL
    r["p2_necessary_recharges"] = r["P2_recharges_lo"] > TOL
    # the discounted metric (reporting gamma) over P2's set
    r["p2_disc_variable"] = not r["P2_discounted_fixed"]
    r["p2_disc_inf_zero"] = r["P2_discounted_lo"] <= TOL
    r["p2_disc_inf_unattained"] = not r["P2_discounted_lo_att"]
    # lexicographic probe over P2's min-energy face: can min energy and min actions be reached together?
    r["p2_energy_actions_gap"] = max(0.0, r["P2_minE_actions_min"] - r["P2_actions_lo"])
    r["p2_energy_actions_tradeoff"] = r["p2_energy_actions_gap"] > TOL * max(1.0, r["P2_actions_lo"])
    r["all_certain"] = all(r[f"{k}_{m}_certain"] for k in SETS for m in METRICS)


FLAGS_P2 = ["p2_success_below_one", "p2_energy_variable", "p2_energy_spread_material", "p2_actions_variable",
            "p2_recharges_variable", "p2_energy_unbounded", "p2_actions_unbounded", "p2_recharges_unbounded",
            "p2_all_unbounded", "p2_bounded", "p2_energy_cycle_exists", "p2_energy_unbounded_by_energy_cycle",
            "p2_only_free_loops", "p2_recharges", "p2_necessary_recharges", "p2_disc_variable",
            "p2_disc_inf_zero", "p2_disc_inf_unattained", "p2_energy_actions_tradeoff", "all_certain"]
FLAGS = FLAGS_P1   # the planner of this run (set by main)


def frequencies(rows: list[dict]) -> list[dict]:
    out = []
    keys = ([("all", "all")] + [(f, "all") for f in FAMILIES] + [("all", b) for b in BATTERIES]
            + [(f, b) for f in FAMILIES for b in BATTERIES])
    for fam, bat in keys:
        sub = [r for r in rows if fam in ("all", r["family"]) and bat in ("all", r["battery"])]
        comp = [r for r in sub if r["status"] == "comparative"]
        row = {"family": fam, "battery": bat, "scenarios": len(sub),
               **{s: sum(r["status"] == s for r in sub) for s in STATUSES}}
        for f in FLAGS:
            k = sum(bool(r[f]) for r in comp)
            row[f] = k
            row[f + "_pct"] = round(100 * k / len(comp), 2) if comp else None
            row[f + "_formulas"] = len({r["formula"] for r in comp if r[f]})
        out.append(row)
    return out


def _q(vals: list[float], p: float) -> float:
    vals = sorted(vals)
    return vals[min(len(vals) - 1, max(0, int(math.ceil(p * len(vals))) - 1))]


DIST_P1 = [("p1_energy_spread", "p1_energy_variable"), ("p1_energy_spread_rel", "p1_energy_variable"),
           ("p1_success_spread", "p1_success_variable"), ("p1_actions_spread", "p1_actions_variable"),
           ("p1_energy_actions_gap", "p1_energy_actions_tradeoff"),
           ("p1_energy_success_gap", "p1_energy_success_tradeoff"),
           ("V_star", None), ("P1_success_hi", None), ("P1_actions_hi", None), ("P1_energy_hi", None)]
DIST_P2 = [("p2_energy_spread", "p2_energy_variable_bounded"), ("p2_energy_spread_rel", "p2_energy_variable_bounded"),
           ("p2_actions_spread", "p2_actions_variable_bounded"),
           ("p2_energy_actions_gap", "p2_energy_actions_tradeoff"),
           ("V2", None), ("V2_lp_gap", None), ("P2_energy_lo", None), ("P2_actions_lo", None),
           ("P2_recharges_lo", "p2_necessary_recharges")]
DIST = DIST_P1   # the planner of this run (set by main)


def distributions(rows: list[dict]) -> list[dict]:
    comp = [r for r in rows if r["status"] == "comparative"]
    out = []
    for fam in ("all",) + FAMILIES:
        for key, cond in DIST:
            vals = [r[key] for r in comp if fam in ("all", r["family"]) and (cond is None or r[cond])]
            if vals:
                out.append({"family": fam, "quantity": key, "condition": cond or "all", "n": len(vals),
                            "min": min(vals), "median": statistics.median(vals), "p90": _q(vals, 0.9),
                            "max": max(vals), "mean": statistics.mean(vals)})
    return out


# ------------------------------------------------------------------ representatives
CATEGORIES_P1 = {
    "energy_spread": ("p1_energy_spread_material", lambda r: r["p1_energy_spread_rel"]),
    "success_spread": ("p1_success_variable", lambda r: r["p1_success_spread"]),
    "energy_vs_actions": ("p1_energy_actions_tradeoff", lambda r: r["p1_energy_actions_gap"]),
    "energy_vs_success": ("p1_energy_success_tradeoff", lambda r: r["p1_energy_success_gap"]),
    "necessary_recharges": ("p1_necessary_recharges", lambda r: r["P1_recharges_lo"]),
}
CATEGORIES_P2 = {
    "energy_unbounded_by_cycle": ("p2_energy_unbounded_by_energy_cycle", lambda r: r["P2_ec_energy_cycle"]),
    "only_free_loops": ("p2_only_free_loops", lambda r: r["P2_end_components"]),
    "bounded_energy_spread": ("p2_energy_variable_bounded", lambda r: r["p2_energy_spread_rel"]),
    "energy_vs_actions": ("p2_energy_actions_tradeoff", lambda r: r["p2_energy_actions_gap"]),
    "necessary_recharges": ("p2_necessary_recharges", lambda r: r["P2_recharges_lo"]),
}
CATEGORIES = CATEGORIES_P1   # the planner of this run (set by main)
SIMPLE = {f: i for i, f in enumerate(FAMILIES)}


def representatives(rows: list[dict]) -> list[dict]:
    comp = [r for r in rows if r["status"] == "comparative"]
    out = []
    for cat, (flag, score) in CATEGORIES.items():
        rob = Counter((r["formula"], r["location"]) for r in comp if r[flag])
        for fam in ("all",) + FAMILIES:
            cand = sorted((r for r in comp if r[flag] and fam in ("all", r["family"])),
                          key=lambda r: (-rob[(r["formula"], r["location"])], -score(r), SIMPLE[r["family"]],
                                         r["product_states"], r["formula"], r["location"], -r["battery"]))
            seen = set()
            for r in cand:
                if (r["formula"], r["location"]) in seen:
                    continue
                seen.add((r["formula"], r["location"]))
                out.append({"category": cat, "scope": fam, "rank": len(seen), "score": score(r),
                            "batteries_with_flag": rob[(r["formula"], r["location"])],
                            **{k: r[k] for k in ("family", "formula", "location", "battery")},
                            **{f"{k}_{m}": r[f"{k}_{m}"] for k in SETS for m in METRICS}})
                if len(seen) == (5 if fam == "all" else 1):
                    break
    return out


def table(r: dict) -> list[str]:
    lines = ["| set | " + " | ".join(METRICS) + " |", "|---|" + "---|" * len(METRICS)]
    lines += [f"| {k} | " + " | ".join(r[f"{k}_{m}"] for m in METRICS) + " |" for k in SETS]
    return lines


def summary_md(rows, freq, dists, reps, elapsed, workers, args) -> str:
    comp = [r for r in rows if r["status"] == "comparative"]
    L = [f"# Optimal policy-set search ({SETS[0]}, reward-based formulation): {Path(args.config).name}, "
         f"gamma {args.gamma}", "",
         f"{len(rows)} scenarios ({len({r['formula'] for r in rows})} formulas x 9 locations x batteries "
         f"{list(BATTERIES)}); exact ranges over all optimal stationary randomized policies; "
         f"{elapsed:.0f} s on {workers} workers. Notation: single value = fixed; [a, b] attained; "
         "(a = infimum not attained; ∞) = unbounded.", "", "## Status", "",
         "| family | scenarios | " + " | ".join(STATUSES) + " |", "|---" * (len(STATUSES) + 2) + "|"]
    L += [f"| {f['family']} | {f['scenarios']} | " + " | ".join(str(f[s]) for s in STATUSES) + " |"
          for f in freq if f["battery"] == "all"]
    errs = Counter(r["error"].split(":")[0] + ": " + r["error"].split(":")[1][:80] for r in rows
                   if r["status"] == "error")
    L += ["", f"Errors: {sum(errs.values())}" + ("".join(f"\n- {n} x {e}" for e, n in errs.most_common()) if errs
                                                 else " (every consistency check passed)"),
          f"Mask separation (no possible false optimal action): {sum(r['all_certain'] for r in comp)} of "
          f"{len(comp)} comparative scenarios.", ""]
    groups = GROUPS[SETS[0]]
    for title, cols in groups:
        L += [f"## {title} (% of comparative scenarios)", "",
              "| family | battery | n | " + " | ".join(cols) + " |", "|---" * (len(cols) + 3) + "|"]
        L += [f"| {f['family']} | {f['battery']} | {f['comparative']} | "
              + " | ".join(f"{f[c + '_pct']}%" if f[c + "_pct"] is not None else "-" for c in cols) + " |"
              for f in freq]
        L.append("")
    L += ["## Distributions", "", "| family | quantity | condition | n | min | median | p90 | max |",
          "|---|---|---|---|---|---|---|---|"]
    L += [f"| {d['family']} | {d['quantity']} | {d['condition']} | {d['n']} | {d['min']:.4g} | "
          f"{d['median']:.4g} | {d['p90']:.4g} | {d['max']:.4g} |" for d in dists]
    L += ["", "## Representative scenarios", ""]
    by_key = {(r["formula"], r["location"], r["battery"]): r for r in comp}
    for rep in reps:
        if rep["scope"] == "all" and rep["rank"] <= 2:
            r = by_key[(rep["formula"], rep["location"], rep["battery"])]
            L += [f"### {rep['category']} #{rep['rank']}: `{rep['formula']}` from ({rep['location']}, "
                  f"{rep['battery']}) — flag at {rep['batteries_with_flag']}/4 batteries", ""] + table(r) + [""]
    return "\n".join(L) + "\n"


GROUPS = {
    "P1": [("P1: variability within the optimal set", ["p1_success_variable", "p1_energy_variable",
                                                         "p1_energy_spread_material", "p1_actions_variable",
                                                         "p1_recharges_variable"]),
           ("P1: lexicographic trade-offs", ["p1_energy_actions_tradeoff", "p1_energy_success_tradeoff"]),
           ("P1: recharges, risk and boundedness", ["p1_recharges", "p1_necessary_recharges",
                                                     "p1_success_below_one", "p1_bounded"])],
    "P2": [("P2: variability within the optimal set", ["p2_energy_variable", "p2_energy_spread_material",
                                                         "p2_actions_variable", "p2_recharges_variable"]),
           ("P2: unboundedness and cycles", ["p2_energy_unbounded", "p2_actions_unbounded",
                                             "p2_recharges_unbounded", "p2_all_unbounded", "p2_bounded",
                                             "p2_energy_cycle_exists", "p2_energy_unbounded_by_energy_cycle",
                                             "p2_only_free_loops"]),
           ("P2: recharges, risk, discounting and trade-offs", ["p2_recharges", "p2_necessary_recharges",
                                                                 "p2_success_below_one", "p2_disc_inf_zero",
                                                                 "p2_disc_inf_unattained",
                                                                 "p2_energy_actions_tradeoff"])],
}
SPECS = {"P1": (add_flags_p1, FLAGS_P1, DIST_P1, CATEGORIES_P1),
         "P2": (add_flags_p2, FLAGS_P2, DIST_P2, CATEGORIES_P2)}


def main() -> None:
    global SETS, FLAGS, DIST, CATEGORIES
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--planner", choices=tuple(SPECS), default="P1")
    ap.add_argument("--config", default=str(ROOT / "configs" / "grid_onediag.yaml"))
    ap.add_argument("--gamma", type=float, default=0.95, help="discount (P1) / reporting discount (P2)")
    ap.add_argument("--pilot", action="store_true")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    ap.add_argument("--out", default=None,
                    help="default evaluations/planners/<planner>/exp2_scenario_analysis/raw_search")
    args = ap.parse_args()
    SETS = (args.planner,)
    add_flags, FLAGS, DIST, CATEGORIES = SPECS[args.planner]
    if args.out is None:
        args.out = str(ROOT / "evaluations" / "planners" / args.planner / "exp2_scenario_analysis" / "raw_search")

    from robot_env import load_config

    rooms = [r.name for r in load_config(args.config).rooms]
    jobs = [(f, formula, lab, args.config, args.gamma, loc, args.planner)
            for f, formula, lab in missions(rooms, args.pilot) for loc in rooms]
    print(f"{len(jobs)} jobs ({len(jobs) * len(BATTERIES)} scenarios) on {args.workers} workers", flush=True)
    t0 = time.perf_counter()
    done: dict[int, list[dict]] = {}
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futures = {ex.submit(run_job, job): i for i, job in enumerate(jobs)}
        for k, fut in enumerate(as_completed(futures), 1):
            done[futures[fut]] = fut.result()
            if k % max(1, len(jobs) // 100) == 0 or k == len(jobs):
                job = jobs[futures[fut]]
                progress(k, len(jobs), time.perf_counter() - t0, f"{job[1]} from {job[5]}")
    rows = [r for i in range(len(jobs)) for r in done[i]]
    elapsed = time.perf_counter() - t0
    for r in rows:
        if r["status"] == "comparative":
            add_flags(r)
    freq, dists, reps = frequencies(rows), distributions(rows), representatives(rows)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "scenarios.csv", rows)
    write_csv(out / "frequencies.csv", freq)
    write_csv(out / "distributions.csv", dists)
    write_csv(out / "representatives.csv", reps)
    (out / "summary.md").write_text(summary_md(rows, freq, dists, reps, elapsed, args.workers, args),
                                    encoding="utf-8")
    secs = [r["seconds"] for r in rows if r["status"] == "comparative"]
    print(f"{len(rows)} scenarios in {elapsed:.1f} s; comparative mean {statistics.mean(secs):.2f} s, "
          f"max {max(secs):.2f} s; errors {sum(r['status'] == 'error' for r in rows)}; wrote {out}", flush=True)


if __name__ == "__main__":
    main()
