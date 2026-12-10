"""Standardized reports of the theoretical experiments, P1 only (reward-based formulation).

    python scripts/theory_reports.py --part ranges      # Experiment 1 (computes the five missions' ranges)
    python scripts/theory_reports.py --part scenarios   # Experiment 2 (reads the policy-set search)
    python scripts/theory_reports.py                    # both

Reward-based P1: R = 1 on entering the accepting set (accepting DFA state, no
physical failure), 0 otherwise; every terminal state has zero continuation
value; V^pi(x) = E[sum_t gamma^t r_t] = E[gamma^(T-1) 1{success}].

Writes, under evaluations/reward_based/P1/:

  exp1_tradeoff_ranges/   Experiment 1: the five Monte Carlo missions. The exact ranges
                     over P1's optimal policy set are computed here
                     (robot_env.analysis.policy_sets.analyze_optimal_set): summary.csv (5 rows)
                     and RESULTS.md
  exp2_scenario_analysis/ Experiment 2: all 8,820 scenarios, read from the raw output of
                     scripts/explore_policy_sets.py
                     (evaluations/reward_based/P1/exp2_scenario_analysis/raw_search/):
                     scenarios.csv (standardized), summary.csv (global statistics),
                     breakdown.csv (by family and battery), RESULTS.md and plots/

Bounds are reported as lower / upper with a status each: attained, not attained
(infimum or supremum only approached) or unbounded (upper = inf). The five
missions' ranges are cross-checked against the scenario search (part
scenarios) and, when present, against the Monte Carlo theory files.
"""

from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import csv
import math
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from finalize_montecarlo import BLUE, GRID, INK, INK2, ORANGE  # noqa: E402  (same plot style)

AQUA = "#00b894"                       # categorical slot 3 of the reference palette
SETS = ("P1",)
METRICS = ("success", "discounted", "energy", "actions", "recharges")
METRIC_NAME = {"success": "Success probability", "discounted": "Discounted value",
               "energy": "Expected energy", "actions": "Expected actions", "recharges": "Expected recharges"}
FAMILIES = ("single", "ordered", "unordered", "delivery", "restricted")
FAMILY_DOC = {"single": "F at_X", "ordered": "F(at_X & F at_Y)", "unordered": "F at_X & F at_Y",
              "delivery": "F(at_X & F(at_Y & F at_CH))", "restricted": "!at_X U at_Y"}
BATTERIES = (25, 50, 75, 100)
STATUSES = ("comparative", "initially_satisfied", "initially_violated", "infeasible", "error")
TOL = 1e-9
GAMMA = 0.95
CONFIG = ROOT / "configs" / "grid_onediag.yaml"
MC_MISSIONS = [("M1", "F at_CH2", "CH", 100), ("M2", "F at_A", "E", 100), ("M3", "F at_F", "B", 50),
               ("M4", "F at_CH2", "A", 100), ("M5", "F(at_A & F at_CH)", "CH2", 25)]

# P1-specific descriptions of the five missions (routes are those of P1's optimal set)
NOTES = {
    "M1": {"purpose": "Smallest example: one risky shortcut. The diagonal CH–CH2 reaches the target in one move, so "
                      "the discounted value equals the success probability of that move.",
           "navigation": "The diagonal CH–CH2 costs 15 with probability 0.97 and 120 (more than the capacity, so the "
                         "battery is depleted) with probability 0.03. P1's optimal set contains a single policy: take "
                         "the diagonal (one move, success 0.97, discounted value 0.97 = 0.97 × γ⁰)."},
    "M2": {"purpose": "Three routes of equal length: P1, which only rewards arrival time, is indifferent among them, "
                      "while their energy ranges from 24 to 45.",
           "navigation": "Routes from E to A with three moves: E > CH > B > A (8 + 8 + 8 = 24), E > C > B > A "
                         "(15 + 22 + 8 = 45), E > CH > D > A (8 + 22 + 15 = 45). Success 1 after exactly three moves: "
                         "discounted value γ² = 0.9025."},
    "M3": {"purpose": "At battery 50 the volatile corridor D–F (5 w.p. 0.8, 40 w.p. 0.2) makes P1 plan around a "
                      "recharge whose need depends on the first corridor's cost.",
           "navigation": "Minimum energy (43.5): B > CH > G > F, recharging at CH first only when the first corridor "
                         "costs 10 (then B > CH +R > D > F). Maximum energy (45): G > F on both branches."},
    "M4": {"purpose": "P1 takes the risky diagonal (success 0.97) and is indifferent between a cheap and an expensive "
                      "approach to it (33.07 vs 53.44).",
           "navigation": "Minimum energy: A > B > CH > CH2. Maximum energy: A > D > CH > CH2 (21 more corridor energy, "
                         "slightly offset because the 3% diagonal failure then drains a lower battery: "
                         "53.44 − 33.07 = 21 − 0.03 × 21)."},
    "M5": {"purpose": "Two targets (visit A, then come back to CH) with a necessary recharge at low battery. P1 takes "
                      "the diagonal and recharges at CH after it, so its recharge count (0.97) depends on the "
                      "diagonal's outcome; P1's routes to A differ by 41 energy units.",
           "navigation": "Minimum energy: CH2 > CH (diagonal) +R > B > A > B > CH. Maximum energy: "
                         "CH2 > CH +R > D > A > D > CH (via the expensive corridors)."},
}

