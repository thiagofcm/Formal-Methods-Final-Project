# Report tables: P3 under the reward-based formulation

Environment `grid_onediag.yaml`. P3 keeps P2's maximum success probability V2 (reward 1 on entering the accepting
set, γ = 1) and minimizes the expected total energy among those policies, over undiscounted occupation measures.
The discounted value is reported at γ = 0.95 (a success after n actions is worth γ^(n−1)); P3 does not optimize
it. All paths below are relative to `evaluations/planners/P3/`.

## Table 1. Theoretical ranges over P3's optimal policy set (Experiment 1)

| Mission | Specification | Initial state (location, battery) | Success probability | Discounted value | Expected energy | Expected actions | Expected recharges | P2 returned energy | P2 set energy | Saved vs P2 returned |
|---|---|---|---|---|---|---|---|---|---|---|
| M1 | `F at_CH2` | (CH, 100) | 1 | (0, 0.95] | 30 | [2, ∞) | [0, ∞) | 30 | [30, ∞) | 0 |
| M2 | `F at_A` | (E, 100) | 1 | (0, 0.9025] | 24 | [3, ∞) | [0, ∞) | 45 | [24, ∞) | 21 |
| M3 | `F at_F` | (B, 50) | 1 | (0, 0.8574] | 42 | [4, ∞) | [1, ∞) | 49 | [42, ∞) | 7 |
| M4 | `F at_CH2` | (A, 100) | 1 | (0, 0.8574] | 46 | [4, ∞) | [0, ∞) | 67 | [46, ∞) | 21 |
| M5 | `F(at_A & F at_CH)` | (CH2, 25) | 1 | (0, 0.7351] | 62 | [7, ∞) | [1, ∞) | 83 | [62, ∞) | 21 |

A single value means the metric is the same for every optimal policy; `[a, b]` both bounds attained; `(a, …`
infimum approached but not attained; `…, ∞)` unbounded. Exact, infinite horizon. All five sets are certified.
Success and energy are fixed over P3's set. Expected actions and recharges are unbounded in every mission, only
because recharging at a full charger is a zero-energy loop (`free_self_loop`). *P2 returned energy* is the energy
of the policy the P2 planner returns; *P2 set energy* is the range over P2's optimal set.

The P3 planner's own policy (the normalized LP vertex) has 2, 3.5, 4, 4.25 and 7 expected actions (0, 0.5, 1,
0.25 and 1 recharges). In M2 and M4 it includes an optional zero-energy recharge, which is allowed because P3 has
no tie-break below energy.

**Source.** `exp1_tradeoff_ranges/summary.csv`: columns `<metric>_lower`, `<metric>_upper`, `<metric>_range`,
`<metric>_unbounded_by`, `certified`, `lp_objective`, `indep_lp`, `planner_*`, `P2_returned_energy`,
`P2_set_energy_lo`, `P2_set_energy_hi`, `saving_vs_P2_returned`.

**Cross-checks.** The ranges are identical in:
- `exp2_scenario_analysis/scenarios.csv`;
- `exp3_montecarlo/<mission>/<bXXX>/theory/ranges.csv`.

## Table 2. Global theoretical scenario analysis (Experiment 2)

