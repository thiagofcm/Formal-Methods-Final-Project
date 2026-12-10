# M5: `F(at_A & F at_CH)` from CH2

Environment: `environment.yaml` (copy of `configs/grid_onediag.yaml`), discount γ = 0.95. Initial batteries: 25 (folders b025). Monte Carlo: 1000 episodes per distinct policy, results in `b025/results/`, plots in `b025/plots/`, overview in `../RESULTS.md`.

## Purpose

A two-target mission (visit A, then come back to CH) with a necessary recharge at low battery. P1 takes the diagonal and recharges at CH after it, so its recharge count (0.97) depends on the diagonal's outcome; P1's routes to A differ by 41 energy units. P2/P3 recharge first and take the long, safe way around.

## Navigation behaviour

P1_minE = P4_minA: CH2 > CH (diagonal) +R > B > A > B > CH. P1_maxE: CH2 > CH +R > D > A > D > CH (via the expensive corridors). P2_minE = P3_minA: CH2 +R > G > CH > B > A > B > CH (62). P2_cycle repeats CH2 > E > CH2 + recharge (44 per round; G is on the base route); P3_loop repeats the free recharge at (CH2, 100) after the first recharge.

## Selected policies

Deterministic boundary policies are stored in the `robot-env/product-policy` format (`robot_env/policy.py`); randomized ones in `robot-env/stochastic-product-policy` (`robot_env/stochastic_policy.py`). Identical policies (same action distribution on every reachable state) are stored and evaluated once; the others point to them (`same_as`).

- **P1_minE**: P1 set: minimum expected energy; taken as P4_minA, since P1's minimum-energy policies are exactly P4's set
- **P1_maxE**: P1 set: maximum expected energy (fewest expected actions among those)
- **P2_minE**: P2 set: minimum expected energy; taken as P3_minA, since P2's minimum-energy policies are exactly P3's set
- **P2_cycle**: P2 set: P2_minE + an energy-consuming charger cycle, left w.p. eps = 0.1 per visit
- **P3_minA**: P3 set: minimum expected actions
- **P3_loop**: P3 set: P3_minA + the free recharge self-loop at a full charger, left w.p. eps = 0.1 per visit
- **P4_minA**: P4 set: minimum expected actions
- **P4_maxA**: P4 set: maximum expected actions

Exit probability ε = 0.1; P(T>1000) is the exact probability that an episode is still running after 1000 actions (it will be reported as truncated, not as a failure).

## Condition b025: initial state <(CH2, 25), q0>

Start (CH2, 25).

### Optimal policy-set ranges (exact)

| Metric | P1 | P2 | P3 | P4 |
|---|---|---|---|---|
| Success probability | 0.97 | 1 | 1 | 0.97 |
| Discounted reachability | 0.713 | (0, 0.6983] | (0, 0.6983] | 0.713 |
| Expected energy | [46.34, 87.08] | [62, ∞) | 62 | 46.34 |
| Expected actions | [5.85, 5.88] | [7, ∞) | [7, ∞) | 5.85 |
| Expected recharges | [0.97, 1] | [1, ∞) | [1, ∞) | 0.97 |

### Selected policies (exact metrics)

| Policy | Set | ε | Success | Discounted | Energy | Actions | Recharges | P(T>1000) | Members of | Evaluated as | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P1_minE | P1 |  | 0.97 | 0.713 | 46.34 | 5.85 | 0.97 | 0 | P1/P4 | own run | taken as P4_minA (P1's minimum-energy policies = P4's set) |
| P1_maxE | P1 |  | 0.97 | 0.713 | 87.08 | 5.85 | 0.97 | 0 | P1 | own run |  |
| P2_minE | P2 |  | 1 | 0.6983 | 62 | 7 | 1 | 0 | P2/P3 | own run | taken as P3_minA (P2's minimum-energy policies = P3's set) |
| P2_cycle | P2 | 0.1 | 1 | 0.3058 | 458 | 34 | 10 | 6.4e-16 | P2 | own run |  |
| P3_minA | P3 |  | 1 | 0.6983 | 62 | 7 | 1 | 0 | P2/P3 | same run as P2_minE | identical to P2_minE |
| P3_loop | P3 | 0.1 | 1 | 0.4816 | 62 | 16 | 10 | 3.3e-46 | P2/P3 | own run |  |
| P4_minA | P4 |  | 0.97 | 0.713 | 46.34 | 5.85 | 0.97 | 0 | P1/P4 | same run as P1_minE | identical to P1_minE |
| P4_maxA | P4 |  | 0.97 | 0.713 | 46.34 | 5.85 | 0.97 | 0 | P1/P4 | same run as P1_minE | coincides with P4_minA: expected actions are fixed (5.85) over P4's set |

### Routes

**P1_minE** (= P4_minA, P4_maxA)

- p = 0.97: `CH2 > CH +R > B > A > B > CH [OK]`
- p = 0.03: `CH2 > CH [FAIL(battery)]`

**P1_maxE**

- p = 0.97: `CH2 > CH +R > D > A > D > CH [OK]`
- p = 0.03: `CH2 > CH [FAIL(battery)]`

**P2_minE** (= P3_minA)

- p = 1: `CH2 +R > G > CH > B > A > B > CH [OK]`

**P2_cycle** (eps = 0.1): at <(CH2, 100), q0> take move(E) w.p. 1-eps, then move(CH2) / recharge back to CH2 (expected cycle energy 44), else follow the base policy

**P3_loop** (eps = 0.1): at <(CH2, 100), q0> recharge again w.p. 1-eps (zero energy, same state), else follow the base policy

## Layout

```
mission.json        mission, initial conditions, discount, environment hash, product DFA
environment.yaml    environment configuration used
bXXX/theory/        ranges.md/.csv (P1-P4 ranges), selected_policies.csv, routes.md
bXXX/policies/      saved policies (one JSON per evaluated policy)
bXXX/results/       Monte Carlo results (empty)
bXXX/plots/         plots (empty)
```
