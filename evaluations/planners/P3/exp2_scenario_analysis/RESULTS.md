# Global theoretical scenario analysis (P3, reward-based formulation)

All 8,820 scenarios of the optimal policy-set search: environment `grid_onediag.yaml`, 245 LTL formulas × 9 initial locations × 4 initial battery levels (25, 50, 75, 100). For each scenario, the exact range of each metric over P3's set of optimal stationary (randomized) policies (undiscounted, infinite horizon; no simulation), and P3's energy against P2's. Raw source: `evaluations/planners/P3/exp2_scenario_analysis/raw_search/`.

**Formulation.** P3 keeps P2's maximum success probability V2 (γ = 1) and minimizes the expected total energy from x₀ over the undiscounted occupation measures with flow conservation, restricted to P2's certified optimal actions A2. A finite occupation measure excludes never-ending loops, so the LP ranges exactly over the reachability-optimal terminating policies. Its optimal set is P2's minimum-energy face; its policy is the normalized optimal occupation measure (computed per scenario from x₀). The discounted metric is reported at γ = 0.95 for comparison with P1; P3 does not optimize it.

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

### Within P3's optimal set (same protocol as P1, P2 and P4)

| Finding | Scenarios | Share |
|---|---|---|
| Success varies within P3's set | 0 / 8,193 | 0.0% |
| Energy varies within P3's set | 0 / 8,193 | 0.0% |
| Actions vary | 6,591 / 8,193 | 80.5% |
| Actions unbounded | 6,591 / 8,193 | 80.5% |
| Recharges vary | 6,591 / 8,193 | 80.5% |
| Recharges unbounded | 6,591 / 8,193 | 80.5% |
| Energy unbounded | 0 / 8,193 | 0.0% |
| Loops in P3's set | 6,591 / 8,193 | 80.5% |
| Recharge at a full charger available | 6,591 / 8,193 | 80.5% |
| Other zero-energy loop available | 0 / 8,193 | 0.0% |
| Energy-consuming loop available | 0 / 8,193 | 0.0% |
| Actions unbounded by a full-charger recharge | 6,591 / 8,193 | 80.5% |
| Trade-off: min energy vs min actions | 0 / 8,193 | 0.0% |
| Some P3 policy recharges | 6,591 / 8,193 | 80.5% |
| Every P3 policy recharges | 4,158 / 8,193 | 50.8% |
| Failure risk unavoidable | 687 / 8,193 | 8.4% |
| Discounted value varies | 6,591 / 8,193 | 80.5% |
| Discounted value approaches 0 | 6,454 / 8,193 | 78.8% |
| P3 bounded in every metric | 1,602 / 8,193 | 19.6% |

### P3 against P2 (additional results)

| Finding | Scenarios | Share |
|---|---|---|
| P3 saves energy vs P2's returned policy | 3,296 / 8,193 | 40.2% |
| Material saving vs P2's returned policy | 3,111 / 8,193 | 38.0% |
| P2's returned policy is already energy-optimal | 4,897 / 8,193 | 59.8% |
| P2's energy unbounded | 7,858 / 8,193 | 95.9% |
| P3 saves energy vs P2's worst optimal policy | 7,937 / 8,193 | 96.9% |
| Success differs from P2's returned policy | 0 / 8,193 | 0.0% |

### Magnitudes

| Quantity | Scenarios | Median | 90th pct | Max |
|---|---|---|---|---|
| Energy saved vs P2's returned policy (energy units) | 3,296 | 11 | 21 | 48.88 |
| Energy saved vs P2's returned policy (% of its energy) | 3,296 | 14.3 | 33.57 | 56.76 |
| Energy saved vs P2's worst optimal policy, where P2's energy is bounded (energy units) | 79 | 32 | 61.63 | 83.12 |
| Bounded expected-actions spread within P3's set (max - min) | 0 | – | – | – |
| Maximum success probability V2(x0), where below 1 | 687 | 0.75 | 0.75 | 0.95 |

## By family and initial battery

Share of comparable scenarios (%). Full table: `breakdown.csv`.

