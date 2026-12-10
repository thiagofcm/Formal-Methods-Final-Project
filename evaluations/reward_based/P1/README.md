# Evaluations — P1 under the reward-based formulation

All results use the environment `configs/grid_onediag.yaml` and discount γ = 0.95. They cover **P1 only**
(discounted reachability). The previous results in `evaluations/` (P1–P4, terminal-value formulation) are unchanged.

## Formulation

The product state is s = (ℓ, b, q). The accepting set F contains the states with an accepting DFA state and no
physical failure.

- **Transition reward:** R(s, a, s') = 1 if s ∉ F and s' ∈ F, and 0 otherwise. Physical failure, a DFA trap and an
  impossible state earn nothing.
- **Expected immediate reward:** r(s, a) = Σ_{s'∈F} P(s'|s, a).
- **Terminal states** (success, physical failure, DFA trap, impossible): zero continuation value.
- **Value of a policy:** V^π(s) = E[Σ_t γ^t r_t] = E[γ^(T−1) 1{success}]. A success after n actions is worth
  γ^(n−1), so a deterministic one-step success is worth 1.
- **Bellman equation** on nonterminal states: V*(s) = max_a [ r(s, a) + γ Σ_{s'} P(s'|s, a) V*(s') ].
- **Initially satisfied, initially violated and infeasible scenarios** are reported separately.

## Results

| Experiment | Directory | Contents |
|---|---|---|
| 1. Theoretical trade-off ranges | [`exp1_tradeoff_ranges/`](exp1_tradeoff_ranges/) | Exact ranges of the five metrics over P1's optimal policy set for the five Monte Carlo missions: `summary.csv` (5 rows), `RESULTS.md` |
| 2. Global theoretical scenario analysis | [`exp2_scenario_analysis/`](exp2_scenario_analysis/) | All 8,820 scenarios: `scenarios.csv`, `summary.csv`, `breakdown.csv`, `RESULTS.md`, `plots/` |
| 3. Monte Carlo evaluation | [`exp3_montecarlo/`](exp3_montecarlo/) | P1_minE and P1_maxE for the five missions (10 selections, 9 distinct policies), 1,000 episodes each, seed 0: `summary.csv`, `RESULTS.md`, one folder per mission |

The raw search output is in [`exp2_scenario_analysis/raw_search/`](exp2_scenario_analysis/raw_search/)
(`scenarios.csv`, `frequencies.csv`, `distributions.csv`, `representatives.csv`, `summary.md`, `progress.log`).

### How to reproduce

```
python scripts/theory_reports.py --part ranges        # Experiment 1
python scripts/explore_policy_sets.py --workers 20     # Experiment 2, raw search (about 3 min)
python scripts/theory_reports.py --part scenarios     # Experiment 2, reports
python scripts/prepare_montecarlo.py                  # Experiment 3: select, extract, verify
python scripts/run_montecarlo.py --episodes 1000 --seed 0
python scripts/finalize_montecarlo.py --source evaluations/reward_based/P1/exp3_montecarlo
```

## Implementation checks against the previous formulation

These are sanity checks on the implementation, not experiments.

**Planner on every state.** All 245 formulas, 414,177 nonterminal product states:

- V_new = V_old / γ, with a largest relative deviation of 1.0e-15.
- Value iteration needed the same number of sweeps for every formula.
- The certified optimal-action sets A* are identical on every (state, action) pair.
- Every certificate gap (the smallest excluded deficit) scales by exactly 1/γ = 1.0526, so the masks stay separated
  as before. The absolute tolerances (1e-10) are unaffected, because the values only grow by 5%.
- The greedy policy differs at 858 states in 62 formulas. All of them are exact ties (Q-values equal within 1e-12)
  that floating-point rounding resolves differently. Policy-set analyses do not use the greedy choice, so they are
  unaffected.

**Experiment 1.** All five rows are identical to the previous P1 rows, except that the discounted value is divided by
γ. Bound statuses and certification are unchanged.

**Experiment 2.**

- All 8,820 scenario statuses are identical.
- In every comparable scenario, the P1 success, energy, action and recharge bounds are identical, and the discounted
  bounds are the old ones divided by γ (largest relative deviation 1.1e-15).
- Certification and the energy, action and recharge variability flags are identical.

**Experiment 3.**

- The selected policies choose the same actions as before on every state they reach. The previous `P1_minE` file
  also listed P1's greedy fallback on unreachable states, because it was taken from P4's set. The new one is
  extracted directly from P1's minimum-energy face, the same method `P1_maxE` always used.
- With the same seed, every episode has the same outcome, energy, actions and recharges as before, and its
  discounted return is the old one divided by γ.
