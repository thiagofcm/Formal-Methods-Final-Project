"""Monte Carlo evaluation of the prepared experiments (evaluations/planners/<planner>/exp3_montecarlo/...).

    python scripts/run_montecarlo.py --episodes 10000                 # full run, into each bXXX/results/
    python scripts/run_montecarlo.py --episodes 500 --out /tmp/pilot  # pilot, mirrored under --out
    python scripts/run_montecarlo.py --planner P2 --episodes 1000     # P2's experiments (default P1)

Reads the experiment directory written by prepare_montecarlo.py (mission.json,
environment.yaml, bXXX/theory/selected_policies.csv, bXXX/policies/*.json) and
simulates every distinct policy once (rows with evaluate = True); selections
that are identical to another one (same_as) are reported with that policy's
results. Policies and theory are never modified.

Per distinct policy, before simulating, the exact metrics are recomputed from
the saved policy file with robot_env.analysis.exact_metrics.analyze (an implementation
independent of the one that produced the theory files) and must agree with
selected_policies.csv. Then config.episodes episodes are run with the
(deterministic or randomized) policy, seed --seed for every policy (common
random numbers within a mission), action limit from mission.json.

Output per policy (<cond>/results/<role>/): episodes.csv, summary.csv (the
evaluator's), comparison.csv (Monte Carlo mean, standard error and 99%
confidence interval against the exact value for success, discounted
reachability, energy, actions, recharges; all over every episode, as the exact
values are) and run.json. Top level: montecarlo_summary.csv (one row per
selection: 40 rows) and montecarlo_comparison.csv.
"""

from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import csv
import json
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

METRICS = ("success", "discounted", "energy", "actions", "recharges")
Z99 = 2.5758293035489
EXACT_RTOL = 1e-9


def load_jobs(root: Path, only: set[str] | None) -> tuple[list[dict], list[dict]]:
    jobs, selections = [], []
    for mdir in sorted(p for p in root.iterdir() if p.is_dir() and (p / "mission.json").exists()):
        spec = json.loads((mdir / "mission.json").read_text())
        for cond, battery in zip(spec["conditions"], spec["initial_batteries"]):
            with open(mdir / cond / "theory" / "selected_policies.csv", newline="") as fh:
                rows = list(csv.DictReader(fh))
            for r in rows:
                r["mission_folder"] = mdir.name
                selections.append(r)
                if r["evaluate"] != "True" or (only and r["experiment_id"] not in only):
                    continue
                jobs.append({"mission_dir": str(mdir), "condition": cond, "battery": int(battery),
                             "location": spec["initial_location"], "gamma": spec["gamma"],
                             "max_actions": spec["monte_carlo"]["max_actions"], "row": r})
    return jobs, selections


def _mc_stats(summary: dict, episodes: list) -> dict[str, tuple[float, float]]:
    """(mean, standard error) over all episodes, for each metric."""
    n = len(episodes)

    def mse(xs):
        m = sum(xs) / n
        var = sum((x - m) ** 2 for x in xs) / (n - 1) if n > 1 else 0.0
        return m, math.sqrt(var / n)

    return {"success": mse([float(e.outcome == "success") for e in episodes]),
            "discounted": mse([e.discounted_return for e in episodes]),
            "energy": mse([float(e.energy) for e in episodes]),
            "actions": mse([float(e.actions) for e in episodes]),
            "recharges": mse([float(e.recharges) for e in episodes])}