| Group | Comparable | Actions unbounded | Every policy recharges | Failure unavoidable | P2 energy unbounded | Saves vs P2 returned | Material vs P2 returned | Median saving vs P2 returned (%) |
|---|---|---|---|---|---|---|---|---|
| all | 8,193 | 80.45 | 50.75 | 8.39 | 95.91 | 40.23 | 37.97 | 14.3 |
| single | 288 | 60.07 | 23.96 | 7.29 | 93.06 | 23.26 | 23.26 | 30.4 |
| ordered | 2,592 | 87.65 | 55.86 | 8.22 | 98.96 | 44.91 | 42.98 | 17.1 |
| unordered | 1,296 | 82.64 | 44.91 | 8.1 | 97.99 | 40.05 | 39.35 | 18.6 |
| delivery | 2,016 | 94.15 | 78.62 | 8.33 | 99.9 | 59.67 | 54.12 | 10.4 |
| restricted | 2,001 | 58.82 | 23.69 | 9.0 | 87.01 | 17.14 | 16.44 | 23.3 |
| battery 25 | 2,037 | 88.81 | 85.42 | 32.79 | 90.57 | 35.44 | 33.53 | 15.2 |
| battery 50 | 2,052 | 83.53 | 62.67 | 0.83 | 96.2 | 40.06 | 37.72 | 10.4 |
| battery 75 | 2,052 | 77.0 | 37.38 | 0.1 | 98.0 | 44.59 | 42.3 | 14.4 |
| battery 100 | 2,052 | 72.51 | 17.79 | 0.0 | 98.83 | 40.79 | 38.3 | 20.7 |

## Interpretation

1. **P3 determines success and energy.** Over P3's optimal set, success varies in 0.0% of scenarios (it is V2 by construction) and energy in 0.0%; energy is unbounded in 0.0% and an energy-consuming loop survives in 0.0%. The energy minimization removes every charger round trip that makes P2's energy unbounded.
2. **Actions and recharges stay open.** Expected actions vary in 80.5% of scenarios and are unbounded in 80.5% (recharges: 80.5%), always because recharging at a full charger is a zero-energy loop (80.5%; other zero-energy loops: 0.0%). Such delays leave success and energy unchanged, so P3 cannot exclude them; the reporting discounted value therefore has infimum 0 in 78.8%. P3 is bounded in every metric in 19.6%.
3. **No lexicographic trade-off.** Every P3 policy has the minimum energy, so the energy–actions probe finds no trade-off (0.0%).
4. **Energy saved against the policy P2 returns.** P2's returned policy is already energy-optimal in 59.8% of scenarios; P3 saves energy in 40.2% (38.0% materially, ≥ 1 unit and ≥ 2%), by median 14.3, 90th percentile 33.6, max 56.8 % of the returned policy's energy where it does.
5. **Energy saved against P2's set.** P2's energy is unbounded in 95.9% of scenarios; P3 consumes less than P2's most expensive (or unbounded) optimal policies in 96.9%. Success is the same as P2's returned policy everywhere (0 scenario(s) differ).
6. **Recharges and risk.** Some P3 policy recharges in 80.5% of scenarios, every one does in 50.8%. Failure is unavoidable (V2 < 1) in 8.4%.

## Plots

