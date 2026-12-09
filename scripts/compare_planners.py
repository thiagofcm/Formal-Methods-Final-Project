"""Compare P1 (discounted reachability) and P4 (energy-aware discounted reachability).

    python scripts/compare_planners.py "F(at_B & F at_D)" --location A --battery 100 --gamma 0.95

Plans once (P4 reuses P1's value iteration), evaluates both policies under the
same mission, initial state, seed and episode settings (identical seeds mean
both policies draw the same random numbers), and writes
    evaluations/comparisons/<run>/P1/{episodes,summary}.csv
    evaluations/comparisons/<run>/P4/{episodes,summary}.csv
    evaluations/comparisons/<run>/comparison.csv
plus the checks V^{pi4}(x0) = V^{pi1}(x0) and C^{pi4}(x0) <= C^{pi1}(x0).
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from robot_env import RobotMDP, State, load_config  # noqa: E402
from robot_env.energy_planning import plan_energy_from  # noqa: E402
from robot_env.evaluation import (  # noqa: E402
    DEFAULT_EPISODES,
    DEFAULT_MAX_ACTIONS,
    EvaluationConfig,
    evaluate,
    run_name,
    write_csv,
)
from robot_env.planning import DEFAULT_ACCURACY, MissionInfeasibleError, plan  # noqa: E402

COLUMNS = [
    "planner", "predicted_value", "policy_value", "policy_terminates", "predicted_energy",
    "success_rate_pct", "failure_rate_pct", "truncation_rate_pct",
    "empirical_discounted_value", "empirical_value_stderr",
    "actions_mean_success", "actions_std_success", "actions_mean_all", "actions_std_all",
    "energy_mean_success", "energy_std_success", "energy_mean_all", "energy_std_all",
    "recharges_mean_success", "recharges_std_success", "recharges_mean_all", "recharges_std_all",
]


def fmt(v, digits=4) -> str:
    if v is None:
        return "undefined"
    return f"{v:.{digits}f}" if isinstance(v, float) else str(v)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("formula", help="co-safe LTL mission, e.g. \"F(at_B & F at_D)\"")
    ap.add_argument("--config", default=str(ROOT / "configs" / "four_rooms.yaml"))
    ap.add_argument("--location", help="initial room (default: from the config)")
    ap.add_argument("--battery", type=int, help="initial battery (default: from the config)")
    ap.add_argument("--gamma", type=float, required=True, help="discount factor, 0 < gamma < 1")
    ap.add_argument("--accuracy", type=float, default=DEFAULT_ACCURACY)
    ap.add_argument("--episodes", type=int, default=DEFAULT_EPISODES)
    ap.add_argument("--max-actions", type=int, default=DEFAULT_MAX_ACTIONS,
                    help="evaluation-only cap on actions per episode")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out-root", default=str(ROOT / "evaluations" / "comparisons"))
    ap.add_argument("--out", help="output folder (default: <out-root>/<run name>)")
    args = ap.parse_args()

    mdp = RobotMDP(load_config(args.config))
    init = mdp.initial_state
    config = EvaluationConfig(
        formula=args.formula,
        initial_location=args.location or init.location,
        initial_battery=init.battery if args.battery is None else args.battery,
        gamma=args.gamma, episodes=args.episodes, max_actions=args.max_actions, seed=args.seed,
    )
    start = State(config.initial_location, config.initial_battery)
    if not mdp.is_valid_state(start):
        sys.exit(f"invalid initial state {start}")

    try:
        p1 = plan(config.formula, mdp, config.gamma, args.accuracy)
        p4 = plan_energy_from(p1, start)
    except MissionInfeasibleError as exc:
        sys.exit(f"rejected: {exc}")
    x0 = p1.lift(start)

    folder = Path(args.out) if args.out else Path(args.out_root) / run_name(config)
    summaries = {}
    for p in (p1, p4):
        ev = evaluate(p, config)
        write_csv(ev, folder / p.planner)
        summaries[p.planner] = ev.summary

    # Policy differences on the states either policy can reach from x0.
    reach = [x for x in dict.fromkeys(list(p1.policy_reachable(x0)) + list(p4.policy_reachable(x0)))
             if not p1.is_terminal(x)]
    differ = [x for x in reach if p1.action(x) != p4.action(x)]
    e1, e4 = p4.reference_energy, p4.energy
    reach_gap = abs(p4.policy_value(x0) - p1.policy_value(x0))
    reach_ok = reach_gap <= p4.tau / (1 - p1.gamma) + 1e-9
    energy_ok = (e4.expected_energy <= e1.expected_energy + 1e-6 * max(1.0, e1.expected_energy)
                 if e1.terminates else None)
    extra = {
        "formula": config.formula, "initial_state": str(x0), "gamma": config.gamma,
        "episodes": config.episodes, "max_actions": config.max_actions, "seed": config.seed,
        "lp_objective": p4.lp.objective, "lp_variables": p4.lp.variables,
        "lp_constraints": p4.lp.constraints, "lp_split_states": p4.lp.split_states,
        "policy_states_compared": len(reach), "policy_states_differing": len(differ),
        "reachability_preserved": reach_ok, "energy_not_worse": energy_ok,
    }

    comparison = folder / "comparison.csv"
    with open(comparison, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS + list(extra))
        w.writeheader()
        for name in ("P1", "P4"):
            s = summaries[name]
            w.writerow({**{k: ("" if s[k] is None else s[k]) for k in COLUMNS}, **extra})

    print(f"mission {config.formula}   start {x0}   gamma {config.gamma}   {config.episodes} episodes, "
          f"max {config.max_actions} actions, seed {config.seed}")
    print(f"value iteration: {p1.vi.iterations} iterations, error bound {p1.vi.error_bound:.2e}; "
          f"A* tolerance {p4.tau:.1e}")
    print(f"occupancy LP: {p4.lp.status}  LP* = {p4.lp.objective:.4f}  ({p4.lp.variables} variables, "
          f"{p4.lp.constraints} constraints, {p4.lp.split_states} split states)")
    print(f"policies differ on {len(differ)} of {len(reach)} nonterminal states reachable from x0"
          + ("".join(f"\n    {x}: P1 {p1.action(x)}, P4 {p4.action(x)}" for x in differ[:10])))
    print()
    rows = [
        ("V(x0) (value iteration)", "predicted_value", 6),
        ("V^pi(x0) (exact)", "policy_value", 6),
        ("E[energy] (exact)", "predicted_energy", 4),
        ("success rate %", "success_rate_pct", 1),
        ("failure rate %", "failure_rate_pct", 1),
        ("truncation rate %", "truncation_rate_pct", 1),
        ("empirical disc. value", "empirical_discounted_value", 4),
        ("  std. error", "empirical_value_stderr", 4),
        ("actions (success)", "actions_mean_success", 3), ("  std", "actions_std_success", 3),
        ("actions (all)", "actions_mean_all", 3), ("  std", "actions_std_all", 3),
        ("energy (success)", "energy_mean_success", 3), ("  std", "energy_std_success", 3),
        ("energy (all)", "energy_mean_all", 3), ("  std", "energy_std_all", 3),
        ("recharges (success)", "recharges_mean_success", 3), ("  std", "recharges_std_success", 3),
        ("recharges (all)", "recharges_mean_all", 3), ("  std", "recharges_std_all", 3),
    ]
    print(f"  {'':26}{'P1':>12}{'P4':>12}")
    for label, key, d in rows:
        print(f"  {label:<26}{fmt(summaries['P1'][key], d):>12}{fmt(summaries['P4'][key], d):>12}")
    print()
    print(f"check V^pi4(x0) = V^pi1(x0): |diff| = {reach_gap:.2e} -> {'OK' if reach_ok else 'VIOLATED'}")
    if e1.terminates:
        print(f"check C^pi4(x0) <= C^pi1(x0): {e4.expected_energy:.4f} <= {e1.expected_energy:.4f} -> "
              f"{'OK' if energy_ok else 'VIOLATED'}")
    else:
        print("check C^pi4(x0) <= C^pi1(x0): not applicable, P1 does not terminate from x0")
    print(f"\nwrote {folder}/P1/, {folder}/P4/ and {comparison}")


if __name__ == "__main__":
    main()
