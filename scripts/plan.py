"""Plan for a co-safe LTL mission: DFA -> product MDP -> value iteration -> greedy policy.

    python scripts/plan.py "F(at_B & F at_D)" --gamma 0.95
    python scripts/plan.py "F(at_B & F(at_D & F at_CH))" --location CH --battery 40 --gamma 0.9
    python scripts/plan.py "F(at_B & F at_D)" --gamma 0.95 --planner P4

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
from robot_env.planning import (  # noqa: E402
    DEFAULT_ACCURACY,
    DEFAULT_MAX_ITER,
    MissionInfeasibleError,
    plan,
    policy_energy,
    require_feasible,
)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("formula", help="co-safe LTL mission, e.g. \"F(at_B & F at_D)\"")
    ap.add_argument("--config", default=str(ROOT / "configs" / "four_rooms.yaml"))
    ap.add_argument("--location", help="initial room (default: from the config)")
    ap.add_argument("--battery", type=int, help="initial battery (default: from the config)")
    ap.add_argument("--gamma", type=float, required=True, help="discount factor, 0 < gamma < 1")
    ap.add_argument("--planner", choices=["P1", "P4"], default="P1")
    ap.add_argument("--accuracy", type=float, default=DEFAULT_ACCURACY,
                    help="target bound on ||V - V*|| (residual / (1 - gamma))")
    ap.add_argument("--max-iter", type=int, default=DEFAULT_MAX_ITER)
    ap.add_argument("--max-rows", type=int, default=40, help="policy rows to print")
    args = ap.parse_args()

    mdp = RobotMDP(load_config(args.config))
    init = mdp.initial_state
    start = State(args.location or init.location,
                  init.battery if args.battery is None else args.battery)
    if not mdp.is_valid_state(start):
        sys.exit(f"invalid initial state {start}")

    p = plan(args.formula, mdp, args.gamma, args.accuracy, args.max_iter)
    x0 = p.lift(start)
    try:
        require_feasible(p, x0)
        if args.planner == "P4":
            from robot_env.energy_planning import plan_energy_from  # needs SciPy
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


if __name__ == "__main__":
    main()
