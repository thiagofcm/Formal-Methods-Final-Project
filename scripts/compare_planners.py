"""Compare planners on the same mission, initial state and seed.

    python scripts/compare_planners.py "F(at_B & F at_D)" --location A --battery 100 --gamma 0.95
    python scripts/compare_planners.py "F at_CH2" --config configs/grid_onediag.yaml \\
        --location CH --battery 100 --gamma 0.95 --planners P1,P2
    python scripts/compare_planners.py "F at_CH2" --config configs/grid_onediag.yaml \\
        --location CH --battery 100 --gamma 0.95 --planners P1,P2,P3,P4 --selection worst-case-energy

Planners (--planners, default P1,P4):
    P1  discounted reachability (planning discount --gamma), greedy policy
    P2  maximum undiscounted reachability, then fewest expected actions
    P3  maximum undiscounted reachability, then minimum expected energy (LP)
    P4  P1's optimal actions, minimum expected energy from the initial state (LP)
Plans once (P4 reuses P1's value iteration; P2 shares P1's product; P3 uses
P2's certified values), then treats every result as a plain policy: the same
planner-independent Monte Carlo evaluation (identical seeds mean all policies
draw the same random numbers) and the same exact analysis, at the reporting
discount --report-gamma (default: --gamma, or 1 when only P2/P3 are compared).

--selection chooses the one deterministic policy evaluated per planner:
    planner            the planner's own policy (ties broken by action order)
    worst-case-energy  among the policies satisfying the planner's objectives,
                       the one with the largest expected energy from the
                       initial state (energy_selection.py); P3 and P4 are
                       unchanged (their energy is already the minimum).
Writes
    <out-root>/<run>/<P>/{episodes,summary,analysis,verification}.csv, policy.json
    <out-root>/<run>/comparison.csv
<run> gets the suffix __<planners> unless the planners are P1,P4, and
__worst_energy with the worst-case selection. Checks: with P4,
V^{pi4}(x0) = V^{pi1}(x0) and C^{pi4}(x0) <= C^{pi1}(x0); with P2 (P3),
P^{pi2}(success) (P^{pi3}) >= P^{pi}(success) for every other policy; with P2
and P3, equal success probability and C^{pi3} <= C^{pi2}; with the worst-case
selection and P1, P4: C^{pi4} = P1's minimum energy <= P1's worst case.
"""

from __future__ import annotations

import argparse
import csv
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
from robot_env.energy_selection import select  # noqa: E402
from robot_env.planners.p1_discounted_reachability import DEFAULT_ACCURACY, plan  # noqa: E402
from robot_env.formal.mission import MissionInfeasibleError  # noqa: E402
from robot_env.analysis.exact_metrics import analyze  # noqa: E402

PLANNERS = ("P1", "P2", "P3", "P4")
SELECTION = ["energy_selection", "base_policy_energy_x0", "optimal_energy_min_x0", "optimal_energy_max_x0"]
ANALYSIS = ["terminates", "termination_probability", "success_probability", "failure_probability",
            "nontermination_probability", "discounted_value", "expected_actions", "expected_energy",
            "expected_recharges"]
MONTE_CARLO = [
    "success_rate_pct", "failure_rate_pct", "truncation_rate_pct",
    "empirical_success_probability", "empirical_success_stderr",
    "empirical_discounted_value", "empirical_value_stderr",
    "actions_mean_success", "actions_std_success", "actions_mean_all", "actions_std_all",
    "energy_mean_success", "energy_std_success", "energy_mean_all", "energy_std_all",
    "recharges_mean_success", "recharges_std_success", "recharges_mean_all", "recharges_std_all",
]


def fmt(v, digits=4) -> str:
    if v is None:
        return "undefined"
    return f"{v:.{digits}f}" if isinstance(v, float) else str(v)


