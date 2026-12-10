"""Theoretical comparison tables: metric ranges over P1-P4's optimal policy sets.

    python scripts/policy_set_tables.py                       # default representative missions
    python scripts/policy_set_tables.py --mission "F at_CH2" CH 100 --mission "F(at_D & F at_B)" CH2 100

For each mission and initial state, the five metrics (success, discounted
reachability at --gamma, expected energy, actions, recharges) are bounded over
each planner's full set of optimal stationary randomized policies
(robot_env/policy_sets.py). Exact, infinite horizon, no simulation. Notation:
a single value = fixed over the set; [a, b] attained bounds; (a, ... = infimum
not attained; ..., ∞) = unbounded, with the end component (repeatable loop)
that causes it. Writes <out>/tables.md and <out>/ranges.csv.
"""

from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import csv
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

DEFAULT_MISSIONS = [
    ("F at_CH2", "CH", 100),
    ("F(at_D & F at_B)", "CH2", 100),
    ("F at_A & F at_CH", "D", 100),
    ("F(at_B & F at_E)", "CH2", 50),
    ("F(at_CH2 & F(at_A & F at_CH))", "B", 100),
    ("F(at_A & F(at_CH2 & F at_CH))", "CH2", 100),
    ("F(at_A & F(at_CH2 & F at_CH))", "G", 25),
    ("!at_CH U at_CH2", "B", 50),
]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(ROOT / "configs" / "grid_onediag.yaml"))
    ap.add_argument("--gamma", type=float, default=0.95)
    ap.add_argument("--mission", nargs=3, action="append", metavar=("FORMULA", "LOCATION", "BATTERY"))
    ap.add_argument("--out", default=str(ROOT / "evaluations" / "policy_sets" / "grid_onediag_g0.95"))
    args = ap.parse_args()

    from robot_env import RobotMDP, State, load_config
    from robot_env.planners.p1_discounted_reachability import plan
    from robot_env.analysis.policy_sets import METRICS, analyze_policy_sets, format_table
    from robot_env.planners.p2_max_success_min_actions import plan_reachability_product

    missions = [(f, l, int(b)) for f, l, b in args.mission] if args.mission else DEFAULT_MISSIONS
    mdp = RobotMDP(load_config(args.config))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    md = [f"# Optimal policy sets: {Path(args.config).name}, gamma {args.gamma}", "",
          "Ranges over all stationary randomized policies optimal for each objective (exact, infinite "
          "horizon). Single value: fixed over the set. [a, b]: attained bounds. (a: infimum not attained. "
          "∞): unbounded, caused by the listed end component (a loop the set can repeat with any "
          "probability while keeping its objective optimal).", ""]
    rows, cache = [], {}
    for formula, loc, bat in missions:
        t = time.perf_counter()
        if formula not in cache:
            p1 = plan(formula, mdp, args.gamma)
            cache[formula] = (p1, plan_reachability_product(p1.product, _compiled=p1._c))
        p1, p2 = cache[formula]
        sets = analyze_policy_sets(p1, p2, State(loc, bat), args.gamma)
        secs = time.perf_counter() - t
        md += [f"## `{formula}` from ({loc}, {bat})", "", format_table(sets)]
        notes = []
        for k, s in sets.items():
            for m in METRICS:
                r = s.ranges[m]
                if r.unbounded:
                    ec = r.unbounded_by[0]
                    w = ", ".join(f"ε={e:g}: {v:.4g}" for e, v in r.witness)
                    notes.append(f"- {k} {m} unbounded: {len(r.unbounded_by)} end component(s), e.g. "
                                 f"{ec.describe(3)}; exact π_ε witness {w}")
            if not s.mask.separated:
                notes.append(f"- {k}: mask {s.mask.name} NOT separated (max included deficit "
                             f"{s.mask.max_included_deficit:.2e}, min excluded {s.mask.min_excluded_gap:.2e})")
        md += notes + ["", f"_{secs:.2f} s; masks: " + ", ".join(
            f"{k} {s.mask.name} tol {s.mask.tolerance:.0e}, max incl. {s.mask.max_included_deficit:.0e}, "
            f"min excl. {s.mask.min_excluded_gap if s.mask.min_excluded_gap is None else f'{s.mask.min_excluded_gap:.2g}'}"
            for k, s in sets.items()) + "_", ""]
        for k, s in sets.items():
            rows.append({"formula": formula, "location": loc, "battery": bat, **s.row()})
        print(f"{formula} from ({loc}, {bat}): {secs:.2f} s")
        print(format_table(sets))
    (out / "tables.md").write_text("\n".join(md), encoding="utf-8")
    cols: list[str] = []
    for r in rows:
        cols += [k for k in r if k not in cols]
    with open(out / "ranges.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {out / 'tables.md'} and {out / 'ranges.csv'}")


if __name__ == "__main__":
    main()
