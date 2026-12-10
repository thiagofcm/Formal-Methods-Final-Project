# Monte Carlo results

Environment `grid_onediag.yaml`, discount γ = 0.95. 1,000 episodes per distinct policy (seed 0, action limit 1000; no episode was truncated). Five missions, eight policy selections each (40); identical selections share one simulation and report the same results.

Every metric is averaged over **all** episodes (successful or not), as are the exact values. Cells: Monte Carlo mean ± empirical standard deviation, with the exact value in brackets. Success: empirical rate [exact probability]. Discounted return: γ^T on success, 0 otherwise.

**Boundary policies versus representative loops.** The minimum and maximum selections are *boundary* policies: their exact values are the attained extremes of the planner's optimal set. The `cycle` (P2) and `loop` (P3) selections are *representative members* that repeat a charger loop with exit probability ε = 0.1. They are **not upper bounds**: the sets' suprema of energy (P2), actions and recharges (P2, P3) are infinite, and smaller ε gives arbitrarily large values. They illustrate that unboundedness, nothing more.

## M1: `F at_CH2` from (CH, 100)

Smallest example of the trade-off between discounted reachability (P1) and success probability (P2): one risky shortcut against a two-move detour. Also shows that P3 fixes the expected energy but not the number of actions, because the robot starts on a charger and recharging at full battery is free.

| Planner | Selection | Type | Success | Discounted return | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|---|
| P1 | min energy (= P1_maxE, P4_minA, P4_maxA) | minimum boundary | 0.972 [0.970] | 0.923 ± 0.157 [0.921] | 17.38 ± 14.03 [17.55] | 1 ± 0 [1] | 0 ± 0 [0] |
| P1 | max energy (= P1_minE, P4_minA, P4_maxA) | maximum boundary | 0.972 [0.970] | 0.923 ± 0.157 [0.921] | 17.38 ± 14.03 [17.55] | 1 ± 0 [1] | 0 ± 0 [0] |
| P2 | min energy (= P3_minA) | minimum boundary | 1.000 [1.000] | 0.902 ± 0 [0.902] | 29.97 ± 4.35 [30] | 2 ± 0 [2] | 0 ± 0 [0] |
| P2 | cycle, ε=0.1 | representative loop (ε = 0.1) | 1.000 [1.000] | 0.393 ± 0.29 [0.395] | 177.4 ± 160.5 [174.0] | 29.58 ± 29.91 [29] | 9.19 ± 9.97 [9] |
| P3 | min actions (= P2_minE) | minimum boundary | 1.000 [1.000] | 0.902 ± 0 [0.902] | 29.97 ± 4.35 [30] | 2 ± 0 [2] | 0 ± 0 [0] |
| P3 | loop, ε=0.1 | representative loop (ε = 0.1) | 1.000 [1.000] | 0.624 ± 0.215 [0.622] | 29.92 ± 4.42 [30] | 10.95 ± 9.4 [11] | 8.95 ± 9.4 [9] |
| P4 | min actions (= P1_minE, P1_maxE, P4_maxA) | minimum boundary | 0.972 [0.970] | 0.923 ± 0.157 [0.921] | 17.38 ± 14.03 [17.55] | 1 ± 0 [1] | 0 ± 0 [0] |
| P4 | max actions (= P1_minE, P1_maxE, P4_minA) | maximum boundary | 0.972 [0.970] | 0.923 ± 0.157 [0.921] | 17.38 ± 14.03 [17.55] | 1 ± 0 [1] | 0 ± 0 [0] |

Exact ranges over each optimal set (for reference: a loop selection is one member, not the upper end of these ranges):

| Set | Success | Discounted | Energy | Actions | Recharges |
|---|---|---|---|---|---|
| P1 | 0.97 | 0.9215 | 17.55 | 1 | 0 |
| P2 | 1 | (0, 0.9025] | [30, ∞) | [2, ∞) | [0, ∞) |
| P3 | 1 | (0, 0.9025] | 30 | [2, ∞) | [0, ∞) |
| P4 | 0.97 | 0.9215 | 17.55 | 1 | 0 |

