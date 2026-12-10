# Global theoretical scenario analysis

All 8,820 scenarios of the optimal policy-set search: environment `grid_onediag.yaml`, γ = 0.95, 245 LTL formulas × 9 initial locations × 4 initial battery levels (25, 50, 75, 100). For each scenario, the exact range of each metric over each planner's set of optimal stationary (randomized) policies (infinite horizon; no simulation). Raw source: `evaluations/policy_set_search/grid_onediag_g0.95/`.

| Family | Template | Formulas |
|---|---|---|
| single | `F at_X` | 9 |
| ordered | `F(at_X & F at_Y)` | 72 |
| unordered | `F at_X & F at_Y` | 36 |
| delivery | `F(at_X & F(at_Y & F at_CH))` | 56 |
| restricted | `!at_X U at_Y` | 72 |

## Scenario status

| Status | Scenarios | Share |
|---|---|---|
| Status: comparative | 8,193 / 8,820 | 92.9% |
| Status: initially_satisfied | 324 / 8,820 | 3.7% |
| Status: initially_violated | 288 / 8,820 | 3.3% |
| Status: infeasible | 15 / 8,820 | 0.2% |
| Status: error | 0 / 8,820 | 0.0% |

All findings below are over the 8,193 comparable scenarios.

## Main findings

| Finding | Scenarios | Share |
|---|---|---|
| P1 sacrifices success (all P1 policies) | 1,849 / 8,193 | 22.6% |
| P1 sacrifices success (some P1 policies) | 1 / 8,193 | 0.0% |
| P1 trade-off: less success, fewer actions | 1,849 / 8,193 | 22.6% |
| P1 energy varies within its set | 3,621 / 8,193 | 44.2% |
| P4 saves energy over P1's worst | 3,371 / 8,193 | 41.1% |
| P1 actions vary | 469 / 8,193 | 5.7% |
| P1 recharges vary | 468 / 8,193 | 5.7% |
| P1 and P4 bounded in every metric | 8,193 / 8,193 | 100.0% |
| P2 energy unbounded | 7,858 / 8,193 | 95.9% |
| P2 actions unbounded | 7,866 / 8,193 | 96.0% |
| P2 recharges unbounded | 7,866 / 8,193 | 96.0% |
| P2 energy unbounded via energy cycles | 7,858 / 8,193 | 95.9% |
| P2 must recharge | 3,979 / 8,193 | 48.6% |
| P3 fixes P2's variable energy | 7,937 / 8,193 | 96.9% |
| P3 keeps unbounded actions or recharges | 6,583 / 8,193 | 80.3% |
| P3 unbounded via the free recharge loop | 6,591 / 8,193 | 80.5% |
| P3 fully determined | 1,602 / 8,193 | 19.6% |
| P3 and P4 differ in energy | 2,456 / 8,193 | 30.0% |
| P2 discounted infimum = 0 | 7,856 / 8,193 | 95.9% |
| P2 discounted infimum not attained | 7,866 / 8,193 | 96.0% |
| P3 discounted infimum not attained | 6,591 / 8,193 | 80.5% |
| All four sets differ | 857 / 8,193 | 10.5% |
| P3 uses less energy than P4 | 878 / 8,193 | 10.7% |
| P3 uses more energy than P4 | 1,578 / 8,193 | 19.3% |

### Magnitudes

| Quantity | Scenarios | Median | 90th pct | Max |
|---|---|---|---|---|
| P1 success loss (V2 - P1 max success) | 1,849 | 0.03 | 0.0591 | 0.2 |
| P4 energy saving over P1's max (energy units) | 3,621 | 7 | 21 | 59.28 |
| P4 energy saving over P1's max (%) | 3,621 | 13.46 | 38.64 | 56.76 |
| Energy difference between P3 and P4 (absolute, energy units) | 2,456 | 11.46 | 16.3 | 49 |

## By family and initial battery

Share of comparable scenarios (%). Full table: `breakdown.csv`.

| Group | Comparable | P1 loses success | P1 energy varies | P4 saves energy | P2 must recharge | P3 unbounded actions | P3 fully determined | All differ |
|---|---|---|---|---|---|---|---|---|
| all | 8,193 | 22.57 | 44.2 | 41.14 | 48.57 | 80.35 | 19.55 | 10.46 |
| single | 288 | 13.89 | 30.56 | 30.56 | 22.22 | 60.07 | 39.93 | 3.12 |
| ordered | 2,592 | 22.72 | 49.31 | 47.03 | 52.85 | 87.65 | 12.35 | 10.57 |
| unordered | 1,296 | 18.29 | 44.44 | 43.21 | 41.98 | 82.64 | 17.36 | 7.48 |
| delivery | 2,016 | 35.71 | 61.46 | 52.88 | 76.98 | 94.15 | 5.85 | 21.18 |
| restricted | 2,001 | 13.14 | 21.99 | 21.89 | 22.44 | 58.42 | 41.18 | 2.5 |
| battery 25 | 2,037 | 29.85 | 43.3 | 40.06 | 85.42 | 88.71 | 11.19 | 16.05 |
| battery 50 | 2,052 | 19.79 | 42.11 | 38.65 | 62.28 | 83.43 | 16.47 | 9.45 |
| battery 75 | 2,052 | 20.81 | 42.45 | 39.04 | 32.85 | 76.9 | 23.0 | 7.89 |
| battery 100 | 2,052 | 19.88 | 48.93 | 46.83 | 13.99 | 72.42 | 27.49 | 8.48 |

