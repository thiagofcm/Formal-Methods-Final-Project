# Monte Carlo results (P4, reward-based formulation)

Environment `grid_onediag.yaml`, discount γ = 0.95. 1,000 episodes per distinct policy (seed 0, action limit 1000; no episode was truncated). Five missions, 2 policy selections each (10 in all); identical selections share one simulation and report the same results.

Every metric is averaged over **all** episodes (successful or not), as are the exact values. Cells: Monte Carlo mean ± empirical standard deviation, with the exact value in brackets. Success: empirical rate [exact probability]. Discounted return (reward-based: R = 1 on entering the accepting set): γ^(T−1) on a success after T actions, 0 otherwise.

**Selections.** `P4_minA` and `P4_maxA` are the *boundary* policies of P4's optimal set for expected actions (fewest expected actions among each). P4's set is P1's set of minimum-energy policies, and the P4 planner returns the normalized optimal occupation measure from the initial state; `coincidences.csv` records whether the selections are the same policy as each other, as P1_minE (P1's Experiment 3) and as the planner's policy.

## M1: `F at_CH2` from (CH, 100)

P1's set contains a single policy (the risky diagonal), so P4 coincides with P1: there is no energy to save.

| Planner | Selection | Type | Success | Discounted return | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|---|
| P4 | min actions (= P4_maxA) | minimum boundary | 0.972 [0.970] | 0.972 ± 0.165 [0.97] | 17.38 ± 14.03 [17.55] | 1 ± 0 [1] | 0 ± 0 [0] |
| P4 | max actions (= P4_minA) | maximum boundary | 0.972 [0.970] | 0.972 ± 0.165 [0.97] | 17.38 ± 14.03 [17.55] | 1 ± 0 [1] | 0 ± 0 [0] |

Exact ranges over P4's optimal set:

| Set | Success | Discounted | Energy | Actions | Recharges |
|---|---|---|---|---|---|
| P4 | 0.97 | 0.97 | 17.55 | 1 | 0 |

Plots: [`success`](M1_reach-CH2_from-CH/b100/plots/success.png), [`energy`](M1_reach-CH2_from-CH/b100/plots/energy.png), [`actions`](M1_reach-CH2_from-CH/b100/plots/actions.png) (PDF versions alongside).

## M2: `F at_A` from (E, 100)

Three equally fast routes: P1 is indifferent among them, P4 takes the cheapest. This is the one mission where the policy the P1 planner returns is not energy-optimal.

| Planner | Selection | Type | Success | Discounted return | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|---|
| P4 | min actions (= P4_maxA) | minimum boundary | 1.000 [1.000] | 0.902 ± 0 [0.902] | 24.07 ± 3.38 [24] | 3 ± 0 [3] | 0 ± 0 [0] |
| P4 | max actions (= P4_minA) | maximum boundary | 1.000 [1.000] | 0.902 ± 0 [0.902] | 24.07 ± 3.38 [24] | 3 ± 0 [3] | 0 ± 0 [0] |

Exact ranges over P4's optimal set:

| Set | Success | Discounted | Energy | Actions | Recharges |
|---|---|---|---|---|---|
| P4 | 1 | 0.9025 | 24 | 3 | 0 |

Plots: [`success`](M2_reach-A_from-E/b100/plots/success.png), [`energy`](M2_reach-A_from-E/b100/plots/energy.png), [`actions`](M2_reach-A_from-E/b100/plots/actions.png) (PDF versions alongside).

## M3: `F at_F` from (B, 50)

At battery 50, P4 keeps P1's minimum-energy plan around the volatile corridor D–F.

| Planner | Selection | Type | Success | Discounted return | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|---|
| P4 | min actions (= P4_maxA) | minimum boundary | 1.000 [1.000] | 0.88 ± 0.023 [0.88] | 43.88 ± 11.08 [43.5] | 3.5 ± 0.5 [3.5] | 0.49 ± 0.5 [0.5] |
| P4 | max actions (= P4_minA) | maximum boundary | 1.000 [1.000] | 0.88 ± 0.023 [0.88] | 43.88 ± 11.08 [43.5] | 3.5 ± 0.5 [3.5] | 0.49 ± 0.5 [0.5] |

Exact ranges over P4's optimal set:

