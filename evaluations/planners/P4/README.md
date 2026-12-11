# Evaluations — P4 under the reward-based formulation

All results use the environment `configs/grid_onediag.yaml` and discount γ = 0.95. P4 is **energy-optimal
discounted reachability**: among the policies that attain P1's optimal discounted reachability value, it minimizes
the expected total energy. Implementation: `robot_env/planners/p4_energy_discounted_reachability.py`.

## Formulation

The product MDP, the accepting set F, the rewards and the terminal states are those of P1 (see `../P1/README.md`).

1. **Primary objective (P1).** V* is P1's optimal discounted reachability value, and
   A*_d(s) = argmax_a [ r(s, a) + γ Σ_{s'} P(s'|s, a) V*(s') ]. P4 uses P1's **certified** optimal-action set
   (`certified_a_star`): it is computed from the exact value of P1's policy, with a tolerance that provably drops
   no optimal action, and its separation gap is reported.
2. **Energy LP** over the undiscounted, unnormalized occupation measure
   d(s, a) = E^π_μ[ Σ_t 1{s_t = s, a_t = a} ], with μ the point mass at the initial product state x₀:
   - objective: min Σ d(s, a) c_E(s, a);
   - flow conservation: Σ_a d(s, a) = μ(s) + Σ_{s', a'} P(s|s', a') d(s', a') on nonterminal states;
   - optimal-action restriction: d(s, a) = 0 for a ∉ A*_d(s);
   - nonnegativity: d ≥ 0.

   c_E(s, a) is the expected energy actually drawn (capped by the battery). The LP is solved by the shared
   occupation-measure solver (`solvers/occupancy.solve_occupancy_lp`, undiscounted flow rows) over the states x₀
   can reach with A*_d actions; every other state has d = 0. γ appears only in V* and A*_d.
3. **Policy recovery:** π*(a|s) = d*(s, a) / Σ_{a'} d*(s, a') on the states with positive total occupation. No
   other objective or tie-break is used. The solver returns a basic (vertex) solution, so π* is deterministic on
   every occupied state. If a solution ever randomized, the planner would stop with an error rather than alter
   π*; this never happened (0 of 8,193 scenarios). On states with no occupation π* is undefined, and the policy
   keeps P1's action there: that action is in A*_d, and these states are never visited from x₀.

The LP is feasible and bounded. Every A*_d policy terminates, because P1's optimal set has no end component, and
c_E ≥ 0.

**P4's optimal set** (Experiments 1–3) is the set of the LP's optimal solutions: the minimum-energy face of P1's
pruned optimal set. By complementary slackness, these are the A*_d actions with zero reduced cost in the
minimum-energy LP.

## Results

| Experiment | Directory | Contents |
|---|---|---|
| 1. Theoretical trade-off ranges | [`exp1_tradeoff_ranges/`](exp1_tradeoff_ranges/) | Exact ranges of the five metrics over P4's optimal policy set for the five Monte Carlo missions, with the P4-vs-P1 energy comparison: `summary.csv` (5 rows), `RESULTS.md` |
| 2. Global theoretical scenario analysis | [`exp2_scenario_analysis/`](exp2_scenario_analysis/) | All 8,820 scenarios: `scenarios.csv`, `summary.csv`, `breakdown.csv`, `RESULTS.md`, `plots/`. Same protocol and metrics as P1 and P2, plus the P4-vs-P1 energy comparison as additional results |
| 3. Monte Carlo evaluation | [`exp3_montecarlo/`](exp3_montecarlo/) | P4_minA and P4_maxA for the five missions (10 selections, 5 distinct policies), 1,000 episodes each, seed 0: `summary.csv`, `RESULTS.md`, `coincidences.csv`, one folder per mission |

The report tables are in [`TABLES.md`](TABLES.md). The raw search output is in
[`exp2_scenario_analysis/raw_search/`](exp2_scenario_analysis/raw_search/).

**Main observations.**

- **Every metric is fixed over P4's optimal set** in all 8,193 comparable scenarios: success, discounted value,
  energy, expected actions and recharges. P4 fully determines the behaviour that P1 leaves open.
- **Energy saved against P1's most expensive optimal policy:** 44.2% of scenarios, materially in 41.1%, by a
  median of 13.5% (up to 56.8%). This is P1's energy spread.
- **Energy saved against the policy the P1 planner returns:** 20.7% of scenarios (median 11.7%, up to 56.8%). In
  the other 79.3%, P1's tie-break already happens to pick a minimum-energy policy.
- **Experiment 3 coincidences.** P4_minA and P4_maxA coincide in every mission. They are also the same policy as
  P1_minE of P1's Experiment 3 and as the P4 planner's own policy. With seed 0 the episodes are identical to
  P1_minE's.

### How to reproduce

```
python scripts/explore_policy_sets.py --planner P4 --workers 22     # Experiment 2, raw search (about 7 min)
python scripts/prepare_montecarlo.py --planner P4                  # Experiment 3: select, extract, verify
python scripts/theory_reports.py --planner P4                      # Experiments 1 and 2, reports
python scripts/run_montecarlo.py --planner P4 --episodes 1000 --seed 0
python scripts/finalize_montecarlo.py --planner P4 --source evaluations/planners/P4/exp3_montecarlo
```

Experiment 1 cross-checks its ranges against the scenario search and the Monte Carlo theory files, so it runs after
both.

## Implementation checks

These are sanity checks on the implementation, not experiments.

**Planner, every comparable scenario** (8,193; the P4 plan is solved from each initial state):

- The normalized policy is deterministic on every occupied state (0 scenarios with a split state).
- The policy uses only A*_d actions and terminates.
- It keeps V*(x₀), within the certified tolerance.
- Its exact expected energy equals the LP optimum.
- Its energy does not exceed that of P1's returned policy.
- The LP optimum equals P1's minimum energy, which is computed independently over P1's optimal set.
- The identities of P4's set hold: energy and discounted value fixed, discounted value = V*, every metric
  bounded, discounted value ≤ success, minimum energy = the planner's LP and policy energy. No scenario raised an
  error.

**Against `master`** (the terminal-value P4):

- All 8,820 scenario statuses are identical.
- In all 8,193 comparable scenarios, P4's success, energy, action and recharge bounds are identical, and the
  discounted bounds are the old ones divided by γ.
- The P1 energy range computed in the P4 search equals `master`'s P1 range.

**Experiment 3.**

- The selected policies attain P4's defining values (V* and minimum energy) and use only actions of P4's set.
- They are identical to the saved P1_minE policies of P1's Experiment 3, and the 1,000 simulated episodes are
  identical to P1_minE's for every mission.

**Tests.** `tests/test_energy_planning.py` covers:

- P4's use of P1's certified A*_d;
- policy recovery by normalization (π*(a|s) = d*(s,a)/Σ d*, including a split flow);
- the energy savings on tie layouts and the edge cases.
