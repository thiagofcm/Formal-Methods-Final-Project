# Theoretical trade-off ranges: five selected missions

Exact ranges of the five metrics over each planner's full set of optimal stationary (randomized) policies, infinite horizon (`robot_env/policy_sets.py`). Environment `grid_onediag.yaml`, discount γ = 0.95. These are the missions of the Monte Carlo experiments (`evaluations/montecarlo/grid_onediag_g0.95/`).

**Notation.** A single value: the metric is the same for every optimal policy. `[a, b]`: both bounds attained by some optimal policy. `(a, …`: the infimum a is approached but not attained (e.g. by policies that stall in a loop with growing probability). `…, ∞)`: unbounded, no finite upper bound; `unbounded_by` in `summary.csv` gives the cause: `energy_cycle` (a repeatable loop through a charger that consumes energy) or `free_self_loop` (recharging again at a full charger, which costs no energy).

**Planners.** P1: maximum discounted reachability. P2: maximum success probability. P3: minimum expected energy among P2's policies. P4: minimum expected energy among P1's policies.

## M1: `F at_CH2` from (CH, 100)

Smallest example of the trade-off between discounted reachability (P1) and success probability (P2): one risky shortcut against a two-move detour. Also shows that P3 fixes the expected energy but not the number of actions, because the robot starts on a charger and recharging at full battery is free.

| Metric | P1 | P2 | P3 | P4 |
|---|---|---|---|---|
| Success probability | 0.97 | 1 | 1 | 0.97 |
| Discounted reachability | 0.9215 | (0, 0.9025] | (0, 0.9025] | 0.9215 |
| Expected energy | 17.55 | [30, ∞) | 30 | 17.55 |
| Expected actions | 1 | [2, ∞) | [2, ∞) | 1 |
| Expected recharges | 0 | [0, ∞) | [0, ∞) | 0 |

Unbounded because of: P2 actions: energy_cycle; P2 energy: energy_cycle; P2 recharges: energy_cycle; P3 actions: free_self_loop; P3 recharges: free_self_loop.

*Behaviour.* The diagonal CH-CH2 costs 15 with probability 0.97 and 120 (more than the capacity, so the battery is depleted) with probability 0.03. P1 = P4 takes it: one move, success 0.97. P1's and P4's sets contain a single policy here, so their two boundaries coincide. P2 and P3 avoid the diagonal with CH > E > CH2 or CH > G > CH2 (a cheap corridor plus an expensive one, expected 30). P2_cycle repeats CH > B > CH followed by a recharge (16 energy units per round); P3_loop repeats the zero-energy recharge at (CH, 100).

## M2: `F at_A` from (E, 100)

Cleanest P1 vs P4 energy saving: three routes of equal length, so P1 (discounted reachability, which depends only on arrival time) is indifferent among them, while energy ranges from 24 to 45. Minimising energy (P4) selects the 24 route, which is also P3's unique minimum-energy route. The route passes a charger, so P3 still admits unbounded actions through the free recharge loop.

| Metric | P1 | P2 | P3 | P4 |
|---|---|---|---|---|
| Success probability | 1 | 1 | 1 | 1 |
| Discounted reachability | 0.8574 | (0, 0.8574] | (0, 0.8574] | 0.8574 |
| Expected energy | [24, 45] | [24, ∞) | 24 | 24 |
| Expected actions | 3 | [3, ∞) | [3, ∞) | 3 |
| Expected recharges | 0 | [0, ∞) | [0, ∞) | 0 |

Unbounded because of: P2 actions: energy_cycle; P2 energy: energy_cycle; P2 recharges: energy_cycle; P3 actions: free_self_loop; P3 recharges: free_self_loop.

*Behaviour.* Routes from E to A with three moves: E > CH > B > A (8 + 8 + 8 = 24), E > C > B > A (15 + 22 + 8 = 45), E > CH > D > A (8 + 22 + 15 = 45). P1_maxE takes E > C > B > A; P1_minE = P3_minA = P4_minA take E > CH > B > A. The randomized families divert at CH: recharge there (w.p. 1-eps), then at (CH, 100) either loop (P3: recharge again; P2: CH > E > CH + recharge, 16 per round) or continue to B and A.

## M3: `F at_F` from (B, 50)

At battery 50 the volatile corridor D-F (5 w.p. 0.8, 40 w.p. 0.2) forces planning around a recharge. P3 (minimum energy over success-optimal policies, 4 actions) and P4 (minimum energy over discount-optimal policies, 3.5 actions) choose different policies although both have success 1: P3 trades arrival time for energy (42 vs 43.5).

| Metric | P1 | P2 | P3 | P4 |
|---|---|---|---|---|
| Success probability | 1 | 1 | 1 | 1 |
| Discounted reachability | 0.8359 | (0, 0.8359] | (0, 0.8145] | 0.8359 |
| Expected energy | [43.5, 45] | [42, ∞) | 42 | 43.5 |
| Expected actions | 3.5 | [3.5, ∞) | [4, ∞) | 3.5 |
| Expected recharges | 0.5 | [0.25, ∞) | [1, ∞) | 0.5 |