| Set | Success | Discounted | Energy | Actions | Recharges |
|---|---|---|---|---|---|
| P4 | 1 | 0.8799 | 43.5 | 3.5 | 0.5 |

Plots: [`success`](M3_reach-F_from-B/b050/plots/success.png), [`energy`](M3_reach-F_from-B/b050/plots/energy.png), [`actions`](M3_reach-F_from-B/b050/plots/actions.png) (PDF versions alongside).

## M4: `F at_CH2` from (A, 100)

P4 keeps P1's risky diagonal (success 0.97) and its cheap approach: energy 33.07 against 53.44 for P1's most expensive optimal policy.

| Planner | Selection | Type | Success | Discounted return | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|---|
| P4 | min actions (= P4_maxA) | minimum boundary | 0.966 [0.970] | 0.872 ± 0.164 [0.875] | 33.43 ± 12.8 [33.07] | 3 ± 0 [3] | 0 ± 0 [0] |
| P4 | max actions (= P4_minA) | maximum boundary | 0.966 [0.970] | 0.872 ± 0.164 [0.875] | 33.43 ± 12.8 [33.07] | 3 ± 0 [3] | 0 ± 0 [0] |

Exact ranges over P4's optimal set:

| Set | Success | Discounted | Energy | Actions | Recharges |
|---|---|---|---|---|---|
| P4 | 0.97 | 0.8754 | 33.07 | 3 | 0 |

Plots: [`success`](M4_reach-CH2_from-A/b100/plots/success.png), [`energy`](M4_reach-CH2_from-A/b100/plots/energy.png), [`actions`](M4_reach-CH2_from-A/b100/plots/actions.png) (PDF versions alongside).

## M5: `F(at_A & F at_CH)` from (CH2, 25)

Two targets with a necessary recharge: P4 keeps the diagonal and the cheap corridors to A, 41 energy units below P1's most expensive optimal policy.

| Planner | Selection | Type | Success | Discounted return | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|---|
| P4 | min actions (= P4_maxA) | minimum boundary | 0.968 [0.970] | 0.749 ± 0.136 [0.751] | 46.46 ± 5.51 [46.34] | 5.84 ± 0.88 [5.85] | 0.97 ± 0.18 [0.97] |
| P4 | max actions (= P4_minA) | maximum boundary | 0.968 [0.970] | 0.749 ± 0.136 [0.751] | 46.46 ± 5.51 [46.34] | 5.84 ± 0.88 [5.85] | 0.97 ± 0.18 [0.97] |

Exact ranges over P4's optimal set:

| Set | Success | Discounted | Energy | Actions | Recharges |
|---|---|---|---|---|---|
| P4 | 0.97 | 0.7506 | 46.34 | 5.85 | 0.97 |

Plots: [`success`](M5_A-then-CH_from-CH2/b025/plots/success.png), [`energy`](M5_A-then-CH_from-CH2/b025/plots/energy.png), [`actions`](M5_A-then-CH_from-CH2/b025/plots/actions.png) (PDF versions alongside).

## Main findings

1. **Simulation agrees with theory.** For every distinct policy and metric (5 × 5 = 25 comparisons) the exact value lies inside the Monte Carlo 99% confidence interval (25 of 25; largest |z| = 1.08), and no episode reached the 1,000-action limit.
2. **The two selections coincide.** In all five missions every metric, including expected actions, is fixed over P4's optimal set, so P4_minA and P4_maxA are the same policy and were simulated once per mission (5 distinct policies for 10 selections).
3. **P4 = P1_minE.** In every mission the P4 selection is the same policy as P1_minE of P1's Experiment 3 (the saved policies list the same action on every reachable state) and as the P4 planner's own policy (the normalized optimal occupation measure). With the same seed the 1,000 episodes are identical to P1_minE's, episode by episode (`coincidences.csv`).
4. **Energy saved against P1.** P4 consumes 17.55 (M1), 24 (M2), 43.5 (M3), 33.07 (M4) and 46.34 (M5) in expectation (Monte Carlo 17.38, 24.07, 43.88, 33.43, 46.46): 0, 21, 1.5, 20.37 and 40.74 units less than P1's most expensive optimal policy, with the same success probability and discounted value. Against the policy the P1 planner returns, the saving is 21 units in M2 and 0 elsewhere.
