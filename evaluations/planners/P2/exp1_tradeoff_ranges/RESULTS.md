# Theoretical trade-off ranges: five selected missions (P2, reward-based formulation)

Exact ranges of the five metrics over P2's full set of reachability-optimal stationary (randomized) policies, infinite horizon (`robot_env/analysis/policy_sets.py`, `analyze_optimal_set`). Environment `grid_onediag.yaml`. These are the missions of the Monte Carlo experiments (`evaluations/planners/P2/exp3_montecarlo/`).

**Formulation.** Reward R = 1 on entering the accepting set (accepting DFA state, no physical failure), 0 otherwise; every terminal state has zero continuation value; no discount (γ = 1). The value of a policy is its success probability, V^π(x₀) = P^π(success), and V2 is the least fixed point of the Bellman operator (value iteration from 0, certified). P2's optimal set is every stationary randomized policy that uses only reachability-optimal actions (A2) and keeps the success probability at V2(x₀): policies that loop for a while (end components) are included, since a loop that is eventually left does not change the success probability.

**Discounted value.** Reported with γ = 0.95 for comparison with P1: E[γ^(T−1) 1{success}]. P2 does not optimize it.

**Notation.** A single value: the metric is the same for every optimal policy. `[a, b]`: both bounds attained by some optimal policy. `(a, …`: infimum approached but not attained. `…, ∞)`: unbounded (the end components responsible are classified as `energy_cycle`, `zero_energy` or `free_self_loop`).

**Trade-off probe.** `minE_actions_min` is the smallest expected number of actions among P2's minimum-energy policies (exact LP over the minimum-energy face). If it exceeds P2's minimum actions, no single P2 policy is best in both. Success is fixed at V2 over the whole set, so `minE_success_max` = V2 by construction.

**Independent check.** `V2_lp` is the maximum success probability over the occupancy measures of all terminating policies from x₀ (every action allowed; no value iteration); it must equal V2(x₀).

## M1: `F at_CH2` from (CH, 100)

Smallest example of P2 ignoring time: it avoids the risky diagonal CH–CH2 (success 0.97) and takes a two-move detour that always succeeds.

| Metric | P2 |
|---|---|
| Success probability | 1 |
| Discounted value | (0, 0.95] |
| Expected energy | [30, ∞) |
| Expected actions | [2, ∞) |
| Expected recharges | [0, ∞) |

V2(x₀) = 1 (independent LP: 1). End components in P2's set: 1 (1 energy_cycle).
Unbounded: expected energy, expected actions, expected recharges, by an energy-consuming loop (charger round trip).
Trade-off probe: the minimum-energy policies also attain P2's minimum actions (no trade-off between these metrics).

*Behaviour.* Minimum energy and minimum actions: CH > G > CH2 or CH > E > CH2 (22 + 8 = 30 in expectation, two moves, success 1). Because P2 values only the success probability, inserting any number of charger round trips (e.g. CH > B > CH, recharge) before the detour is equally optimal: energy, actions and recharges are unbounded and the discounted value can be made arbitrarily small.

## M2: `F at_A` from (E, 100)

The three equally long routes of P1 are all reachability-optimal too, but P2 is also indifferent to delays, so its set is no longer bounded.

| Metric | P2 |
|---|---|
| Success probability | 1 |
| Discounted value | (0, 0.9025] |
| Expected energy | [24, ∞) |
| Expected actions | [3, ∞) |
| Expected recharges | [0, ∞) |

V2(x₀) = 1 (independent LP: 1). End components in P2's set: 1 (1 energy_cycle).
Unbounded: expected energy, expected actions, expected recharges, by an energy-consuming loop (charger round trip).
Trade-off probe: the minimum-energy policies also attain P2's minimum actions (no trade-off between these metrics).

*Behaviour.* Minimum energy: E > CH > B > A (8 + 8 + 8 = 24, three moves). The 45-unit routes and policies that repeat round trips through CH (recharging there) are equally optimal: energy, actions and recharges are unbounded.

## M3: `F at_F` from (B, 50)

At battery 50 the volatile corridor D–F (5 w.p. 0.8, 40 w.p. 0.2) can deplete the battery; P2's minimum-energy policies need more actions than its minimum-action ones (a trade-off inside P2's set).