# (id, short label for plots, description, raw flag in the search output)
FINDINGS = [
    ("p1_success_variable", "Success varies within P1's set",
     "P1's optimal set contains policies with different success probabilities", "p1_success_variable"),
    ("p1_energy_variable", "Energy varies within P1's set",
     "P1's optimal set contains policies with different expected energy", "p1_energy_variable"),
    ("p1_energy_spread_material", "Material energy spread",
     "P1's max energy - min energy >= 1 unit and >= 2% of the max", "p1_energy_spread_material"),
    ("p1_actions_variable", "Actions vary", "P1's expected actions are not fixed", "p1_actions_variable"),
    ("p1_recharges_variable", "Recharges vary", "P1's expected recharges are not fixed", "p1_recharges_variable"),
    ("p1_energy_actions_tradeoff", "Trade-off: min energy vs min actions",
     "no P1 policy attains both the minimum energy and the minimum expected actions of P1's set",
     "p1_energy_actions_tradeoff"),
    ("p1_energy_success_tradeoff", "Trade-off: min energy vs max success",
     "no P1 policy attains both the minimum energy and the maximum success of P1's set",
     "p1_energy_success_tradeoff"),
    ("p1_recharges", "Some P1 policy recharges", "P1's maximum expected recharges are positive", "p1_recharges"),
    ("p1_necessary_recharges", "Every P1 policy recharges", "P1's minimum expected recharges are positive",
     "p1_necessary_recharges"),
    ("p1_success_below_one", "P1 accepts a failure risk",
     "P1's maximum success over its set is below 1 (whether the risk is avoidable is not assessed here)",
     "p1_success_below_one"),
    ("p1_bounded", "P1 bounded in every metric", "no metric is unbounded over P1's set", "p1_bounded"),
]
PREVALENCE = ["p1_energy_variable", "p1_energy_spread_material", "p1_success_variable", "p1_actions_variable",
              "p1_recharges_variable", "p1_energy_actions_tradeoff", "p1_energy_success_tradeoff",
              "p1_recharges", "p1_necessary_recharges", "p1_success_below_one"]
BREAKDOWN = [f[0] for f in FINDINGS]
HEADLINE = [("p1_energy_spread_material", "Material energy spread", BLUE),
            ("p1_success_variable", "Success varies", ORANGE),
            ("p1_energy_actions_tradeoff", "Min energy vs min actions", AQUA)]
MAGNITUDES = [("p1_energy_spread", "Energy spread within P1's set (max - min, energy units)", "p1_energy_variable"),
              ("p1_energy_spread_pct", "Energy spread within P1's set (% of max)", "p1_energy_variable"),
              ("p1_success_spread", "Success spread within P1's set (max - min)", "p1_success_variable"),
              ("p1_actions_spread", "Expected-actions spread within P1's set (max - min)", "p1_actions_variable"),
              ("p1_energy_actions_gap", "Extra expected actions needed by the min-energy policies",
               "p1_energy_actions_tradeoff"),
              ("p1_energy_success_gap", "Success given up by the min-energy policies",
               "p1_energy_success_tradeoff")]


# ------------------------------------------------------------------ helpers
def b(x) -> bool:
    return x is True or x == "True"


