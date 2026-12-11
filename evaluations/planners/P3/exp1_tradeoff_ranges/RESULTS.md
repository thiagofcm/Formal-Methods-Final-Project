# Theoretical trade-off ranges: five selected missions (P3, reward-based formulation)

Exact ranges of the five metrics over P3's full set of optimal stationary (randomized) policies, infinite horizon (`robot_env/analysis/policy_sets.py`, `analyze_optimal_set`). Environment `grid_onediag.yaml`. These are the missions of the Monte Carlo experiments (`evaluations/planners/P3/exp3_montecarlo/`).

**Formulation.** P3 keeps P2's maximum success probability V2 (reward R = 1 on entering the accepting set, zero terminal values, γ = 1) and, among those policies, minimizes the expected total energy from x₀: an LP over the undiscounted occupation measure with flow conservation from x₀, restricted to P2's certified optimal actions A*_u = A2. A finite feasible occupation measure excludes policies that stay forever in a loop, so the LP's feasible points are exactly the reachability-optimal terminating policies. P3's optimal set is the set of the LP's optimal solutions, i.e. P2's minimum-energy policies; the planner's policy is the normalized optimal occupation measure (P2's action on states with zero occupation).

**Discounted value.** Reported with γ = 0.95 for comparison with P1: E[γ^(T−1) 1{success}]. P3 does not optimize it.

**Notation.** A single value: the metric is the same for every optimal policy. `[a, b]`: both bounds attained. `(a, …`: infimum approached but not attained. `…, ∞)`: unbounded (the end components responsible are classified as `energy_cycle`, `zero_energy` or `free_self_loop`).

**Comparison with P2.** `P2 returned` is the energy of the policy the P2 planner returns; `P2 set` is the energy range over P2's whole optimal set. P3's energy equals P2's minimum energy by construction.

