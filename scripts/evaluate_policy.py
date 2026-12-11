"""Evaluate a policy by Monte Carlo rollouts: plan it now, or load a saved one.

    python scripts/evaluate_policy.py "F(at_B & F at_D)" --location A --battery 100 --gamma 0.95
    python scripts/evaluate_policy.py "F(at_B & F at_D)" --gamma 0.95 --planner P4
    python scripts/evaluate_policy.py "!at_C U at_D" --gamma 0.9 --episodes 500 --max-actions 200 --seed 3
    python scripts/evaluate_policy.py "F at_CH2" --config configs/grid_onediag.yaml --location CH \
        --planner P2 --report-gamma 0.95
    python scripts/evaluate_policy.py "F at_CH2" --config configs/grid_onediag.yaml --location CH \
        --planner P3 --report-gamma 0.95
    python scripts/evaluate_policy.py "F at_CH2" --config configs/grid_onediag.yaml --location CH \
        --planner P1 --gamma 0.95 --selection worst-case-energy
    python scripts/evaluate_policy.py --policy evaluations/<run>/policy.json --report-gamma 0.95

Planning (formula given): P1 (discounted reachability, greedy) or P4 (P1's
optimal actions, minimum expected energy from the initial state via an LP),
with planning discount --gamma; or P2 (maximum undiscounted reachability, then
fewest expected actions) or P3 (maximum undiscounted reachability, then
minimum expected energy from the initial state via an LP), which have no
planning discount. --selection worst-case-energy evaluates, instead of the
planner's own policy, the one with the largest expected energy from the
initial state among the policies satisfying the planner's objectives (P1, P2;
P3 and P4 are unchanged, their energy being minimal already).
Loading (--policy): a policy saved as JSON (by this script, plan.py
--save-policy or compare_planners.py) is evaluated without running any planner.
Its environment is rebuilt from the file, or, with --config, the given
environment is checked against the file's fingerprint.

--report-gamma is the reporting discount of the evaluation (0 < gamma <= 1,
default: --gamma, or the gamma stored in the policy file, which is 1 for P2);
it does not affect execution. The same metrics are computed for every policy.

Output folder (default evaluations/<run>, with suffix __<policy name> unless P1,
and __worst_energy with the worst-case selection):
    episodes.csv       one row per episode (Monte Carlo)
    summary.csv        Monte Carlo metrics
    analysis.csv       exact predictions for the policy (planner-independent)
    verification.csv   the planner's own optimality checks (only when planned now)
    policy.json        the evaluated policy
A mission that is impossible from the initial state is rejected.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from robot_env import RobotMDP, State, load_config  # noqa: E402
from robot_env.analysis.monte_carlo import (  # noqa: E402
    DEFAULT_EPISODES,
    DEFAULT_MAX_ACTIONS,
    EvaluationConfig,
    evaluate,
    run_name,
    write_csv,
    write_row_csv,
)
from robot_env.formal.mission import MissionInfeasibleError, MissionMismatchError  # noqa: E402
from robot_env.policies.deterministic import ProductPolicy  # noqa: E402
from robot_env.analysis.exact_metrics import analyze  # noqa: E402

DEFAULT_CONFIG = ROOT / "configs" / "four_rooms.yaml"


def fmt(v, digits=4) -> str:
    if v is None:
        return "undefined"
    return f"{v:.{digits}f}" if isinstance(v, float) else str(v)


def planned_policy(args, mdp: RobotMDP, start: State):
    """Run the requested planner (and selection); returns (policy, verification dict)."""
    from robot_env.planners.p1_discounted_reachability import plan

    if args.planner in ("P2", "P3"):
        from robot_env.planners.p2_undiscounted_reachability import plan as plan_reachability

        p = plan_reachability(args.formula, mdp)
        p.mission.require_feasible(p.lift(start))
        if args.planner == "P3":
            from robot_env.planners.p3_energy_undiscounted_reachability import plan_reachability_energy_from

            p = plan_reachability_energy_from(p, start)
    else:
        p = plan(args.formula, mdp, args.gamma, args.accuracy)  # computed once
        if args.planner == "P4":
            from robot_env.planners.p4_energy_discounted_reachability import plan_energy_from  # needs SciPy

            p = plan_energy_from(p, start)
    x0 = p.lift(start)
    if args.selection == "planner":
        return p.as_policy(), p.verification(x0)
    from robot_env.energy_selection import select_worst_case_energy

    sel = select_worst_case_energy(p, start)
    return sel.policy, {**p.verification(x0), **sel.verification()}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("formula", nargs="?", help="co-safe LTL mission, e.g. \"F(at_B & F at_D)\" (to plan)")
    ap.add_argument("--policy", help="evaluate a saved policy (JSON) instead of planning")
    ap.add_argument("--config", help=f"environment YAML (default when planning: {DEFAULT_CONFIG.name}; "
                                     "when loading: the file's environment, checked against this one if given)")
    ap.add_argument("--location", help="initial room (default: from the environment)")
    ap.add_argument("--battery", type=int, help="initial battery (default: from the environment)")
    ap.add_argument("--planner", choices=["P1", "P2", "P3", "P4"], default="P1")
    ap.add_argument("--selection", choices=["planner", "worst-case-energy"], default="planner",
                    help="evaluate the planner's own policy, or its worst-case-energy optimal policy")
    ap.add_argument("--gamma", type=float, help="planning discount factor of P1/P4, 0 < gamma < 1")
    ap.add_argument("--report-gamma", type=float,
                    help="reporting discount of the evaluation, 0 < gamma <= 1 (default: the planning gamma)")
    from robot_env.planners.p1_discounted_reachability import DEFAULT_ACCURACY

    ap.add_argument("--accuracy", type=float, default=DEFAULT_ACCURACY,
                    help="value-iteration accuracy (bound on ||V - V*||)")
    ap.add_argument("--episodes", type=int, default=DEFAULT_EPISODES)
    ap.add_argument("--max-actions", type=int, default=DEFAULT_MAX_ACTIONS,
                    help="evaluation-only cap on actions per episode")
    ap.add_argument("--seed", type=int, default=0, help="seed of the environment's transition sampling")
    ap.add_argument("--out-root", default=str(ROOT / "evaluations"))
    ap.add_argument("--out", help="output folder (default: <out-root>/<run name>)")
    args = ap.parse_args()
    if (args.formula is None) == (args.policy is None):
        ap.error("give either a formula (to plan) or --policy FILE (to load)")

    verification = None
    try:
        if args.policy:
            mdp = RobotMDP(load_config(args.config)) if args.config else None
            policy = ProductPolicy.load(args.policy, mdp=mdp)
            mdp = policy.mission.mdp
        else:
            if args.gamma is None and args.planner in ("P1", "P4"):
                ap.error("--gamma (planning discount) is required for P1 and P4")
            mdp = RobotMDP(load_config(args.config or DEFAULT_CONFIG))
    except MissionMismatchError as exc:
        sys.exit(f"policy does not match the environment: {exc}")

    init = mdp.initial_state
    start = State(args.location or init.location, init.battery if args.battery is None else args.battery)
    if not mdp.is_valid_state(start) or start.failed:
        sys.exit(f"invalid initial state {start}")
    try:
        if not args.policy:
            policy, verification = planned_policy(args, mdp, start)
    except MissionInfeasibleError as exc:
        sys.exit(f"rejected: {exc}")

    gamma = args.report_gamma or args.gamma or policy.info.get("gamma")
    if gamma is None:
        ap.error("--report-gamma is required (the policy file stores no planning gamma)")
    config = EvaluationConfig(initial_location=start.location, initial_battery=start.battery, gamma=gamma,
                              episodes=args.episodes, max_actions=args.max_actions, seed=args.seed)
    try:
        ev = evaluate(policy, config)
    except MissionInfeasibleError as exc:
        sys.exit(f"rejected: {exc}")
    analysis = analyze(policy, start, gamma)

    name = (run_name(policy.mission.formula, config) + ("" if policy.name == "P1" else f"__{policy.name}")
            + ("__worst_energy" if policy.info.get("energy_selection") == "worst_case_energy" else ""))
    folder = Path(args.out) if args.out else Path(args.out_root) / name
    episodes_csv, summary_csv = write_csv(ev, folder)
    written = [episodes_csv, summary_csv, write_row_csv(analysis.as_dict(), folder / "analysis.csv")]
    if verification is not None:
        written.append(write_row_csv(verification, folder / "verification.csv"))
    written.append(policy.save(folder / "policy.json"))

    s = ev.summary
    print(f"[{policy.name}] mission {s['formula']}   start {s['initial_product_state']}   "
          f"reporting gamma {gamma}   {s['episodes']} episodes, max {s['max_actions']} actions, seed {s['seed']}")
    if "initial_state" in policy.info and policy.info["initial_state"] != s["initial_product_state"]:
        print(f"note: {policy.name} was optimized for initial state {policy.info['initial_state']}")
    if verification is not None and verification.get("planner") == "P3":
        v = verification
        print(f"verification (P3): occupancy LP {v['lp_status']}, LP* = {v['lp_objective']:.6f}, success row "
              f"{v['lp_success']:.10f} >= V2(x0) - {v['success_slack']:g}; duality gap {v['lp_duality_gap']:.1e}; "
              f"max success probability {v['max_success_probability_x0']:.6f}")
    elif verification is not None and "certified_optimal" in verification:  # P2
        v = verification
        print(f"verification (P2): value iteration {v['vi_iterations']} iterations, "
              f"{v['certificate_rounds']} certificate round(s), Bellman violation "
              f"{v['certificate_max_bellman_violation']:.1e}; {v['ssp_policy_iterations']} shortest-path "
              f"iterations; max success probability {v['max_success_probability_x0']:.6f}")
    elif verification is not None:
        print(f"verification ({verification['planner']}): value iteration {verification['vi_iterations']} "
              f"iterations, error bound {verification['vi_error_bound']:.2e}; "
              f"policy gap {verification['policy_max_gap']:.2e}")
    else:
        print(f"loaded from {args.policy} (planner checks not re-run); info {policy.info}")
    if verification is not None and "energy_selection" in verification:
        v = verification
        if v["energy_selection"] == "worst_case_energy":
            print(f"selection: worst-case energy; optimal policies' energy from x0 in "
                  f"[{v['optimal_energy_min_x0']:.4f}, {v['optimal_energy_max_x0']:.4f}], "
                  f"own policy {fmt(v['base_policy_energy_x0'])}, selected {v['selected_policy_energy_x0']:.4f}")
        else:
            print("selection: energy fixed by the planner's objective (worst case = minimum)")
    print()
    print(f"  {'':30}{'exact':>12}{'Monte Carlo':>14}")
    rows = [("success probability", analysis.success_probability, s["empirical_success_probability"]),
            ("failure probability", analysis.failure_probability, s["failure_rate_pct"] / 100),
            ("never terminates / truncated", analysis.nontermination_probability,
             s["truncation_rate_pct"] / 100),
            (f"discounted value (gamma {gamma:g})", analysis.discounted_value, s["empirical_discounted_value"]),
            ("actions (all episodes)", analysis.expected_actions, s["actions_mean_all"]),
            ("energy (all episodes)", analysis.expected_energy, s["energy_mean_all"]),
            ("recharges (all episodes)", analysis.expected_recharges, s["recharges_mean_all"])]
    for label, exact, mc in rows:
        print(f"  {label:<30}{fmt(exact):>12}{fmt(mc):>14}")
    if not analysis.terminates:
        print(f"  (the policy does not terminate with probability 1: with probability "
              f"{analysis.nontermination_probability:.4f} it never stops; expectations are infinite)")
    print(f"  success / failure / trunc. %  {s['success_rate_pct']:.1f} / {s['failure_rate_pct']:.1f} / "
          f"{s['truncation_rate_pct']:.1f}")
    print(f"\n  {'':27}{'success: mean':>14}{'std':>10}{'all: mean':>12}{'std':>10}")
    for key, label in (("actions", "actions"), ("energy", "energy consumed"), ("recharges", "recharges")):
        print(f"  {label:<27}{fmt(s[f'{key}_mean_success']):>14}{fmt(s[f'{key}_std_success']):>10}"
              f"{fmt(s[f'{key}_mean_all']):>12}{fmt(s[f'{key}_std_all']):>10}")
    print("\nwrote " + "\n      ".join(str(p) for p in written))


if __name__ == "__main__":
    main()