Unbounded because of: P2 actions: energy_cycle; P2 energy: energy_cycle; P2 recharges: energy_cycle; P3 actions: free_self_loop; P3 recharges: free_self_loop.

*Behaviour.* P2_minE = P3_minA always recharges at CH: B > CH +R > D > F (42). P1_minE = P4 recharges only when the first corridor costs 10: B > CH > G > F or B > CH +R > D > F (43.5). P1_maxE takes G > F on both branches (45). P2_cycle repeats CH > B > CH + recharge after the recharge at CH; P3_loop repeats the free recharge there.

## M4: `F at_CH2` from (A, 100)

All four objectives differ with a single target. P1 risks the diagonal (success 0.97) and is indifferent between a cheap and an expensive approach to it (33.07 vs 53.44); P4 keeps the cheap one. P2 and P3 add one move to avoid the diagonal (success 1, energy 46); P2 also admits unbounded energy, P3 only unbounded actions and recharges.

| Metric | P1 | P2 | P3 | P4 |
|---|---|---|---|---|
| Success probability | 0.97 | 1 | 1 | 0.97 |
| Discounted reachability | 0.8317 | (0, 0.8145] | (0, 0.8145] | 0.8317 |
| Expected energy | [33.07, 53.44] | [46, ∞) | 46 | 33.07 |
| Expected actions | 3 | [4, ∞) | [4, ∞) | 3 |
| Expected recharges | 0 | [0, ∞) | [0, ∞) | 0 |

Unbounded because of: P2 actions: energy_cycle; P2 energy: energy_cycle; P2 recharges: energy_cycle; P3 actions: free_self_loop; P3 recharges: free_self_loop.

*Behaviour.* P1_minE = P4_minA: A > B > CH > CH2. P1_maxE: A > D > CH > CH2 (21 more corridor energy, slightly offset because the 3% diagonal failure then drains a lower battery: 53.44 - 33.07 = 21 - 0.03 * 21). P2_minE = P3_minA: A > B > CH, then CH > G > CH2 or CH > E > CH2 (both 8 + 22 in some order), depending on the battery after the first two moves. The families divert at CH by recharging (w.p. 1-eps); P2_cycle repeats CH > D > CH + recharge (44 per round: the cheaper neighbours B, E and G are on the base or exit route), P3_loop repeats the free recharge.

## M5: `F(at_A & F at_CH)` from (CH2, 25)

A two-target mission (visit A, then come back to CH) with a necessary recharge at low battery. P1 takes the diagonal and recharges at CH after it, so its recharge count (0.97) depends on the diagonal's outcome; P1's routes to A differ by 41 energy units. P2/P3 recharge first and take the long, safe way around.

| Metric | P1 | P2 | P3 | P4 |
|---|---|---|---|---|
| Success probability | 0.97 | 1 | 1 | 0.97 |
| Discounted reachability | 0.713 | (0, 0.6983] | (0, 0.6983] | 0.713 |
| Expected energy | [46.34, 87.08] | [62, ∞) | 62 | 46.34 |
| Expected actions | [5.85, 5.88] | [7, ∞) | [7, ∞) | 5.85 |
| Expected recharges | [0.97, 1] | [1, ∞) | [1, ∞) | 0.97 |

Unbounded because of: P2 actions: energy_cycle; P2 energy: energy_cycle; P2 recharges: energy_cycle; P3 actions: free_self_loop; P3 recharges: free_self_loop.

*Behaviour.* P1_minE = P4_minA: CH2 > CH (diagonal) +R > B > A > B > CH. P1_maxE: CH2 > CH +R > D > A > D > CH (via the expensive corridors). P2_minE = P3_minA: CH2 +R > G > CH > B > A > B > CH (62). P2_cycle repeats CH2 > E > CH2 + recharge (44 per round; G is on the base route); P3_loop repeats the free recharge at (CH2, 100) after the first recharge.

## Trade-offs across the five missions

- **P1 vs P2 (success).** Where the risky CH–CH2 diagonal is the fastest route (M1, M4, M5), every P1 policy accepts a 3% failure risk (success 0.97) to arrive sooner; P2 always reaches success 1 by detouring.
- **P1 vs P4 (energy).** Discounted reachability only rewards arrival time, so P1 is indifferent between equally fast routes of very different cost (M2: 24 vs 45, M4: 33.07 vs 53.44, M5: 46.34 vs 87.08). P4 keeps the cheapest and, in all five missions, also fixes the number of actions and recharges.
- **P2 vs P3 (energy).** Success probability does not care how long the robot takes, so P2's set contains policies with unbounded energy (energy-consuming cycles through a charger). P3 fixes the energy at P2's minimum.
- **P3 (actions and recharges).** Recharging at a full charger costs no energy, so P3 can still repeat it indefinitely: expected actions and recharges stay unbounded, and the discounted reachability infimum is 0 and not attained.
- **P3 vs P4.** Both minimise energy, over different sets; they coincide only when the fastest route is also the safest (M2). In M3 they differ even though both have success 1: P3 spends 42 energy units and 4 actions, P4 43.5 and 3.5.

**Numerical certification.** All 20 planner sets are certified (`certified = True`): see `../scenario_search/RESULTS.md` for the definition.
