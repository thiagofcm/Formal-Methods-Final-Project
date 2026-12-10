# Monte Carlo results (P1, reward-based formulation)

Environment `grid_onediag.yaml`, discount γ = 0.95. 1,000 episodes per distinct policy (seed 0, action limit 1000; no episode was truncated). Five missions, 2 policy selections each (10); identical selections share one simulation and report the same results.

Every metric is averaged over **all** episodes (successful or not), as are the exact values. Cells: Monte Carlo mean ± empirical standard deviation, with the exact value in brackets. Success: empirical rate [exact probability]. Discounted return (reward-based: R = 1 on entering the accepting set): γ^(T−1) on a success after T actions, 0 otherwise.

**Selections.** `P1_minE` and `P1_maxE` are the *boundary* policies of P1's optimal set for expected energy (fewest expected actions among each); their exact values are the attained extremes of the set.

## M1: `F at_CH2` from (CH, 100)

Smallest example: one risky shortcut. The diagonal CH–CH2 reaches the target in one move, so the discounted value equals the success probability of that move.

| Planner | Selection | Type | Success | Discounted return | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|---|
| P1 | min energy (= P1_maxE) | minimum boundary | 0.972 [0.970] | 0.972 ± 0.165 [0.97] | 17.38 ± 14.03 [17.55] | 1 ± 0 [1] | 0 ± 0 [0] |
| P1 | max energy (= P1_minE) | maximum boundary | 0.972 [0.970] | 0.972 ± 0.165 [0.97] | 17.38 ± 14.03 [17.55] | 1 ± 0 [1] | 0 ± 0 [0] |

Exact ranges over P1's optimal set:

| Set | Success | Discounted | Energy | Actions | Recharges |
|---|---|---|---|---|---|
| P1 | 0.97 | 0.97 | 17.55 | 1 | 0 |

Plots: [`success`](M1_reach-CH2_from-CH/b100/plots/success.png), [`energy`](M1_reach-CH2_from-CH/b100/plots/energy.png), [`actions`](M1_reach-CH2_from-CH/b100/plots/actions.png) (PDF versions alongside).

## M2: `F at_A` from (E, 100)

Three routes of equal length: P1, which only rewards arrival time, is indifferent among them, while their energy ranges from 24 to 45.

| Planner | Selection | Type | Success | Discounted return | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|---|
| P1 | min energy | minimum boundary | 1.000 [1.000] | 0.902 ± 0 [0.902] | 24.07 ± 3.38 [24] | 3 ± 0 [3] | 0 ± 0 [0] |
| P1 | max energy | maximum boundary | 1.000 [1.000] | 0.902 ± 0 [0.902] | 45.12 ± 5.27 [45] | 3 ± 0 [3] | 0 ± 0 [0] |

Exact ranges over P1's optimal set:

| Set | Success | Discounted | Energy | Actions | Recharges |
|---|---|---|---|---|---|
| P1 | 1 | 0.9025 | [24, 45] | 3 | 0 |

Plots: [`success`](M2_reach-A_from-E/b100/plots/success.png), [`energy`](M2_reach-A_from-E/b100/plots/energy.png), [`actions`](M2_reach-A_from-E/b100/plots/actions.png) (PDF versions alongside).

## M3: `F at_F` from (B, 50)

At battery 50 the volatile corridor D–F (5 w.p. 0.8, 40 w.p. 0.2) makes P1 plan around a recharge whose need depends on the first corridor's cost.

| Planner | Selection | Type | Success | Discounted return | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|---|
| P1 | min energy | minimum boundary | 1.000 [1.000] | 0.88 ± 0.023 [0.88] | 43.88 ± 11.08 [43.5] | 3.5 ± 0.5 [3.5] | 0.49 ± 0.5 [0.5] |
| P1 | max energy | maximum boundary | 1.000 [1.000] | 0.88 ± 0.023 [0.88] | 45.18 ± 5.41 [45] | 3.5 ± 0.5 [3.5] | 0.49 ± 0.5 [0.5] |

Exact ranges over P1's optimal set:

