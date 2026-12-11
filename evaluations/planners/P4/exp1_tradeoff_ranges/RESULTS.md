# Theoretical trade-off ranges: five selected missions (P4, reward-based formulation)

Exact ranges of the five metrics over P4's full set of optimal stationary (randomized) policies, infinite horizon (`robot_env/analysis/policy_sets.py`, `analyze_optimal_set`). Environment `grid_onediag.yaml`, discount γ = 0.95. These are the missions of the Monte Carlo experiments (`evaluations/planners/P4/exp3_montecarlo/`).

**Formulation.** P4 keeps P1's optimal discounted reachability V* (reward R = 1 on entering the accepting set, zero terminal values) and, among those policies, minimizes the expected total energy from x₀: an LP over the undiscounted occupation measure, restricted to P1's certified optimal actions A*_d. γ enters only through V* and A*_d. P4's optimal set is the set of the LP's optimal solutions, i.e. P1's minimum-energy policies; the planner's policy is the normalized optimal occupation measure.

**Notation.** A single value: the metric is the same for every optimal policy. `[a, b]`: both bounds attained by some optimal policy.

**Comparison with P1.** `P1 returned` is the energy of the policy the P1 planner returns (its greedy tie-break); `P1 set` is the energy range over P1's whole optimal set. P4's energy equals P1's minimum energy by construction; the savings are the differences.

## M1: `F at_CH2` from (CH, 100)

P1's set contains a single policy (the risky diagonal), so P4 coincides with P1: there is no energy to save.

| Metric | P4 |
|---|---|
| Success probability | 0.97 |
| Discounted value | 0.97 |
| Expected energy | 17.55 |
| Expected actions | 1 |
| Expected recharges | 0 |

Energy: P4 17.55; P1 returned 17.55 (saving 0); P1 set 17.55 (saving against the worst 0). LP optimum 17.55; normalized policy deterministic on all 1 occupied states.

*Behaviour.* CH > CH2 by the diagonal (one move, energy 17.55, success 0.97). The P1 planner returns the same policy.

## M2: `F at_A` from (E, 100)

Three equally fast routes: P1 is indifferent among them, P4 takes the cheapest. This is the one mission where the policy the P1 planner returns is not energy-optimal.

| Metric | P4 |
|---|---|
| Success probability | 1 |
| Discounted value | 0.9025 |
| Expected energy | 24 |
| Expected actions | 3 |
| Expected recharges | 0 |

Energy: P4 24; P1 returned 45 (saving 21); P1 set [24, 45] (saving against the worst 21). LP optimum 24; normalized policy deterministic on all 6 occupied states.

*Behaviour.* E > CH > B > A (8 + 8 + 8 = 24, three moves, success 1). The P1 planner returns E > C > B > A (45): P4 saves 21 energy units without changing the discounted value.

## M3: `F at_F` from (B, 50)

At battery 50, P4 keeps P1's minimum-energy plan around the volatile corridor D–F.

| Metric | P4 |
|---|---|
| Success probability | 1 |
| Discounted value | 0.8799 |
| Expected energy | 43.5 |
| Expected actions | 3.5 |
| Expected recharges | 0.5 |

Energy: P4 43.5; P1 returned 43.5 (saving 0); P1 set [43.5, 45] (saving against the worst 1.5). LP optimum 43.5; normalized policy deterministic on all 8 occupied states.

*Behaviour.* B > CH > G > F, recharging at CH first only when the first corridor costs 10 (then B > CH +R > D > F): energy 43.5, 3.5 expected actions, 0.5 recharges. The P1 planner returns a policy with the same energy.

## M4: `F at_CH2` from (A, 100)

P4 keeps P1's risky diagonal (success 0.97) and its cheap approach: energy 33.07 against 53.44 for P1's most expensive optimal policy.

| Metric | P4 |
|---|---|
| Success probability | 0.97 |
| Discounted value | 0.8754 |
| Expected energy | 33.07 |
| Expected actions | 3 |
| Expected recharges | 0 |

Energy: P4 33.07; P1 returned 33.07 (saving 0); P1 set [33.07, 53.44] (saving against the worst 20.37). LP optimum 33.07; normalized policy deterministic on all 6 occupied states.

*Behaviour.* A > B > CH > CH2 (diagonal). The P1 planner returns the same route.

## M5: `F(at_A & F at_CH)` from (CH2, 25)

Two targets with a necessary recharge: P4 keeps the diagonal and the cheap corridors to A, 41 energy units below P1's most expensive optimal policy.

| Metric | P4 |
|---|---|
| Success probability | 0.97 |
| Discounted value | 0.7506 |
| Expected energy | 46.34 |
| Expected actions | 5.85 |
| Expected recharges | 0.97 |

Energy: P4 46.34; P1 returned 46.34 (saving 0); P1 set [46.34, 87.08] (saving against the worst 40.74). LP optimum 46.34; normalized policy deterministic on all 12 occupied states.

*Behaviour.* CH2 > CH (diagonal) +R > B > A > B > CH: energy 46.34, 5.85 expected actions, 0.97 recharges. The P1 planner returns a policy with the same energy.

## Across the five missions

- **Fixed over P4's set in every mission:** success probability, discounted value, expected energy, expected actions, expected recharges: every P4 optimal policy has the same metrics, so P4 determines the behaviour that P1 left open.
- **Energy saved against P1's worst optimal policy:** M1: 0, M2: 21, M3: 1.5, M4: 20.37, M5: 40.74.
- **Energy saved against the policy the P1 planner returns:** M1: 0, M2: 21, M3: 0, M4: 0, M5: 0 (P1's tie-break happens to pick a minimum-energy policy wherever the saving is 0).

**Numerical certification.** All 5 P4 sets are certified (`certified = True`): the minimum-energy face is separated (excluded actions have reduced cost above 1,000 times the tolerance), on top of P1's certified A*_d. P4's energy equals the LP optimum and P1's minimum energy in every mission. Ranges agree with the Monte Carlo theory files of 5 missions.