| Quantity | Value |
|---|---|
| Scenarios (245 formulas × 9 locations × 4 batteries) | 8,820 |
| Comparable scenarios | 8,193 (92.9%) |
| Excluded: initially satisfied / initially violated / infeasible | 324 (3.7%) / 288 (3.3%) / 15 (0.2%) |
| Certified (P3's minimum-energy face numerically separated) | 8,191 / 8,193 (99.98%); the other 2 were verified independently (see note) |
| P3's LP = independent success-constrained LP over all actions | 8,193 / 8,193 (100%) |
| **Variability within P3's optimal set** (share of comparable scenarios) | |
| Success probability varies | 0 (0%) |
| Expected energy varies | 0 (0%) |
| Expected actions vary | 6,591 (80.5%), always unbounded |
| Expected recharges vary | 6,591 (80.5%), always unbounded |
| Bounded in every metric | 1,602 (19.6%) |
| **Unboundedness and loops** | |
| Energy unbounded | 0 (0%) |
| Loop available: recharge at a full charger / other zero-energy / energy-consuming | 6,591 (80.5%) / 0 (0%) / 0 (0%) |
| Discounted value has infimum 0 | 6,454 (78.8%) |
| **Trade-offs, recharges and risk** | |
| Minimum energy incompatible with minimum expected actions | 0 (0%) |
| Some P3 policy recharges / every P3 policy recharges | 6,591 (80.5%) / 4,158 (50.8%) |
| Failure unavoidable (V2 < 1) | 687 (8.4%) |
| **P3 against P2 (additional results)** | |
| P3 saves energy against the policy the P2 planner returns | 3,296 (40.2%); material (≥ 1 unit and ≥ 2%): 3,111 (38.0%) |
| Saving against P2's returned policy: median / 90th percentile / max | 11 / 21 / 48.9 units; 14.3% / 33.6% / 56.8% |
| The P2 planner's returned policy is already energy-optimal | 4,897 (59.8%) |
| P2's energy unbounded over its optimal set | 7,858 (95.9%) |
| P3 saves energy against P2's most expensive (or unbounded) optimal policies | 7,937 (96.9%) |
| Saving against P2's most expensive policy where P2's energy is bounded: median / 90th pct / max | 32 / 61.6 / 83.1 units (79 scenarios) |
| Success differs from P2's returned policy | 0 (0%) |

**Note on the 2 uncertain sets.** `F(at_C & F(at_E & F at_CH))` from (F, 100) and `F(at_F & F(at_E & F at_CH))`
from (CH, 50) each have one excluded action whose reported reduced cost (5.0e-5 and 8.0e-5) lies within 1,000
times the tolerance, so they are not certified under the unchanged criterion. An independent check
(`scripts/verify_uncertain_sets.py`, `exp2_scenario_analysis/uncertain_sets.csv`) forces flow through each such
action and evaluates the resulting policy exactly. The energy rises at 6 and 71.8 units per unit of forced flow,
with success unchanged, so both actions are correctly excluded and both sets are exact. The small reported reduced
costs come from a degenerate dual solution, not from a near-optimal action.

**Sources.**
- `exp2_scenario_analysis/summary.csv`: rows `status_*`, `certified`, `p3_indep_lp_check`, `p3_*`, `p2_*`, with
  columns `count`, `denominator`, `percent`, `median`, `p90` and `max`.
- Per-scenario values: `exp2_scenario_analysis/scenarios.csv` (including `P3_lp_objective`,
  `P3_indep_lp_objective`, `P2_returned_energy`, `P2_set_energy_lo`, `P2_set_energy_hi`).
- Raw search output: `exp2_scenario_analysis/raw_search/scenarios.csv`.

### Table 2b (optional). By mission family and initial battery

Values are percentages of the comparable scenarios in each group. The median saving is relative to P2's returned
policy, over the scenarios where P3 saves energy against it.

| Group | Comparable | Actions unbounded | Every policy recharges | V2 < 1 | P2 energy unbounded | Saves vs P2 returned | Material vs P2 returned | Median saving vs P2 returned |
|---|---|---|---|---|---|---|---|---|
| All | 8,193 | 80.5 | 50.8 | 8.4 | 95.9 | 40.2 | 38.0 | 14.3% |
| Single `F at_X` | 288 | 60.1 | 24.0 | 7.3 | 93.1 | 23.3 | 23.3 | 30.4% |
| Ordered `F(at_X & F at_Y)` | 2,592 | 87.7 | 55.9 | 8.2 | 99.0 | 44.9 | 43.0 | 17.1% |
| Unordered `F at_X & F at_Y` | 1,296 | 82.6 | 44.9 | 8.1 | 98.0 | 40.1 | 39.4 | 18.6% |
| Delivery `F(at_X & F(at_Y & F at_CH))` | 2,016 | 94.2 | 78.6 | 8.3 | 99.9 | 59.7 | 54.1 | 10.4% |
| Restricted `!at_X U at_Y` | 2,001 | 58.8 | 23.7 | 9.0 | 87.0 | 17.1 | 16.4 | 23.3% |
| Battery 25 | 2,037 | 88.8 | 85.4 | 32.8 | 90.6 | 35.4 | 33.5 | 15.2% |
| Battery 50 | 2,052 | 83.5 | 62.7 | 0.8 | 96.2 | 40.1 | 37.7 | 10.4% |
| Battery 75 | 2,052 | 77.0 | 37.4 | 0.1 | 98.0 | 44.6 | 42.3 | 14.4% |
| Battery 100 | 2,052 | 72.5 | 17.8 | 0.0 | 98.8 | 40.8 | 38.3 | 20.7% |

**Source.** `exp2_scenario_analysis/breakdown.csv`: columns `*_pct` and `p3_saving_vs_p2_returned_pct_median`.

## Table 3. Monte Carlo evaluation of P3_minA and P3_loop (Experiment 3)

Each policy was run for 1,000 episodes with seed 0 and an action limit of 1,000; no episode was truncated.

- `P3_minA` is the policy of P3's set with the fewest expected actions.
- `P3_loop` is P3_minA diverted into the zero-energy loop, recharging at a full charger, which it repeats with
  probability 1 − ε = 0.9 on each visit. It is a representative of the unbounded part of the set, not a bound.

How to read a cell: `mean (99% CI) [exact value]`.
- Success uses a Wilson score interval.
- The other metrics use mean ± 2.576·s/√n.
- When the CI shows only one number, every episode had the same value.
- Every metric is averaged over all episodes, successful or not.

| Mission | Policy | Success | Discounted value | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|
| M1 | P3_minA | 1.000 (0.993–1.000) [1.000] | 0.950 (0.950) [0.950] | 29.97 (29.62–30.33) [30.00] | 2.00 (2.00) [2.00] | 0.00 (0.00) [0.00] |
| M1 | P3_loop | 1.000 (0.993–1.000) [1.000] | 0.656 (0.638–0.675) [0.655] | 29.92 (29.56–30.28) [30.00] | 10.95 (10.18–11.71) [11.00] | 8.95 (8.18–9.71) [9.00] |
| M2 | P3_minA | 1.000 (0.993–1.000) [1.000] | 0.902 (0.902) [0.902] | 24.07 (23.79–24.34) [24.00] | 3.00 (3.00) [3.00] | 0.00 (0.00) [0.00] |
| M2 | P3_loop | 1.000 (0.993–1.000) [1.000] | 0.624 (0.606–0.641) [0.622] | 23.92 (23.64–24.21) [24.00] | 11.95 (11.18–12.71) [12.00] | 8.95 (8.18–9.71) [9.00] |
| M3 | P3_minA | 1.000 (0.993–1.000) [1.000] | 0.857 (0.857) [0.857] | 42.38 (41.18–43.58) [42.00] | 4.00 (4.00) [4.00] | 1.00 (1.00) [1.00] |
| M3 | P3_loop | 1.000 (0.993–1.000) [1.000] | 0.592 (0.576–0.609) [0.591] | 42.22 (41.01–43.42) [42.00] | 12.95 (12.18–13.71) [13.00] | 9.95 (9.18–10.71) [10.00] |
| M4 | P3_minA | 1.000 (0.993–1.000) [1.000] | 0.857 (0.857) [0.857] | 46.18 (45.75–46.61) [46.00] | 4.00 (4.00) [4.00] | 0.00 (0.00) [0.00] |
| M4 | P3_loop | 1.000 (0.993–1.000) [1.000] | 0.592 (0.576–0.609) [0.591] | 45.99 (45.56–46.42) [46.00] | 12.95 (12.18–13.71) [13.00] | 8.95 (8.18–9.71) [9.00] |
| M5 | P3_minA | 1.000 (0.993–1.000) [1.000] | 0.735 (0.735) [0.735] | 62.10 (61.61–62.59) [62.00] | 7.00 (7.00) [7.00] | 1.00 (1.00) [1.00] |
| M5 | P3_loop | 1.000 (0.993–1.000) [1.000] | 0.508 (0.494–0.522) [0.507] | 62.15 (61.67–62.64) [62.00] | 15.95 (15.18–16.71) [16.00] | 9.95 (9.18–10.71) [10.00] |

**Notes.**
- P3_loop was constructed in all five missions (`exp3_montecarlo/loop_status.csv`, status `constructed`). In M2
  and M4 the full charger lies off P3_minA's route, so the loop is entered by an extra recharge at CH.
- **Same energy, more actions.** P3_loop keeps success 1 and P3's minimum energy but takes 9 more actions in
  expectation, and its discounted value drops by about 30%. P2_cycle, by contrast, also raises the energy.
- **P3_minA = P2_minE** in M1, M2, M3 and M5: the same policy as in P2's Experiment 3. With the same seed, the
  1,000 episodes are identical to P2_minE's. In M4 the two are tie variants with identical exact metrics
  (P3_minA always continues CH > G > CH2, P2_minE sometimes goes through E), so the samples differ (energy 46.18
  against 46.23).
- **Planner policy.** It equals P3_minA in M3 and M5. It differs in M1 (CH > G > CH2 instead of CH > E > CH2, same
  metrics) and in M2 and M4 (an optional zero-energy recharge, 3.5 and 4.25 expected actions). See
  `exp3_montecarlo/loop_status.csv`.
- All 50 exact values (10 distinct policies × 5 metrics) lie inside their 99% CIs; the largest |z| is 1.07.

**Sources.**
- `exp3_montecarlo/summary.csv`: columns `<metric>_mean`, `<metric>_std`, `<metric>_ci99_low`,
  `<metric>_ci99_high`, `<metric>_theory`, `episodes` and `truncated_episodes`.
- Standard errors and z-scores: `exp3_montecarlo/montecarlo_comparison.csv`.
- Per-episode data: `exp3_montecarlo/<mission>/<bXXX>/results/<policy>/episodes.csv`.
- Selected policies: `exp3_montecarlo/<mission>/<bXXX>/policies/`; loop status and coincidences:
  `exp3_montecarlo/loop_status.csv`.
