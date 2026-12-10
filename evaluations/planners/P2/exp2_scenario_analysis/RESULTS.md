# Global theoretical scenario analysis (P2, reward-based formulation)

All 8,820 scenarios of the optimal policy-set search: environment `grid_onediag.yaml`, 245 LTL formulas × 9 initial locations × 4 initial battery levels (25, 50, 75, 100). For each scenario, the exact range of each metric over P2's set of reachability-optimal stationary (randomized) policies (undiscounted, infinite horizon; no simulation). Raw source: `evaluations/planners/P2/exp2_scenario_analysis/raw_search/`.

**Formulation.** Reward R = 1 on entering the accepting set (accepting DFA state, no physical failure), 0 otherwise; zero terminal continuation values; γ = 1, so V^π = P^π(success) and V2 = max success probability (least fixed point, certified). P2's set contains every stationary randomized policy that uses only reachability-optimal actions and keeps the success probability at V2(x₀); loops that are eventually left (end components) are allowed. The discounted metric is reported at γ = 0.95 for comparison with P1; P2 does not optimize it.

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

Initially satisfied, initially violated and infeasible scenarios are reported separately and excluded from the analysis. All findings below are over the 8,193 comparable scenarios.

## Main findings

| Finding | Scenarios | Share |
|---|---|---|
| Energy varies within P2's set | 7,937 / 8,193 | 96.9% |
| Energy unbounded | 7,858 / 8,193 | 95.9% |
| Energy varies, bounded | 79 / 8,193 | 1.0% |
| Material energy spread | 7,937 / 8,193 | 96.9% |
| Actions vary | 7,945 / 8,193 | 97.0% |
| Actions unbounded | 7,866 / 8,193 | 96.0% |
| Recharges vary | 7,866 / 8,193 | 96.0% |
| Recharges unbounded | 7,866 / 8,193 | 96.0% |
| Energy, actions and recharges unbounded | 7,858 / 8,193 | 95.9% |
| Energy-consuming loop available | 7,858 / 8,193 | 95.9% |
| Energy unbounded by an energy-consuming loop | 7,858 / 8,193 | 95.9% |
| Only zero-energy loops | 8 / 8,193 | 0.1% |
| Trade-off: min energy vs min actions | 894 / 8,193 | 10.9% |
| Some P2 policy recharges | 7,866 / 8,193 | 96.0% |
| Every P2 policy recharges | 3,979 / 8,193 | 48.6% |
| Failure risk unavoidable | 687 / 8,193 | 8.4% |
| Discounted value varies | 7,945 / 8,193 | 97.0% |
| Discounted value approaches 0 | 7,856 / 8,193 | 95.9% |
| P2 bounded in every metric | 327 / 8,193 | 4.0% |

### Magnitudes

| Quantity | Scenarios | Median | 90th pct | Max |
|---|---|---|---|---|
| Bounded energy spread within P2's set (max - min, energy units) | 79 | 32 | 61.63 | 83.12 |
| Bounded energy spread within P2's set (% of max) | 79 | 61.45 | 82.44 | 91.22 |
| Bounded expected-actions spread within P2's set (max - min) | 79 | 2.5 | 6.804 | 9.82 |
| Extra expected actions needed by the min-energy policies | 894 | 0.4137 | 1 | 3 |
| Maximum success probability V2(x0), where below 1 | 687 | 0.75 | 0.75 | 0.95 |

## By family and initial battery

Share of comparable scenarios (%). Full table: `breakdown.csv`.

| Group | Comparable | Energy varies | Energy unbounded | Energy-consuming loop | Energy varies, bounded | Min E vs min actions | Every policy recharges | Failure unavoidable | Median bounded energy spread (%) |
|---|---|---|---|---|---|---|---|---|---|
| all | 8,193 | 96.88 | 95.91 | 95.91 | 0.96 | 10.91 | 48.57 | 8.39 | 61.4 |
| single | 288 | 94.1 | 93.06 | 93.06 | 1.04 | 3.12 | 22.22 | 7.29 | 61.4 |
| ordered | 2,592 | 99.07 | 98.96 | 98.96 | 0.12 | 12.08 | 52.85 | 8.22 | 61.4 |
| unordered | 1,296 | 98.23 | 97.99 | 97.99 | 0.23 | 9.57 | 41.98 | 8.1 | 61.4 |
| delivery | 2,016 | 99.9 | 99.9 | 99.9 | 0.0 | 19.44 | 76.98 | 8.33 | – |
| restricted | 2,001 | 90.5 | 87.01 | 87.01 | 3.5 | 2.8 | 22.44 | 9.0 | 61.9 |
| battery 25 | 2,037 | 90.57 | 90.57 | 90.57 | 0.0 | 9.23 | 85.42 | 32.79 | – |
| battery 50 | 2,052 | 98.0 | 96.2 | 96.2 | 1.8 | 10.28 | 62.28 | 0.83 | 61.4 |
| battery 75 | 2,052 | 99.27 | 98.0 | 98.0 | 1.27 | 13.89 | 32.85 | 0.1 | 63.5 |
| battery 100 | 2,052 | 99.61 | 98.83 | 98.83 | 0.78 | 10.23 | 13.99 | 0.0 | 74.1 |

## Interpretation