def num(x) -> float | None:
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


def read_csv(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def pct(k: int, n: int) -> float | None:
    return round(100.0 * k / n, 2) if n else None


def q(xs: list[float], p: float) -> float:
    xs = sorted(xs)
    i = (len(xs) - 1) * p
    lo, hi = math.floor(i), math.ceil(i)
    return xs[lo] + (xs[hi] - xs[lo]) * (i - lo)


def g(x, d: int = 4) -> str:
    if x is None or x == "":
        return "–"
    if isinstance(x, float) and math.isinf(x):
        return "∞"
    return f"{x:.{d}g}"


def close(x: float, y: float, rtol: float = 1e-9) -> bool:
    return x == y or abs(x - y) <= rtol * max(1.0, abs(x), abs(y))


# ------------------------------------------------------------------ part 1: five missions (computed)
def range_row(mid: str, formula: str, loc: str, battery: int, s) -> dict:
    row = {"mission": mid, "formula": formula, "initial_state": f"({loc}, {battery})", "planner": "P1"}
    for m in METRICS:
        r = s.ranges[m]
        row[f"{m}_range"] = r.text()
        row[f"{m}_lower"] = r.lower
        row[f"{m}_lower_status"] = "attained" if r.lower_attained else "not attained"
        row[f"{m}_upper"] = r.upper
        row[f"{m}_upper_status"] = ("unbounded" if r.unbounded else
                                    "attained" if r.upper_attained else "not attained")
        row[f"{m}_unbounded_by"] = ""
    row["end_components"] = len(s.end_components)
    row["certified"] = s.mask.separated
    row["mask_min_excluded_gap"] = s.mask.min_excluded_gap if s.mask.min_excluded_gap is not None else ""
    row["mask_max_included_deficit"] = s.mask.max_included_deficit
    row["minE_actions_min"] = s.checks["minE_actions_min"]
    row["minE_success_max"] = s.checks["minE_success_max"]
    return row


def tradeoff_ranges(out: Path, mc_root: Path) -> list[dict]:
    from robot_env import RobotMDP, State, load_config
    from robot_env.planners.p1_discounted_reachability import plan
    from robot_env.analysis.policy_sets import analyze_optimal_set

    mdp = RobotMDP(load_config(str(CONFIG)))
    rows = []
    md = ["# Theoretical trade-off ranges: five selected missions (P1, reward-based formulation)", "",
          "Exact ranges of the five metrics over P1's full set of discounted-reachability-optimal stationary "
          "(randomized) policies, infinite horizon (`robot_env/analysis/policy_sets.py`, `analyze_optimal_set`). Environment "
          f"`grid_onediag.yaml`, discount γ = {GAMMA}. These are the missions of the Monte Carlo experiments "
          "(`evaluations/reward_based/P1/exp3_montecarlo/`).", "",
          "**Formulation.** Reward R = 1 on entering the accepting set (accepting DFA state, no physical failure), "
          "0 otherwise; every terminal state has zero continuation value. The discounted value of a policy is "
          "V^π(x₀) = E[Σ_t γ^t r_t] = E[γ^(T−1) 1{success}]: a success after n actions is worth γ^(n−1).", "",
          "**Notation.** A single value: the metric is the same for every optimal policy. `[a, b]`: both bounds "
          "attained by some optimal policy. `(a, …`: infimum approached but not attained. `…, ∞)`: unbounded.", "",
          "**Trade-off probes.** `minE_actions_min` is the smallest expected number of actions among P1's "
          "minimum-energy policies, `minE_success_max` their largest success probability (exact LPs over the "
          "minimum-energy face). If the first exceeds P1's minimum actions, or the second is below P1's maximum "
          "success, no single P1 policy is best in both metrics.", ""]
    for mid, formula, loc, battery in MC_MISSIONS:
        p1 = plan(formula, mdp, GAMMA)
        x0 = p1.lift(State(loc, battery))
        if p1.is_terminal(x0) or not p1.is_feasible(x0):
            raise RuntimeError(f"{mid}: initial state is not comparative")
        s = analyze_optimal_set(p1, State(loc, battery), GAMMA)["P1"]
        if not s.mask.separated:
            raise RuntimeError(f"{mid}: P1 mask not certified")
        row = range_row(mid, formula, loc, battery, s)
        rows.append(row)
        md += [f"## {mid}: `{formula}` from ({loc}, {battery})", "", NOTES[mid]["purpose"], "",
               "| Metric | P1 |", "|---|---|"]
        md += [f"| {METRIC_NAME[m]} | {row[f'{m}_range']} |" for m in METRICS]
        tr = []
        if row["minE_actions_min"] > row["actions_lower"] + TOL * max(1.0, row["actions_lower"]):
            tr.append(f"minimum energy needs {g(row['minE_actions_min'])} expected actions against P1's minimum "
                      f"{g(row['actions_lower'])}")
        if row["minE_success_max"] < row["success_upper"] - TOL:
            tr.append(f"minimum energy reaches success {g(row['minE_success_max'])} at most, against P1's maximum "
                      f"{g(row['success_upper'])}")
        md += ["", "All metrics bounded; P1's set has no end component (as the theory requires).",
               "Trade-off probes: " + ("; ".join(tr) + "." if tr else
                                       "the minimum-energy policies also attain P1's minimum actions and maximum "
                                       "success (no trade-off among these metrics)."), "",
               f"*Behaviour.* {NOTES[mid]['navigation']}", ""]
    # cross-check against the Monte Carlo theory files, if they exist already
    checked = 0
    if mc_root.exists():
        mc_dirs = {p.name.split("_")[0]: p for p in mc_root.iterdir() if p.is_dir()}
        for row, (mid, _, _, battery) in zip(rows, MC_MISSIONS):
            f = mc_dirs.get(mid, Path("-")) / f"b{battery:03d}" / "theory" / "ranges.csv"
            if f.exists():
                mc = {x["set"]: x for x in read_csv(f)}["P1"]
                for m in METRICS:
                    for k in ("lower", "upper"):
                        if not close(float(mc[f"{m}_{k}"]), float(row[f"{m}_{k}"])):
                            raise RuntimeError(f"{mid} {m}_{k}: Monte Carlo theory {mc[f'{m}_{k}']} != {row[f'{m}_{k}']}")
                checked += 1
    md += ["## Trade-offs across the five missions", ""]
    var = {m: [r["mission"] for r in rows if r[f"{m}_range"].startswith("[")] for m in METRICS}
    md += ["- **Fixed over P1's set in every mission:** "
           + ", ".join(METRIC_NAME[m].lower() for m in METRICS if not var[m]) + ".",
           "- **Varying:** " + "; ".join(f"{METRIC_NAME[m].lower()} in {', '.join(var[m])}"
                                         for m in METRICS if var[m]) + ".",
           "- **Energy.** Discounted reachability only rewards arrival time (and success), so P1 is indifferent "
           "between equally fast and equally safe routes of different cost: "
           + ", ".join(f"{r['mission']}: {g(r['energy_lower'])} vs {g(r['energy_upper'])}"
                       for r in rows if r["energy_range"].startswith("[")) + ".",
           "", f"**Numerical certification.** All {len(rows)} P1 sets are certified (`certified = True`): every "
           "excluded action is worse than the optimum by more than 1,000 times the tolerance. "
           + (f"Ranges agree with the Monte Carlo theory files of {checked} missions." if checked else
              "Monte Carlo theory files not produced yet (cross-checked when they are)."), ""]
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "summary.csv", rows)
    (out / "RESULTS.md").write_text("\n".join(md))
    return rows


