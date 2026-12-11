"""Exact scenario search over mission families, initial locations and batteries.

    python scripts/explore_scenarios.py                       # full search
    python scripts/explore_scenarios.py --pilot --out <dir>   # one formula per family
    python scripts/explore_scenarios.py --workers 8

For every (formula, initial location, initial battery) the four planners are
run (P1 and P4 with planning discount --gamma) and each is represented by one
deterministic policy chosen by the worst-case energy selection
(energy_selection.py: P1 and P2 the largest expected energy among their optimal
policies, P3 and P4 their own). The four policies are analyzed EXACTLY
(policy_analysis.analyze, reporting discount --gamma); no Monte Carlo.

Mission families (rooms of the map; X != Y):
    single      F at_X
    ordered     F(at_X & F at_Y)
    unordered   F at_X & F at_Y              (unordered pairs)
    delivery    F(at_X & F(at_Y & F at_CH))  (X, Y != CH)
    restricted  !at_X U at_Y

Scenarios that are initially satisfied, initially violated (DFA trap) or
infeasible (success unreachable) are counted separately and excluded from the
comparative statistics. Trade-off flags, strict (numerical tolerance) and
material (success gap >= 0.01, energy saving >= 1 unit and >= 2%, action
difference >= 0.5):
    p1_p2   P2 succeeds more often than P1 and needs more expected actions
    p1_p4   P1's worst-case energy exceeds P4's (equal discounted reachability)
    p2_p3   P2's worst-case energy exceeds P3's (equal success probability)
    all3    the three at once
Recharge flags: planners differ in expected recharges; a planner's recharge
count changes with the initial battery (same formula and location); and the
P3 free-recharge indicator (P3 recharges more than P2 and takes more actions
although a step-optimal policy has P3's energy).

Outputs (in --out): scenarios.csv (one row per scenario), frequencies.csv,
representatives.csv, summary.md. The planners and the map are not modified.
"""

from __future__ import annotations

import os

# One BLAS thread per worker process: the dense linear solves of P1/P4 would
# otherwise start one thread per core in every worker and oversubscribe the CPU.
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import csv
import math
import statistics
import sys
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

FAMILIES = ("single", "ordered", "unordered", "delivery", "restricted")
BATTERIES = (25, 50, 75, 100)
PLANNERS = ("P1", "P2", "P3", "P4")
P_TOL, E_RTOL, A_TOL = 1e-6, 1e-6, 1e-6           # strict
P_MAT, E_MAT_ABS, E_MAT_REL, A_MAT = 0.01, 1.0, 0.02, 0.5   # material
METRICS = ("success", "discounted", "actions", "energy", "recharges")


def missions(rooms: list[str], pilot: bool) -> list[tuple[str, str, str]]:
    """(family, formula, rooms label)."""
    out = []
    for x in rooms:
        out.append(("single", f"F at_{x}", x))
    for x in rooms:
        for y in rooms:
            if x != y:
                out.append(("ordered", f"F(at_{x} & F at_{y})", f"{x}>{y}"))
    for i, x in enumerate(rooms):
        for y in rooms[i + 1:]:
            out.append(("unordered", f"F at_{x} & F at_{y}", f"{x}+{y}"))
    for x in rooms:
        for y in rooms:
            if x != y and "CH" not in (x, y):
                out.append(("delivery", f"F(at_{x} & F(at_{y} & F at_CH))", f"{x}>{y}>CH"))
    for x in rooms:
        for y in rooms:
            if x != y:
                out.append(("restricted", f"!at_{x} U at_{y}", f"!{x}U{y}"))
    if pilot:
        keep = {"F at_CH2", "F(at_A & F at_CH2)", "F at_A & F at_CH2", "F(at_A & F(at_CH2 & F at_CH))",
                "!at_CH U at_CH2"}
        out = [m for m in out if m[1] in keep]
    return out