Plots: [`success`](M1_reach-CH2_from-CH/b100/plots/success.png), [`energy`](M1_reach-CH2_from-CH/b100/plots/energy.png), [`actions`](M1_reach-CH2_from-CH/b100/plots/actions.png) (PDF versions alongside).

## M2: `F at_A` from (E, 100)

Cleanest P1 vs P4 energy saving: three routes of equal length, so P1 (discounted reachability, which depends only on arrival time) is indifferent among them, while energy ranges from 24 to 45. Minimising energy (P4) selects the 24 route, which is also P3's unique minimum-energy route. The route passes a charger, so P3 still admits unbounded actions through the free recharge loop.

| Planner | Selection | Type | Success | Discounted return | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|---|
| P1 | min energy (= P2_minE, P3_minA, P4_minA, P4_maxA) | minimum boundary | 1.000 [1.000] | 0.857 ± 0 [0.857] | 24.07 ± 3.38 [24] | 3 ± 0 [3] | 0 ± 0 [0] |
| P1 | max energy | maximum boundary | 1.000 [1.000] | 0.857 ± 0 [0.857] | 45.12 ± 5.27 [45] | 3 ± 0 [3] | 0 ± 0 [0] |
| P2 | min energy (= P1_minE, P3_minA, P4_minA, P4_maxA) | minimum boundary | 1.000 [1.000] | 0.857 ± 0 [0.857] | 24.07 ± 3.38 [24] | 3 ± 0 [3] | 0 ± 0 [0] |
| P2 | cycle, ε=0.1 | representative loop (ε = 0.1) | 1.000 [1.000] | 0.408 ± 0.289 [0.407] | 152.9 ± 149.3 [153.6] | 28.05 ± 28.01 [28.2] | 8.95 ± 9.4 [9] |
| P3 | min actions (= P1_minE, P2_minE, P4_minA, P4_maxA) | minimum boundary | 1.000 [1.000] | 0.857 ± 0 [0.857] | 24.07 ± 3.38 [24] | 3 ± 0 [3] | 0 ± 0 [0] |
| P3 | loop, ε=0.1 | representative loop (ε = 0.1) | 1.000 [1.000] | 0.592 ± 0.205 [0.591] | 23.92 ± 3.5 [24] | 11.95 ± 9.4 [12] | 8.95 ± 9.4 [9] |
| P4 | min actions (= P1_minE, P2_minE, P3_minA, P4_maxA) | minimum boundary | 1.000 [1.000] | 0.857 ± 0 [0.857] | 24.07 ± 3.38 [24] | 3 ± 0 [3] | 0 ± 0 [0] |
| P4 | max actions (= P1_minE, P2_minE, P3_minA, P4_minA) | maximum boundary | 1.000 [1.000] | 0.857 ± 0 [0.857] | 24.07 ± 3.38 [24] | 3 ± 0 [3] | 0 ± 0 [0] |

Exact ranges over each optimal set (for reference: a loop selection is one member, not the upper end of these ranges):

| Set | Success | Discounted | Energy | Actions | Recharges |
|---|---|---|---|---|---|
| P1 | 1 | 0.8574 | [24, 45] | 3 | 0 |
| P2 | 1 | (0, 0.8574] | [24, ∞) | [3, ∞) | [0, ∞) |
| P3 | 1 | (0, 0.8574] | 24 | [3, ∞) | [0, ∞) |
| P4 | 1 | 0.8574 | 24 | 3 | 0 |

Plots: [`success`](M2_reach-A_from-E/b100/plots/success.png), [`energy`](M2_reach-A_from-E/b100/plots/energy.png), [`actions`](M2_reach-A_from-E/b100/plots/actions.png) (PDF versions alongside).

## M3: `F at_F` from (B, 50)