| Metric | P2 |
|---|---|
| Success probability | 1 |
| Discounted value | (0, 0.8799] |
| Expected energy | [42, ∞) |
| Expected actions | [3.5, ∞) |
| Expected recharges | [0.25, ∞) |

V2(x₀) = 1 (independent LP: 1). End components in P2's set: 1 (1 energy_cycle).
Unbounded: expected energy, expected actions, expected recharges, by an energy-consuming loop (charger round trip).
Trade-off probe: minimum energy needs 4 expected actions against P2's minimum 3.5.

*Behaviour.* Minimum energy (42, 4 actions, 1 recharge): B > CH +R > D > F, always recharging before the volatile corridor. Fewest expected actions (3.5): recharge at CH only when B–CH cost 10, otherwise CH > G > F (energy 43.5).

## M4: `F at_CH2` from (A, 100)

P2 avoids the risky diagonal that P1 takes: success rises from 0.97 to 1 at the price of one more move and more energy (P2's minimum 46 against P1's 33.07–53.44).

| Metric | P2 |
|---|---|
| Success probability | 1 |
| Discounted value | (0, 0.8574] |
| Expected energy | [46, ∞) |
| Expected actions | [4, ∞) |
| Expected recharges | [0, ∞) |

V2(x₀) = 1 (independent LP: 1). End components in P2's set: 1 (1 energy_cycle).
Unbounded: expected energy, expected actions, expected recharges, by an energy-consuming loop (charger round trip).
Trade-off probe: the minimum-energy policies also attain P2's minimum actions (no trade-off between these metrics).

*Behaviour.* Minimum energy: A > B > CH > G > CH2 or A > B > CH > E > CH2 (8 + 8 + 22 + 8 = 46, four moves). Charger round trips are also optimal: unbounded energy, actions and recharges.

## M5: `F(at_A & F at_CH)` from (CH2, 25)

Two targets with a necessary recharge at low battery: P2 recharges at CH2 and avoids the diagonal, so it always recharges once and succeeds with probability 1 (P1: 0.97).

| Metric | P2 |
|---|---|
| Success probability | 1 |
| Discounted value | (0, 0.7351] |
| Expected energy | [62, ∞) |
| Expected actions | [7, ∞) |
| Expected recharges | [1, ∞) |

V2(x₀) = 1 (independent LP: 1). End components in P2's set: 2 (2 energy_cycle).
Unbounded: expected energy, expected actions, expected recharges, by an energy-consuming loop (charger round trip).
Trade-off probe: the minimum-energy policies also attain P2's minimum actions (no trade-off between these metrics).

*Behaviour.* Minimum energy (62, 7 actions, 1 recharge): CH2 +R > G > CH > B > A > B > CH. Two end components (round trips before and after visiting A) make energy, actions and recharges unbounded.

## Trade-offs across the five missions

- **Fixed over P2's set in every mission:** success probability (success = V2 = M1: 1, M2: 1, M3: 1, M4: 1, M5: 1).
- **Varying:** discounted value in M1, M2, M3, M4, M5; expected energy in M1, M2, M3, M4, M5; expected actions in M1, M2, M3, M4, M5; expected recharges in M1, M2, M3, M4, M5.
- **Unbounded costs.** Energy is unbounded over P2's set in 5 of 5 missions (M1, M2, M3, M4, M5): with γ = 1 a loop that is eventually left does not lower the success probability, so P2 cannot exclude repeated charger round trips. The cheapest P2 policies consume M1: 30, M2: 24, M3: 42, M4: 46, M5: 62.
- **Discounted value.** P2's set reaches the reporting discounted value at most M1: 0.95, M2: 0.9025, M3: 0.8799, M4: 0.8574, M5: 0.7351; its infimum is 0 wherever arbitrary delays are optimal.

**Numerical certification.** All 5 P2 sets are certified (`certified = True`): every excluded action is worse than the optimum by more than 1,000 times the tolerance; V2 agrees with the independent LP in every mission (largest gap 0.0e+00). Ranges agree with the Monte Carlo theory files of 5 missions.