def run_formula(job: tuple[str, str, str, str, float, list[str]]) -> list[dict]:
    """All batteries of one (formula, initial location); `rooms` = [location]."""
    family, formula, label, config, gamma, rooms = job
    from robot_env import RobotMDP, State, load_config
    from robot_env.planners.p4_energy_discounted_reachability import plan_energy_from
    from robot_env.energy_selection import select_worst_case_energy
    from robot_env.formal.mission import FAIL_TRAP
    from robot_env.planners.p1_discounted_reachability import plan
    from robot_env.analysis.exact_metrics import analyze
    from robot_env.planners.p3_energy_undiscounted_reachability import plan_reachability_energy_from
    from robot_env.planners.p2_undiscounted_reachability import plan_product as plan_reachability_product

    t0 = time.perf_counter()
    mdp = RobotMDP(load_config(config))
    p1 = plan(formula, mdp, gamma)
    p2 = plan_reachability_product(p1.product, _compiled=p1._c)
    base = {"family": family, "formula": formula, "rooms": label, "dfa_states": p1.dfa.num_states,
            "product_states": p1.product.num_states}
    rows = []
    for loc in rooms:
        for b in BATTERIES:
            t = time.perf_counter()
            s = State(loc, b)
            x0 = p1.lift(s)
            row = {**base, "location": loc, "battery": b}
            if p1.is_success(x0):
                row["status"] = "initially_satisfied"
            elif p1.is_terminal(x0) and p1.failure_reason(x0) == FAIL_TRAP:
                row["status"] = "initially_violated"
            elif not p1.is_feasible(x0):
                row["status"] = "infeasible"
            else:
                try:
                    plans = {"P1": p1, "P2": p2, "P3": plan_reachability_energy_from(p2, s),
                             "P4": plan_energy_from(p1, s)}
                    row["status"] = "comparative"
                    for n, p in plans.items():
                        sel = select_worst_case_energy(p, s)
                        a = analyze(sel.policy, s, gamma)
                        row.update({
                            f"{n}_first_action": str(sel.policy.action(x0)),
                            f"{n}_terminates": a.terminates,
                            f"{n}_success": a.success_probability,
                            f"{n}_discounted": a.discounted_value,
                            f"{n}_actions": a.expected_actions,
                            f"{n}_energy": a.expected_energy,
                            f"{n}_recharges": a.expected_recharges,
                            f"{n}_own_energy": sel.base_energy,
                            f"{n}_energy_min": sel.energy_min,
                            f"{n}_energy_max": sel.energy_max,
                        })
                except Exception as exc:  # recorded, never hidden
                    row["status"] = "error"
                    row["error"] = f"{type(exc).__name__}: {exc}"
            row["seconds"] = time.perf_counter() - t
            rows.append(row)
    rows[0]["formula_seconds"] = time.perf_counter() - t0
    return rows


# ------------------------------------------------------------------ flags
def e_gt(a: float, b: float) -> bool:
    return a > b + E_RTOL * max(1.0, abs(a), abs(b))


def e_mat(a: float, b: float) -> bool:
    return a - b >= E_MAT_ABS and a - b >= E_MAT_REL * a


def add_flags(r: dict) -> None:
    S = {n: r[f"{n}_success"] for n in PLANNERS}
    T = {n: r[f"{n}_actions"] for n in PLANNERS}
    C = {n: r[f"{n}_energy"] for n in PLANNERS}
    R = {n: r[f"{n}_recharges"] for n in PLANNERS}
    r["d_success_p2_p1"] = S["P2"] - S["P1"]
    r["d_actions_p2_p1"] = T["P2"] - T["P1"]
    r["saving_p1_p4"] = C["P1"] - C["P4"]
    r["saving_p2_p3"] = C["P2"] - C["P3"]
    r["rel_saving_p1_p4"] = r["saving_p1_p4"] / C["P1"] if C["P1"] > 0 else 0.0
    r["rel_saving_p2_p3"] = r["saving_p2_p3"] / C["P2"] if C["P2"] > 0 else 0.0
    r["d_actions_p3_p2"] = T["P3"] - T["P2"]
    r["flag_p1_p2"] = S["P2"] > S["P1"] + P_TOL and T["P2"] > T["P1"] + A_TOL
    r["flag_p1_p2_success_only"] = S["P2"] > S["P1"] + P_TOL and not T["P2"] > T["P1"] + A_TOL
    r["flag_p1_p4"] = e_gt(C["P1"], C["P4"])
    r["flag_p2_p3"] = e_gt(C["P2"], C["P3"])
    r["flag_all3"] = r["flag_p1_p2"] and r["flag_p1_p4"] and r["flag_p2_p3"]
    r["mat_p1_p2"] = S["P2"] - S["P1"] >= P_MAT and T["P2"] - T["P1"] >= A_MAT
    r["mat_p1_p4"] = e_mat(C["P1"], C["P4"])
    r["mat_p2_p3"] = e_mat(C["P2"], C["P3"])
    r["mat_all3"] = r["mat_p1_p2"] and r["mat_p1_p4"] and r["mat_p2_p3"]
    r["any_recharge"] = any(v > A_TOL for v in R.values())
    r["recharge_differs"] = max(R.values()) - min(R.values()) > A_TOL
    r["recharge_differs_p1_p4"] = abs(R["P1"] - R["P4"]) > A_TOL
    r["recharge_differs_p2_p3"] = abs(R["P2"] - R["P3"]) > A_TOL
    r["recharge_differs_p1_p2"] = abs(R["P1"] - R["P2"]) > A_TOL
    r["p3_free_recharge"] = (R["P3"] > R["P2"] + A_TOL and T["P3"] > T["P2"] + A_TOL
                             and abs(C["P3"] - r["P2_energy_min"]) <= E_RTOL * max(1.0, C["P3"]))
    r["all_terminate"] = all(r[f"{n}_terminates"] for n in PLANNERS)
    r["checks_ok"] = (abs(S["P2"] - S["P3"]) <= 1e-9 and abs(r["P1_discounted"] - r["P4_discounted"]) <= 1e-6
                      and S["P2"] >= max(S.values()) - 1e-9 and not e_gt(C["P3"], C["P2"])
                      and not e_gt(C["P4"], C["P1"]))


