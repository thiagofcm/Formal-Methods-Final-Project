# Evaluations — P3 under the reward-based formulation

All results use the environment `configs/grid_onediag.yaml`. P3 is **energy-optimal undiscounted reachability**:
among the policies that attain P2's maximum success probability, it minimizes the expected total energy. P3 is
undiscounted (γ = 1); the discounted metric is reported at γ = 0.95 for comparison with P1. Implementation:
`robot_env/planners/p3_energy_undiscounted_reachability.py`.

## Formulation

The product MDP, the accepting set F, the rewards and the terminal states are those of P1 and P2 (see
`../P1/README.md` and `../P2/README.md`).

1. **Primary objective (P2).** V2 is P2's maximum success probability: the least fixed point of the undiscounted
   Bellman operator, certified by P2. The optimal-action set is
   A*_u(s) = argmax_a [ r(s, a) + Σ_{s'} P(s'|s, a) V2(s') ]. P3 uses P2's **certified** set A2
   (`p2_undiscounted_reachability.a2_mask`), with its reported separation gap.
2. **Energy LP** over the undiscounted, unnormalized occupation measure
   d(s, a) = E^π_μ[ Σ_t 1{s_t = s, a_t = a} ], with μ the point mass at the initial product state x₀:
   - objective: min Σ d(s, a) c_E(s, a);
   - flow conservation: Σ_a d(s, a) = μ(s) + Σ_{s', a'} P(s|s', a') d(s', a') on nonterminal states;
   - optimal-action restriction: d(s, a) = 0 for a ∉ A*_u(s);
   - nonnegativity: d ≥ 0.

   c_E(s, a) is the expected energy actually drawn (capped by the battery). The LP is solved by the shared
   occupation-measure solver (`solvers/occupancy.solve_occupancy_lp`) over the states x₀ can reach with A2
   actions.
3. **Policy recovery:** π*(a|s) = d*(s, a) / Σ_{a'} d*(s, a') on the states with positive total occupation
   (`solvers/occupancy.occupancy_policy`, shared with P4). No other objective or tie-break is used. The solver
   returns a vertex solution, so π* is deterministic on every occupied state. If a solution ever randomized, the
   planner would stop with an error rather than alter π*; this never happened (0 of 8,193 scenarios). States with
   zero occupation are never visited from x₀, so any action may be chosen there; the policy keeps P2's action,
   which is in A2 and terminates.

**Why flow conservation matters with γ = 1.** Using only A2 actions is not enough for optimality: a policy could
stay forever in a nonterminal loop of A2 actions, for example by recharging at a full charger. A finite feasible
d rules this out. Summing the flow rows over a closed class of π_d gives μ(class) + inflow = 0, so x₀ never reaches
such a class and π_d terminates with probability 1. A terminating policy that uses only A2 actions attains V2. The
LP's feasible points are therefore exactly the reachability-optimal terminating policies. The LP is feasible,
because P2's own policy qualifies, and it is bounded, because c_E ≥ 0.

**P3's optimal set** (Experiments 1–3) is the set of the LP's optimal solutions: the minimum-energy face of P2's
pruned optimal set. By complementary slackness, these are the A2 actions with zero reduced cost. End components
are allowed. Only zero-energy loops can remain, because an energy-consuming loop would raise the energy. In this
environment the only such loop is recharging at a full charger, which makes expected actions and recharges
unbounded while success and energy stay fixed.

## Results

| Experiment | Directory | Contents |
|---|---|---|
| 1. Theoretical trade-off ranges | [`exp1_tradeoff_ranges/`](exp1_tradeoff_ranges/) | Exact ranges of the five metrics over P3's optimal policy set for the five Monte Carlo missions, with the P3-vs-P2 energy comparison and the planner policy's metrics: `summary.csv` (5 rows), `RESULTS.md` |
| 2. Global theoretical scenario analysis | [`exp2_scenario_analysis/`](exp2_scenario_analysis/) | All 8,820 scenarios: `scenarios.csv`, `summary.csv`, `breakdown.csv`, `RESULTS.md`, `plots/`, `uncertain_sets.csv`. Same protocol and metrics as P1 and P2, plus the P3-vs-P2 energy comparison as additional results |
| 3. Monte Carlo evaluation | [`exp3_montecarlo/`](exp3_montecarlo/) | P3_minA and P3_loop (ε = 0.1) for the five missions (10 selections, 10 distinct policies), 1,000 episodes each, seed 0: `summary.csv`, `RESULTS.md`, `loop_status.csv`, one folder per mission |

The report tables are in [`TABLES.md`](TABLES.md). The raw search output is in
[`exp2_scenario_analysis/raw_search/`](exp2_scenario_analysis/raw_search/).

**Main observations.**

- **Success and energy are fixed over P3's optimal set** in all 8,193 comparable scenarios. The energy
  minimization removes every energy-consuming loop that makes P2's energy unbounded (95.9% of scenarios).
- **Expected actions and recharges stay open:** they are unbounded in 80.5% of scenarios, always and only because
  recharging at a full charger costs no energy. P3 is bounded in every metric in 19.6%.
- **Energy saved against the policy the P2 planner returns:** 40.2% of scenarios (38.0% materially), by a median
  of 14.3% (up to 56.8%). In the other 59.8%, P2's policy is already energy-optimal. Success never changes.
- **Experiment 3.** P3_loop has the same success and energy as P3_minA, with 9 more actions in expectation.
  P3_minA is the same policy as P2_minE in four missions (identical episodes). In M4 it is a tie variant with the
  same exact metrics.
- **The planner's policy** is one optimal vertex. In M2 and M4 it includes an optional zero-energy recharge (3.5
  and 4.25 expected actions instead of the minimum 3 and 4), because P3 has no criterion below energy.

### How to reproduce

```
python scripts/explore_policy_sets.py --planner P3 --workers 22     # Experiment 2, raw search (about 9 min)
python scripts/prepare_montecarlo.py --planner P3                  # Experiment 3: select, extract, verify
python scripts/theory_reports.py --planner P3                      # Experiments 1 and 2, reports
python scripts/verify_uncertain_sets.py                            # independent check of the uncertain sets
python scripts/run_montecarlo.py --planner P3 --episodes 1000 --seed 0
python scripts/finalize_montecarlo.py --planner P3 --source evaluations/planners/P3/exp3_montecarlo
```

Experiment 1 cross-checks its ranges against the scenario search and the Monte Carlo theory files, so it runs after
both.

## Implementation checks

These are sanity checks on the implementation, not experiments.

**Planner, every comparable scenario** (8,193; the P3 plan is solved from each initial state):

- The normalized policy is deterministic on every occupied state (0 scenarios with a split state).
- The complete policy uses only A2 actions and terminates from every nonterminal state.
- Its exact success probability equals V2 at every state.
- Its exact expected energy equals the LP optimum and does not exceed that of P2's returned policy.
- The LP optimum equals P2's minimum energy, which is computed independently over P2's optimal set.
- **Independent optimality check.** P3's LP optimum agrees with the minimum energy over the occupancy measures
  of all terminating policies with success ≥ V2(x₀) − 1e-9. This LP allows every action and uses neither A2 nor
  value iteration. The two agree within |λ|·1e-9, where λ is the dual of the success row, in 8,193 of 8,193
  scenarios. The largest difference is 1.2e-6, which is exactly the value of the slack.
- The identities of P3's set hold: success fixed and equal to V2, energy fixed and finite, minimum energy equal to
  the face LP and to the planner's LP and policy energy, discounted value ≤ success. No scenario raised an error.

**Certification and the 2 uncertain sets.** The certification criterion is unchanged: every excluded action must
have a reduced cost above 1,000 times the tolerance. 8,191 of 8,193 sets meet it. The other two each have one
excluded action with a reported reduced cost of 5.0e-5 or 8.0e-5:

- `F(at_C & F(at_E & F at_CH))` from (F, 100): move(CH2) at (G, 82).
- `F(at_F & F(at_E & F at_CH))` from (CH, 50): move(G) at (F, 78), second DFA state.

`scripts/verify_uncertain_sets.py` checks them independently. It forces flow through the action (δ = 0.1 to 1e-4
and the largest feasible flow), normalizes the LP solution, and evaluates the policy exactly. The energy rises
linearly at 6 and 71.8 units per unit of flow, and success stays at V2. Both actions are therefore correctly
excluded, and the reported reduced costs are artifacts of a degenerate dual. The two sets are exact. They remain
marked as not certified (`P3_certified = False`) because the criterion was not relaxed. No uncertainty remains
about these sets (`exp2_scenario_analysis/uncertain_sets.csv`).

**Against `master`** (the terminal-value P3, which used a success-constrained LP):

- All 8,820 scenario statuses are identical.
- In all 8,193 comparable scenarios, P3's success, energy, action and recharge bounds are identical, and the
  discounted bounds are the old ones divided by γ. The same 6,591 scenarios have unbounded actions, and the same
  2 sets are uncertain.
- Experiment 3: every exact value of P3_minA and P3_loop equals `master`'s. The Monte Carlo means are identical,
  except for M4's P3_minA (46.18 against 46.23), which is a different tie variant with the same exact metrics.

**Experiment 3.**

- The selected policies attain P3's defining values (V2 and the minimum energy) and use only actions of P3's
  set.
- P3_loop takes more actions than P3_minA, at the same energy.
- Where P3_minA is the same policy as P2_minE (M1, M2, M3, M5), the 1,000 simulated episodes are identical to
  P2_minE's.
- In M2 and M4 the loop's full charger lies off P3_minA's route. P3_minA is therefore completed on the states it
  never reaches with a terminating policy of P3's mask, so the loop has an exit. This does not change P3_minA on
  any state it reaches, and the result is verified by value.

**Tests.** `tests/test_reachability_energy_planning.py` covers:

- probability before energy, and energy before action count;
- zero-cost recharges: never looping forever, and used when needed;
- a brute-force comparison over every deterministic policy;
- the guarantees on `four_rooms`;
- policy recovery by normalization;
- the earlier slack-extraction regression.