- `plots/prevalence`: share of scenarios showing each property (within P3's set and against P2).
- `plots/by_battery`, `plots/by_family`: material savings against P2's returned policy, unbounded actions and necessary recharges, by initial battery and mission family.
- `plots/magnitudes`: distributions of the relative energy saved against P2's returned policy and of the bounded actions spread within P3's set.
PNG and PDF versions of each.

## Definitions and numerical certification

**Bounds** (`scenarios.csv`, per metric): `lower`, `upper` and their status, as for P2; `unbounded_by` names the classes of the end components responsible.

**Certification.** `P3_certified` (raw `mask_separated`): P3's minimum-energy face is separated (every excluded A2 action has a reduced cost above 1,000 times the tolerance), on top of P2's certified A2. 8,191 of 8,193 comparable scenarios are certified. The 2 uncertain set(s) keep this criterion and were verified independently (`scripts/verify_uncertain_sets.py`, `uncertain_sets.csv`): forcing flow through each near-threshold excluded action and evaluating the resulting policy exactly raises the energy at a strictly positive rate, so the excluded actions are not optimal and the sets are exact.

**Independent optimality check.** In 8,193 of 8,193 scenarios P3's LP optimum agrees with the minimum energy over the occupancy measures of all terminating policies with success ≥ V2(x₀) − 1e-9 (every action allowed; P2's action set is not used), within |λ|·1e-9 (largest difference 1.2e-06; the difference is exactly the success slack's worth, |λ|·1e-9, where the relaxed LP uses the slack).

**Consistency.** In every comparable scenario the planner was run from x₀ and its own checks passed (its normalized policy uses only A2, terminates from every state, its success equals V2 everywhere, and its exact energy equals the LP optimum and does not exceed that of P2's returned policy); the LP optimum equals P2's minimum energy (computed independently over P2's set), and the identities of P3's set hold (success fixed = V2, energy fixed and finite, minimum energy = face LP = the planner's LP and policy energy, discounted value ≤ success). The normalized policy randomized at some state in 0 scenario(s); the LP vertex used a zero-energy action (a recharge) in 5,456 scenarios. There were no errors. The five Experiment-1 missions have identical ranges here (5 checked).

**Flag definitions** (column names in `scenarios.csv`, rows of `summary.csv`):

- `p3_success_variable`: P3's optimal set contains policies with different success probabilities (impossible: success = V2).
- `p3_energy_variable`: P3's optimal set contains policies with different expected energy (impossible by definition).
- `p3_actions_variable`: P3's expected actions are not fixed.
- `p3_actions_unbounded`: P3's expected actions have no finite maximum.
- `p3_recharges_variable`: P3's expected recharges are not fixed.
- `p3_recharges_unbounded`: P3's expected recharges have no finite maximum.
- `p3_energy_unbounded`: P3's expected energy has no finite maximum (impossible: fixed).
- `p3_end_component`: P3's set has an end component.
- `p3_free_self_loop_exists`: P3's set contains the zero-energy self-loop of recharging at a full charger.
- `p3_zero_energy_loop_exists`: P3's set contains a zero-energy end component other than a full-charger recharge.
- `p3_energy_cycle_exists`: P3's set contains an energy-consuming end component (impossible: it would raise the energy).
- `p3_actions_unbounded_by_free_loop`: P3's actions are unbounded and recharging at a full charger is responsible.
- `p3_energy_actions_tradeoff`: no P3 policy attains both the minimum energy and the minimum expected actions of P3's set (impossible: every P3 policy has minimum energy).
- `p3_recharges`: P3's maximum expected recharges are positive.
- `p3_necessary_recharges`: P3's minimum expected recharges are positive.
- `p3_success_below_one`: V2(x0) < 1: the maximum success probability over all policies is below 1.
- `p3_disc_variable`: the reporting discounted value (γ = 0.95) is not fixed over P3's set.
- `p3_disc_inf_zero`: the infimum of the discounted value over P3's set is 0 (arbitrary zero-energy delays are optimal).
- `p3_bounded`: no metric is unbounded over P3's set.
- `p3_saves_vs_p2_returned`: P3's energy is below that of the policy the P2 planner returns (relative tolerance 1e-6).
- `p3_saves_material_vs_p2_returned`: the saving against P2's returned policy is >= 1 unit and >= 2% of that policy's energy.
- `p2_returned_energy_optimal`: the policy the P2 planner returns has P3's (minimum) energy.
- `p2_set_energy_unbounded`: the expected energy is unbounded over P2's optimal set (P3 fixes it).
- `p3_saves_vs_p2_worst`: P3's energy is below the supremum of the energy over P2's optimal set.
- `p3_success_differs_p2_returned`: P3's success probability differs from that of the policy the P2 planner returns (impossible: both V2).
- `p3_saving_vs_p2_returned`: energy saved vs P2's returned policy (energy units).
- `p3_saving_vs_p2_returned_pct`: energy saved vs P2's returned policy (% of its energy).
- `p3_saving_vs_p2_worst_bounded`: energy saved vs P2's worst optimal policy, where P2's energy is bounded (energy units).
- `p3_actions_spread`: bounded expected-actions spread within P3's set (max - min).
- `p3_max_success`: maximum success probability V2(x0), where below 1.
- Tolerance for strict comparisons: 1e-09.