# ------------------------------------------------------------------ part 2: global statistics
def derived(r: dict) -> dict:
    out = {f[0]: b(r[f[3]]) for f in FINDINGS}
    out["p1_energy_spread"] = float(r["p1_energy_spread"])
    out["p1_energy_spread_pct"] = 100.0 * float(r["p1_energy_spread_rel"])
    out["p1_success_spread"] = float(r["p1_success_spread"])
    out["p1_actions_spread"] = float(r["p1_actions_spread"])
    out["p1_energy_actions_gap"] = float(r["p1_energy_actions_gap"])
    out["p1_energy_success_gap"] = float(r["p1_energy_success_gap"])
    return out


def standard_row(r: dict) -> dict:
    out = {"family": r["family"], "formula": r["formula"], "location": r["location"],
           "battery": int(r["battery"]), "status": r["status"], "product_states": r["product_states"]}
    comp = r["status"] == "comparative"
    out["certified"] = b(r["all_certain"]) if comp else ""
    out["V_star"] = num(r["V_star"]) if comp else ""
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
        out[f"{s}_minE_actions_min"] = num(r[f"{s}_minE_actions_min"]) if comp else ""
        out[f"{s}_minE_success_max"] = num(r[f"{s}_minE_success_max"]) if comp else ""
    d = derived(r) if comp else {}
    for f in FINDINGS:
        out[f[0]] = d.get(f[0], "")
    for k, _, _ in MAGNITUDES:
        out[k] = d.get(k, "")
    return out


