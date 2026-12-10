"""Scenario search over optimal POLICY SETS (exact ranges; no Monte Carlo).

    python scripts/explore_policy_sets.py                  # full search (8,820 scenarios)
    python scripts/explore_policy_sets.py --pilot          # one formula per family
    python scripts/explore_policy_sets.py --workers 8

Same scenario space as explore_scenarios.py (245 formulas of five families x 9
initial locations x batteries 25/50/75/100 on --config, discount --gamma).
For every feasible scenario robot_env.policy_sets.analyze_policy_sets computes,
for P1-P4's full sets of optimal stationary randomized policies, the ranges of
success probability, discounted reachability, expected energy, actions and
recharges, distinguishing attained bounds, unattained infima / suprema and
unbounded quantities (with the end components responsible), and runs its
mathematical consistency checks (a failure is recorded as an error).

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

SETS = ("P1", "P2", "P3", "P4")
METRICS = ("success", "discounted", "energy", "actions", "recharges")
TOL = 1e-9
E_MAT_ABS, E_MAT_REL = 1.0, 0.02
STATUSES = ["comparative", "initially_satisfied", "initially_violated", "infeasible", "error"]


def ec_kind(ec, capacity: int) -> str:
    if (len(ec.states) == 1 and all(str(a) == "recharge" for _, a in ec.pairs)
            and ec.states[0].s.battery == capacity):
        return "free_self_loop"
    return "energy_cycle" if ec.positive_energy else "zero_energy"


def run_job(job) -> list[dict]:
    family, formula, label, config, gamma, loc = job
    from robot_env import RobotMDP, State, load_config
    from robot_env.mission import FAIL_TRAP
    from robot_env.planning import plan
    from robot_env.policy_sets import analyze_policy_sets
    from robot_env.reachability_planning import plan_reachability_product

    mdp = RobotMDP(load_config(config))
    p1 = plan(formula, mdp, gamma)
    p2 = plan_reachability_product(p1.product, _compiled=p1._c)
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
                sets = analyze_policy_sets(p1, p2, State(loc, b), gamma)
                row["status"] = "comparative"
                for k, s in sets.items():
                    kinds = Counter(ec_kind(ec, mdp.capacity) for ec in s.end_components)
                    row.update({f"{k}_mask_separated": s.mask.separated,
                                f"{k}_mask_min_excluded_gap": s.mask.min_excluded_gap,
                                f"{k}_mask_max_included_deficit": s.mask.max_included_deficit,
                                f"{k}_region_states": s.region_states,
                                f"{k}_end_components": len(s.end_components),
                                **{f"{k}_ec_{kind}": kinds.get(kind, 0)
                                   for kind in ("free_self_loop", "zero_energy", "energy_cycle")}})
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


# ------------------------------------------------------------------ flags
def add_flags(r: dict) -> None:
    v2 = r["P2_success_lo"]
    r["V2"] = v2
    r["p1_success_gap_guaranteed"] = v2 - r["P1_success_hi"]   # every P1 policy loses at least this
    r["p1_success_gap_worst"] = v2 - r["P1_success_lo"]        # some P1 policy loses this much
    r["p1_success_all_lower"] = r["p1_success_gap_guaranteed"] > TOL
    r["p1_success_some_lower"] = r["p1_success_gap_worst"] > TOL and not r["p1_success_all_lower"]
    r["p1_success_never_lower"] = not (r["p1_success_all_lower"] or r["p1_success_some_lower"])
    r["p1_fewer_actions"] = r["P1_actions_hi"] < r["P2_actions_lo"] - TOL  # every P1 policy is faster than any P2 one
    r["p1_tradeoff"] = r["p1_success_all_lower"] and r["p1_fewer_actions"]
    r["p1_energy_variable"] = not r["P1_energy_fixed"]
    r["p4_saving"] = r["P1_energy_hi"] - r["P4_energy_lo"]
    r["p4_saving_rel"] = r["p4_saving"] / r["P1_energy_hi"] if r["P1_energy_hi"] > 0 else 0.0
    r["p4_saving_material"] = r["p4_saving"] >= E_MAT_ABS and r["p4_saving_rel"] >= E_MAT_REL
    r["p1_actions_variable"] = not r["P1_actions_fixed"]
    r["p1_recharges_variable"] = not r["P1_recharges_fixed"]
    for m in ("energy", "actions", "recharges"):
        r[f"p2_{m}_unbounded"] = r[f"P2_{m}_unbounded"]
        r[f"p3_{m}_unbounded"] = r[f"P3_{m}_unbounded"]
    r["p2_energy_variable"] = not r["P2_energy_fixed"]
    r["p2_all_unbounded"] = all(r[f"P2_{m}_unbounded"] for m in ("energy", "actions", "recharges"))
    r["p3_removes_energy_variability"] = r["p2_energy_variable"]  # P3's energy is fixed by definition
    r["p3_keeps_unbounded"] = r["p3_removes_energy_variability"] and (r["P3_actions_unbounded"]
                                                                      or r["P3_recharges_unbounded"])
    r["p3_fully_determined"] = all(r[f"P3_{m}_fixed"] for m in METRICS)
    r["p3_unbounded_only_free_self_loop"] = (r["P3_actions_unbounded"]
                                             and r["P3_actions_mechanism"] == "free_self_loop")
    r["p2_energy_unbounded_by_energy_cycle"] = "energy_cycle" in r["P2_energy_mechanism"]
    r["p2_disc_inf_zero"] = r["P2_discounted_lo"] <= TOL
    r["p2_disc_inf_unattained"] = not r["P2_discounted_lo_att"]
    r["p3_disc_inf_unattained"] = not r["P3_discounted_lo_att"]
    r["p2_necessary_recharges"] = r["P2_recharges_lo"] > TOL
    r["p1_recharges"] = r["P1_recharges_hi"] > TOL
    r["all_differences"] = r["p1_success_all_lower"] and r["p1_energy_variable"] and r["p2_energy_variable"]
    r["all_certain"] = all(r[f"{k}_{m}_certain"] for k in SETS for m in METRICS)


FLAGS = ["p1_success_all_lower", "p1_success_some_lower", "p1_success_never_lower", "p1_tradeoff",
         "p1_energy_variable", "p4_saving_material", "p1_actions_variable", "p1_recharges_variable",
         "p2_energy_unbounded", "p2_actions_unbounded", "p2_recharges_unbounded", "p2_all_unbounded",
         "p2_energy_unbounded_by_energy_cycle", "p3_removes_energy_variability", "p3_keeps_unbounded",
         "p3_actions_unbounded", "p3_recharges_unbounded", "p3_unbounded_only_free_self_loop",
         "p3_fully_determined", "p2_disc_inf_zero", "p2_disc_inf_unattained", "p3_disc_inf_unattained",
         "p2_necessary_recharges", "p1_recharges", "all_differences", "all_certain"]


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


DIST = [("p1_success_gap_guaranteed", "p1_success_all_lower"), ("p1_success_gap_worst", "p1_success_some_lower"),
        ("p4_saving", "p1_energy_variable"), ("p4_saving_rel", "p1_energy_variable"),
        ("P2_actions_lo", None), ("P1_actions_hi", None), ("P2_recharges_lo", None),
        ("P2_energy_lo", None), ("P1_energy_hi", None)]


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
CATEGORIES = {
    "success_sacrifice": ("p1_tradeoff", lambda r: r["p1_success_gap_guaranteed"]),
    "p4_energy_saving": ("p4_saving_material", lambda r: r["p4_saving_rel"]),
    "p3_resolves_p2": ("p3_fully_determined", lambda r: float(r["p2_energy_unbounded"])),
    "p3_free_recharge_only": ("p3_unbounded_only_free_self_loop", lambda r: float(r["p2_energy_unbounded"])),
    "necessary_recharges": ("p2_necessary_recharges", lambda r: r["P2_recharges_lo"]),
    "all_differences": ("all_differences", lambda r: min(r["p1_success_gap_guaranteed"] / 0.03,
                                                          r["p4_saving_rel"] / 0.2)),
}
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
    L = [f"# Optimal policy-set search: {Path(args.config).name}, gamma {args.gamma}", "",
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
    groups = [("P1 vs P2: success", ["p1_success_all_lower", "p1_success_some_lower", "p1_success_never_lower",
                                     "p1_tradeoff"]),
              ("P1 / P4: energy", ["p1_energy_variable", "p4_saving_material", "p1_actions_variable",
                                   "p1_recharges_variable", "p1_recharges"]),
              ("P2: unboundedness", ["p2_energy_unbounded", "p2_actions_unbounded", "p2_recharges_unbounded",
                                     "p2_all_unbounded", "p2_energy_unbounded_by_energy_cycle",
                                     "p2_necessary_recharges"]),
              ("P3", ["p3_removes_energy_variability", "p3_keeps_unbounded", "p3_actions_unbounded",
                      "p3_recharges_unbounded", "p3_unbounded_only_free_self_loop", "p3_fully_determined"]),
              ("Discounted reachability", ["p2_disc_inf_zero", "p2_disc_inf_unattained", "p3_disc_inf_unattained"]),
              ("Combined", ["all_differences"])]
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


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(ROOT / "configs" / "grid_onediag.yaml"))
    ap.add_argument("--gamma", type=float, default=0.95)
    ap.add_argument("--pilot", action="store_true")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    ap.add_argument("--out", default=str(ROOT / "evaluations" / "policy_set_search" / "grid_onediag_g0.95"))
    args = ap.parse_args()

    from robot_env import load_config

    rooms = [r.name for r in load_config(args.config).rooms]
    jobs = [(f, formula, lab, args.config, args.gamma, loc)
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