**Independent check.** `indep_lp` is the minimum expected energy over the occupancy measures of all terminating policies from x₀ with success ≥ V2(x₀) − 1e-9 (every action allowed; neither V2's action set nor value iteration is used); it must agree with P3's LP within |λ|·1e-9 (λ: the success row's dual).

## M1: `F at_CH2` from (CH, 100)

P3 keeps P2's safe detour around the risky diagonal (success 1) and its minimum energy; the P2 planner's policy already has it.

| Metric | P3 |
|---|---|
| Success probability | 1 |
| Discounted value | (0, 0.95] |
| Expected energy | 30 |
| Expected actions | [2, ∞) |
| Expected recharges | [0, ∞) |

V2(x₀) = 1. Energy: P3 30 (LP 30, independent LP 30); P2 returned 30 (saving 0); P2 set [30, ∞).
End components in P3's set: 1 (1 free_self_loop). Unbounded: expected actions, expected recharges, by recharging at a full charger.
Planner policy (normalized LP vertex, deterministic on all 3 occupied states): energy 30, 2 expected actions, 0 recharges, discounted value 0.95.

*Behaviour.* CH > G > CH2 (22 + 8 = 30, two moves, success 1). Recharging at the full charger CH before leaving is a zero-energy loop, so actions and recharges stay unbounded over P3's set; the planner never takes it.

## M2: `F at_A` from (E, 100)

P3 removes the 45-unit routes and the charger round trips that P2 allows: energy is fixed at 24 (the P2 planner returns E > C > B > A, 45).

| Metric | P3 |
|---|---|
| Success probability | 1 |
| Discounted value | (0, 0.9025] |
| Expected energy | 24 |
| Expected actions | [3, ∞) |
| Expected recharges | [0, ∞) |

V2(x₀) = 1. Energy: P3 24 (LP 24, independent LP 24); P2 returned 45 (saving 21); P2 set [24, ∞).
End components in P3's set: 1 (1 free_self_loop). Unbounded: expected actions, expected recharges, by recharging at a full charger.
Planner policy (normalized LP vertex, deterministic on all 8 occupied states): energy 24, 3.5 expected actions, 0.5 recharges, discounted value 0.8799.

*Behaviour.* E > CH > B > A (8 + 8 + 8 = 24). The LP vertex recharges at CH when it arrives with 90 (a zero-energy recharge that leaves the energy unchanged): 3.5 expected actions, 0.5 recharges, against P3's minimum of 3 actions.

## M3: `F at_F` from (B, 50)

At battery 50 the only minimum-energy way through the volatile corridor D–F recharges first: every P3 policy recharges (P2's returned policy consumes 49).

| Metric | P3 |
|---|---|
| Success probability | 1 |
| Discounted value | (0, 0.8574] |
| Expected energy | 42 |
| Expected actions | [4, ∞) |
| Expected recharges | [1, ∞) |

V2(x₀) = 1. Energy: P3 42 (LP 42, independent LP 42); P2 returned 49 (saving 7); P2 set [42, ∞).
End components in P3's set: 1 (1 free_self_loop). Unbounded: expected actions, expected recharges, by recharging at a full charger.
Planner policy (normalized LP vertex, deterministic on all 6 occupied states): energy 42, 4 expected actions, 1 recharges, discounted value 0.8574.

*Behaviour.* B > CH +R > D > F (energy 42 in expectation, four actions, one recharge, success 1).

## M4: `F at_CH2` from (A, 100)

P3 keeps P2's safe approach (success 1, no diagonal) at its minimum energy, 21 units below the P2 planner's policy.

| Metric | P3 |
|---|---|
| Success probability | 1 |
| Discounted value | (0, 0.8574] |
| Expected energy | 46 |
| Expected actions | [4, ∞) |
| Expected recharges | [0, ∞) |

V2(x₀) = 1. Energy: P3 46 (LP 46, independent LP 46); P2 returned 67 (saving 21); P2 set [46, ∞).
End components in P3's set: 1 (1 free_self_loop). Unbounded: expected actions, expected recharges, by recharging at a full charger.
Planner policy (normalized LP vertex, deterministic on all 13 occupied states): energy 46, 4.25 expected actions, 0.25 recharges, discounted value 0.8467.

*Behaviour.* A > B > CH > G > CH2 or A > B > CH > E > CH2 (46). The LP vertex recharges at CH when it arrives with 88 (zero energy): 4.25 expected actions, 0.25 recharges.

## M5: `F(at_A & F at_CH)` from (CH2, 25)

Two targets with a necessary recharge: P3 recharges once at CH2, avoids the diagonal and consumes 62, 21 units below the P2 planner's policy.

| Metric | P3 |
|---|---|
| Success probability | 1 |
| Discounted value | (0, 0.7351] |
| Expected energy | 62 |
| Expected actions | [7, ∞) |
| Expected recharges | [1, ∞) |

V2(x₀) = 1. Energy: P3 62 (LP 62, independent LP 62); P2 returned 83 (saving 21); P2 set [62, ∞).
End components in P3's set: 2 (2 free_self_loop). Unbounded: expected actions, expected recharges, by recharging at a full charger.
Planner policy (normalized LP vertex, deterministic on all 26 occupied states): energy 62, 7 expected actions, 1 recharges, discounted value 0.7351.

*Behaviour.* CH2 +R > G > CH > B > A > B > CH (62, seven actions, one recharge, success 1).

## Across the five missions

- **Fixed over P3's set in every mission:** success probability, expected energy.
- **Varying:** discounted value in M1, M2, M3, M4, M5; expected actions in M1, M2, M3, M4, M5; expected recharges in M1, M2, M3, M4, M5.
- **Why actions stay unbounded.** Recharging at a full charger consumes no energy and keeps the success probability, so a P3 policy may repeat it any number of times before leaving (an end component of zero energy). Energy-consuming loops (charger round trips), which make P2's energy unbounded, are excluded by the energy minimization.
- **Energy saved against the policy the P2 planner returns:** M1: 0, M2: 21, M3: 7, M4: 21, M5: 21.
- **P2's energy range:** M1: [30, ∞), M2: [24, ∞), M3: [42, ∞), M4: [46, ∞), M5: [62, ∞).

**Numerical certification.** All 5 P3 sets are certified (`certified = True`): the minimum-energy face is separated (excluded actions have reduced cost above 1,000 times the tolerance), on top of P2's certified A2. P3's energy equals the LP optimum, P2's minimum energy and the independent success-constrained LP in every mission. Ranges agree with the Monte Carlo theory files of 5 missions.