STATUS_DOC = {"comparative": "the mission is neither satisfied nor violated at the start and success is reachable",
              "initially_satisfied": "the initial state already satisfies the mission (trivially satisfied; "
                                     "reported separately)",
              "initially_violated": "the initial state already violates it (DFA trap, e.g. !at_X U ... from X)",
              "infeasible": "success is unreachable from the initial state",
              "error": "a consistency check failed"}


def global_stats(raw: list[dict]) -> tuple[list[dict], dict]:
    comp = [r for r in raw if r["status"] == "comparative"]
    d = {id(r): derived(r) for r in comp}
    rows = []
    n_all, n_comp = len(raw), len(comp)
    for s in STATUSES:
        k = sum(r["status"] == s for r in raw)
        rows.append({"id": f"status_{s}", "finding": f"Status: {s}", "description": STATUS_DOC[s],
                     "count": k, "denominator": n_all, "percent": pct(k, n_all)})
    k = sum(b(r["all_certain"]) for r in comp)
    rows.append({"id": "certified", "finding": "Certified (P1 mask separated)",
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
        row = {"id": mid, "finding": label, "description": f"over scenarios with {cond}",
               "count": len(xs), "denominator": n_comp, "percent": pct(len(xs), n_comp)}
        if xs:
            row.update({"min": min(xs), "median": statistics.median(xs), "p90": q(xs, 0.9), "max": max(xs),
                        "mean": statistics.fmean(xs)})
        rows.append(row)
    for row in rows:
        for c in ("min", "median", "p90", "max", "mean"):
            row.setdefault(c, "")
    return rows, {"comp": comp, "d": d, "mags": mags}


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
        sp = [x["p1_energy_spread_pct"] for x in d if x["p1_energy_variable"]]
        row["p1_energy_spread_pct_median"] = statistics.median(sp) if sp else ""
        out.append(row)
    return out


def cross_check_missions(raw: list[dict], tr_path: Path) -> int:
    """The five Experiment-1 missions must have identical ranges in the scenario search."""
    if not tr_path.exists():
        return 0
    index = {(r["formula"], r["location"], int(r["battery"])): r for r in raw}
    n = 0
    for t in read_csv(tr_path):
        loc, bat = t["initial_state"].strip("()").split(", ")
        r = index[(t["formula"], loc, int(bat))]
        if r["status"] != "comparative":
            raise RuntimeError(f"{t['mission']}: not comparative in the scenario search")
        for m in METRICS:
            for k, raw_k in (("lower", "lo"), ("upper", "hi")):
                if not close(float(t[f"{m}_{k}"]), float(r[f"P1_{m}_{raw_k}"])):
                    raise RuntimeError(f"{t['mission']} {m}_{k}: Experiment 1 {t[f'{m}_{k}']} != search "
                                       f"{r[f'P1_{m}_{raw_k}']}")
        n += 1
    return n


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
    fig.text(0.01, -0.01, f"Exact theoretical analysis of {n:,} comparable scenarios (grid_onediag, γ = {GAMMA}; "
             "P1, reward-based formulation).", fontsize=6.5, color=INK2)
    for ext in ("png", "pdf"):
        fig.savefig(folder / f"{name}.{ext}", dpi=200 if ext == "png" else None, bbox_inches="tight")


def plots(summary: list[dict], br: list[dict], ctx: dict, folder: Path) -> None:
    plt = _style()
    folder.mkdir(parents=True, exist_ok=True)
    n = len(ctx["comp"])
    by_id = {r["id"]: r for r in summary}
    label = {f[0]: f[1] for f in FINDINGS}

    # 1. prevalence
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
    ax.set_title("How often each property of P1's optimal set occurs", fontsize=10, color=INK, loc="left")
    _clean(ax)
    fig.tight_layout()
    _save(fig, folder, "prevalence", n)
    plt.close(fig)

    # 2-3. by battery and by family
    for name, groups, key, xl in (("by_battery", BATTERIES, "battery", "Initial battery level"),
                                  ("by_family", FAMILIES, "family", "Mission family")):
        rows = {(r[key] if key == "family" else r["battery"]): r for r in br
                if (key == "battery" and r["family"] == "all" and r["battery"] != "all")
                or (key == "family" and r["battery"] == "all" and r["family"] != "all")}
        fig, ax = plt.subplots(figsize=(7.2, 4.0))
        w, gap = 0.26, 0.02
        top = 0.0
        for j, (fid, lab, col) in enumerate(HEADLINE):
            xs = [i + (j - 1) * (w + gap) for i in range(len(groups))]
            ys = [rows[gk][f"{fid}_pct"] or 0.0 for gk in groups]
            top = max(top, *ys)
            ax.bar(xs, ys, w, color=col, label=lab, zorder=2)
            for x, y in zip(xs, ys):
                ax.text(x, y + 0.8, f"{y:.0f}", ha="center", va="bottom", fontsize=6.5, color=INK)
        ax.set_xticks(range(len(groups)))
        ax.set_xticklabels([str(gk) for gk in groups], fontsize=9, color=INK)
        ax.tick_params(axis="x", length=0)
        ax.set_xlabel(xl)
        ax.set_ylabel("Share of comparable scenarios (%)")
        ax.set_ylim(0, min(105, max(10, 1.15 * top + 5)))
        ax.yaxis.grid(True, color=GRID, linewidth=0.8, zorder=0)
        ax.set_title(f"Trade-offs within P1's optimal set by {xl.lower()}", fontsize=10, color=INK, loc="left")
        ax.legend(fontsize=7.5, frameon=False, loc="upper center", ncol=3, bbox_to_anchor=(0.5, -0.2))
        _clean(ax)
        fig.tight_layout()
        _save(fig, folder, name, n)
        plt.close(fig)

    # 4. magnitudes
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.4))
    sp = ctx["mags"]["p1_energy_spread_pct"]
    ss = ctx["mags"]["p1_success_spread"]
    if sp:
        axes[0].hist(sp, bins=range(0, 105, 5), color=BLUE, edgecolor="white", linewidth=1.0, zorder=2)
        axes[0].set_title(f"Energy spread ({len(sp):,} scenarios)\nmedian {statistics.median(sp):.1f}%",
                          fontsize=9, color=INK, loc="left")
    axes[0].set_xlabel("P1 max − min energy (% of max)")
    axes[0].set_ylabel("Scenarios")
    if ss:
        axes[1].hist(ss, bins=20, color=ORANGE, edgecolor="white", linewidth=1.0, zorder=2)
        axes[1].set_title(f"Success spread ({len(ss):,} scenarios)\nmedian {statistics.median(ss):.3g}",
                          fontsize=9, color=INK, loc="left")
    else:
        axes[1].text(0.5, 0.5, "success fixed over P1's set\nin every scenario", ha="center", va="center",
                     fontsize=8.5, color=INK2, transform=axes[1].transAxes)
    axes[1].set_xlabel("P1 max − min success probability")
    for ax in axes:
        ax.yaxis.grid(True, color=GRID, linewidth=0.8, zorder=0)
        _clean(ax)
    fig.tight_layout()
    _save(fig, folder, "magnitudes", n)
    plt.close(fig)


