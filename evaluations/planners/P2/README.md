# Evaluations — P2 under the reward-based formulation

All results use the environment `configs/grid_onediag.yaml`. P2 is **undiscounted reachability**: it maximizes the
probability of satisfying the mission, with γ = 1. The discounted value is reported at γ = 0.95 only so that it can
be compared with P1. Implementation: `robot_env/planners/p2_undiscounted_reachability.py`.

## Formulation

The product MDP, the accepting set F, the rewards and the terminal states are those of P1 (see `../P1/README.md`):

- **Transition reward:** R(s, a, s') = 1 if s ∉ F and s' ∈ F, and 0 otherwise.
- **Terminal states** (success, physical failure, DFA trap, impossible): zero continuation value.
- **Value of a policy:** with γ = 1, V^π(s) = E[Σ_t r_t] = P^π(success from s).
- **Bellman equation** on nonterminal states: V2(s) = max_a [ r(s, a) + Σ_{s'} P(s'|s, a) V2(s') ].

With γ = 1 the Bellman operator is not a contraction, and it has many fixed points. The maximum success
probability is its **least** fixed point:

1. **Value iteration from V₀ = 0** converges to the least fixed point from below.
2. **Policy extraction.** Among the near-greedy actions, the planner picks those that make progress toward F
   (a progress ranking), so the policy terminates. A plain greedy choice could pick a loop that never reaches F.
3. **Exact evaluation.** It solves (I − P_π) v = r_π for that policy.
4. **Certificate (Knaster–Tarski).** If max_a Q[v_π](s) ≤ v_π(s) + 1e-10 everywhere, then v_π is above the least
   fixed point while being achievable, so v_π = V2. If not, value iteration restarts from max(v, v_π) with 100×
   tighter accuracy (at most 20 rounds).
5. **Optimal actions:** A2(s) = { a : Q[V2](s, a) ≥ V2(s) − 1e-10 }, with a recorded separation gap.

The objective is the success probability **only**. P2 does not minimize expected actions or energy.

**P2's optimal set** (Experiments 1–3) is every stationary randomized policy that, from x₀:

- uses only A2 actions on the states it reaches (the A2 mask, pruned to what is reachable from x₀); and
- attains V2(x₀).

Unlike in P1, policies that loop for a while (end components) belong to the set: a loop that is eventually left
does not change the success probability. This is why most metrics are unbounded over P2's set.

## Results

| Experiment | Directory | Contents |
|---|---|---|
| 1. Theoretical trade-off ranges | [`exp1_tradeoff_ranges/`](exp1_tradeoff_ranges/) | Exact ranges of the five metrics over P2's optimal policy set for the five Monte Carlo missions: `summary.csv` (5 rows), `RESULTS.md` |
| 2. Global theoretical scenario analysis | [`exp2_scenario_analysis/`](exp2_scenario_analysis/) | All 8,820 scenarios: `scenarios.csv`, `summary.csv`, `breakdown.csv`, `RESULTS.md`, `plots/` |
| 3. Monte Carlo evaluation | [`exp3_montecarlo/`](exp3_montecarlo/) | P2_minE and P2_cycle (ε = 0.1) for the five missions (10 distinct policies), 1,000 episodes each, seed 0: `summary.csv`, `RESULTS.md`, `cycle_status.csv`, one folder per mission |

The report tables are in [`TABLES.md`](TABLES.md). The raw search output is in
[`exp2_scenario_analysis/raw_search/`](exp2_scenario_analysis/raw_search/).

**Experiment 3 selections.**

- **P2_minE:** the minimum-energy policy of P2's set, with ties broken by the fewest expected actions.
- **P2_cycle:** P2_minE diverted into an energy-consuming charger cycle (full charger → neighbour → charger →
  recharge). On each visit it leaves the cycle with probability ε = 0.1, so it terminates almost surely and still
  succeeds with probability V2.

`exp3_montecarlo/cycle_status.csv` records, for each condition, whether P2_cycle was built. It separates two reasons
it may be missing:

- `none_theoretical`: P2's set has no energy-consuming end component, so no policy of the set can exploit a cycle.
- `construction_failed`: such an end component exists, but the current construction finds no cycle it can enter
  from the P2_minE route.

All five missions have the status `constructed`. Across Experiment 2, an energy-consuming end component exists in
7,858 of 8,193 scenarios (95.9%; column `p2_energy_cycle_exists`).

### How to reproduce

```
python scripts/theory_reports.py --planner P2 --part ranges        # Experiment 1
python scripts/explore_policy_sets.py --planner P2 --workers 22     # Experiment 2, raw search (about 7 min)
python scripts/theory_reports.py --planner P2 --part scenarios     # Experiment 2, reports
python scripts/prepare_montecarlo.py --planner P2                  # Experiment 3: select, extract, verify
python scripts/run_montecarlo.py --planner P2 --episodes 1000 --seed 0
python scripts/finalize_montecarlo.py --planner P2 --source evaluations/planners/P2/exp3_montecarlo
```

Experiment 1 cross-checks its ranges against the Monte Carlo theory files when they exist, so run it again after
`prepare_montecarlo.py`.

## Implementation checks

These are sanity checks on the implementation, not experiments.

**Planner on every state.** All 245 formulas, 414,177 nonterminal product states:

- The certificate holds for every formula after one round. The largest Bellman violation is 4.4e-16.
- The extracted policy terminates from every state and uses only A2 actions.
- Terminal values are 0, V2 > 0 on every nonterminal state, and V2 ∈ [0, 1].
- **Against `master`** (the terminal-value P2):
  - V2 is identical (largest difference 0.0) and the A2 masks are identical on every (state, action) pair.
  - Separation is wide: the smallest excluded gap is 0.012, and the largest included deficit is 4.4e-16.
  - The policies differ at 21,620 states, because `master` broke ties by minimizing expected actions, which this
    planner no longer does. `master`'s policy is still optimal under the new planner for all 245 formulas.

**Independent optimality check.** In every comparable scenario of Experiment 2 and in every Experiment 1 mission,
V2(x₀) equals the maximum success probability over the occupancy measures of all terminating policies from x₀.
This LP allows every action and uses no value iteration. The largest gap is 6.7e-16.

**Experiment 1.** All five rows are identical to `master`'s P2 rows in success, energy, actions and recharges, and in
bound statuses and unboundedness mechanisms. The discounted value is the old one divided by γ.

**Experiment 2.** All 8,820 scenario statuses are identical to `master`'s policy-set search. In all 8,193 comparable
scenarios, the P2 success, energy, action and recharge bounds are identical, and the discounted bounds are the old
ones divided by γ.

**Experiment 3.**

- P2_minE and P2_cycle have the same exact success, energy, actions, recharges and truncation probability as
  `master`'s P2_minE and P2_cycle.
- With seed 0 the Monte Carlo means are identical, and the discounted returns are the old ones divided by γ.
- Every selected policy was verified twice: by its support (only A2 actions, terminating with probability 1) and by
  its exact success probability (= V2).
- P2_cycle was also checked to consume more energy than P2_minE.