At battery 50 the volatile corridor D-F (5 w.p. 0.8, 40 w.p. 0.2) forces planning around a recharge. P3 (minimum energy over success-optimal policies, 4 actions) and P4 (minimum energy over discount-optimal policies, 3.5 actions) choose different policies although both have success 1: P3 trades arrival time for energy (42 vs 43.5).

| Planner | Selection | Type | Success | Discounted return | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|---|
| P1 | min energy (= P4_minA, P4_maxA) | minimum boundary | 1.000 [1.000] | 0.836 ± 0.021 [0.836] | 43.88 ± 11.08 [43.5] | 3.5 ± 0.5 [3.5] | 0.49 ± 0.5 [0.5] |
| P1 | max energy | maximum boundary | 1.000 [1.000] | 0.836 ± 0.021 [0.836] | 45.18 ± 5.41 [45] | 3.5 ± 0.5 [3.5] | 0.49 ± 0.5 [0.5] |
| P2 | min energy (= P3_minA) | minimum boundary | 1.000 [1.000] | 0.815 ± 0 [0.815] | 42.38 ± 14.74 [42] | 4 ± 0 [4] | 1 ± 0 [1] |
| P2 | cycle, ε=0.1 | representative loop (ε = 0.1) | 1.000 [1.000] | 0.354 ± 0.262 [0.357] | 189.8 ± 160.8 [186.0] | 31.58 ± 29.91 [31] | 10.19 ± 9.97 [10] |
| P3 | min actions (= P2_minE) | minimum boundary | 1.000 [1.000] | 0.815 ± 0 [0.815] | 42.38 ± 14.74 [42] | 4 ± 0 [4] | 1 ± 0 [1] |
| P3 | loop, ε=0.1 | representative loop (ε = 0.1) | 1.000 [1.000] | 0.563 ± 0.194 [0.562] | 42.22 ± 14.77 [42] | 12.95 ± 9.4 [13] | 9.95 ± 9.4 [10] |
| P4 | min actions (= P1_minE, P4_maxA) | minimum boundary | 1.000 [1.000] | 0.836 ± 0.021 [0.836] | 43.88 ± 11.08 [43.5] | 3.5 ± 0.5 [3.5] | 0.49 ± 0.5 [0.5] |
| P4 | max actions (= P1_minE, P4_minA) | maximum boundary | 1.000 [1.000] | 0.836 ± 0.021 [0.836] | 43.88 ± 11.08 [43.5] | 3.5 ± 0.5 [3.5] | 0.49 ± 0.5 [0.5] |

Exact ranges over each optimal set (for reference: a loop selection is one member, not the upper end of these ranges):

| Set | Success | Discounted | Energy | Actions | Recharges |
|---|---|---|---|---|---|
| P1 | 1 | 0.8359 | [43.5, 45] | 3.5 | 0.5 |
| P2 | 1 | (0, 0.8359] | [42, ∞) | [3.5, ∞) | [0.25, ∞) |
| P3 | 1 | (0, 0.8145] | 42 | [4, ∞) | [1, ∞) |
| P4 | 1 | 0.8359 | 43.5 | 3.5 | 0.5 |

Plots: [`success`](M3_reach-F_from-B/b050/plots/success.png), [`energy`](M3_reach-F_from-B/b050/plots/energy.png), [`actions`](M3_reach-F_from-B/b050/plots/actions.png) (PDF versions alongside).

## M4: `F at_CH2` from (A, 100)

All four objectives differ with a single target. P1 risks the diagonal (success 0.97) and is indifferent between a cheap and an expensive approach to it (33.07 vs 53.44); P4 keeps the cheap one. P2 and P3 add one move to avoid the diagonal (success 1, energy 46); P2 also admits unbounded energy, P3 only unbounded actions and recharges.