## Interpretation

1. **Maximising discounted reachability (P1) costs success in about one scenario in five (22.6%).** When it does, every P1 policy is less safe than P2 (median loss 0.03, up to 0.2) and faster: the discount rewards a risky shortcut. Delivery missions and low battery levels are most affected.
2. **P1 does not determine energy.** In 44.2% of scenarios equally optimal P1 policies consume different energy; minimising energy within P1 (P4) saves a median 13.5% (90th percentile 38.6%, up to 56.8%) of the worst P1 policy's energy, without losing discounted reachability. P1 and P4 are bounded in every metric in every scenario.
3. **Maximising success (P2) leaves energy unbounded almost always (95.9%).** Success probability ignores time, so P2's set includes policies that repeat energy-consuming cycles through a charger; every such case is caused by an energy cycle.
4. **P3 fixes energy but usually not time.** It removes P2's energy variability (96.9%), yet its actions and recharges stay unbounded in 80.3% of scenarios, always and only because recharging at a full charger is free. P3 is fully determined in 19.6%, more often at high battery (no charger needed on the cheapest route).
5. **P3 and P4 differ in energy in 30.0% of scenarios**: P3 uses less energy in 10.7% (it can take a slower route) and more in 19.3% (it pays to avoid P4's risk).
6. **All four objectives differ in 10.5% of scenarios**, mostly in most often in delivery missions (21%) and at battery 25 (16%).

## Plots

- `plots/prevalence`: share of scenarios showing each main finding.
- `plots/by_battery`, `plots/by_family`: the three headline trade-offs by initial battery and mission family.
- `plots/magnitudes`: distributions of P1's success loss and P4's energy saving.
PNG and PDF versions of each.

## Definitions and numerical certification

**Bounds** (`scenarios.csv`, per planner and metric): `lower`, `upper` and their status. `attained`: some optimal policy achieves it. `not attained`: approached arbitrarily closely but never reached (for the discounted reachability infimum, by policies that delay success with growing probability). `unbounded` (upper = inf): no finite bound; `unbounded_by` names the cause: `energy_cycle` (an end component with positive energy: a repeatable cycle through a charger) or `free_self_loop` (recharging at a full charger, zero energy). Unboundedness is confirmed in two ways: an unbounded linear program, and explicit policies whose metric grows like 1/ε.

**Certification flags.** `<P>_certified` (raw name `mask_separated`): the set of optimal actions is separated, i.e. every excluded action is worse than the optimum by more than 1,000 times the numerical tolerance, so no near-optimal action could have been misclassified. `<P>_mask_min_excluded_gap` is the smallest such gap and `<P>_mask_max_included_deficit` the largest deficit of an included action. `certified` (raw `all_certain`): all four planners certified. 8,191 of 8,193 comparable scenarios are certified. The 2 others are P3 sets in delivery missions whose excluded actions are worse by 5e-5 to 8e-5 energy units against a tolerance near 1e-7: almost certainly genuine small differences, kept flagged rather than reinterpreted.

**Consistency.** Every comparable scenario passed nine identities implied by the definitions (e.g. P3's energy = P2's minimum energy, P4's energy = P1's minimum energy, P1's success ≤ V2); there were no errors.

**Flag definitions** (column names in `scenarios.csv`, rows of `summary.csv`):

- `p1_success_all_lower`: every P1 policy has a lower success probability than P2's maximum V2.
- `p1_success_some_lower`: some, but not all, P1 policies have a lower success probability than V2.
- `p1_tradeoff`: every P1 policy loses success and needs fewer expected actions than any P2 policy.
- `p1_energy_variable`: P1's optimal set contains policies with different expected energy.
- `p4_saving_material`: P1's max energy - P4's energy >= 1 unit and >= 2%.
- `p1_actions_variable`: P1's expected actions are not fixed.
- `p1_recharges_variable`: P1's expected recharges are not fixed.
- `p1p4_bounded`: no metric is unbounded over P1's or P4's set.
- `p2_energy_unbounded`: P2's expected energy has no finite upper bound.
- `p2_actions_unbounded`: P2's expected actions are unbounded.
- `p2_recharges_unbounded`: P2's expected recharges are unbounded.
- `p2_energy_unbounded_by_energy_cycle`: P2's energy is unbounded through an energy-consuming end component.
- `p2_necessary_recharges`: even P2's minimum expected recharges are positive.
- `p3_removes_energy_variability`: P2's energy varies and P3's (by definition) is fixed.
- `p3_keeps_unbounded`: P3 fixes the energy but its actions or recharges remain unbounded.
- `p3_unbounded_only_free_self_loop`: P3's actions are unbounded and the only cause is the zero-energy recharge at a full charger.
- `p3_fully_determined`: all five metrics are fixed over P3's set.
- `p3_p4_energy_differ`: P3's and P4's (fixed) expected energies differ.
- `p2_disc_inf_zero`: P2's set approaches zero discounted reachability.
- `p2_disc_inf_unattained`: the infimum of P2's discounted reachability is approached, not attained.
- `p3_disc_inf_unattained`: the infimum of P3's discounted reachability is approached, not attained.
- `all_differences`: P1 loses success, P1's energy varies and P2's energy varies.
- `p1_success_gap`: V2 − P1's maximum success; `p4_energy_saving(_pct)`: P1's maximum energy − P4's energy (absolute, and % of P1's maximum); `p3_energy_minus_p4`: P3's energy − P4's energy.
- Tolerance for strict comparisons: 1e-09.
