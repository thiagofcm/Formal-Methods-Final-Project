"""Plan for a co-safe LTL mission: DFA -> product MDP -> value iteration -> greedy policy.

    python scripts/plan.py "F(at_B & F at_D)" --gamma 0.95
    python scripts/plan.py "F(at_B & F(at_D & F at_CH))" --location CH --battery 40 --gamma 0.9
    python scripts/plan.py "F(at_B & F at_D)" --gamma 0.95 --planner P4
    python scripts/plan.py "F at_CH2" --config configs/grid_onediag.yaml --location CH --planner P2
    python scripts/plan.py "F at_CH2" --config configs/grid_onediag.yaml --location CH --planner P3

Prints the convergence report, V(x0), the exact value and expected energy of
the extracted policy (P1 greedy, or P4: minimum energy among P1's optimal
actions, via an occupancy LP), the Q-values at x0, and the policy on the
states it can reach from x0.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from robot_env import RobotMDP, State, load_config  # noqa: E402
from robot_env.planners.p1_discounted_reachability import DEFAULT_ACCURACY, plan  # noqa: E402
from robot_env.planners.base import DEFAULT_MAX_ITER, policy_energy, require_feasible  # noqa: E402
from robot_env.formal.mission import MissionInfeasibleError  # noqa: E402


def report_p2(args, mdp: RobotMDP, start: State) -> None:
    from robot_env.planners.p2_undiscounted_reachability import plan as plan_reachability

    p = plan_reachability(args.formula, mdp, max_iter=args.max_iter)
    x0 = p.lift(start)
    try:
        require_feasible(p, x0)
    except MissionInfeasibleError as exc:
        sys.exit(f"rejected: {exc}")
    v = p.verification(x0)
    print("planner        P2 (max success probability, then min expected actions)")
    print(f"mission        {p.formula}")
    print(f"DFA            {p.dfa.num_states} states, accepting {sorted(p.dfa.accepting)}, "
          f"traps {sorted(p.dfa.traps)}")
    print(f"product        {p.product.num_states} states (S x Q)")
    print(f"reachability   {v['vi_iterations']} value-iteration sweeps, {v['certificate_rounds']} certificate "
          f"round(s), max Bellman violation {v['certificate_max_bellman_violation']:.1e} "
          f"(tolerance {v['certificate_tolerance']:g})")
    print(f"actions        {v['ssp_policy_iterations']} shortest-path policy iterations; "
          f"{v['states_with_alternatives']} states with several optimal actions; "
          f"min excluded gap {v['min_excluded_gap']}")
    print(f"start          {x0}   P(success) = {p.value(x0):.6f}   E[actions] = {p.expected_actions(x0):.4f}")
    energy = policy_energy(p, x0)
    print(f"energy         E[C^pi] = {energy.expected_energy:.6f} (exact), terminates w.p. 1")
    if not p.is_terminal(x0):
        q = p.q_values(x0)
        print("Q(x0, a)       " + ", ".join(f"{a}: {val:.6f}" for a, val in q.items()))
    print(f"\npolicy on the states reachable from {x0} (BFS order):")
    print(f"  {'state':<22}{'P(succ)':>10}{'E[act]':>9}   action")
    for i, x in enumerate(p.policy_reachable(x0)):
        if i >= args.max_rows:
            print("  ...")
            break
        a = p.action(x)
        tag = str(a) if a is not None else ("SUCCESS" if p.is_success(x)
                                             else f"FAILURE ({p.failure_reason(x)})")
        print(f"  {str(x):<22}{p.value(x):>10.6f}{p.expected_actions(x):>9.3f}   {tag}")
    if args.save_policy:
        print(f"\nsaved policy to {p.as_policy().save(args.save_policy)}")


def report_p3(args, mdp: RobotMDP, start: State) -> None:
    from robot_env.planners.p3_energy_undiscounted_reachability import plan_reachability_energy_from
    from robot_env.planners.p2_undiscounted_reachability import plan as plan_reachability

    p2 = plan_reachability(args.formula, mdp, max_iter=args.max_iter)
    x0 = p2.lift(start)
    try:
        require_feasible(p2, x0)
    except MissionInfeasibleError as exc:
        sys.exit(f"rejected: {exc}")
    p = plan_reachability_energy_from(p2, start)
    v = p.verification(x0)
    print("planner        P3 (max success probability, then min expected energy)")
    print(f"mission        {p.formula}")
    print(f"product        {p.product.num_states} states (S x Q)")
    print(f"reachability   certified by P2: {v['certificate_rounds']} certificate round(s), "
          f"max Bellman violation {v['certificate_max_bellman_violation']:.1e}")
    if p.lp is not None:
        print(f"occupancy LP   {v['lp_status']}: LP* = {v['lp_objective']:.6f}, {v['lp_variables']} variables, "
              f"{v['lp_constraints']} flow constraints, {v['lp_split_states']} split; success row "
              f"{v['lp_success']:.10f} (dual {v['lp_success_dual']:.4g}); duality gap {v['lp_duality_gap']:.1e}")
    print(f"start          {x0}   P(success) = {p.policy_value(x0):.6f} (max {p.value(x0):.6f})   "
          f"E[energy] = {p.expected_energy(x0):.6f}   (P2: {v['reference_energy_x0']:.6f})")
    print(f"\npolicy on the states reachable from {x0} (BFS order):")
    print(f"  {'state':<22}{'P(succ)':>10}{'E[energy]':>11}   action")
    for i, x in enumerate(p.policy_reachable(x0)):
        if i >= args.max_rows:
            print("  ...")
            break
        a = p.action(x)
        tag = str(a) if a is not None else ("SUCCESS" if p.is_success(x)
                                             else f"FAILURE ({p.failure_reason(x)})")
        print(f"  {str(x):<22}{p.value(x):>10.6f}{p.expected_energy(x):>11.3f}   {tag}")
    if args.save_policy:
        print(f"\nsaved policy to {p.as_policy().save(args.save_policy)}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("formula", help="co-safe LTL mission, e.g. \"F(at_B & F at_D)\"")
    ap.add_argument("--config", default=str(ROOT / "configs" / "four_rooms.yaml"))
    ap.add_argument("--location", help="initial room (default: from the config)")
    ap.add_argument("--battery", type=int, help="initial battery (default: from the config)")
    ap.add_argument("--gamma", type=float, help="discount factor of P1/P4, 0 < gamma < 1")
    ap.add_argument("--planner", choices=["P1", "P2", "P3", "P4"], default="P1")
    ap.add_argument("--accuracy", type=float, default=DEFAULT_ACCURACY,
                    help="target bound on ||V - V*|| (residual / (1 - gamma))")
    ap.add_argument("--max-iter", type=int, default=DEFAULT_MAX_ITER)
    ap.add_argument("--max-rows", type=int, default=40, help="policy rows to print")
    ap.add_argument("--save-policy", metavar="FILE", help="save the policy as JSON")
    args = ap.parse_args()
    if args.planner in ("P1", "P4") and args.gamma is None:
        ap.error("--gamma is required for P1 and P4")

    mdp = RobotMDP(load_config(args.config))
    init = mdp.initial_state
    start = State(args.location or init.location,
                  init.battery if args.battery is None else args.battery)
    if not mdp.is_valid_state(start):
        sys.exit(f"invalid initial state {start}")

    if args.planner == "P2":
        report_p2(args, mdp, start)
        return
    if args.planner == "P3":
        report_p3(args, mdp, start)
        return
    p = plan(args.formula, mdp, args.gamma, args.accuracy, args.max_iter)
    x0 = p.lift(start)
    try:
        require_feasible(p, x0)
        if args.planner == "P4":
            from robot_env.planners.p4_energy_discounted_reachability import plan_energy_from  # needs SciPy
            p = plan_energy_from(p, start)
    except MissionInfeasibleError as exc:
        sys.exit(f"rejected: {exc}")
    vi, chk = p.vi, p.check
    print(f"planner        {p.planner}")
    print(f"mission        {p.formula}")
    print(f"DFA            {p.dfa.num_states} states, accepting {sorted(p.dfa.accepting)}, "
          f"traps {sorted(p.dfa.traps)}")
    print(f"product        {p.product.num_states} states (S x Q)")
    print(f"value iter.    gamma {vi.gamma}, {vi.iterations} iterations, residual {vi.bellman_residual:.3e}, "
          f"error bound {vi.error_bound:.3e} (accuracy {vi.accuracy:g})")
    print(f"policy check   max |V^pi - V| = {chk.max_gap:.3e} (allowed {chk.allowed_gap:.3e}), "
          f"V* - V^pi <= {chk.suboptimality_bound:.3e}")
    print(f"start          {x0}   V = {p.value(x0):.6f}   V^pi = {p.policy_value(x0):.6f}")
    energy = policy_energy(p, x0)
    print("energy         " + (f"E[C^pi] = {energy.expected_energy:.6f} (exact), terminates w.p. 1"
                               if energy.terminates else "policy does not terminate: energy undefined"))
    if p.planner == "P4":
        lp = p.lp
        print(f"occupancy LP   {lp.status}: LP* = {lp.objective:.6f}, {lp.variables} variables "
              f"(A* pairs), {lp.constraints} flow constraints, {lp.occupied_states} occupied states, "
              f"{lp.split_states} split; A* tolerance {p.tau:.1e}")
        e1 = p.reference_energy
        print(f"vs P1          V^pi1 = {p.reference.policy_value(x0):.6f}, E[C^pi1] = "
              + (f"{e1.expected_energy:.6f}" if e1.terminates else "undefined (P1 does not terminate)"))
    if p.is_terminal(x0):
        print("               (terminal: " + ("success" if p.is_success(x0) else "failure") + ")")
    else:
        q = p.q_values(x0)
        print("Q(x0, a)       " + ", ".join(f"{a}: {v:.6f}" for a, v in q.items()))

    print(f"\npolicy on the states reachable from {x0} (BFS order):")
    print(f"  {'state':<22}{'V':>10}   action")
    for i, x in enumerate(p.policy_reachable(x0)):
        if i >= args.max_rows:
            print("  ...")
            break
        a = p.action(x)
        tag = str(a) if a is not None else ("SUCCESS" if p.is_success(x)
                                             else f"FAILURE ({p.failure_reason(x)})")
        print(f"  {str(x):<22}{p.value(x):>10.6f}   {tag}")
    if args.save_policy:
        print(f"\nsaved policy to {p.as_policy().save(args.save_policy)}")


if __name__ == "__main__":
    main()