def battery_flags(rows: list[dict]) -> None:
    """Per (formula, location): does a planner's recharge count / first action change with battery?"""
    groups = defaultdict(list)
    for r in rows:
        if r["status"] == "comparative":
            groups[(r["formula"], r["location"])].append(r)
    for g in groups.values():
        for n in PLANNERS:
            rs = {round(r[f"{n}_recharges"], 6) for r in g}
            fa = {r[f"{n}_first_action"] for r in g}
            for r in g:
                r[f"{n}_recharge_varies_with_battery"] = len(rs) > 1
                r[f"{n}_first_action_varies_with_battery"] = len(fa) > 1
        for r in g:
            r["battery_group_size"] = len(g)
            r["recharge_varies_with_battery"] = any(r[f"{n}_recharge_varies_with_battery"] for n in PLANNERS)


FLAG_COLS = ["flag_p1_p2", "mat_p1_p2", "flag_p1_p2_success_only", "flag_p1_p4", "mat_p1_p4", "flag_p2_p3",
             "mat_p2_p3", "flag_all3", "mat_all3", "any_recharge", "recharge_differs", "recharge_differs_p1_p2",
             "recharge_differs_p1_p4", "recharge_differs_p2_p3", "recharge_varies_with_battery",
             "p3_free_recharge"]
STATUSES = ["comparative", "initially_satisfied", "initially_violated", "infeasible", "error"]


def frequencies(rows: list[dict]) -> list[dict]:
    out = []
    keys = ([("all", "all")] + [(f, "all") for f in FAMILIES] + [("all", b) for b in BATTERIES]
            + [(f, b) for f in FAMILIES for b in BATTERIES])
    for fam, bat in keys:
        sub = [r for r in rows if fam in ("all", r["family"]) and bat in ("all", r["battery"])]
        comp = [r for r in sub if r["status"] == "comparative"]
        row = {"family": fam, "battery": bat, "scenarios": len(sub),
               **{s: sum(r["status"] == s for r in sub) for s in STATUSES}}
        for f in FLAG_COLS:
            k = sum(bool(r[f]) for r in comp)
            row[f] = k
            row[f + "_pct"] = round(100 * k / len(comp), 2) if comp else None
            row[f + "_formulas"] = len({r["formula"] for r in comp if r[f]})
        out.append(row)
    return out


def dist(vals: list[float]) -> str:
    if not vals:
        return "-"
    vals = sorted(vals)
    p90 = vals[min(len(vals) - 1, int(math.ceil(0.9 * len(vals))) - 1)]
    return f"median {statistics.median(vals):.4g}, p90 {p90:.4g}, max {vals[-1]:.4g} (n={len(vals)})"


def robustness(rows: list[dict], flag: str) -> dict:
    n = defaultdict(int)
    for r in rows:
        if r["status"] == "comparative" and r[flag]:
            n[(r["formula"], r["location"])] += 1
    return n


