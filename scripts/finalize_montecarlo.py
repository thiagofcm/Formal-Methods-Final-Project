"""Finalize the Monte Carlo results from an existing run (no new simulation).

    python scripts/finalize_montecarlo.py --source <run folder of run_montecarlo.py --out>

Reads the per-policy episodes written by run_montecarlo.py and, inside the
experiment directory (default evaluations/planners/<planner>/exp3_montecarlo,
--planner P1, P2, P3 or P4; reward-based formulation):

  <mission>/<cond>/results/<policy>/episodes.csv   one per distinct policy:
        episode, success, energy, actions, recharges, discounted_return, outcome
  <mission>/<cond>/plots/{success,energy,actions}.{png,pdf}
        grouped bars (planner x two selections), 99% confidence intervals, exact values
        (P2/P3: if P2_cycle / P3_loop could not be built, see cycle_status.csv /
        loop_status.csv, only the boundary policy is shown)
  summary.csv      one row per selection (10), metrics over all episodes, exact values
  RESULTS.md       one table per mission and the main findings
  montecarlo_run.json  provenance of the reused run

Statistics are over all episodes (successful or not), like the exact values.
99% confidence intervals: Wilson score interval for the success probability,
mean +/- z * s / sqrt(n) for the other metrics.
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
sys.path.insert(0, str(ROOT))

Z99 = 2.5758293035489
SETS = ("P1",)   # the planner of this run (set from --planner)
# the two selections per planner: (first, second)
PAIRS = {"P1": ("P1_minE", "P1_maxE"), "P2": ("P2_minE", "P2_cycle"),
         "P3": ("P3_minA", "P3_loop"), "P4": ("P4_minA", "P4_maxA")}
TICK = {"P1_minE": "min\nenergy", "P1_maxE": "max\nenergy", "P2_minE": "min\nenergy", "P2_cycle": "cycle\nε = 0.1",
        "P3_minA": "min\nactions", "P3_loop": "loop\nε = 0.1", "P4_minA": "min\nactions", "P4_maxA": "max\nactions"}
SHORT = {"P1_minE": "min energy", "P1_maxE": "max energy", "P2_minE": "min energy", "P2_cycle": "cycle, ε=0.1",
         "P3_minA": "min actions", "P3_loop": "loop, ε=0.1", "P4_minA": "min actions", "P4_maxA": "max actions"}
KIND = {"P1_minE": "minimum boundary", "P1_maxE": "maximum boundary", "P2_minE": "minimum boundary",
        "P2_cycle": "representative loop (ε = 0.1)", "P3_minA": "minimum boundary",
        "P3_loop": "representative loop (ε = 0.1)", "P4_minA": "minimum boundary", "P4_maxA": "maximum boundary"}
METRICS = ("success", "discounted", "energy", "actions", "recharges")

BLUE, ORANGE = "#257de0", "#f47230"          # categorical slots 1-2 of the reference palette
ORANGE_LIGHT = "#fbc4a6"                      # tone-on-tone ground for the textured loop bars
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"


# ------------------------------------------------------------------ statistics
def wilson(k: int, n: int, z: float = Z99) -> tuple[float, float]:
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    lo, hi = max(0.0, c - h), min(1.0, c + h)
    return min(lo, p), max(hi, p)          # guard against rounding at p = 0 or 1


def stats(episodes: list[dict]) -> dict:
    n = len(episodes)
    out: dict = {"episodes": n,
                 "truncated_episodes": sum(e["outcome"] == "truncated" for e in episodes)}
    k = sum(e["success"] for e in episodes)
    out["success_mean"] = k / n
    out["success_std"] = statistics.stdev([float(e["success"]) for e in episodes]) if n > 1 else 0.0
    out["success_ci99_low"], out["success_ci99_high"] = wilson(k, n)
    for m, col in (("discounted", "discounted_return"), ("energy", "energy"), ("actions", "actions"),
                   ("recharges", "recharges")):
        xs = [float(e[col]) for e in episodes]
        mean, sd = statistics.fmean(xs), (statistics.stdev(xs) if n > 1 else 0.0)
        out[f"{m}_mean"], out[f"{m}_std"] = mean, sd
        out[f"{m}_ci99_low"], out[f"{m}_ci99_high"] = mean - Z99 * sd / math.sqrt(n), mean + Z99 * sd / math.sqrt(n)
    return out


# ------------------------------------------------------------------ io
def read_csv(path: Path) -> list[dict]:
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def simplify(raw: list[dict]) -> list[dict]:
    out = []
    for r in raw:
        outcome = r["outcome"] if r["outcome"] != "failure" else f"failure ({r['failure_reason']})"
        out.append({"episode": int(r["episode"]), "success": int(r["outcome"] == "success"),
                    "energy": int(r["energy"]), "actions": int(r["actions"]), "recharges": int(r["recharges"]),
                    "discounted_return": float(r["discounted_return"]), "outcome": outcome})
    return out


def fmt(x: float, d: int = 3) -> str:
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return ""
    if abs(x) >= 100:
        return f"{x:.1f}"
    return f"{x:.{d}f}".rstrip("0").rstrip(".") if d else f"{x:.0f}"


# ------------------------------------------------------------------ plots
def plot_mission(rows: dict[str, dict], title: str, folder: Path, episodes: int) -> list[Path]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": INK2,
                         "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                         "hatch.color": ORANGE, "hatch.linewidth": 1.0})
    specs = [("success", "Success probability", "Success probability", "success"),
             ("energy", "Mean energy consumption", "Mean energy consumed per episode (energy units)", "energy"),
             ("actions", "Mean number of actions", "Mean actions per episode (actions)", "actions")]
    paths = []
    width, gap = 0.36, 0.02
    for metric, name, ylabel, fname in specs:
        fig, ax = plt.subplots(figsize=(7.2, 4.6))
        any_shared = False
        top = 0.0
        for gi, s in enumerate(SETS):
            for j, role in enumerate(PAIRS[s]):
                if role not in rows:          # P2_cycle not available (see cycle_status.csv)
                    continue
                r = rows[role]
                x = gi + (j - 0.5) * (width + gap)
                mean = r[f"{metric}_mean"]
                lo, hi = r[f"{metric}_ci99_low"], r[f"{metric}_ci99_high"]
                loop = role in ("P2_cycle", "P3_loop")
                color = BLUE if j == 0 else (ORANGE_LIGHT if loop else ORANGE)
                ax.bar(x, mean, width, color=color, edgecolor=ORANGE if loop else "white",
                       linewidth=1.0 if loop else 0.0, hatch="////" if loop else None, zorder=2)
                ax.errorbar(x, mean, yerr=[[mean - lo], [hi - mean]], fmt="none", ecolor=INK, elinewidth=1.0,
                            capsize=3, capthick=1.0, zorder=3)
                ax.scatter([x], [r[f"{metric}_theory"]], marker="D", s=14, color="white", edgecolor=INK,
                           linewidth=1.0, zorder=4)
                label = f"{mean:.3f}" if metric == "success" else f"{mean:.1f}"
                ax.text(x, hi, label + "\n", ha="center", va="bottom", fontsize=7, color=INK, zorder=5,
                        linespacing=0.6)
                top = max(top, hi, r[f"{metric}_theory"])
                shared = r["shared_with_in_planner"]
                any_shared |= shared
                tick = TICK[role] + "*" if shared and j == 1 else TICK[role]
                ax.text(x, -0.03, tick, ha="center", va="top", fontsize=7, color=INK2, linespacing=1.1,
                        transform=ax.get_xaxis_transform())
        ax.set_xticks(range(len(SETS)))
        ax.set_xticklabels(SETS, fontsize=10, color=INK, fontweight="bold")
        ax.tick_params(axis="x", length=0, pad=30)
        ax.set_xlim(-0.6, len(SETS) - 0.4)
        ax.set_ylim(0, (1.08 if metric == "success" else 1.15) * top if top > 0 else 1)
        if metric == "success":
            ax.set_ylim(0, 1.12)
        ax.set_ylabel(ylabel)
        ax.set_title(f"{title}\n{name}", fontsize=10, color=INK, loc="left")
        ax.yaxis.grid(True, color=GRID, linewidth=0.8, zorder=0)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        handles = [Patch(facecolor=BLUE, label="Policy 1: minimum boundary")]
        if any(PAIRS[s][1] in rows and PAIRS[s][1] not in ("P2_cycle", "P3_loop") for s in SETS):
            handles.append(Patch(facecolor=ORANGE, label="Policy 2: maximum boundary"))
        if any(PAIRS[s][1] in rows and PAIRS[s][1] in ("P2_cycle", "P3_loop") for s in SETS):
            handles.append(Patch(facecolor=ORANGE_LIGHT, edgecolor=ORANGE, hatch="////",
                                 label="Policy 2: representative loop, ε = 0.1 (not a bound)"))
        handles += [Line2D([], [], color=INK, marker="|", linestyle="none", markersize=9, label="99% CI"),
                   Line2D([], [], marker="D", color="white", markeredgecolor=INK, linestyle="none", markersize=5,
                          label="Exact value (theory)")]
        ax.legend(handles=handles, fontsize=7.5, frameon=False, loc="upper center", ncol=3,
                  bbox_to_anchor=(0.5, -0.2), columnspacing=1.2, handlelength=1.6)
        foot = (f"Monte Carlo over {episodes:,} episodes per policy; all episodes included."
                + ("  * Same policy as the planner's other selection (boundaries coincide; one simulation)."
                   if any_shared else ""))
        fig.tight_layout()
        fig.text(0.01, -0.02, foot, fontsize=6.5, color=INK2, transform=fig.transFigure)
        for ext in ("png", "pdf"):
            p = folder / f"{fname}.{ext}"
            fig.savefig(p, dpi=200 if ext == "png" else None, bbox_inches="tight")
            paths.append(p)
        plt.close(fig)
    return paths


# ------------------------------------------------------------------ main
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--planner", choices=("P1", "P2", "P3", "P4"), default="P1")
    ap.add_argument("--root", default=None, help="default: evaluations/planners/<planner>/exp3_montecarlo")
    ap.add_argument("--source", required=True, help="output folder of run_montecarlo.py --out")
    args = ap.parse_args()
    args.root = args.root or str(ROOT / "evaluations" / "planners" / args.planner / "exp3_montecarlo")
    global SETS
    SETS = (args.planner,)
    root, src = Path(args.root), Path(args.source)
    notes = json.loads((root / "notes.json").read_text()) if (root / "notes.json").exists() else {}

    summary, md_missions, runs = [], [], []
    for mdir in sorted(p for p in root.iterdir() if p.is_dir() and (p / "mission.json").exists()):
        spec = json.loads((mdir / "mission.json").read_text())
        for cond, battery in zip(spec["conditions"], spec["initial_batteries"]):
            sel = read_csv(mdir / cond / "theory" / "selected_policies.csv")
            ranges = {r["set"]: r for r in read_csv(mdir / cond / "theory" / "ranges.csv")}
            by_role = {r["role"]: r for r in sel}
            # distinct policies: copy simplified episodes, compute statistics
            st: dict[str, dict] = {}
            for r in sel:
                if r["evaluate"] != "True":
                    continue
                rdir = src / mdir.name / cond / "results" / r["role"]
                run = json.loads((rdir / "run.json").read_text())
                if run["experiment_id"] != r["experiment_id"] or run["policy_file"] != f"{cond}/{r['policy_file']}":
                    raise RuntimeError(f"{rdir}: run does not match {r['experiment_id']}")
                eps = simplify(read_csv(rdir / "episodes.csv"))
                if len(eps) != run["episodes"]:
                    raise RuntimeError(f"{rdir}: {len(eps)} episodes, expected {run['episodes']}")
                write_csv(mdir / cond / "results" / r["role"] / "episodes.csv", eps)
                st[r["role"]] = stats(eps)
                runs.append(run)
            for placeholder in (mdir / cond / "results" / "README.md", mdir / cond / "plots" / "README.md"):
                if placeholder.exists():
                    placeholder.unlink()
            # one row per selection
            rows: dict[str, dict] = {}
            for s in SETS:
                for role in PAIRS[s]:
                    if role not in by_role:   # not selected (P2_cycle unavailable: cycle_status.csv)
                        continue
                    r = by_role[role]
                    run_role = r["same_as"] or role
                    x = st[run_role]
                    other = [o for o in PAIRS[s] if o != role][0]
                    row = {"mission": r["mission"], "formula": spec["formula"],
                           "initial_state": f"({spec['initial_location']}, {battery})", "planner": s,
                           "selection": role, "selection_type": KIND[role],
                           "evaluated_policy": f"{r['mission']}-{cond}-{run_role}",
                           "shared_with": ", ".join(o["role"] for o in sel
                                                    if o["role"] != role and (o["same_as"] or o["role"]) == run_role),
                           "episodes": x["episodes"], "truncated_episodes": x["truncated_episodes"]}
                    for m in METRICS:
                        row[f"{m}_mean"] = x[f"{m}_mean"]
                        row[f"{m}_std"] = x[f"{m}_std"]
                        row[f"{m}_ci99_low"] = x[f"{m}_ci99_low"]
                        row[f"{m}_ci99_high"] = x[f"{m}_ci99_high"]
                        row[f"{m}_theory"] = float(r[m])
                    row["shared_with_in_planner"] = (other in by_role
                                                     and (by_role[other]["same_as"] or other) == run_role)
                    rows[role] = row
            folder = mdir / cond / "plots"
            folder.mkdir(parents=True, exist_ok=True)
            title = f"{spec['mission_id']}: {spec['formula']} from ({spec['initial_location']}, {battery})"
            plot_mission(rows, title, folder, next(iter(st.values()))["episodes"])
            for role in rows:
                rows[role].pop("shared_with_in_planner")
                summary.append(rows[role])
            md_missions.append((spec, cond, battery, rows, ranges, mdir.name))
            # status in mission.json
            spec["monte_carlo"]["status"] = (f"completed: {runs[-1]['episodes']} episodes per distinct policy, "
                                             f"seed {runs[-1]['seed']}")
            (mdir / "mission.json").write_text(json.dumps(spec, indent=1) + "\n")
            readme = mdir / "README.md"
            readme.write_text(readme.read_text().replace(
                "Monte Carlo: not run yet.",
                f"Monte Carlo: {runs[-1]['episodes']} episodes per distinct policy, results in `{cond}/results/`, "
                f"plots in `{cond}/plots/`, overview in `../RESULTS.md`."))

    write_csv(root / "summary.csv", summary)
    seeds = {(r["seed"], r["action_seed"], r["episodes"], r["max_actions"], r["gamma"]) for r in runs}
    (root / "montecarlo_run.json").write_text(json.dumps({
        "source": f"scripts/run_montecarlo.py output in {src} (finalized, no new simulation)",
        "distinct_policies": len(runs), "selections": len(summary),
        "episodes_per_policy": runs[0]["episodes"], "seed": runs[0]["seed"], "action_seed": runs[0]["action_seed"],
        "max_actions": runs[0]["max_actions"], "gamma": runs[0]["gamma"], "consistent": len(seeds) == 1,
        "policies": sorted(r["experiment_id"] for r in runs)}, indent=1) + "\n")
    top = root / "README.md"
    top.write_text(top.read_text().replace(
        "Prepared (policies selected, extracted and verified); **Monte Carlo not run yet**.",
        f"Policies selected, extracted and verified; Monte Carlo completed ({runs[0]['episodes']:,} episodes per "
        "distinct policy): see `RESULTS.md` and `summary.csv`."))
    write_results_md(root, md_missions, notes, runs[0])
    print(f"wrote {len(runs)} episode files, {len(summary)} summary rows, {3 * len(md_missions)} plots (png+pdf), "
          f"RESULTS.md in {root}")


def write_results_md(root: Path, missions, notes: dict, run: dict) -> None:
    n = run["episodes"]
    n_sel = sum(len(PAIRS[s]) for s in SETS)
    pl = SETS[0]
    status_file = root / ("loop_status.csv" if pl == "P3" else "cycle_status.csv")
    cycles = {(r["mission"], r["condition"]): r for r in read_csv(status_file)} if status_file.exists() else {}
    trunc = sum(r["truncated_episodes"] for _, _, _, rows, _, _ in missions for r in rows.values())
    disc = (f"undiscounted planner (γ = 1); discounted return reported at γ = {run['gamma']}" if pl in ("P2", "P3") else
            f"discount γ = {run['gamma']}")
    md = [f"# Monte Carlo results ({pl}, reward-based formulation)", "",
          f"Environment `grid_onediag.yaml`, {disc}. {n:,} episodes per distinct policy "
          f"(seed {run['seed']}, action limit {run['max_actions']}; "
          + ("no episode was truncated" if trunc == 0 else f"{trunc} truncated episode(s)") + f"). Five missions, "
          f"{n_sel} policy selections each ({sum(len(x[3]) for x in missions)} in all); identical selections share one simulation and "
          "report the same results.", "",
          "Every metric is averaged over **all** episodes (successful or not), as are the exact values. Cells: "
          "Monte Carlo mean ± empirical standard deviation, with the exact value in brackets. Success: empirical "
          "rate [exact probability]. Discounted return (reward-based: R = 1 on entering the accepting set): "
          "γ^(T−1) on a success after T actions, 0 otherwise.", "",
          ("**Selections.** `P1_minE` and `P1_maxE` are the *boundary* policies of P1's optimal set for expected "
           "energy (fewest expected actions among each); their exact values are the attained extremes of the set."
           if pl == "P1" else
           "**Selections.** `P4_minA` and `P4_maxA` are the *boundary* policies of P4's optimal set for expected "
           "actions (fewest expected actions among each). P4's set is P1's set of minimum-energy policies, and "
           "the P4 planner returns the normalized optimal occupation measure from the initial state; "
           "`coincidences.csv` records whether the selections are the same policy as each other, as P1_minE "
           "(P1's Experiment 3) and as the planner's policy."
           if pl == "P4" else
           "**Selections.** `P3_minA` is the minimum-expected-actions policy of P3's optimal set (P2's "
           "minimum-energy policies): its exact actions are the attained lower bound of the set, and its success "
           "and energy are fixed over the set (V2 and P3's minimum energy). `P3_loop` is P3_minA diverted into "
           "a zero-energy loop, recharging at a full charger, which it repeats with probability 1 − ε = 0.9 per "
           "visit: same success and energy, more actions and recharges; a *representative* of the unbounded part "
           "of P3's set, not a bound (the supremum of actions is ∞). The P3 planner returns the normalized "
           "optimal occupation measure from the initial state; `loop_status.csv` records whether P3_loop was "
           "built (`none_theoretical`: no zero-energy end component; `construction_failed`: one exists but the "
           "construction found none) and whether P3_minA coincides with P2_minE (P2's Experiment 3) and with "
           "the planner's policy."
           if pl == "P3" else
           "**Selections.** `P2_minE` is the minimum-energy policy of P2's optimal set (fewest expected actions "
           "among those): its exact energy is the attained lower bound of the set. `P2_cycle` is P2_minE diverted "
           "into an energy-consuming charger cycle that it leaves with probability ε = 0.1 per visit: it still "
           "succeeds with probability V2 and terminates almost surely, but its energy and actions are a "
           "*representative* of the unbounded part of P2's set, not a bound (the supremum is ∞; smaller ε "
           "gives arbitrarily large values). `cycle_status.csv` records why P2_cycle would be missing "
           "(`none_theoretical`: no energy-consuming end component in P2's set; `construction_failed`: one "
           "exists but the construction found none)."),
          ""]
    for spec, cond, battery, rows, ranges, folder in missions:
        mid = spec["mission_id"]
        md += [f"## {mid}: `{spec['formula']}` from ({spec['initial_location']}, {battery})", ""]
        nt = notes.get(mid, {})
        if nt.get("purpose"):
            md += [nt["purpose"], ""]
        md += ["| Planner | Selection | Type | Success | Discounted return | Energy | Actions | Recharges |",
               "|---|---|---|---|---|---|---|---|"]
        for s in SETS:
            for role in PAIRS[s]:
                if role not in rows:
                    cy = cycles.get((mid, cond), {})
                    md.append(f"| {s} | {SHORT[role]} | not available: {cy.get('status', 'not selected')} | "
                              "– | – | – | – | – |")
                    continue
                r = rows[role]
                shared = f" (= {r['shared_with']})" if r["shared_with"] else ""
                cells = [f"{r['success_mean']:.3f} [{r['success_theory']:.3f}]"]
                for m in ("discounted", "energy", "actions", "recharges"):
                    d = 3 if m == "discounted" else 2
                    cells.append(f"{fmt(r[f'{m}_mean'], d)} ± {fmt(r[f'{m}_std'], d)} [{fmt(r[f'{m}_theory'], d)}]")
                md.append(f"| {s} | {SHORT[role]}{shared} | {r['selection_type']} | " + " | ".join(cells) + " |")
        md += ["", f"Exact ranges over {pl}'s optimal set:", "",
               "| Set | Success | Discounted | Energy | Actions | Recharges |", "|---|---|---|---|---|---|"]
        for s in SETS:
            md.append(f"| {s} | " + " | ".join(ranges[s][m] for m in METRICS) + " |")
        md += ["", f"Plots: [`success`]({folder}/{cond}/plots/success.png), [`energy`]({folder}/{cond}/plots/energy.png), "
               f"[`actions`]({folder}/{cond}/plots/actions.png) (PDF versions alongside).", ""]
        if nt.get("mc"):
            md += [nt["mc"], ""]
    if notes.get("findings"):
        md += ["## Main findings", ""] + [f"{i}. {f}" for i, f in enumerate(notes["findings"], 1)] + [""]
    (root / "RESULTS.md").write_text("\n".join(md))


if __name__ == "__main__":
    main()
