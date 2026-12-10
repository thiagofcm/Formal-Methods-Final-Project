# Monte Carlo results (P2, reward-based formulation)

Environment `grid_onediag.yaml`, undiscounted planner (γ = 1); discounted return reported at γ = 0.95. 1,000 episodes per distinct policy (seed 0, action limit 1000; no episode was truncated). Five missions, 2 policy selections each (10 in all); identical selections share one simulation and report the same results.

Every metric is averaged over **all** episodes (successful or not), as are the exact values. Cells: Monte Carlo mean ± empirical standard deviation, with the exact value in brackets. Success: empirical rate [exact probability]. Discounted return (reward-based: R = 1 on entering the accepting set): γ^(T−1) on a success after T actions, 0 otherwise.

**Selections.** `P2_minE` is the minimum-energy policy of P2's optimal set (fewest expected actions among those): its exact energy is the attained lower bound of the set. `P2_cycle` is P2_minE diverted into an energy-consuming charger cycle that it leaves with probability ε = 0.1 per visit: it still succeeds with probability V2 and terminates almost surely, but its energy and actions are a *representative* of the unbounded part of P2's set, not a bound (the supremum is ∞; smaller ε gives arbitrarily large values). `cycle_status.csv` records why P2_cycle would be missing (`none_theoretical`: no energy-consuming end component in P2's set; `construction_failed`: one exists but the construction found none).

## M1: `F at_CH2` from (CH, 100)

Smallest example of P2 ignoring time: it avoids the risky diagonal CH–CH2 (success 0.97) and takes a two-move detour that always succeeds.

| Planner | Selection | Type | Success | Discounted return | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|---|
| P2 | min energy | minimum boundary | 1.000 [1.000] | 0.95 ± 0 [0.95] | 29.97 ± 4.35 [30] | 2 ± 0 [2] | 0 ± 0 [0] |
| P2 | cycle, ε=0.1 | representative loop (ε = 0.1) | 1.000 [1.000] | 0.413 ± 0.305 [0.416] | 177.4 ± 160.5 [174.0] | 29.58 ± 29.91 [29] | 9.19 ± 9.97 [9] |

Exact ranges over P2's optimal set:

| Set | Success | Discounted | Energy | Actions | Recharges |
|---|---|---|---|---|---|
| P2 | 1 | (0, 0.95] | [30, ∞) | [2, ∞) | [0, ∞) |

Plots: [`success`](M1_reach-CH2_from-CH/b100/plots/success.png), [`energy`](M1_reach-CH2_from-CH/b100/plots/energy.png), [`actions`](M1_reach-CH2_from-CH/b100/plots/actions.png) (PDF versions alongside).

## M2: `F at_A` from (E, 100)

The three equally long routes of P1 are all reachability-optimal too, but P2 is also indifferent to delays, so its set is no longer bounded.

| Planner | Selection | Type | Success | Discounted return | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|---|
| P2 | min energy | minimum boundary | 1.000 [1.000] | 0.902 ± 0 [0.902] | 24.07 ± 3.38 [24] | 3 ± 0 [3] | 0 ± 0 [0] |
| P2 | cycle, ε=0.1 | representative loop (ε = 0.1) | 1.000 [1.000] | 0.43 ± 0.304 [0.428] | 152.9 ± 149.3 [153.6] | 28.05 ± 28.01 [28.2] | 8.95 ± 9.4 [9] |

Exact ranges over P2's optimal set:

| Set | Success | Discounted | Energy | Actions | Recharges |
|---|---|---|---|---|---|
| P2 | 1 | (0, 0.9025] | [24, ∞) | [3, ∞) | [0, ∞) |

Plots: [`success`](M2_reach-A_from-E/b100/plots/success.png), [`energy`](M2_reach-A_from-E/b100/plots/energy.png), [`actions`](M2_reach-A_from-E/b100/plots/actions.png) (PDF versions alongside).

## M3: `F at_F` from (B, 50)

At battery 50 the volatile corridor D–F (5 w.p. 0.8, 40 w.p. 0.2) can deplete the battery; P2's minimum-energy policies need more actions than its minimum-action ones (a trade-off inside P2's set).

| Planner | Selection | Type | Success | Discounted return | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|---|
| P2 | min energy | minimum boundary | 1.000 [1.000] | 0.857 ± 0 [0.857] | 42.38 ± 14.74 [42] | 4 ± 0 [4] | 1 ± 0 [1] |
| P2 | cycle, ε=0.1 | representative loop (ε = 0.1) | 1.000 [1.000] | 0.373 ± 0.276 [0.375] | 189.8 ± 160.8 [186.0] | 31.58 ± 29.91 [31] | 10.19 ± 9.97 [10] |

