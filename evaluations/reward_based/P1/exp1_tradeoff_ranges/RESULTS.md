# Theoretical trade-off ranges: five selected missions (P1, reward-based formulation)

Exact ranges of the five metrics over P1's full set of discounted-reachability-optimal stationary (randomized) policies, infinite horizon (`robot_env/analysis/policy_sets.py`, `analyze_optimal_set`). Environment `grid_onediag.yaml`, discount γ = 0.95. These are the missions of the Monte Carlo experiments (`evaluations/reward_based/P1/exp3_montecarlo/`).

**Formulation.** Reward R = 1 on entering the accepting set (accepting DFA state, no physical failure), 0 otherwise; every terminal state has zero continuation value. The discounted value of a policy is V^π(x₀) = E[Σ_t γ^t r_t] = E[γ^(T−1) 1{success}]: a success after n actions is worth γ^(n−1).

**Notation.** A single value: the metric is the same for every optimal policy. `[a, b]`: both bounds attained by some optimal policy. `(a, …`: infimum approached but not attained. `…, ∞)`: unbounded.

**Trade-off probes.** `minE_actions_min` is the smallest expected number of actions among P1's minimum-energy policies, `minE_success_max` their largest success probability (exact LPs over the minimum-energy face). If the first exceeds P1's minimum actions, or the second is below P1's maximum success, no single P1 policy is best in both metrics.

## M1: `F at_CH2` from (CH, 100)

Smallest example: one risky shortcut. The diagonal CH–CH2 reaches the target in one move, so the discounted value equals the success probability of that move.

| Metric | P1 |
|---|---|
| Success probability | 0.97 |
| Discounted value | 0.97 |
| Expected energy | 17.55 |
| Expected actions | 1 |
| Expected recharges | 0 |

All metrics bounded; P1's set has no end component (as the theory requires).
Trade-off probes: the minimum-energy policies also attain P1's minimum actions and maximum success (no trade-off among these metrics).

*Behaviour.* The diagonal CH–CH2 costs 15 with probability 0.97 and 120 (more than the capacity, so the battery is depleted) with probability 0.03. P1's optimal set contains a single policy: take the diagonal (one move, success 0.97, discounted value 0.97 = 0.97 × γ⁰).

## M2: `F at_A` from (E, 100)

Three routes of equal length: P1, which only rewards arrival time, is indifferent among them, while their energy ranges from 24 to 45.

| Metric | P1 |
|---|---|
| Success probability | 1 |
| Discounted value | 0.9025 |
| Expected energy | [24, 45] |
| Expected actions | 3 |
| Expected recharges | 0 |

All metrics bounded; P1's set has no end component (as the theory requires).
Trade-off probes: the minimum-energy policies also attain P1's minimum actions and maximum success (no trade-off among these metrics).

*Behaviour.* Routes from E to A with three moves: E > CH > B > A (8 + 8 + 8 = 24), E > C > B > A (15 + 22 + 8 = 45), E > CH > D > A (8 + 22 + 15 = 45). Success 1 after exactly three moves: discounted value γ² = 0.9025.

## M3: `F at_F` from (B, 50)

At battery 50 the volatile corridor D–F (5 w.p. 0.8, 40 w.p. 0.2) makes P1 plan around a recharge whose need depends on the first corridor's cost.

| Metric | P1 |
|---|---|
| Success probability | 1 |
| Discounted value | 0.8799 |
| Expected energy | [43.5, 45] |
| Expected actions | 3.5 |
| Expected recharges | 0.5 |

All metrics bounded; P1's set has no end component (as the theory requires).
Trade-off probes: the minimum-energy policies also attain P1's minimum actions and maximum success (no trade-off among these metrics).

*Behaviour.* Minimum energy (43.5): B > CH > G > F, recharging at CH first only when the first corridor costs 10 (then B > CH +R > D > F). Maximum energy (45): G > F on both branches.

## M4: `F at_CH2` from (A, 100)

P1 takes the risky diagonal (success 0.97) and is indifferent between a cheap and an expensive approach to it (33.07 vs 53.44).

| Metric | P1 |
|---|---|
| Success probability | 0.97 |
| Discounted value | 0.8754 |
| Expected energy | [33.07, 53.44] |
| Expected actions | 3 |
| Expected recharges | 0 |

All metrics bounded; P1's set has no end component (as the theory requires).
Trade-off probes: the minimum-energy policies also attain P1's minimum actions and maximum success (no trade-off among these metrics).

*Behaviour.* Minimum energy: A > B > CH > CH2. Maximum energy: A > D > CH > CH2 (21 more corridor energy, slightly offset because the 3% diagonal failure then drains a lower battery: 53.44 − 33.07 = 21 − 0.03 × 21).

## M5: `F(at_A & F at_CH)` from (CH2, 25)

Two targets (visit A, then come back to CH) with a necessary recharge at low battery. P1 takes the diagonal and recharges at CH after it, so its recharge count (0.97) depends on the diagonal's outcome; P1's routes to A differ by 41 energy units.

| Metric | P1 |
|---|---|
| Success probability | 0.97 |
| Discounted value | 0.7506 |
| Expected energy | [46.34, 87.08] |
| Expected actions | [5.85, 5.88] |
| Expected recharges | [0.97, 1] |

All metrics bounded; P1's set has no end component (as the theory requires).
Trade-off probes: the minimum-energy policies also attain P1's minimum actions and maximum success (no trade-off among these metrics).

*Behaviour.* Minimum energy: CH2 > CH (diagonal) +R > B > A > B > CH. Maximum energy: CH2 > CH +R > D > A > D > CH (via the expensive corridors).

## Trade-offs across the five missions

- **Fixed over P1's set in every mission:** success probability, discounted value.
- **Varying:** expected energy in M2, M3, M4, M5; expected actions in M5; expected recharges in M5.
- **Energy.** Discounted reachability only rewards arrival time (and success), so P1 is indifferent between equally fast and equally safe routes of different cost: M2: 24 vs 45, M3: 43.5 vs 45, M4: 33.07 vs 53.44, M5: 46.34 vs 87.08.

**Numerical certification.** All 5 P1 sets are certified (`certified = True`): every excluded action is worse than the optimum by more than 1,000 times the tolerance. Ranges agree with the Monte Carlo theory files of 5 missions.
