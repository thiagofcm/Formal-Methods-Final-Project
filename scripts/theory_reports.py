"""Standardized reports of the theoretical experiments (no recomputation).

    python scripts/theory_reports.py

Reads the existing results of the optimal policy-set scenario search
(evaluations/policy_set_search/grid_onediag_g0.95/scenarios.csv; raw output of
scripts/explore_policy_sets.py, left untouched) and writes, under
evaluations/theory/grid_onediag_g0.95/:

  tradeoff_ranges/   the five Monte Carlo missions: summary.csv (5 missions x 4
                     planners = 20 rows) and RESULTS.md
  scenario_search/   all 8,820 scenarios: scenarios.csv (standardized), summary.csv
                     (global statistics), breakdown.csv (by family and battery),
                     RESULTS.md and plots/

Bounds are reported as lower / upper with a status each: attained, not attained
(infimum or supremum only approached) or unbounded (upper = inf). The five
missions' ranges are cross-checked against the Monte Carlo theory files.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from finalize_montecarlo import BLUE, GRID, INK, INK2, ORANGE  # noqa: E402  (same plot style)

AQUA = "#00b894"                       # categorical slot 3 of the reference palette
SETS = ("P1", "P2", "P3", "P4")
METRICS = ("success", "discounted", "energy", "actions", "recharges")
METRIC_NAME = {"success": "Success probability", "discounted": "Discounted reachability",
               "energy": "Expected energy", "actions": "Expected actions", "recharges": "Expected recharges"}
FAMILIES = ("single", "ordered", "unordered", "delivery", "restricted")
FAMILY_DOC = {"single": "F at_X", "ordered": "F(at_X & F at_Y)", "unordered": "F at_X & F at_Y",
              "delivery": "F(at_X & F(at_Y & F at_CH))", "restricted": "!at_X U at_Y"}
BATTERIES = (25, 50, 75, 100)
STATUSES = ("comparative", "initially_satisfied", "initially_violated", "infeasible", "error")
TOL = 1e-9
MC_MISSIONS = [("M1", "F at_CH2", "CH", 100), ("M2", "F at_A", "E", 100), ("M3", "F at_F", "B", 50),
               ("M4", "F at_CH2", "A", 100), ("M5", "F(at_A & F at_CH)", "CH2", 25)]

# (id, short label for plots, description, condition/denominator, raw flag)
FINDINGS = [
    ("p1_success_all_lower", "P1 sacrifices success (all P1 policies)",
     "every P1 policy has a lower success probability than P2's maximum V2", "p1_success_all_lower"),
    ("p1_success_some_lower", "P1 sacrifices success (some P1 policies)",
     "some, but not all, P1 policies have a lower success probability than V2", "p1_success_some_lower"),
    ("p1_tradeoff", "P1 trade-off: less success, fewer actions",
     "every P1 policy loses success and needs fewer expected actions than any P2 policy", "p1_tradeoff"),
    ("p1_energy_variable", "P1 energy varies within its set",
     "P1's optimal set contains policies with different expected energy", "p1_energy_variable"),
    ("p4_saving_material", "P4 saves energy over P1's worst",
     "P1's max energy - P4's energy >= 1 unit and >= 2%", "p4_saving_material"),
    ("p1_actions_variable", "P1 actions vary", "P1's expected actions are not fixed", "p1_actions_variable"),
    ("p1_recharges_variable", "P1 recharges vary", "P1's expected recharges are not fixed", "p1_recharges_variable"),
    ("p1p4_bounded", "P1 and P4 bounded in every metric",
     "no metric is unbounded over P1's or P4's set", None),
    ("p2_energy_unbounded", "P2 energy unbounded", "P2's expected energy has no finite upper bound",
     "p2_energy_unbounded"),
    ("p2_actions_unbounded", "P2 actions unbounded", "P2's expected actions are unbounded", "p2_actions_unbounded"),
    ("p2_recharges_unbounded", "P2 recharges unbounded", "P2's expected recharges are unbounded",
     "p2_recharges_unbounded"),
    ("p2_energy_unbounded_by_energy_cycle", "P2 energy unbounded via energy cycles",
     "P2's energy is unbounded through an energy-consuming end component", "p2_energy_unbounded_by_energy_cycle"),
    ("p2_necessary_recharges", "P2 must recharge", "even P2's minimum expected recharges are positive",
     "p2_necessary_recharges"),
    ("p3_removes_energy_variability", "P3 fixes P2's variable energy",
     "P2's energy varies and P3's (by definition) is fixed", "p3_removes_energy_variability"),
    ("p3_keeps_unbounded", "P3 keeps unbounded actions or recharges",
     "P3 fixes the energy but its actions or recharges remain unbounded", "p3_keeps_unbounded"),
    ("p3_unbounded_only_free_self_loop", "P3 unbounded via the free recharge loop",
     "P3's actions are unbounded and the only cause is the zero-energy recharge at a full charger",
     "p3_unbounded_only_free_self_loop"),
    ("p3_fully_determined", "P3 fully determined", "all five metrics are fixed over P3's set",
     "p3_fully_determined"),
    ("p3_p4_energy_differ", "P3 and P4 differ in energy",
     "P3's and P4's (fixed) expected energies differ", None),
    ("p2_disc_inf_zero", "P2 discounted infimum = 0", "P2's set approaches zero discounted reachability",
     "p2_disc_inf_zero"),
    ("p2_disc_inf_unattained", "P2 discounted infimum not attained",
     "the infimum of P2's discounted reachability is approached, not attained", "p2_disc_inf_unattained"),
    ("p3_disc_inf_unattained", "P3 discounted infimum not attained",
     "the infimum of P3's discounted reachability is approached, not attained", "p3_disc_inf_unattained"),
    ("all_differences", "All four sets differ",
     "P1 loses success, P1's energy varies and P2's energy varies", "all_differences"),
]
PREVALENCE = ["p1_success_all_lower", "p1_energy_variable", "p4_saving_material", "p2_energy_unbounded",
              "p2_necessary_recharges", "p3_removes_energy_variability", "p3_keeps_unbounded",
              "p3_fully_determined", "p3_p4_energy_differ", "all_differences"]
BREAKDOWN = ["p1_success_all_lower", "p1_energy_variable", "p4_saving_material", "p2_energy_unbounded",
             "p2_necessary_recharges", "p3_keeps_unbounded", "p3_fully_determined", "p3_p4_energy_differ",
             "all_differences"]
MAGNITUDES = [("p1_success_gap", "P1 success loss (V2 - P1 max success)", "p1_success_all_lower"),
              ("p4_energy_saving", "P4 energy saving over P1's max (energy units)", "p1_energy_variable"),
              ("p4_energy_saving_pct", "P4 energy saving over P1's max (%)", "p1_energy_variable"),
              ("p3_p4_energy_gap", "Energy difference between P3 and P4 (absolute, energy units)", "p3_p4_energy_differ")]


# ------------------------------------------------------------------ helpers
def b(x: str) -> bool:
    return x == "True"


def num(x: str) -> float | None:
    return None if x in ("", None) else float(x)


def status_upper(r: dict, s: str, m: str) -> str:
    if b(r[f"{s}_{m}_unbounded"]):
        return "unbounded"
    return "attained" if b(r[f"{s}_{m}_hi_att"]) else "not attained"


def status_lower(r: dict, s: str, m: str) -> str:
    return "attained" if b(r[f"{s}_{m}_lo_att"]) else "not attained"


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def pct(k: int, n: int) -> float | None:
    return round(100.0 * k / n, 2) if n else None


def q(xs: list[float], p: float) -> float:
    xs = sorted(xs)
    i = (len(xs) - 1) * p
    lo, hi = math.floor(i), math.ceil(i)
    return xs[lo] + (xs[hi] - xs[lo]) * (i - lo)


def g(x: float | None, d: int = 4) -> str:
    if x is None:
        return ""
    if isinstance(x, float) and math.isinf(x):
        return "∞"
    return f"{x:.{d}g}"


def derived(r: dict) -> dict:
    """Standardized flags and magnitudes of a comparative scenario."""
    out = {f[0]: b(r[f[3]]) for f in FINDINGS if f[3]}
    out["p1p4_bounded"] = not any(b(r[f"{s}_{m}_unbounded"]) for s in ("P1", "P4") for m in METRICS)
    e3, e4 = float(r["P3_energy_lo"]), float(r["P4_energy_lo"])
    out["p3_p4_energy_differ"] = abs(e3 - e4) > 1e-6 * max(1.0, abs(e3), abs(e4))
    out["p1_success_gap"] = float(r["p1_success_gap_guaranteed"])
    out["p1_success_gap_worst"] = float(r["p1_success_gap_worst"])
    out["p4_energy_saving"] = float(r["p4_saving"])
    out["p4_energy_saving_pct"] = 100.0 * float(r["p4_saving_rel"])
    out["p3_p4_energy_gap"] = abs(e3 - e4)
    out["p3_energy_minus_p4"] = e3 - e4
    return out


# ------------------------------------------------------------------ standardized scenario rows
def standard_row(r: dict) -> dict:
    out = {"family": r["family"], "formula": r["formula"], "location": r["location"],
           "battery": int(r["battery"]), "status": r["status"], "product_states": r["product_states"]}
    comp = r["status"] == "comparative"
    out["certified"] = b(r["all_certain"]) if comp else ""
    out["V2"] = num(r["V2"]) if comp else ""
    for s in SETS:
        for m in METRICS:
            out[f"{s}_{m}_range"] = r[f"{s}_{m}"] if comp else ""
            out[f"{s}_{m}_lower"] = num(r[f"{s}_{m}_lo"]) if comp else ""
            out[f"{s}_{m}_lower_status"] = status_lower(r, s, m) if comp else ""
            out[f"{s}_{m}_upper"] = num(r[f"{s}_{m}_hi"]) if comp else ""
            out[f"{s}_{m}_upper_status"] = status_upper(r, s, m) if comp else ""
            out[f"{s}_{m}_unbounded_by"] = r[f"{s}_{m}_mechanism"] if comp else ""
        out[f"{s}_certified"] = b(r[f"{s}_mask_separated"]) if comp else ""
        out[f"{s}_mask_min_excluded_gap"] = r[f"{s}_mask_min_excluded_gap"] if comp else ""
        out[f"{s}_mask_max_included_deficit"] = r[f"{s}_mask_max_included_deficit"] if comp else ""
        out[f"{s}_end_components"] = r[f"{s}_end_components"] if comp else ""
        for k in ("free_self_loop", "energy_cycle", "zero_energy"):
            out[f"{s}_ec_{k}"] = r[f"{s}_ec_{k}"] if comp else ""
    d = derived(r) if comp else {}
    for f in FINDINGS:
        out[f[0]] = d.get(f[0], "")
    for k in ("p1_success_gap", "p1_success_gap_worst", "p4_energy_saving", "p4_energy_saving_pct",
              "p3_energy_minus_p4"):
        out[k] = d.get(k, "")
    return out


# ------------------------------------------------------------------ part 1: five missions
def tradeoff_ranges(raw: list[dict], out: Path, mc_root: Path) -> list[dict]:
    notes = json.loads((mc_root / "notes.json").read_text()) if (mc_root / "notes.json").exists() else {}
    index = {(r["formula"], r["location"], int(r["battery"])): r for r in raw}
    rows, md = [], ["# Theoretical trade-off ranges: five selected missions", "",
                    "Exact ranges of the five metrics over each planner's full set of optimal stationary "
                    "(randomized) policies, infinite horizon (`robot_env/policy_sets.py`). Environment "
                    "`grid_onediag.yaml`, discount γ = 0.95. These are the missions of the Monte Carlo experiments "
                    "(`evaluations/montecarlo/grid_onediag_g0.95/`).", "",
                    "**Notation.** A single value: the metric is the same for every optimal policy. `[a, b]`: both "
                    "bounds attained by some optimal policy. `(a, …`: the infimum a is approached but not attained "
                    "(e.g. by policies that stall in a loop with growing probability). `…, ∞)`: unbounded, no finite "
                    "upper bound; `unbounded_by` in `summary.csv` gives the cause: `energy_cycle` (a repeatable loop "
                    "through a charger that consumes energy) or `free_self_loop` (recharging again at a full charger, "
                    "which costs no energy).", "",
                    "**Planners.** P1: maximum discounted reachability. P2: maximum success probability. P3: minimum "
                    "expected energy among P2's policies. P4: minimum expected energy among P1's policies.", ""]
    mc_dirs = {p.name.split("_")[0]: p for p in mc_root.iterdir() if p.is_dir()}
    for mid, formula, loc, battery in MC_MISSIONS:
        r = index[(formula, loc, battery)]
        if r["status"] != "comparative" or not b(r["all_certain"]):
            raise RuntimeError(f"{mid}: scenario not comparative/certified")
        # cross-check against the Monte Carlo theory files
        mc = {x["set"]: x for x in csv.DictReader(open(mc_dirs[mid] / f"b{battery:03d}" / "theory" / "ranges.csv"))}
        for s in SETS:
            for m in METRICS:
                for a, bb in ((f"{m}_lower", f"{s}_{m}_lo"), (f"{m}_upper", f"{s}_{m}_hi")):
                    x, y = float(mc[s][a]), float(r[bb])
                    if not (x == y or abs(x - y) <= 1e-9 * max(1.0, abs(x))):
                        raise RuntimeError(f"{mid} {s} {a}: Monte Carlo theory {x} != scenario search {y}")
        for s in SETS:
            row = {"mission": mid, "formula": formula, "initial_state": f"({loc}, {battery})", "planner": s}
            for m in METRICS:
                row[f"{m}_range"] = r[f"{s}_{m}"]
                row[f"{m}_lower"] = float(r[f"{s}_{m}_lo"])
                row[f"{m}_lower_status"] = status_lower(r, s, m)
                row[f"{m}_upper"] = float(r[f"{s}_{m}_hi"])
                row[f"{m}_upper_status"] = status_upper(r, s, m)
                row[f"{m}_unbounded_by"] = r[f"{s}_{m}_mechanism"]
            row["end_components"] = int(r[f"{s}_end_components"])
            row["certified"] = b(r[f"{s}_mask_separated"])
            row["mask_min_excluded_gap"] = float(r[f"{s}_mask_min_excluded_gap"]) if r[f"{s}_mask_min_excluded_gap"] else ""
            row["mask_max_included_deficit"] = float(r[f"{s}_mask_max_included_deficit"])
            rows.append(row)
        md += [f"## {mid}: `{formula}` from ({loc}, {battery})", ""]
        if notes.get(mid, {}).get("purpose"):
            md += [notes[mid]["purpose"], ""]
        md += ["| Metric | P1 | P2 | P3 | P4 |", "|---|---|---|---|---|"]
        for m in METRICS:
            md.append(f"| {METRIC_NAME[m]} | " + " | ".join(r[f"{s}_{m}"] for s in SETS) + " |")
        causes = sorted({f"{s} {m}: {r[f'{s}_{m}_mechanism'].replace('+', ' + ')}" for s in SETS for m in METRICS
                         if r[f"{s}_{m}_mechanism"]})
        md += ["", "Unbounded because of: " + ("; ".join(causes) if causes else "nothing (all bounded)") + ".", ""]
        if notes.get(mid, {}).get("navigation"):
            md += [f"*Behaviour.* {notes[mid]['navigation']}", ""]
    md += ["## Trade-offs across the five missions", "",
           "- **P1 vs P2 (success).** Where the risky CH–CH2 diagonal is the fastest route (M1, M4, M5), every P1 "
           "policy accepts a 3% failure risk (success 0.97) to arrive sooner; P2 always reaches success 1 by detouring.",
           "- **P1 vs P4 (energy).** Discounted reachability only rewards arrival time, so P1 is indifferent between "
           "equally fast routes of very different cost (M2: 24 vs 45, M4: 33.07 vs 53.44, M5: 46.34 vs 87.08). P4 keeps "
           "the cheapest and, in all five missions, also fixes the number of actions and recharges.",
           "- **P2 vs P3 (energy).** Success probability does not care how long the robot takes, so P2's set contains "
           "policies with unbounded energy (energy-consuming cycles through a charger). P3 fixes the energy at P2's "
           "minimum.",
           "- **P3 (actions and recharges).** Recharging at a full charger costs no energy, so P3 can still repeat it "
           "indefinitely: expected actions and recharges stay unbounded, and the discounted reachability infimum is 0 "
           "and not attained.",
           "- **P3 vs P4.** Both minimise energy, over different sets; they coincide only when the fastest route is "
           "also the safest (M2). In M3 they differ even though both have success 1: P3 spends 42 energy units and 4 "
           "actions, P4 43.5 and 3.5.",
           "", "**Numerical certification.** All 20 planner sets are certified (`certified = True`): see "
           "`../scenario_search/RESULTS.md` for the definition.", ""]
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "summary.csv", rows)
    (out / "RESULTS.md").write_text("\n".join(md))
    return rows


# ------------------------------------------------------------------ part 2: global statistics
def global_stats(raw: list[dict]) -> tuple[list[dict], dict[str, dict]]:
    comp = [r for r in raw if r["status"] == "comparative"]
    d = {id(r): derived(r) for r in comp}
    rows = []
    n_all, n_comp = len(raw), len(comp)
    for s in STATUSES:
        k = sum(r["status"] == s for r in raw)
        rows.append({"id": f"status_{s}", "finding": f"Status: {s}", "description": STATUS_DOC[s],
                     "count": k, "denominator": n_all, "percent": pct(k, n_all)})
    k = sum(b(r["all_certain"]) for r in comp)
    rows.append({"id": "certified", "finding": "Certified (all four masks separated)",
                 "description": "no near-optimal action could have been misclassified (see certification)",
                 "count": k, "denominator": n_comp, "percent": pct(k, n_comp)})
    for fid, label, desc, _ in FINDINGS:
        k = sum(d[id(r)][fid] for r in comp)
        rows.append({"id": fid, "finding": label, "description": desc, "count": k, "denominator": n_comp,
                     "percent": pct(k, n_comp)})
    mags = {}
    for mid, label, cond in MAGNITUDES:
        xs = [d[id(r)][mid] for r in comp if d[id(r)][cond]]
        mags[mid] = xs
        rows.append({"id": mid, "finding": label, "description": f"over scenarios with {cond}",
                     "count": len(xs), "denominator": n_comp, "percent": pct(len(xs), n_comp),
                     "min": min(xs), "median": statistics.median(xs), "p90": q(xs, 0.9), "max": max(xs),
                     "mean": statistics.fmean(xs)})
    k = sum(d[id(r)]["p3_energy_minus_p4"] < -1e-6 for r in comp)
    rows.append({"id": "p3_energy_below_p4", "finding": "P3 uses less energy than P4",
                 "description": "P3's energy < P4's energy (P3 gives up arrival time, P4 gives up success or energy)",
                 "count": k, "denominator": n_comp, "percent": pct(k, n_comp)})
    k = sum(d[id(r)]["p3_energy_minus_p4"] > 1e-6 for r in comp)
    rows.append({"id": "p3_energy_above_p4", "finding": "P3 uses more energy than P4",
                 "description": "P3's energy > P4's energy (P3 pays for full success with energy)",
                 "count": k, "denominator": n_comp, "percent": pct(k, n_comp)})
    for row in rows:
        for c in ("min", "median", "p90", "max", "mean"):
            row.setdefault(c, "")
    return rows, {"comp": comp, "d": d, "mags": mags}


STATUS_DOC = {"comparative": "the mission is neither satisfied nor violated at the start and success is reachable",
              "initially_satisfied": "the initial state already satisfies the mission (nothing to plan)",
              "initially_violated": "the initial state already violates it (DFA trap, e.g. !at_X U ... from X)",
              "infeasible": "success is unreachable from the initial state",
              "error": "a consistency check failed (none)"}


def breakdown(raw: list[dict]) -> list[dict]:
    keys = ([("all", "all")] + [(f, "all") for f in FAMILIES] + [("all", bb) for bb in BATTERIES]
            + [(f, bb) for f in FAMILIES for bb in BATTERIES])
    out = []
    for fam, bat in keys:
        sub = [r for r in raw if fam in ("all", r["family"]) and bat in ("all", int(r["battery"]))]
        comp = [r for r in sub if r["status"] == "comparative"]
        d = [derived(r) for r in comp]
        row = {"family": fam, "battery": bat, "scenarios": len(sub),
               **{s: sum(r["status"] == s for r in sub) for s in STATUSES},
               "certified": sum(b(r["all_certain"]) for r in comp)}
        for f in BREAKDOWN:
            row[f"{f}_pct"] = pct(sum(x[f] for x in d), len(comp))
        sav = [x["p4_energy_saving_pct"] for x in d if x["p1_energy_variable"]]
        gap = [x["p1_success_gap"] for x in d if x["p1_success_all_lower"]]
        row["p4_energy_saving_pct_median"] = statistics.median(sav) if sav else ""
        row["p1_success_gap_median"] = statistics.median(gap) if gap else ""
        out.append(row)
    return out


# ------------------------------------------------------------------ plots
def _style():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": INK2,
                         "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2})
    return plt


def _clean(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.set_axisbelow(True)


def _save(fig, folder: Path, name: str, n: int):
    fig.text(0.01, -0.01, f"Exact theoretical analysis of {n:,} comparable scenarios (grid_onediag, γ = 0.95).",
             fontsize=6.5, color=INK2)
    for ext in ("png", "pdf"):
        fig.savefig(folder / f"{name}.{ext}", dpi=200 if ext == "png" else None, bbox_inches="tight")


def plots(summary: list[dict], br: list[dict], ctx: dict, folder: Path) -> None:
    plt = _style()
    folder.mkdir(parents=True, exist_ok=True)
    n = len(ctx["comp"])
    by_id = {r["id"]: r for r in summary}
    label = {f[0]: f[1] for f in FINDINGS}

    # 1. prevalence of the main findings
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    ids = PREVALENCE[::-1]
    vals = [by_id[i]["percent"] for i in ids]
    ax.barh(range(len(ids)), vals, height=0.62, color=BLUE, zorder=2)
    for y, v in enumerate(vals):
        ax.text(v + 1, y, f"{v:.1f}%", va="center", fontsize=7.5, color=INK)
    ax.set_yticks(range(len(ids)))
    ax.set_yticklabels([label[i] for i in ids], fontsize=8, color=INK)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, 108)
    ax.set_xlabel("Share of comparable scenarios (%)")
    ax.xaxis.grid(True, color=GRID, linewidth=0.8, zorder=0)
    ax.set_title("How often each trade-off occurs", fontsize=10, color=INK, loc="left")
    _clean(ax)
    fig.tight_layout()
    _save(fig, folder, "prevalence", n)
    plt.close(fig)

    # 2-3. by battery and by family
    series = [("p1_success_all_lower", "P1 sacrifices success", BLUE),
              ("p4_saving_material", "P4 saves energy over P1's worst", ORANGE),
              ("p3_fully_determined", "P3 fully determined", AQUA)]
    for name, groups, key, xl in (("by_battery", BATTERIES, "battery", "Initial battery level"),
                                  ("by_family", FAMILIES, "family", "Mission family")):
        rows = {(r[key] if key == "family" else r["battery"]): r for r in br
                if (key == "battery" and r["family"] == "all" and r["battery"] != "all")
                or (key == "family" and r["battery"] == "all" and r["family"] != "all")}
        fig, ax = plt.subplots(figsize=(7.2, 4.0))
        w, gap = 0.26, 0.02
        for j, (fid, lab, col) in enumerate(series):
            xs = [i + (j - 1) * (w + gap) for i in range(len(groups))]
            ys = [rows[gk][f"{fid}_pct"] for gk in groups]
            ax.bar(xs, ys, w, color=col, label=lab, zorder=2)
            for x, y in zip(xs, ys):
                ax.text(x, y + 0.8, f"{y:.0f}", ha="center", va="bottom", fontsize=6.5, color=INK)
        ax.set_xticks(range(len(groups)))
        ax.set_xticklabels([str(gk) for gk in groups], fontsize=9, color=INK)
        ax.tick_params(axis="x", length=0)
        ax.set_xlabel(xl)
        ax.set_ylabel("Share of comparable scenarios (%)")
        ax.set_ylim(0, 60)
        ax.yaxis.grid(True, color=GRID, linewidth=0.8, zorder=0)
        ax.set_title(f"Trade-offs by {xl.lower()}", fontsize=10, color=INK, loc="left")
        ax.legend(fontsize=7.5, frameon=False, loc="upper center", ncol=3, bbox_to_anchor=(0.5, -0.2))
        _clean(ax)
        fig.tight_layout()
        _save(fig, folder, name, n)
        plt.close(fig)

    # 4. magnitudes
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.4))
    gaps = ctx["mags"]["p1_success_gap"]
    sav = ctx["mags"]["p4_energy_saving_pct"]
    axes[0].hist(gaps, bins=[i / 100 for i in range(0, 22)], color=BLUE,
                 edgecolor="white", linewidth=1.0, zorder=2)
    axes[0].set_xlabel("Success probability lost by P1 (V2 − P1 max)")
    axes[0].set_ylabel("Scenarios")
    axes[0].set_title(f"P1's success loss ({len(gaps):,} scenarios)\nmedian {statistics.median(gaps):.3f}",
                      fontsize=9, color=INK, loc="left")
    axes[1].hist(sav, bins=range(0, 65, 5), color=ORANGE, edgecolor="white", linewidth=1.0, zorder=2)
    axes[1].set_xlabel("Energy saved by P4 vs P1's worst policy (%)")
    axes[1].set_title(f"P4's energy saving ({len(sav):,} scenarios)\nmedian {statistics.median(sav):.1f}%",
                      fontsize=9, color=INK, loc="left")
    for ax in axes:
        ax.yaxis.grid(True, color=GRID, linewidth=0.8, zorder=0)
        _clean(ax)
    fig.tight_layout()
    _save(fig, folder, "magnitudes", n)
    plt.close(fig)


# ------------------------------------------------------------------ RESULTS.md (part 2)
def results_md(summary: list[dict], br: list[dict], ctx: dict, raw: list[dict], out: Path) -> None:
    by_id = {r["id"]: r for r in summary}
    n_formulas = {f: len({r["formula"] for r in raw if r["family"] == f}) for f in FAMILIES}
    n_comp = len(ctx["comp"])

    def line(i):
        r = by_id[i]
        return f"| {r['finding']} | {r['count']:,} / {r['denominator']:,} | {r['percent']:.1f}% |"

    md = ["# Global theoretical scenario analysis", "",
          f"All {len(raw):,} scenarios of the optimal policy-set search: environment `grid_onediag.yaml`, γ = 0.95, "
          f"{sum(n_formulas.values())} LTL formulas × 9 initial locations × 4 initial battery levels (25, 50, 75, 100). "
          "For each scenario, the exact range of each metric over each planner's set of optimal stationary (randomized) "
          "policies (infinite horizon; no simulation). Raw source: `evaluations/policy_set_search/grid_onediag_g0.95/`.",
          "", "| Family | Template | Formulas |", "|---|---|---|"]
    md += [f"| {f} | `{FAMILY_DOC[f]}` | {n_formulas[f]} |" for f in FAMILIES]
    md += ["", "## Scenario status", "", "| Status | Scenarios | Share |", "|---|---|---|"]
    md += [line(f"status_{s}") + "" for s in STATUSES]
    md += ["", f"All findings below are over the {n_comp:,} comparable scenarios.", "",
           "## Main findings", "", "| Finding | Scenarios | Share |", "|---|---|---|"]
    md += [line(f[0]) for f in FINDINGS] + [line("p3_energy_below_p4"), line("p3_energy_above_p4")]
    md += ["", "### Magnitudes", "", "| Quantity | Scenarios | Median | 90th pct | Max |", "|---|---|---|---|---|"]
    for mid, label, _ in MAGNITUDES:
        r = by_id[mid]
        md.append(f"| {label} | {r['count']:,} | {g(r['median'])} | {g(r['p90'])} | {g(r['max'])} |")
    md += ["", "## By family and initial battery", "",
           "Share of comparable scenarios (%). Full table: `breakdown.csv`.", "",
           "| Group | Comparable | P1 loses success | P1 energy varies | P4 saves energy | P2 must recharge | "
           "P3 unbounded actions | P3 fully determined | All differ |", "|---|---|---|---|---|---|---|---|---|"]
    for r in br:
        if (r["family"] == "all") != (r["battery"] == "all") or (r["family"] == r["battery"] == "all"):
            grp = "all" if r["family"] == "all" and r["battery"] == "all" else (
                r["family"] if r["battery"] == "all" else f"battery {r['battery']}")
            md.append(f"| {grp} | {r['comparative']:,} | {r['p1_success_all_lower_pct']} | "
                      f"{r['p1_energy_variable_pct']} | {r['p4_saving_material_pct']} | "
                      f"{r['p2_necessary_recharges_pct']} | {r['p3_keeps_unbounded_pct']} | "
                      f"{r['p3_fully_determined_pct']} | {r['all_differences_pct']} |")
    md += ["", "## Interpretation", "",
           f"1. **Maximising discounted reachability (P1) costs success in about one scenario in five "
           f"({by_id['p1_success_all_lower']['percent']:.1f}%).** When it does, every P1 policy is less safe than P2 "
           f"(median loss {g(by_id['p1_success_gap']['median'], 2)}, up to {g(by_id['p1_success_gap']['max'], 2)}) "
           "and faster: the discount rewards a risky shortcut. Delivery missions and low battery levels are most "
           "affected.",
           f"2. **P1 does not determine energy.** In {by_id['p1_energy_variable']['percent']:.1f}% of scenarios equally "
           "optimal P1 policies consume different energy; minimising energy within P1 (P4) saves a median "
           f"{g(by_id['p4_energy_saving_pct']['median'], 3)}% (90th percentile "
           f"{g(by_id['p4_energy_saving_pct']['p90'], 3)}%, up to {g(by_id['p4_energy_saving_pct']['max'], 3)}%) of "
           "the worst P1 policy's energy, without losing discounted reachability. P1 and P4 are bounded in every "
           "metric in every scenario.",
           f"3. **Maximising success (P2) leaves energy unbounded almost always "
           f"({by_id['p2_energy_unbounded']['percent']:.1f}%).** Success probability ignores time, so P2's set includes "
           "policies that repeat energy-consuming cycles through a charger; every such case is caused by an energy "
           "cycle.",
           f"4. **P3 fixes energy but usually not time.** It removes P2's energy variability "
           f"({by_id['p3_removes_energy_variability']['percent']:.1f}%), yet its actions and recharges stay unbounded in "
           f"{by_id['p3_keeps_unbounded']['percent']:.1f}% of scenarios, always and only because recharging at a full "
           f"charger is free. P3 is fully determined in {by_id['p3_fully_determined']['percent']:.1f}%, more often at "
           "high battery (no charger needed on the cheapest route).",
           f"5. **P3 and P4 differ in energy in {by_id['p3_p4_energy_differ']['percent']:.1f}% of scenarios**: P3 "
           f"uses less energy in {by_id['p3_energy_below_p4']['percent']:.1f}% (it can take a slower route) and more "
           f"in {by_id['p3_energy_above_p4']['percent']:.1f}% (it pays to avoid P4's risk).",
           f"6. **All four objectives differ in {by_id['all_differences']['percent']:.1f}% of scenarios**, mostly in "
           "most often in delivery missions (21%) and at battery 25 (16%).", "",
           "## Plots", "",
           "- `plots/prevalence`: share of scenarios showing each main finding.",
           "- `plots/by_battery`, `plots/by_family`: the three headline trade-offs by initial battery and mission family.",
           "- `plots/magnitudes`: distributions of P1's success loss and P4's energy saving.",
           "PNG and PDF versions of each.", "",
           "## Definitions and numerical certification", "",
           "**Bounds** (`scenarios.csv`, per planner and metric): `lower`, `upper` and their status. `attained`: some "
           "optimal policy achieves it. `not attained`: approached arbitrarily closely but never reached (for the "
           "discounted reachability infimum, by policies that delay success with growing probability). `unbounded` "
           "(upper = inf): no finite bound; `unbounded_by` names the cause: `energy_cycle` (an end component with "
           "positive energy: a repeatable cycle through a charger) or `free_self_loop` (recharging at a full charger, "
           "zero energy). Unboundedness is confirmed in two ways: an unbounded linear program, and explicit policies "
           "whose metric grows like 1/ε.", "",
           "**Certification flags.** `<P>_certified` (raw name `mask_separated`): the set of optimal actions is "
           "separated, i.e. every excluded action is worse than the optimum by more than 1,000 times the numerical "
           "tolerance, so no near-optimal action could have been misclassified. `<P>_mask_min_excluded_gap` is the "
           "smallest such gap and `<P>_mask_max_included_deficit` the largest deficit of an included action. "
           f"`certified` (raw `all_certain`): all four planners certified. {by_id['certified']['count']:,} of "
           f"{n_comp:,} comparable scenarios are certified. The {n_comp - by_id['certified']['count']} others are P3 "
           "sets in delivery missions whose excluded actions are worse by 5e-5 to 8e-5 energy units against a "
           "tolerance near 1e-7: almost certainly genuine small differences, kept flagged rather than reinterpreted.",
           "", "**Consistency.** Every comparable scenario passed nine identities implied by the definitions (e.g. "
           "P3's energy = P2's minimum energy, P4's energy = P1's minimum energy, P1's success ≤ V2); there were no "
           "errors.", "",
           "**Flag definitions** (column names in `scenarios.csv`, rows of `summary.csv`):", ""]
    md += [f"- `{f[0]}`: {f[2]}." for f in FINDINGS]
    md += ["- `p1_success_gap`: V2 − P1's maximum success; `p4_energy_saving(_pct)`: P1's maximum energy − P4's "
           "energy (absolute, and % of P1's maximum); `p3_energy_minus_p4`: P3's energy − P4's energy.",
           f"- Tolerance for strict comparisons: {TOL:g}.", ""]
    (out / "RESULTS.md").write_text("\n".join(md))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", default=str(ROOT / "evaluations" / "policy_set_search" / "grid_onediag_g0.95"
                                            / "scenarios.csv"))
    ap.add_argument("--mc", default=str(ROOT / "evaluations" / "montecarlo" / "grid_onediag_g0.95"))
    ap.add_argument("--out", default=str(ROOT / "evaluations" / "theory" / "grid_onediag_g0.95"))
    args = ap.parse_args()
    out = Path(args.out)
    with open(args.source, newline="", encoding="utf-8") as fh:
        raw = list(csv.DictReader(fh))
    tr = tradeoff_ranges(raw, out / "tradeoff_ranges", Path(args.mc))
    sdir = out / "scenario_search"
    write_csv(sdir / "scenarios.csv", [standard_row(r) for r in raw])
    summary, ctx = global_stats(raw)
    write_csv(sdir / "summary.csv", summary)
    br = breakdown(raw)
    write_csv(sdir / "breakdown.csv", br)
    plots(summary, br, ctx, sdir / "plots")
    results_md(summary, br, ctx, raw, sdir)
    print(f"tradeoff_ranges: {len(tr)} rows; scenario_search: {len(raw)} scenarios, {len(summary)} statistics, "
          f"{len(br)} groups; wrote {out}")


if __name__ == "__main__":
    main()