| Planner | Selection | Type | Success | Discounted return | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|---|
| P1 | min energy (= P4_minA, P4_maxA) | minimum boundary | 0.966 [0.970] | 0.828 ± 0.155 [0.832] | 33.43 ± 12.8 [33.07] | 3 ± 0 [3] | 0 ± 0 [0] |
| P1 | max energy | maximum boundary | 0.966 [0.970] | 0.828 ± 0.155 [0.832] | 53.76 ± 9.95 [53.44] | 3 ± 0 [3] | 0 ± 0 [0] |
| P2 | min energy (= P3_minA) | minimum boundary | 1.000 [1.000] | 0.815 ± 0 [0.815] | 46.23 ± 5.28 [46] | 4 ± 0 [4] | 0 ± 0 [0] |
| P2 | cycle, ε=0.1 | representative loop (ε = 0.1) | 1.000 [1.000] | 0.379 ± 0.273 [0.386] | 415.7 ± 437.7 [402.4] | 30.03 ± 29.69 [29.2] | 9.28 ± 9.96 [9] |
| P3 | min actions (= P2_minE) | minimum boundary | 1.000 [1.000] | 0.815 ± 0 [0.815] | 46.23 ± 5.28 [46] | 4 ± 0 [4] | 0 ± 0 [0] |
| P3 | loop, ε=0.1 | representative loop (ε = 0.1) | 1.000 [1.000] | 0.563 ± 0.194 [0.562] | 45.99 ± 5.27 [46] | 12.95 ± 9.4 [13] | 8.95 ± 9.4 [9] |
| P4 | min actions (= P1_minE, P4_maxA) | minimum boundary | 0.966 [0.970] | 0.828 ± 0.155 [0.832] | 33.43 ± 12.8 [33.07] | 3 ± 0 [3] | 0 ± 0 [0] |
| P4 | max actions (= P1_minE, P4_minA) | maximum boundary | 0.966 [0.970] | 0.828 ± 0.155 [0.832] | 33.43 ± 12.8 [33.07] | 3 ± 0 [3] | 0 ± 0 [0] |

Exact ranges over each optimal set (for reference: a loop selection is one member, not the upper end of these ranges):

| Set | Success | Discounted | Energy | Actions | Recharges |
|---|---|---|---|---|---|
| P1 | 0.97 | 0.8317 | [33.07, 53.44] | 3 | 0 |
| P2 | 1 | (0, 0.8145] | [46, ∞) | [4, ∞) | [0, ∞) |
| P3 | 1 | (0, 0.8145] | 46 | [4, ∞) | [0, ∞) |
| P4 | 0.97 | 0.8317 | 33.07 | 3 | 0 |

Plots: [`success`](M4_reach-CH2_from-A/b100/plots/success.png), [`energy`](M4_reach-CH2_from-A/b100/plots/energy.png), [`actions`](M4_reach-CH2_from-A/b100/plots/actions.png) (PDF versions alongside).

## M5: `F(at_A & F at_CH)` from (CH2, 25)

A two-target mission (visit A, then come back to CH) with a necessary recharge at low battery. P1 takes the diagonal and recharges at CH after it, so its recharge count (0.97) depends on the diagonal's outcome; P1's routes to A differ by 41 energy units. P2/P3 recharge first and take the long, safe way around.