1. **P2 does not determine energy, and usually does not bound it.** In 96.9% of comparable scenarios equally optimal P2 policies consume different expected energy; in 95.9% the expected energy is unbounded (expected actions: 96.0%, recharges: 96.0%; all three: 95.9%). With γ = 1 a loop that is eventually left does not change the success probability, so P2 cannot rule out repeated detours such as charger round trips.
2. **Mechanism.** P2's set contains an energy-consuming end component in 95.9% of scenarios, and such a loop is responsible for the unbounded energy in 95.9%. In 0.1% the only loops consume no energy (e.g. recharging at a full charger), which makes actions unbounded but not energy.
3. **Bounded variation.** Where energy varies but stays bounded (1.0%), the spread is a median 61.4% of the most expensive optimal policy's energy (90th percentile 82.4%, up to 91.2%).
4. **Lexicographic trade-off.** In 10.9% of scenarios no P2 policy attains both P2's minimum energy and its minimum expected actions. Success is fixed at V2 over the whole set, so there is no energy–success trade-off within P2.
5. **Time.** The reporting discounted value varies within P2's set in 97.0% of scenarios; its infimum is 0 in 95.9% (arbitrarily long delays are optimal).
6. **Recharges and risk.** Some P2 policy recharges in 96.0% of scenarios, every one does in 48.6%. Failure is unavoidable (V2 < 1) in 8.4%: since V2 is the maximum success probability over all policies, this risk is intrinsic to the scenario.
7. **P2_cycle (Experiment 3).** A policy that exploits an energy-consuming cycle while terminating almost surely exists in P2's set exactly when it has an energy-consuming end component: 7,858 of 8,193 scenarios. In the other 335 no such policy exists theoretically.

## Plots

- `plots/prevalence`: share of scenarios showing each property of P2's optimal set.
- `plots/by_battery`, `plots/by_family`: unbounded energy, bounded energy variation and the energy–actions trade-off by initial battery and mission family.
- `plots/magnitudes`: distributions of the bounded energy spread and of the bounded actions spread within P2's set.
PNG and PDF versions of each.

## Definitions and numerical certification

**Bounds** (`scenarios.csv`, per metric): `lower`, `upper` and their status. `attained`: some optimal policy achieves it. `not attained`: approached arbitrarily closely but never reached. `unbounded` (upper = inf): no finite bound; `unbounded_by` names the classes of the end components responsible (`energy_cycle`: consumes energy; `zero_energy`: any other zero-energy loop; `free_self_loop`: recharging at a full charger).

**Certification.** `P2_certified` (raw `mask_separated`): the set of optimal actions is separated, i.e. every excluded action is worse than the optimum by more than 1,000 times the numerical tolerance. 8,193 of 8,193 comparable scenarios are certified. V2 itself carries a Knaster–Tarski certificate (the Bellman operator does not increase the exact value of the extracted policy, so it is the least fixed point).

**Independent optimality check.** In 8,193 of 8,193 scenarios the certified V2(x₀) equals the maximum success probability over the occupancy measures of all terminating policies (every action allowed, no value iteration; largest gap 6.7e-16).

**Consistency.** Every comparable scenario passed the identities implied by the definitions (success is fixed over P2's set and equals V2, the minimum energy equals the minimum-energy face LP, and the discounted value does not exceed the success probability); there were no errors. The five Experiment-1 missions have identical ranges here (5 checked).

**Flag definitions** (column names in `scenarios.csv`, rows of `summary.csv`):

- `p2_energy_variable`: P2's optimal set contains policies with different expected energy.
- `p2_energy_unbounded`: P2's set contains policies with arbitrarily large expected energy.
- `p2_energy_variable_bounded`: P2's expected energy varies but has a finite maximum.
- `p2_energy_spread_material`: P2's energy is unbounded, or its max - min >= 1 unit and >= 2% of the max.
- `p2_actions_variable`: P2's expected actions are not fixed.
- `p2_actions_unbounded`: P2's expected actions have no finite maximum.
- `p2_recharges_variable`: P2's expected recharges are not fixed.
- `p2_recharges_unbounded`: P2's expected recharges have no finite maximum.
- `p2_all_unbounded`: all three cost metrics are unbounded over P2's set.
- `p2_energy_cycle_exists`: P2's set contains an end component that consumes energy (e.g. a charger round trip): the theoretical condition for a P2_cycle policy.
- `p2_energy_unbounded_by_energy_cycle`: P2's energy is unbounded and an energy-consuming end component is responsible.
- `p2_only_free_loops`: P2's set has end components but none consumes energy (e.g. recharging at a full charger).
- `p2_energy_actions_tradeoff`: no P2 policy attains both the minimum energy and the minimum expected actions of P2's set.
- `p2_recharges`: P2's maximum expected recharges are positive.
- `p2_necessary_recharges`: P2's minimum expected recharges are positive.
- `p2_success_below_one`: V2(x0) < 1: the maximum success probability over all policies is below 1.
- `p2_disc_variable`: the reporting discounted value (γ = 0.95) is not fixed over P2's set.
- `p2_disc_inf_zero`: the infimum of the discounted value over P2's set is 0 (arbitrary delays are optimal).
- `p2_bounded`: no metric is unbounded over P2's set.
- `p2_energy_spread`: bounded energy spread within P2's set (max - min, energy units).
- `p2_energy_spread_pct`: bounded energy spread within P2's set (% of max).
- `p2_actions_spread`: bounded expected-actions spread within P2's set (max - min).
- `p2_energy_actions_gap`: extra expected actions needed by the min-energy policies.
- `p2_max_success`: maximum success probability V2(x0), where below 1.
- Tolerance for strict comparisons: 1e-09.