def representatives(rows: list[dict]) -> list[dict]:
    comp = [r for r in rows if r["status"] == "comparative"]
    simple = {f: i for i, f in enumerate(FAMILIES)}
    cats = {
        "p1_p2": ("mat_p1_p2", lambda r: r["d_success_p2_p1"]),
        "p1_p4": ("mat_p1_p4", lambda r: r["rel_saving_p1_p4"]),
        "p2_p3": ("mat_p2_p3", lambda r: r["rel_saving_p2_p3"]),
        "recharge": ("recharge_differs", lambda r: max(r[f"{n}_recharges"] for n in PLANNERS)
                     - min(r[f"{n}_recharges"] for n in PLANNERS)),
    }
    mx = {c: max((s(r) for r in comp if r[f]), default=1.0) or 1.0 for c, (f, s) in cats.items()}
    cats["all3"] = ("mat_all3", lambda r: min(r["d_success_p2_p1"] / mx["p1_p2"],
                                              r["rel_saving_p1_p4"] / mx["p1_p4"],
                                              r["rel_saving_p2_p3"] / mx["p2_p3"]))
    out = []
    for cat, (flag, score) in cats.items():
        rob = robustness(rows, flag)
        for fam in ("all",) + FAMILIES:
            cand = [r for r in comp if r[flag] and fam in ("all", r["family"])]
            cand.sort(key=lambda r: (-min(rob[(r["formula"], r["location"])], 4), -score(r),
                                     simple[r["family"]], r["product_states"], r["formula"], r["location"],
                                     -r["battery"]))
            seen = set()
            for r in cand:
                if (r["formula"], r["location"]) in seen:
                    continue
                seen.add((r["formula"], r["location"]))
                out.append({"category": cat, "scope": fam, "rank": len(seen), "score": score(r),
                            "batteries_with_flag": rob[(r["formula"], r["location"])],
                            **{k: r[k] for k in ("family", "formula", "location", "battery")},
                            **{f"{n}_{m}": r[f"{n}_{m}"] for n in PLANNERS for m in METRICS},
                            **{f"{n}_first_action": r[f"{n}_first_action"] for n in PLANNERS},
                            "P1_energy_min": r["P1_energy_min"], "P2_energy_min": r["P2_energy_min"]})
                if len(seen) == (5 if fam == "all" else 2):
                    break
    return out


def write_csv(path: Path, rows: list[dict]) -> None:
    cols: list[str] = []
    for r in rows:
        cols += [k for k in r if k not in cols]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in cols})


def summary_md(rows, freq, reps, elapsed, workers, args) -> str:
    comp = [r for r in rows if r["status"] == "comparative"]
    L = [f"# Scenario search: {Path(args.config).name}, gamma {args.gamma}", "",
         f"{len(rows)} scenarios ({len({r['formula'] for r in rows})} formulas x locations x batteries "
         f"{list(BATTERIES)}); exact analysis, worst-case energy selection; {elapsed:.0f} s on {workers} workers.",
         "", "## Status counts", "", "| family | scenarios | " + " | ".join(STATUSES) + " |",
         "|---" * (len(STATUSES) + 2) + "|"]
    for f in freq:
        if f["battery"] == "all":
            L.append(f"| {f['family']} | {f['scenarios']} | " + " | ".join(str(f[s]) for s in STATUSES) + " |")
    show = ["flag_p1_p2", "mat_p1_p2", "flag_p1_p4", "mat_p1_p4", "flag_p2_p3", "mat_p2_p3", "flag_all3",
            "mat_all3", "recharge_differs", "recharge_varies_with_battery", "p3_free_recharge"]
    L += ["", "## Flag frequencies (% of comparative scenarios; strict / material)", "",
          "| family | battery | comparative | " + " | ".join(show) + " |", "|---" * (len(show) + 3) + "|"]
    for f in freq:
        L.append(f"| {f['family']} | {f['battery']} | {f['comparative']} | "
                 + " | ".join(f"{f[c + '_pct']}% ({f[c + '_formulas']}f)" if f[c + "_pct"] is not None else "-"
                              for c in show) + " |")
    L += ["", "## Effect sizes (flagged scenarios, strict)", ""]
    for fam in ("all",) + FAMILIES:
        sub = [r for r in comp if fam in ("all", r["family"])]
        L.append(f"- **{fam}**: P2-P1 success gap {dist([r['d_success_p2_p1'] for r in sub if r['flag_p1_p2']])}; "
                 f"P2-P1 actions {dist([r['d_actions_p2_p1'] for r in sub if r['flag_p1_p2']])}; "
                 f"P1-P4 saving {dist([r['saving_p1_p4'] for r in sub if r['flag_p1_p4']])} "
                 f"(rel. {dist([r['rel_saving_p1_p4'] for r in sub if r['flag_p1_p4']])}); "
                 f"P2-P3 saving {dist([r['saving_p2_p3'] for r in sub if r['flag_p2_p3']])} "
                 f"(rel. {dist([r['rel_saving_p2_p3'] for r in sub if r['flag_p2_p3']])}); "
                 f"P3-P2 actions {dist([r['d_actions_p3_p2'] for r in sub if r['flag_p2_p3']])}")
    bad = [r for r in comp if not (r["all_terminate"] and r["checks_ok"])]
    L += ["", f"Consistency: {len(bad)} comparative scenarios fail a termination / ordering check.", "",
          "## Top representatives (scope all)", "",
          "| category | formula | start | batteries flagged | S1 S2 S3 S4 | T1 T2 T3 T4 | C1 C2 C3 C4 | R1 R2 R3 R4 |",
          "|---|---|---|---|---|---|---|---|"]
    for r in reps:
        if r["scope"] == "all":
            L.append(f"| {r['category']} | `{r['formula']}` | ({r['location']}, {r['battery']}) | "
                     f"{r['batteries_with_flag']} | "
                     + " | ".join(" ".join(f"{r[f'{n}_{m}']:.3g}" for n in PLANNERS)
                                  for m in ("success", "actions", "energy", "recharges")) + " |")
    return "\n".join(L) + "\n"