def policy_reachable(policy, x0):
    """States reachable from x0 under a ProductPolicy (BFS order, as Plan.policy_reachable)."""
    prod = policy.mission.product
    seen, order = {x0}, [x0]
    for x in order:
        a = policy.action(x)
        if a is None:
            continue
        for o in prod.transitions(x, a):
            if o.next_state not in seen:
                seen.add(o.next_state)
                order.append(o.next_state)
    return order


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("formula", help="co-safe LTL mission, e.g. \"F(at_B & F at_D)\"")
    ap.add_argument("--config", default=str(ROOT / "configs" / "four_rooms.yaml"))
    ap.add_argument("--location", help="initial room (default: from the config)")
    ap.add_argument("--battery", type=int, help="initial battery (default: from the config)")
    ap.add_argument("--planners", default="P1,P4", help="comma-separated subset of P1,P2,P3,P4")
    ap.add_argument("--selection", choices=["planner", "worst-case-energy"], default="planner",
                    help="policy evaluated per planner (default: the planner's own)")
    ap.add_argument("--gamma", type=float, help="planning discount of P1/P4, 0 < gamma < 1")
    ap.add_argument("--report-gamma", type=float, help="reporting discount (default: --gamma, else 1)")
    ap.add_argument("--accuracy", type=float, default=DEFAULT_ACCURACY, help="P1 value-iteration accuracy")
    ap.add_argument("--episodes", type=int, default=DEFAULT_EPISODES)
    ap.add_argument("--max-actions", type=int, default=DEFAULT_MAX_ACTIONS,
                    help="evaluation-only cap on actions per episode")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out-root", default=str(ROOT / "evaluations" / "comparisons"))
    ap.add_argument("--out", help="output folder (default: <out-root>/<run name>)")
    args = ap.parse_args()

    names = [n.strip() for n in args.planners.split(",") if n.strip()]
    if not names or len(set(names)) != len(names) or not set(names) <= set(PLANNERS):
        ap.error(f"--planners must list distinct planners among {', '.join(PLANNERS)}")
    discounted = {"P1", "P4"} & set(names)
    if discounted and args.gamma is None:
        ap.error(f"--gamma is required for {', '.join(sorted(discounted))}")

    mdp = RobotMDP(load_config(args.config))
    init = mdp.initial_state
    start = State(args.location or init.location, init.battery if args.battery is None else args.battery)
    if not mdp.is_valid_state(start) or start.failed:
        sys.exit(f"invalid initial state {start}")
    gamma = args.report_gamma or args.gamma or 1.0
    config = EvaluationConfig(initial_location=start.location, initial_battery=start.battery, gamma=gamma,
                              episodes=args.episodes, max_actions=args.max_actions, seed=args.seed)

    plans = {}
    try:
        p1 = plan(args.formula, mdp, args.gamma, args.accuracy) if discounted else None
        if p1 is not None:
            p1.mission.require_feasible(p1.lift(start))
        p2 = None
        if {"P2", "P3"} & set(names):
            from robot_env.formal.mission import build_product
            from robot_env.planners.p2_max_success_min_actions import plan_reachability_product

            if p1 is not None:
                p2 = plan_reachability_product(p1.product, _compiled=p1._c)
            else:
                p2 = plan_reachability_product(build_product(args.formula, mdp))
                p2.mission.require_feasible(p2.lift(start))
        for name in names:
            if name == "P1":
                plans[name] = p1
            elif name == "P4":
                from robot_env.planners.p4_energy_discounted_reachability import plan_energy_from

                plans[name] = plan_energy_from(p1, start)
            elif name == "P2":
                plans[name] = p2
            else:
                from robot_env.planners.p3_energy_undiscounted_reachability import plan_reachability_energy_from

                plans[name] = plan_reachability_energy_from(p2, start)
    except MissionInfeasibleError as exc:
        sys.exit(f"rejected: {exc}")
    any_plan = plans[names[0]]
    x0 = any_plan.lift(start)

    worst = args.selection == "worst-case-energy"
    default = names == ["P1", "P4"]
    run = (run_name(args.formula, config) + ("" if default else "__" + "_".join(names))
           + ("__worst_energy" if worst else ""))
    folder = Path(args.out) if args.out else Path(args.out_root) / run
    summaries, analyses, verifications, policies, selections = {}, {}, {}, {}, {}
    for name, p in plans.items():
        sel = select(p, x0, args.selection)
        policy = policies[name] = sel.policy
        selections[name] = sel.verification()
        ev = evaluate(policy, config)
        an = analyze(policy, start, gamma)
        verifications[name] = {**p.verification(x0), **selections[name]} if worst else p.verification(x0)
        sub = folder / name
        write_csv(ev, sub)
        write_row_csv(an.as_dict(), sub / "analysis.csv")
        write_row_csv(verifications[name], sub / "verification.csv")
        policy.save(sub / "policy.json")
        summaries[name], analyses[name] = ev.summary, an.as_dict()

    # Policy differences from the first planner, on the states either can reach from x0.
    ref = names[0]
    differing = {}
    for name in names[1:]:
        a, b = policies[ref], policies[name]
        reach = [x for x in dict.fromkeys(policy_reachable(a, x0) + policy_reachable(b, x0))
                 if not a.mission.is_terminal(x)]
        differing[name] = (reach, [x for x in reach if a.action(x) != b.action(x)])

    checks: dict[str, object] = {}
    if "P4" in plans:
        p4 = plans["P4"]
        e1, e4 = p4.reference_energy, p4.energy
        reach_gap = abs(p4.policy_value(x0) - p4.reference.policy_value(x0))
        checks["p4_reachability_preserved"] = reach_gap <= p4.tau / (1 - p4.reference.gamma) + 1e-9
        checks["p4_energy_not_worse"] = (e4.expected_energy <= e1.expected_energy
                                         + 1e-6 * max(1.0, e1.expected_energy) if e1.terminates else None)
    if "P2" in plans:
        best = analyses["P2"]["success_probability"]
        checks["p2_success_not_worse"] = all(analyses[n]["success_probability"] <= best + 1e-9 for n in names)
    if "P3" in plans:
        best = analyses["P3"]["success_probability"]
        checks["p3_success_not_worse"] = all(analyses[n]["success_probability"] <= best + 1e-9 for n in names)
        if "P2" in plans:
            e2, e3 = analyses["P2"]["expected_energy"], analyses["P3"]["expected_energy"]
            checks["p3_success_equals_p2"] = abs(best - analyses["P2"]["success_probability"]) <= 1e-9
            checks["p3_energy_not_worse_than_p2"] = e3 <= e2 + 1e-6 * max(1.0, e2)
    if worst and {"P1", "P4"} <= set(names):
        e4, lo, hi = (analyses["P4"]["expected_energy"], selections["P1"]["optimal_energy_min_x0"],
                      selections["P1"]["optimal_energy_max_x0"])
        checks["p4_energy_equals_p1_min"] = abs(e4 - lo) <= 1e-6 * max(1.0, e4)
        checks["p4_energy_not_worse_than_p1_worst"] = e4 <= hi + 1e-6 * max(1.0, hi)

    extra = {
        "formula": args.formula, "initial_state": str(x0), "planning_gamma": args.gamma,
        "reporting_gamma": gamma, "episodes": config.episodes, "max_actions": config.max_actions,
        "seed": config.seed, **({"selection": args.selection} if worst else {}), **checks,
    }
    if "P4" in plans:
        lp = plans["P4"].lp
        extra.update({"lp_objective": lp.objective, "lp_variables": lp.variables,
                      "lp_constraints": lp.constraints, "lp_split_states": lp.split_states})

    comparison = folder / "comparison.csv"
    with open(comparison, "w", newline="", encoding="utf-8") as fh:
        cols = (["planner", "first_action", f"states_differing_from_{ref}", f"states_compared_with_{ref}"]
                + (SELECTION if worst else []) + [f"exact_{k}" for k in ANALYSIS] + MONTE_CARLO + list(extra))
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for name in names:
            s, a = summaries[name], analyses[name]
            reach, diff = differing.get(name, (None, None))
            row = {"planner": name, "first_action": s["first_action"],
                   f"states_differing_from_{ref}": None if diff is None else len(diff),
                   f"states_compared_with_{ref}": None if reach is None else len(reach),
                   **({k: selections[name][k] for k in SELECTION} if worst else {}),
                   **{f"exact_{k}": a[k] for k in ANALYSIS}, **{k: s[k] for k in MONTE_CARLO}, **extra}
            w.writerow({k: ("" if v is None else v) for k, v in row.items()})

    print(f"mission {args.formula}   start {x0}   planners {', '.join(names)}   planning gamma {args.gamma}   "
          f"reporting gamma {gamma}   {config.episodes} episodes, max {config.max_actions} actions, "
          f"seed {config.seed}   selection {args.selection}")
    for name in names:
        v = verifications[name]
        if name == "P1":
            print(f"  P1: value iteration {v['vi_iterations']} iterations, error bound {v['vi_error_bound']:.2e}")
        elif name == "P4":
            print(f"  P4: A* tolerance {v['a_star_tolerance']:.1e}; LP {v['lp_status']}, "
                  f"LP* = {v['lp_objective']:.4f} ({v['lp_variables']} variables, "
                  f"{v['lp_split_states']} split states)")
        elif name == "P3":
            print(f"  P3: occupancy LP {v['lp_status']}, LP* = {v['lp_objective']:.4f} ({v['lp_variables']} "
                  f"variables, success row {v['lp_success']:.10f}, dual {v['lp_success_dual']:.4g}); "
                  f"duality gap {v['lp_duality_gap']:.1e}, reduced-cost violation {v['lp_dual_violation']:.1e}; "
                  f"{v['zero_cost_pairs_in_support']} zero-energy pairs in the LP support")
        else:
            print(f"  P2: value iteration {v['vi_iterations']} iterations, {v['certificate_rounds']} certificate "
                  f"round(s), Bellman violation {v['certificate_max_bellman_violation']:.1e}; "
                  f"{v['ssp_policy_iterations']} shortest-path iterations; "
                  f"min excluded gap {fmt(v['min_excluded_gap'], 3)}")
    if worst:
        for name in names:
            v = selections[name]
            if v["energy_selection"] == "worst_case_energy":
                print(f"  {name} worst case: energy over its optimal policies from x0 in "
                      f"[{v['optimal_energy_min_x0']:.4f}, {v['optimal_energy_max_x0']:.4f}] "
                      f"({v['optimal_face_pairs']} optimal actions); own policy {fmt(v['base_policy_energy_x0'])}, "
                      f"selected {v['selected_policy_energy_x0']:.4f}")
            else:
                print(f"  {name}: energy fixed by its objective ({v['selected_policy_energy_x0']:.4f}); "
                      f"worst-case selection is redundant")
    for name, (reach, diff) in differing.items():
        print(f"  {name} differs from {ref} on {len(diff)} of {len(reach)} nonterminal states reachable from x0"
              + "".join(f"\n      {x}: {ref} {policies[ref].action(x)}, {name} {policies[name].action(x)}"
                        for x in diff[:8]))
    print()
    rows = [
        ("first action", "s", "first_action", 0),
        ("exact success probability", "a", "success_probability", 6),
        ("exact failure probability", "a", "failure_probability", 6),
        ("exact P(never terminates)", "a", "nontermination_probability", 6),
        (f"exact disc. value (g {gamma:g})", "a", "discounted_value", 6),
        ("exact E[actions]", "a", "expected_actions", 4),
        ("exact E[energy]", "a", "expected_energy", 4),
        ("exact E[recharges]", "a", "expected_recharges", 4),
        ("success rate %", "s", "success_rate_pct", 1),
        ("failure rate %", "s", "failure_rate_pct", 1),
        ("truncation rate %", "s", "truncation_rate_pct", 1),
        ("empirical disc. value", "s", "empirical_discounted_value", 4),
        ("  std. error", "s", "empirical_value_stderr", 4),
        ("actions (success)", "s", "actions_mean_success", 3), ("  std", "s", "actions_std_success", 3),
        ("actions (all)", "s", "actions_mean_all", 3), ("  std", "s", "actions_std_all", 3),
        ("energy (success)", "s", "energy_mean_success", 3), ("  std", "s", "energy_std_success", 3),
        ("energy (all)", "s", "energy_mean_all", 3), ("  std", "s", "energy_std_all", 3),
        ("recharges (success)", "s", "recharges_mean_success", 3), ("  std", "s", "recharges_std_success", 3),
        ("recharges (all)", "s", "recharges_mean_all", 3), ("  std", "s", "recharges_std_all", 3),
    ]
    print(f"  {'':28}" + "".join(f"{n:>12}" for n in names))
    for label, src, key, d in rows:
        tab = analyses if src == "a" else summaries
        print(f"  {label:<28}" + "".join(f"{fmt(tab[n][key], d):>12}" for n in names))
    print()
    if "P4" in plans:
        p4 = plans["P4"]
        e1, e4 = p4.reference_energy, p4.energy
        print(f"check V^pi4(x0) = V^pi1(x0) -> {'OK' if checks['p4_reachability_preserved'] else 'VIOLATED'}")
        if e1.terminates:
            print(f"check C^pi4(x0) <= C^pi1(x0): {e4.expected_energy:.4f} <= {e1.expected_energy:.4f} -> "
                  f"{'OK' if checks['p4_energy_not_worse'] else 'VIOLATED'}")
        else:
            print("check C^pi4(x0) <= C^pi1(x0): not applicable, P1 does not terminate from x0")
    if "P2" in plans:
        print(f"check P2 success probability >= every other policy's -> "
              f"{'OK' if checks['p2_success_not_worse'] else 'VIOLATED'}")
    if "P3" in plans:
        print(f"check P3 success probability >= every other policy's -> "
              f"{'OK' if checks['p3_success_not_worse'] else 'VIOLATED'}")
        if "P2" in plans:
            print(f"check P3 success = P2 success -> {'OK' if checks['p3_success_equals_p2'] else 'VIOLATED'}; "
                  f"C^pi3 <= C^pi2 -> {'OK' if checks['p3_energy_not_worse_than_p2'] else 'VIOLATED'}")
    if "p4_energy_equals_p1_min" in checks:
        print(f"check C^pi4 = P1's minimum energy -> {'OK' if checks['p4_energy_equals_p1_min'] else 'VIOLATED'}; "
              f"C^pi4 <= P1's worst case -> {'OK' if checks['p4_energy_not_worse_than_p1_worst'] else 'VIOLATED'}")
    print(f"\nwrote {', '.join(f'{folder}/{n}/' for n in names)} and {comparison}")


if __name__ == "__main__":
    main()