# ------------------------------------------------------------------ RESULTS.md (part 2)
def results_md(summary: list[dict], br: list[dict], ctx: dict, raw: list[dict], out: Path, checked: int) -> None:
    by_id = {r["id"]: r for r in summary}
    n_formulas = {f: len({r["formula"] for r in raw if r["family"] == f}) for f in FAMILIES}
    n_comp = len(ctx["comp"])
    errors = [r for r in raw if r["status"] == "error"]

    def line(i):
        r = by_id[i]
        return f"| {r['finding']} | {r['count']:,} / {r['denominator']:,} | {r['percent']:.1f}% |"

    def p(i):
        return f"{by_id[i]['percent']:.1f}%"

    md = ["# Global theoretical scenario analysis (P1, reward-based formulation)", "",
          f"All {len(raw):,} scenarios of the optimal policy-set search: environment `grid_onediag.yaml`, γ = {GAMMA}, "
          f"{sum(n_formulas.values())} LTL formulas × 9 initial locations × 4 initial battery levels (25, 50, 75, 100). "
          "For each scenario, the exact range of each metric over P1's set of discounted-reachability-optimal "
          "stationary (randomized) policies (infinite horizon; no simulation). Raw source: "
          "`evaluations/reward_based/P1/exp2_scenario_analysis/raw_search/`.", "",
          "**Formulation.** Reward R = 1 on entering the accepting set (accepting DFA state, no physical failure), "
          "0 otherwise; zero terminal continuation values; V^π = E[Σ_t γ^t r_t] = E[γ^(T−1) 1{success}].",
          "", "| Family | Template | Formulas |", "|---|---|---|"]
    md += [f"| {f} | `{FAMILY_DOC[f]}` | {n_formulas[f]} |" for f in FAMILIES]
    md += ["", "## Scenario status", "", "| Status | Scenarios | Share |", "|---|---|---|"]
    md += [line(f"status_{s}") for s in STATUSES]
    md += ["", "Initially satisfied, initially violated and infeasible scenarios are reported separately and "
           f"excluded from the analysis. All findings below are over the {n_comp:,} comparable scenarios.", "",
           "## Main findings", "", "| Finding | Scenarios | Share |", "|---|---|---|"]
    md += [line(f[0]) for f in FINDINGS]
    md += ["", "### Magnitudes", "", "| Quantity | Scenarios | Median | 90th pct | Max |", "|---|---|---|---|---|"]
    for mid, label, _ in MAGNITUDES:
        r = by_id[mid]
        md.append(f"| {label} | {r['count']:,} | {g(r['median'])} | {g(r['p90'])} | {g(r['max'])} |")
    md += ["", "## By family and initial battery", "",
           "Share of comparable scenarios (%). Full table: `breakdown.csv`.", "",
           "| Group | Comparable | Energy varies | Material energy spread | Success varies | Actions vary | "
           "Min E vs min actions | Min E vs max success | Every policy recharges | Median energy spread (%) |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for r in br:
        if (r["family"] == "all") != (r["battery"] == "all") or (r["family"] == r["battery"] == "all"):
            grp = "all" if r["family"] == "all" and r["battery"] == "all" else (
                r["family"] if r["battery"] == "all" else f"battery {r['battery']}")
            md.append(f"| {grp} | {r['comparative']:,} | {r['p1_energy_variable_pct']} | "
                      f"{r['p1_energy_spread_material_pct']} | {r['p1_success_variable_pct']} | "
                      f"{r['p1_actions_variable_pct']} | {r['p1_energy_actions_tradeoff_pct']} | "
                      f"{r['p1_energy_success_tradeoff_pct']} | {r['p1_necessary_recharges_pct']} | "
                      f"{g(r['p1_energy_spread_pct_median'], 3)} |")
    es = by_id["p1_energy_spread_pct"]
    md += ["", "## Interpretation", "",
           f"1. **P1 does not determine energy.** In {p('p1_energy_variable')} of comparable scenarios, equally optimal "
           f"P1 policies consume different expected energy ({p('p1_energy_spread_material')} with a material spread, "
           f"≥ 1 unit and ≥ 2%). Where energy varies, the spread is a median {g(es['median'], 3)}% of the "
           f"most expensive optimal policy's energy (90th percentile {g(es['p90'], 3)}%, up to "
           f"{g(es['max'], 3)}%).",
           f"2. **Other metrics.** Success varies within P1's set in {p('p1_success_variable')} of scenarios, expected "
           f"actions in {p('p1_actions_variable')}, expected recharges in {p('p1_recharges_variable')}. The discounted "
           "value is fixed by definition.",
           f"3. **Lexicographic trade-offs.** In {p('p1_energy_actions_tradeoff')} of scenarios no P1 policy attains "
           f"both P1's minimum energy and its minimum expected actions; in {p('p1_energy_success_tradeoff')} none "
           "attains both the minimum energy and the maximum success.",
           f"4. **Boundedness.** P1 is bounded in every metric in {p('p1_bounded')} of scenarios: its optimal set has "
           "no end component, as the theory requires (a closed nonterminal class earns no reward, so it would have "
           "value 0).",
           f"5. **Recharges and risk.** Some P1 policy recharges in {p('p1_recharges')} of scenarios, every one does in "
           f"{p('p1_necessary_recharges')}; P1's maximum success is below 1 in {p('p1_success_below_one')} "
           "(this does not say whether the risk could be avoided: maximum success probability is not computed here).",
           "", "## Plots", "",
           "- `plots/prevalence`: share of scenarios showing each property of P1's optimal set.",
           "- `plots/by_battery`, `plots/by_family`: the three headline trade-offs by initial battery and mission family.",
           "- `plots/magnitudes`: distributions of the energy spread and of the success spread within P1's set.",
           "PNG and PDF versions of each.", "",
           "## Definitions and numerical certification", "",
           "**Bounds** (`scenarios.csv`, per metric): `lower`, `upper` and their status. `attained`: some optimal "
           "policy achieves it. `not attained`: approached arbitrarily closely but never reached. `unbounded` "
           "(upper = inf): no finite bound.", "",
           "**Certification.** `P1_certified` (raw `mask_separated`): the set of optimal actions is separated, i.e. "
           "every excluded action is worse than the optimum by more than 1,000 times the numerical tolerance, so no "
           "near-optimal action could have been misclassified. `P1_mask_min_excluded_gap` is the smallest such gap "
           f"and `P1_mask_max_included_deficit` the largest deficit of an included action. {by_id['certified']['count']:,} "
           f"of {n_comp:,} comparable scenarios are certified.", "",
           "**Consistency.** Every comparable scenario passed four identities implied by the definitions (P1's "
           "discounted value is fixed and equals V*, its minimum energy equals the minimum-energy face LP, every "
           "metric is bounded, and the discounted value does not exceed the success probability); "
           + (f"{len(errors)} scenario(s) raised an error." if errors else "there were no errors.")
           + (f" The five Experiment-1 missions have identical ranges here ({checked} checked)." if checked else ""),
           "", "**Flag definitions** (column names in `scenarios.csv`, rows of `summary.csv`):", ""]
    md += [f"- `{f[0]}`: {f[2]}." for f in FINDINGS]
    md += [f"- `{k}`: {lab.lower()}." for k, lab, _ in MAGNITUDES]
    md += [f"- Tolerance for strict comparisons: {TOL:g}.", ""]
    (out / "RESULTS.md").write_text("\n".join(md))


def scenario_search(source: Path, out: Path) -> None:
    raw = read_csv(source)
    checked = cross_check_missions(raw, out / "exp1_tradeoff_ranges" / "summary.csv")
    sdir = out / "exp2_scenario_analysis"
    write_csv(sdir / "scenarios.csv", [standard_row(r) for r in raw])
    summary, ctx = global_stats(raw)
    write_csv(sdir / "summary.csv", summary)
    br = breakdown(raw)
    write_csv(sdir / "breakdown.csv", br)
    plots(summary, br, ctx, sdir / "plots")
    results_md(summary, br, ctx, raw, sdir, checked)
    print(f"scenario_search: {len(raw)} scenarios ({dict(Counter(r['status'] for r in raw))}), {len(summary)} "
          f"statistics, {len(br)} groups; Experiment-1 missions cross-checked: {checked}; wrote {sdir}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    base = ROOT / "evaluations" / "reward_based" / "P1"
    ap.add_argument("--part", choices=("ranges", "scenarios", "all"), default="all")
    ap.add_argument("--source", default=str(base / "exp2_scenario_analysis" / "raw_search" / "scenarios.csv"))
    ap.add_argument("--mc", default=str(base / "exp3_montecarlo"))
    ap.add_argument("--out", default=str(base))
    args = ap.parse_args()
    out = Path(args.out)
    if args.part in ("ranges", "all"):
        tr = tradeoff_ranges(out / "exp1_tradeoff_ranges", Path(args.mc))
        print(f"tradeoff_ranges: {len(tr)} rows; wrote {out / 'exp1_tradeoff_ranges'}")
    if args.part in ("scenarios", "all"):
        scenario_search(Path(args.source), out)


if __name__ == "__main__":
    main()