def progress(k: int, n: int, elapsed: float, last: str, width: int = 40) -> None:
    """One line per finished formula: bar, count, percentage, elapsed time, ETA."""
    fill = int(width * k / n)
    eta = elapsed / k * (n - k)
    print(f"[{'#' * fill}{'-' * (width - fill)}] {k}/{n} jobs ({100 * k / n:5.1f}%)  "
          f"elapsed {elapsed:6.0f} s  ETA {eta:6.0f} s  last: {last}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(ROOT / "configs" / "grid_onediag.yaml"))
    ap.add_argument("--gamma", type=float, default=0.95)
    ap.add_argument("--pilot", action="store_true", help="one formula per family")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    ap.add_argument("--out", default=str(ROOT / "evaluations" / "scenario_search" / "grid_onediag_g0.95"))
    args = ap.parse_args()

    from robot_env import load_config

    rooms = [r.name for r in load_config(args.config).rooms]
    # one job per (formula, initial location): P1 and P2 are recomputed per job
    # (about 0.4 s) to keep all workers busy
    jobs = [(f, formula, lab, args.config, args.gamma, [loc])
            for f, formula, lab in missions(rooms, args.pilot) for loc in rooms]
    t0 = time.perf_counter()
    rows: list[dict] = []
    done: dict[int, list[dict]] = {}
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futures = {ex.submit(run_formula, job): i for i, job in enumerate(jobs)}
        for k, fut in enumerate(as_completed(futures), 1):
            done[futures[fut]] = fut.result()
            if k % max(1, len(jobs) // 100) == 0 or k == len(jobs):  # about every 1%
                job = jobs[futures[fut]]
                progress(k, len(jobs), time.perf_counter() - t0, f"{job[1]} from {job[5][0]}")
    rows = [r for i in range(len(jobs)) for r in done[i]]  # deterministic order
    elapsed = time.perf_counter() - t0
    for r in rows:
        if r["status"] == "comparative":
            add_flags(r)
    battery_flags(rows)
    freq = frequencies(rows)
    reps = representatives(rows)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "scenarios.csv", rows)
    write_csv(out / "frequencies.csv", freq)
    write_csv(out / "representatives.csv", reps)
    (out / "summary.md").write_text(summary_md(rows, freq, reps, elapsed, args.workers, args), encoding="utf-8")
    secs = [r["seconds"] for r in rows if r["status"] == "comparative"]
    print(f"{len(rows)} scenarios in {elapsed:.1f} s; comparative scenario mean {statistics.mean(secs):.3f} s, "
          f"max {max(secs):.3f} s; wrote {out}")


if __name__ == "__main__":
    main()
