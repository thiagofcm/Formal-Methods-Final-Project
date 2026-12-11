# Monte Carlo results (P3, reward-based formulation)

Environment `grid_onediag.yaml`, undiscounted planner (γ = 1); discounted return reported at γ = 0.95. 1,000 episodes per distinct policy (seed 0, action limit 1000; no episode was truncated). Five missions, 2 policy selections each (10 in all); identical selections share one simulation and report the same results.

Every metric is averaged over **all** episodes (successful or not), as are the exact values. Cells: Monte Carlo mean ± empirical standard deviation, with the exact value in brackets. Success: empirical rate [exact probability]. Discounted return (reward-based: R = 1 on entering the accepting set): γ^(T−1) on a success after T actions, 0 otherwise.

**Selections.** `P3_minA` is the minimum-expected-actions policy of P3's optimal set (P2's minimum-energy policies): its exact actions are the attained lower bound of the set, and its success and energy are fixed over the set (V2 and P3's minimum energy). `P3_loop` is P3_minA diverted into a zero-energy loop, recharging at a full charger, which it repeats with probability 1 − ε = 0.9 per visit: same success and energy, more actions and recharges; a *representative* of the unbounded part of P3's set, not a bound (the supremum of actions is ∞). The P3 planner returns the normalized optimal occupation measure from the initial state; `loop_status.csv` records whether P3_loop was built (`none_theoretical`: no zero-energy end component; `construction_failed`: one exists but the construction found none) and whether P3_minA coincides with P2_minE (P2's Experiment 3) and with the planner's policy.

## M1: `F at_CH2` from (CH, 100)

P3 keeps P2's safe detour around the risky diagonal (success 1) and its minimum energy; the P2 planner's policy already has it.

| Planner | Selection | Type | Success | Discounted return | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|---|
| P3 | min actions | minimum boundary | 1.000 [1.000] | 0.95 ± 0 [0.95] | 29.97 ± 4.35 [30] | 2 ± 0 [2] | 0 ± 0 [0] |
| P3 | loop, ε=0.1 | representative loop (ε = 0.1) | 1.000 [1.000] | 0.656 ± 0.227 [0.655] | 29.92 ± 4.42 [30] | 10.95 ± 9.4 [11] | 8.95 ± 9.4 [9] |

Exact ranges over P3's optimal set:

| Set | Success | Discounted | Energy | Actions | Recharges |
|---|---|---|---|---|---|
| P3 | 1 | (0, 0.95] | 30 | [2, ∞) | [0, ∞) |

Plots: [`success`](M1_reach-CH2_from-CH/b100/plots/success.png), [`energy`](M1_reach-CH2_from-CH/b100/plots/energy.png), [`actions`](M1_reach-CH2_from-CH/b100/plots/actions.png) (PDF versions alongside).

## M2: `F at_A` from (E, 100)

P3 removes the 45-unit routes and the charger round trips that P2 allows: energy is fixed at 24 (the P2 planner returns E > C > B > A, 45).

| Planner | Selection | Type | Success | Discounted return | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|---|
| P3 | min actions | minimum boundary | 1.000 [1.000] | 0.902 ± 0 [0.902] | 24.07 ± 3.38 [24] | 3 ± 0 [3] | 0 ± 0 [0] |
| P3 | loop, ε=0.1 | representative loop (ε = 0.1) | 1.000 [1.000] | 0.624 ± 0.215 [0.622] | 23.92 ± 3.5 [24] | 11.95 ± 9.4 [12] | 8.95 ± 9.4 [9] |

Exact ranges over P3's optimal set:

| Set | Success | Discounted | Energy | Actions | Recharges |
|---|---|---|---|---|---|
| P3 | 1 | (0, 0.9025] | 24 | [3, ∞) | [0, ∞) |

Plots: [`success`](M2_reach-A_from-E/b100/plots/success.png), [`energy`](M2_reach-A_from-E/b100/plots/energy.png), [`actions`](M2_reach-A_from-E/b100/plots/actions.png) (PDF versions alongside).

## M3: `F at_F` from (B, 50)

At battery 50 the only minimum-energy way through the volatile corridor D–F recharges first: every P3 policy recharges (P2's returned policy consumes 49).

| Planner | Selection | Type | Success | Discounted return | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|---|
| P3 | min actions | minimum boundary | 1.000 [1.000] | 0.857 ± 0 [0.857] | 42.38 ± 14.74 [42] | 4 ± 0 [4] | 1 ± 0 [1] |
| P3 | loop, ε=0.1 | representative loop (ε = 0.1) | 1.000 [1.000] | 0.592 ± 0.205 [0.591] | 42.22 ± 14.77 [42] | 12.95 ± 9.4 [13] | 9.95 ± 9.4 [10] |

Exact ranges over P3's optimal set:

| Set | Success | Discounted | Energy | Actions | Recharges |
|---|---|---|---|---|---|
| P3 | 1 | (0, 0.8574] | 42 | [4, ∞) | [1, ∞) |

Plots: [`success`](M3_reach-F_from-B/b050/plots/success.png), [`energy`](M3_reach-F_from-B/b050/plots/energy.png), [`actions`](M3_reach-F_from-B/b050/plots/actions.png) (PDF versions alongside).

## M4: `F at_CH2` from (A, 100)

P3 keeps P2's safe approach (success 1, no diagonal) at its minimum energy, 21 units below the P2 planner's policy.

| Planner | Selection | Type | Success | Discounted return | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|---|
| P3 | min actions | minimum boundary | 1.000 [1.000] | 0.857 ± 0 [0.857] | 46.18 ± 5.32 [46] | 4 ± 0 [4] | 0 ± 0 [0] |
| P3 | loop, ε=0.1 | representative loop (ε = 0.1) | 1.000 [1.000] | 0.592 ± 0.205 [0.591] | 45.99 ± 5.27 [46] | 12.95 ± 9.4 [13] | 8.95 ± 9.4 [9] |

Exact ranges over P3's optimal set:

| Set | Success | Discounted | Energy | Actions | Recharges |
|---|---|---|---|---|---|
| P3 | 1 | (0, 0.8574] | 46 | [4, ∞) | [0, ∞) |

Plots: [`success`](M4_reach-CH2_from-A/b100/plots/success.png), [`energy`](M4_reach-CH2_from-A/b100/plots/energy.png), [`actions`](M4_reach-CH2_from-A/b100/plots/actions.png) (PDF versions alongside).

## M5: `F(at_A & F at_CH)` from (CH2, 25)

Two targets with a necessary recharge: P3 recharges once at CH2, avoids the diagonal and consumes 62, 21 units below the P2 planner's policy.

| Planner | Selection | Type | Success | Discounted return | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|---|
| P3 | min actions | minimum boundary | 1.000 [1.000] | 0.735 ± 0 [0.735] | 62.1 ± 6.01 [62] | 7 ± 0 [7] | 1 ± 0 [1] |
| P3 | loop, ε=0.1 | representative loop (ε = 0.1) | 1.000 [1.000] | 0.508 ± 0.175 [0.507] | 62.15 ± 5.96 [62] | 15.95 ± 9.4 [16] | 9.95 ± 9.4 [10] |

Exact ranges over P3's optimal set:

| Set | Success | Discounted | Energy | Actions | Recharges |
|---|---|---|---|---|---|
| P3 | 1 | (0, 0.7351] | 62 | [7, ∞) | [1, ∞) |

Plots: [`success`](M5_A-then-CH_from-CH2/b025/plots/success.png), [`energy`](M5_A-then-CH_from-CH2/b025/plots/energy.png), [`actions`](M5_A-then-CH_from-CH2/b025/plots/actions.png) (PDF versions alongside).

## Main findings

1. **Simulation agrees with theory.** For every distinct policy and metric (10 × 5 = 50 comparisons) the exact value lies inside the Monte Carlo 99% confidence interval (50 of 50; largest |z| = 1.07), and no episode reached the 1,000-action limit (exact probability below 4e-46 for the loop policies, 0 otherwise).
2. **Success and energy are fixed; actions are not.** Both selections succeed with probability 1 (= V2) and consume P3's minimum energy, 30 (M1), 24 (M2), 42 (M3), 46 (M4) and 62 (M5) in expectation. P3_loop repeats the free recharge at a full charger 9 times in expectation: 9 more actions and recharges than P3_minA (2 → 11, 3 → 12, 4 → 13, 4 → 13, 7 → 16 actions) at the same success and energy (Monte Carlo 29.92, 23.92, 42.22, 45.99, 62.15), while the reporting discounted value falls from 0.95, 0.9025, 0.8574, 0.8574, 0.7351 to 0.6552, 0.6224, 0.5913, 0.5913, 0.507. This is the unbounded part of P3's set: smaller ε gives arbitrarily many actions at the same energy.
3. **P3_minA = P2_minE except in M4.** In M1, M2, M3 and M5 P3_minA is the same policy as P2_minE of P2's Experiment 3 (same action on every reachable state) and its 1,000 episodes are identical to P2_minE's, episode by episode. In M4 the two are different tie variants with the same exact metrics (success 1, energy 46, 4 actions, 0 recharges): P3_minA always continues CH > G > CH2, P2_minE goes through E for one of the battery outcomes at CH; the Monte Carlo energy is 46.18 against 46.23 (`loop_status.csv`).
4. **The P3 planner's policy.** It coincides with P3_minA in M3 and M5. In M1 it takes CH > G > CH2 instead of CH > E > CH2 (same metrics). In M2 and M4 the LP vertex includes an optional zero-energy recharge at CH (3.5 and 4.25 expected actions instead of 3 and 4, same success and energy): P3 has no tie-break below energy, and the normalized occupation measure is one optimal vertex (its exact metrics are in `exp1_tradeoff_ranges`).
5. **Energy saved against P2.** P3's minimum energy is 0 (M1), 21 (M2), 7 (M3), 21 (M4) and 21 (M5) units below the energy of the policy the P2 planner returns (30, 45, 49, 67, 83), with the same success probability; P2's own energy range is unbounded in all five missions.