| Planner | Selection | Type | Success | Discounted return | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|---|
| P1 | min energy (= P4_minA, P4_maxA) | minimum boundary | 0.968 [0.970] | 0.712 ± 0.129 [0.713] | 46.46 ± 5.51 [46.34] | 5.84 ± 0.88 [5.85] | 0.97 ± 0.18 [0.97] |
| P1 | max energy | maximum boundary | 0.968 [0.970] | 0.712 ± 0.129 [0.713] | 87.23 ± 13.25 [87.08] | 5.84 ± 0.88 [5.85] | 0.97 ± 0.18 [0.97] |
| P2 | min energy (= P3_minA) | minimum boundary | 1.000 [1.000] | 0.698 ± 0 [0.698] | 62.1 ± 6.01 [62] | 7 ± 0 [7] | 1 ± 0 [1] |
| P2 | cycle, ε=0.1 | representative loop (ε = 0.1) | 1.000 [1.000] | 0.304 ± 0.224 [0.306] | 467.0 ± 439.0 [458.0] | 34.58 ± 29.91 [34] | 10.19 ± 9.97 [10] |
| P3 | min actions (= P2_minE) | minimum boundary | 1.000 [1.000] | 0.698 ± 0 [0.698] | 62.1 ± 6.01 [62] | 7 ± 0 [7] | 1 ± 0 [1] |
| P3 | loop, ε=0.1 | representative loop (ε = 0.1) | 1.000 [1.000] | 0.483 ± 0.167 [0.482] | 62.15 ± 5.96 [62] | 15.95 ± 9.4 [16] | 9.95 ± 9.4 [10] |
| P4 | min actions (= P1_minE, P4_maxA) | minimum boundary | 0.968 [0.970] | 0.712 ± 0.129 [0.713] | 46.46 ± 5.51 [46.34] | 5.84 ± 0.88 [5.85] | 0.97 ± 0.18 [0.97] |
| P4 | max actions (= P1_minE, P4_minA) | maximum boundary | 0.968 [0.970] | 0.712 ± 0.129 [0.713] | 46.46 ± 5.51 [46.34] | 5.84 ± 0.88 [5.85] | 0.97 ± 0.18 [0.97] |

Exact ranges over each optimal set (for reference: a loop selection is one member, not the upper end of these ranges):

| Set | Success | Discounted | Energy | Actions | Recharges |
|---|---|---|---|---|---|
| P1 | 0.97 | 0.713 | [46.34, 87.08] | [5.85, 5.88] | [0.97, 1] |
| P2 | 1 | (0, 0.6983] | [62, ∞) | [7, ∞) | [1, ∞) |
| P3 | 1 | (0, 0.6983] | 62 | [7, ∞) | [1, ∞) |
| P4 | 0.97 | 0.713 | 46.34 | 5.85 | 0.97 |

Plots: [`success`](M5_A-then-CH_from-CH2/b025/plots/success.png), [`energy`](M5_A-then-CH_from-CH2/b025/plots/energy.png), [`actions`](M5_A-then-CH_from-CH2/b025/plots/actions.png) (PDF versions alongside).

## Main findings

1. **Simulation agrees with theory.** For every distinct policy and metric (23 × 5 = 115 comparisons) the exact value lies inside the Monte Carlo 99% confidence interval (largest |z| = 1.37), and no episode reached the 1,000-action limit.
2. **P1 trades success for speed (M1, M4, M5).** Maximising discounted reachability takes the risky CH–CH2 diagonal: success ≈ 0.97 (empirical 0.966–0.972) against 1.000 for every P2/P3 policy, in exchange for a higher discounted return (e.g. M1: 0.923 vs 0.902).
3. **P1 leaves energy undetermined; P4 removes that variability.** Two equally optimal P1 policies differ only in the route: mean energy 24.1 vs 45.1 (M2), 33.4 vs 53.8 (M4), 46.5 vs 87.2 (M5), 43.9 vs 45.2 (M3) with identical success, discounted return and actions. P4 keeps the cheapest; its minimum- and maximum-actions boundaries coincide in all five missions, so P4 is a single behaviour here.
4. **P2 alone does not bound energy.** Its minimum-energy policy is as efficient as P3, but a success-optimal policy that repeats a charger cycle (ε = 0.1) consumes 153–467 energy units per episode with success still 1.000. This bar is one representative member: P2's set has no finite energy upper bound.
5. **P3 fixes energy but not time.** The P3 loop policy consumes the same energy as P3's minimum-actions policy (within the confidence interval, e.g. 29.9 vs 30.0 in M1) while taking 11–16 actions and 9–10 recharges instead of 2–7 and 0–1; its discounted return drops accordingly (M1: 0.624 vs 0.902). Free recharges at a full battery make the number of actions and recharges unbounded over P3's set.
6. **P3 and P4 can disagree even with success 1 (M3).** P3 spends 42.4 energy and 4 actions (always recharging), P4 43.9 energy and 3.5 actions (recharging only when needed): minimising energy over success-optimal vs over discount-optimal policies yields different behaviour.
