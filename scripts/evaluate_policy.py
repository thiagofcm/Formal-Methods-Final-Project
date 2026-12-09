"""Plan once for a co-safe LTL mission, then evaluate the policy by Monte Carlo rollouts.

    python scripts/evaluate_policy.py "F(at_B & F at_D)" --location A --battery 100 --gamma 0.95
    python scripts/evaluate_policy.py "!at_C U at_D" --gamma 0.9 --episodes 500 --max-actions 200 --seed 3
    python scripts/evaluate_policy.py "F(at_B & F at_D)" --gamma 0.95 --planner P4

Planners: P1 (discounted reachability, greedy) or P4 (energy-aware discounted
reachability: P1's optimal actions, minimum expected energy via an LP).
Results go to evaluations/<run>/ (P1) or evaluations/<run>__P4/ (P4), with
episodes.csv and summary.csv; <run> is built from the mission, initial state,
gamma and seed (override with --out). --max-actions only truncates evaluation
episodes; it does not affect planning. A mission that is impossible from the
initial state is rejected.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from robot_env import RobotMDP, State, load_config  # noqa: E402
from robot_env.evaluation import (  # noqa: E402
    DEFAULT_EPISODES,
    DEFAULT_MAX_ACTIONS,
    EvaluationConfig,
    evaluate,
    run_name,
    write_csv,
)
from robot_env.planning import DEFAULT_ACCURACY, MissionInfeasibleError, plan  # noqa: E402


def fmt(v) -> str:
    if v is None:
        return "undefined"
    return f"{v:.4f}" if isinstance(v, float) else str(v)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("formula", help="co-safe LTL mission, e.g. \"F(at_B & F at_D)\"")
    ap.add_argument("--config", default=str(ROOT / "configs" / "four_rooms.yaml"))
    ap.add_argument("--location", help="initial room (default: from the config)")
    ap.add_argument("--battery", type=int, help="initial battery (default: from the config)")
    ap.add_argument("--gamma", type=float, required=True, help="discount factor, 0 < gamma < 1")
    ap.add_argument("--planner", choices=["P1", "P4"], default="P1")
    ap.add_argument("--accuracy", type=float, default=DEFAULT_ACCURACY,
                    help="value-iteration accuracy (bound on ||V - V*||)")
    ap.add_argument("--episodes", type=int, default=DEFAULT_EPISODES)
    ap.add_argument("--max-actions", type=int, default=DEFAULT_MAX_ACTIONS,
                    help="evaluation-only cap on actions per episode")
    ap.add_argument("--seed", type=int, default=0, help="seed of the environment's transition sampling")
    ap.add_argument("--out-root", default=str(ROOT / "evaluations"))
    ap.add_argument("--out", help="output folder (default: <out-root>/<run name>)")
    args = ap.parse_args()

    mdp = RobotMDP(load_config(args.config))
    init = mdp.initial_state
    config = EvaluationConfig(
        formula=args.formula,
        initial_location=args.location or init.location,
        initial_battery=init.battery if args.battery is None else args.battery,
        gamma=args.gamma,
        episodes=args.episodes,
        max_actions=args.max_actions,
        seed=args.seed,
    )
    if not mdp.is_valid_state(State(config.initial_location, config.initial_battery)):
        sys.exit(f"invalid initial state ({config.initial_location}, {config.initial_battery})")

    start = State(config.initial_location, config.initial_battery)
    try:
        p = plan(config.formula, mdp, config.gamma, args.accuracy)  # computed once
        if args.planner == "P4":
            from robot_env.energy_planning import plan_energy_from  # needs SciPy
            p = plan_energy_from(p, start)
        ev = evaluate(p, config)
    except MissionInfeasibleError as exc:
        sys.exit(f"rejected: {exc}")
    name = run_name(config) + ("" if args.planner == "P1" else f"__{args.planner}")
    folder = Path(args.out) if args.out else Path(args.out_root) / name
    episodes_csv, summary_csv = write_csv(ev, folder)

    s = ev.summary
    print(f"[{s['planner']}] mission {s['formula']}   start {s['initial_product_state']}   gamma {s['gamma']}   "
          f"{s['episodes']} episodes, max {s['max_actions']} actions, seed {s['seed']}")
    print(f"value iteration: {s['vi_iterations']} iterations, error bound {s['vi_error_bound']:.2e}; "
          f"policy gap {s['policy_max_gap']:.2e}; first action {s['first_action'] or '-'}")
    print()
    print(f"  predicted V(x0)              {s['predicted_value']:.4f}   (policy V^pi(x0) {s['policy_value']:.4f})")
    print(f"  predicted energy E[C]        "
          + (f"{s['predicted_energy']:.4f}" if s["policy_terminates"] else "undefined: policy does not terminate"))
    se = s["empirical_value_stderr"]
    print(f"  empirical discounted value   {s['empirical_discounted_value']:.4f}"
          + (f"  (std. error {se:.4f})" if se is not None else ""))
    print(f"  success / failure / trunc.   {s['success_rate_pct']:.1f}% / {s['failure_rate_pct']:.1f}% / "
          f"{s['truncation_rate_pct']:.1f}%")
    print(f"  {'':27}{'success: mean':>14}{'std':>10}{'all: mean':>12}{'std':>10}")
    for name, label in (("actions", "actions"), ("energy", "energy consumed"), ("recharges", "recharges")):
        print(f"  {label:<27}{fmt(s[f'{name}_mean_success']):>14}{fmt(s[f'{name}_std_success']):>10}"
              f"{fmt(s[f'{name}_mean_all']):>12}{fmt(s[f'{name}_std_all']):>10}")
    print(f"\nwrote {episodes_csv}\n      {summary_csv}")


if __name__ == "__main__":
    main()