Exact ranges over P2's optimal set:

| Set | Success | Discounted | Energy | Actions | Recharges |
|---|---|---|---|---|---|
| P2 | 1 | (0, 0.8799] | [42, ∞) | [3.5, ∞) | [0.25, ∞) |

Plots: [`success`](M3_reach-F_from-B/b050/plots/success.png), [`energy`](M3_reach-F_from-B/b050/plots/energy.png), [`actions`](M3_reach-F_from-B/b050/plots/actions.png) (PDF versions alongside).

## M4: `F at_CH2` from (A, 100)

P2 avoids the risky diagonal that P1 takes: success rises from 0.97 to 1 at the price of one more move and more energy (P2's minimum 46 against P1's 33.07–53.44).

| Planner | Selection | Type | Success | Discounted return | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|---|
| P2 | min energy | minimum boundary | 1.000 [1.000] | 0.857 ± 0 [0.857] | 46.23 ± 5.28 [46] | 4 ± 0 [4] | 0 ± 0 [0] |
| P2 | cycle, ε=0.1 | representative loop (ε = 0.1) | 1.000 [1.000] | 0.399 ± 0.287 [0.407] | 415.7 ± 437.7 [402.4] | 30.03 ± 29.69 [29.2] | 9.28 ± 9.96 [9] |

Exact ranges over P2's optimal set:

| Set | Success | Discounted | Energy | Actions | Recharges |
|---|---|---|---|---|---|
| P2 | 1 | (0, 0.8574] | [46, ∞) | [4, ∞) | [0, ∞) |

Plots: [`success`](M4_reach-CH2_from-A/b100/plots/success.png), [`energy`](M4_reach-CH2_from-A/b100/plots/energy.png), [`actions`](M4_reach-CH2_from-A/b100/plots/actions.png) (PDF versions alongside).

## M5: `F(at_A & F at_CH)` from (CH2, 25)

Two targets with a necessary recharge at low battery: P2 recharges at CH2 and avoids the diagonal, so it always recharges once and succeeds with probability 1 (P1: 0.97).

| Planner | Selection | Type | Success | Discounted return | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|---|
| P2 | min energy | minimum boundary | 1.000 [1.000] | 0.735 ± 0 [0.735] | 62.1 ± 6.01 [62] | 7 ± 0 [7] | 1 ± 0 [1] |
| P2 | cycle, ε=0.1 | representative loop (ε = 0.1) | 1.000 [1.000] | 0.32 ± 0.236 [0.322] | 467.0 ± 439.0 [458.0] | 34.58 ± 29.91 [34] | 10.19 ± 9.97 [10] |

Exact ranges over P2's optimal set:

| Set | Success | Discounted | Energy | Actions | Recharges |
|---|---|---|---|---|---|
| P2 | 1 | (0, 0.7351] | [62, ∞) | [7, ∞) | [1, ∞) |

Plots: [`success`](M5_A-then-CH_from-CH2/b025/plots/success.png), [`energy`](M5_A-then-CH_from-CH2/b025/plots/energy.png), [`actions`](M5_A-then-CH_from-CH2/b025/plots/actions.png) (PDF versions alongside).

## Main findings

1. **Simulation agrees with theory.** For every distinct policy and metric (10 × 5 = 50 comparisons) the exact value lies inside the Monte Carlo 99% confidence interval (50 of 50; largest |z| = 1.37), and no episode reached the 1,000-action limit.
2. **P2 eliminates the avoidable risk.** Every selected P2 policy succeeds in every episode (exact success 1 in all five missions): where P1 takes the risky CH–CH2 diagonal (M1, M4, M5; success 0.97), P2 takes a detour that cannot fail.
3. **Same success, very different cost.** P2_minE and P2_cycle have the same success probability, but P2_cycle consumes 4–9 times more energy (mean 152.9–467.0 against 24.1–62.1) and needs 28–35 actions on average instead of 2–7, with 9–10 recharges. Both are optimal for P2: with γ = 1 repeated charger round trips that are eventually left do not lower the success probability.
4. **Not a bound.** P2_cycle is one representative of the unbounded part of P2's set (ε = 0.1); its costs grow without limit as ε decreases, so P2's maximum energy, actions and recharges are ∞ in all five missions.
5. **Time is ignored.** The discounted return (reported at γ = 0.95, not optimized by P2) drops from 0.735–0.95 for P2_minE to 0.32–0.43 for P2_cycle.
6. **P2_cycle availability.** The cycle was constructed in all five missions (`cycle_status.csv`: status `constructed`; each set has one or two energy-consuming end components).