def run_job(job: dict, episodes: int, seed: int, out_root: Path | None) -> dict:
    from robot_env import RobotMDP, load_config
    from robot_env.analysis.monte_carlo import EvaluationConfig, evaluate, write_csv, write_row_csv
    from robot_env.policies.deterministic import ProductPolicy
    from robot_env.analysis.exact_metrics import analyze
    from robot_env.policies.stochastic import StochasticProductPolicy

    t0 = time.perf_counter()
    mdir, r = Path(job["mission_dir"]), job["row"]
    mdp = RobotMDP(load_config(mdir / "environment.yaml"))
    path = mdir / job["condition"] / r["policy_file"]
    fmt = json.loads(path.read_text())["format"]
    cls = ProductPolicy if fmt == "robot-env/product-policy" else StochasticProductPolicy
    policy = cls.load(path, mdp=mdp)

    # exact metrics from the saved file, independent implementation
    from robot_env.environment.model import State
    an = analyze(policy, State(job["location"], job["battery"]), job["gamma"])
    exact = {"success": an.success_probability, "discounted": an.discounted_value,
             "energy": an.expected_energy, "actions": an.expected_actions, "recharges": an.expected_recharges}
    if not an.terminates:
        raise RuntimeError(f"{r['experiment_id']}: saved policy does not terminate")
    for m in METRICS:
        theory = float(r[m])
        if abs(exact[m] - theory) > EXACT_RTOL * max(1.0, abs(theory)):
            raise RuntimeError(f"{r['experiment_id']}: exact {m} of the saved policy {exact[m]} != theory {theory}")

    cfg = EvaluationConfig(job["location"], job["battery"], job["gamma"], episodes=episodes,
                           max_actions=job["max_actions"], seed=seed)
    ev = evaluate(policy, cfg)
    t_sim = time.perf_counter() - t0
    stats = _mc_stats(ev.summary, ev.episodes)
    comp = []
    for m in METRICS:
        mean, se = stats[m]
        z = (mean - exact[m]) / se if se > 0 else (0.0 if abs(mean - exact[m]) <= 1e-12 else math.inf)
        comp.append({"metric": m, "exact": exact[m], "mc_mean": mean, "mc_stderr": se,
                     "ci99_low": mean - Z99 * se, "ci99_high": mean + Z99 * se,
                     "z": z, "exact_in_ci99": abs(z) <= Z99})
    base = (out_root / job["mission_dir"].split("/")[-1] if out_root else mdir) / job["condition"] / "results"
    folder = base / r["role"]
    write_csv(ev, folder)
    with open(folder / "comparison.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(comp[0]))
        w.writeheader()
        w.writerows(comp)
    run = {"experiment_id": r["experiment_id"], "policy_file": str(path.relative_to(mdir)), "episodes": episodes,
           "seed": seed, "action_seed": None, "max_actions": job["max_actions"], "gamma": job["gamma"],
           "seconds": round(t_sim, 3), "policy_type": ev.summary["policy_type"]}
    from robot_env.analysis.monte_carlo import policy_seed
    run["action_seed"] = policy_seed(seed)
    (folder / "run.json").write_text(json.dumps(run, indent=1) + "\n")
    return {"row": r, "exact": exact, "comp": comp, "summary": ev.summary, "seconds": t_sim,
            "actions_total": sum(e.actions for e in ev.episodes), "folder": str(folder)}


def progress(done: int, total: int, t0: float, last: str) -> None:
    el = time.perf_counter() - t0
    eta = el / done * (total - done) if done else 0.0
    bar = "#" * int(40 * done / total) + "-" * (40 - int(40 * done / total))
    print(f"[{bar}] {done}/{total} policies ({100 * done / total:5.1f}%)  elapsed {el:7.1f} s  "
          f"ETA {eta:7.1f} s  last: {last}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--planner", choices=("P1", "P2", "P3", "P4"), default="P1")
    ap.add_argument("--root", default=None, help="default: evaluations/planners/<planner>/exp3_montecarlo")
    ap.add_argument("--episodes", type=int, required=True)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    ap.add_argument("--out", default=None, help="write results under this folder instead of the experiment tree")
    ap.add_argument("--only", nargs="*", help="experiment ids to run")
    args = ap.parse_args()
    args.root = args.root or str(ROOT / "evaluations" / "planners" / args.planner / "exp3_montecarlo")

    root = Path(args.root)
    out_root = Path(args.out) if args.out else None
    jobs, selections = load_jobs(root, set(args.only) if args.only else None)
    print(f"{len(jobs)} distinct policies, {len(selections)} selections, {args.episodes} episodes each, "
          f"seed {args.seed}, {args.workers} workers", flush=True)
    t0 = time.perf_counter()
    results: dict[str, dict] = {}
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(run_job, j, args.episodes, args.seed, out_root): j for j in jobs}
        for k, f in enumerate(as_completed(futs), 1):
            res = f.result()
            results[res["row"]["experiment_id"]] = res
            progress(k, len(jobs), t0, res["row"]["experiment_id"])
    wall = time.perf_counter() - t0

    # one row per selection (identical selections report the evaluated policy's results)
    dest = out_root or root
    summary_rows, comp_rows = [], []
    for sel in selections:
        res = results.get(sel["experiment_id"])
        if res is None:
            continue
        s = res["summary"]
        row = {"mission": sel["mission"], "condition": sel["condition"], "selection": sel["role"],
               "set": sel["set"], "experiment_id": sel["experiment_id"],
               "evaluated_as": "own run" if sel["evaluate"] == "True" else f"same run as {sel['same_as']}",
               "note": sel.get("note", ""), "episodes": s["episodes"], "seed": s["seed"],
               "success_rate_pct": s["success_rate_pct"], "failure_rate_pct": s["failure_rate_pct"],
               "truncation_rate_pct": s["truncation_rate_pct"],
               "exact_p_truncated": sel.get(f"p_truncated_{s['max_actions']}", "")}
        for c in res["comp"]:
            m = c["metric"]
            row.update({f"{m}_exact": c["exact"], f"{m}_mc": c["mc_mean"], f"{m}_se": c["mc_stderr"],
                        f"{m}_z": c["z"]})
            comp_rows.append({"experiment_id": sel["experiment_id"], "selection": sel["role"], **c})
        for m in ("energy", "actions", "recharges"):
            row[f"{m}_std_all"] = s[f"{m}_std_all"]
        summary_rows.append(row)
    dest.mkdir(parents=True, exist_ok=True)
    for name, rows in (("montecarlo_summary.csv", summary_rows), ("montecarlo_comparison.csv", comp_rows)):
        with open(dest / name, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    sim = sum(r["seconds"] for r in results.values())
    acts = sum(r["actions_total"] for r in results.values())
    zs = [abs(c["z"]) for r in results.values() for c in r["comp"]]
    outside = sum(not c["exact_in_ci99"] for r in results.values() for c in r["comp"])
    print(f"done: {len(results)} policies in {wall:.1f} s wall ({sim:.1f} s summed, {acts} simulated actions, "
          f"{acts / sim:.0f} actions/s per worker); max |z| {max(zs):.2f}; exact outside 99% CI: "
          f"{outside} of {len(zs)}; wrote {dest}", flush=True)


if __name__ == "__main__":
    main()