| Set | Success | Discounted | Energy | Actions | Recharges |
|---|---|---|---|---|---|
| P1 | 1 | 0.8799 | [43.5, 45] | 3.5 | 0.5 |

Plots: [`success`](M3_reach-F_from-B/b050/plots/success.png), [`energy`](M3_reach-F_from-B/b050/plots/energy.png), [`actions`](M3_reach-F_from-B/b050/plots/actions.png) (PDF versions alongside).

## M4: `F at_CH2` from (A, 100)

P1 takes the risky diagonal (success 0.97) and is indifferent between a cheap and an expensive approach to it (33.07 vs 53.44).

| Planner | Selection | Type | Success | Discounted return | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|---|
| P1 | min energy | minimum boundary | 0.966 [0.970] | 0.872 ± 0.164 [0.875] | 33.43 ± 12.8 [33.07] | 3 ± 0 [3] | 0 ± 0 [0] |
| P1 | max energy | maximum boundary | 0.966 [0.970] | 0.872 ± 0.164 [0.875] | 53.76 ± 9.95 [53.44] | 3 ± 0 [3] | 0 ± 0 [0] |

Exact ranges over P1's optimal set:

| Set | Success | Discounted | Energy | Actions | Recharges |
|---|---|---|---|---|---|
| P1 | 0.97 | 0.8754 | [33.07, 53.44] | 3 | 0 |

Plots: [`success`](M4_reach-CH2_from-A/b100/plots/success.png), [`energy`](M4_reach-CH2_from-A/b100/plots/energy.png), [`actions`](M4_reach-CH2_from-A/b100/plots/actions.png) (PDF versions alongside).

## M5: `F(at_A & F at_CH)` from (CH2, 25)

Two targets (visit A, then come back to CH) with a necessary recharge at low battery. P1 takes the diagonal and recharges at CH after it, so its recharge count (0.97) depends on the diagonal's outcome; P1's routes to A differ by 41 energy units.

| Planner | Selection | Type | Success | Discounted return | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|---|
| P1 | min energy | minimum boundary | 0.968 [0.970] | 0.749 ± 0.136 [0.751] | 46.46 ± 5.51 [46.34] | 5.84 ± 0.88 [5.85] | 0.97 ± 0.18 [0.97] |
| P1 | max energy | maximum boundary | 0.968 [0.970] | 0.749 ± 0.136 [0.751] | 87.23 ± 13.25 [87.08] | 5.84 ± 0.88 [5.85] | 0.97 ± 0.18 [0.97] |

Exact ranges over P1's optimal set:

| Set | Success | Discounted | Energy | Actions | Recharges |
|---|---|---|---|---|---|
| P1 | 0.97 | 0.7506 | [46.34, 87.08] | [5.85, 5.88] | [0.97, 1] |

Plots: [`success`](M5_A-then-CH_from-CH2/b025/plots/success.png), [`energy`](M5_A-then-CH_from-CH2/b025/plots/energy.png), [`actions`](M5_A-then-CH_from-CH2/b025/plots/actions.png) (PDF versions alongside).

## Main findings

1. **Simulation agrees with theory.** For every distinct policy and metric (9 × 5 = 45 comparisons) the exact value lies inside the Monte Carlo 99% confidence interval (45 of 45; largest |z| = 1.08), and no episode reached the 1,000-action limit.
2. **Reward-based discounted return.** A success after n actions returns γ^(n−1): in M1 the one-move diagonal returns 1 on success, so the empirical discounted return equals the success rate (0.972); in M2 every episode succeeds after exactly three moves and returns γ² = 0.9025.
3. **P1 leaves energy undetermined.** The two boundary policies of P1's optimal set have identical success, discounted return, actions and recharges, but mean energy 24.1 vs 45.1 (M2), 43.9 vs 45.2 (M3), 33.4 vs 53.8 (M4) and 46.5 vs 87.2 (M5). In M1 P1's set contains a single policy.
4. **Failure risk.** Where the fastest route uses the risky CH–CH2 diagonal (M1, M4, M5), every P1 policy succeeds with probability 0.97 (empirical 0.966–0.972).
