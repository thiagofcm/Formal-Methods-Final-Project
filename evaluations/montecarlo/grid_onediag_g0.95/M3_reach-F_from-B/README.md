# M3: `F at_F` from B

Environment: `environment.yaml` (copy of `configs/grid_onediag.yaml`), discount γ = 0.95. Initial batteries: 50 (folders b050). Monte Carlo: 1000 episodes per distinct policy, results in `b050/results/`, plots in `b050/plots/`, overview in `../RESULTS.md`.

## Purpose

At battery 50 the volatile corridor D-F (5 w.p. 0.8, 40 w.p. 0.2) forces planning around a recharge. P3 (minimum energy over success-optimal policies, 4 actions) and P4 (minimum energy over discount-optimal policies, 3.5 actions) choose different policies although both have success 1: P3 trades arrival time for energy (42 vs 43.5).

## Navigation behaviour

P2_minE = P3_minA always recharges at CH: B > CH +R > D > F (42). P1_minE = P4 recharges only when the first corridor costs 10: B > CH > G > F or B > CH +R > D > F (43.5). P1_maxE takes G > F on both branches (45). P2_cycle repeats CH > B > CH + recharge after the recharge at CH; P3_loop repeats the free recharge there.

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

## Condition b050: initial state <(B, 50), q0>

Start (B, 50).

### Optimal policy-set ranges (exact)

| Metric | P1 | P2 | P3 | P4 |
|---|---|---|---|---|
| Success probability | 1 | 1 | 1 | 1 |
| Discounted reachability | 0.8359 | (0, 0.8359] | (0, 0.8145] | 0.8359 |
| Expected energy | [43.5, 45] | [42, ∞) | 42 | 43.5 |
| Expected actions | 3.5 | [3.5, ∞) | [4, ∞) | 3.5 |
| Expected recharges | 0.5 | [0.25, ∞) | [1, ∞) | 0.5 |

### Selected policies (exact metrics)

| Policy | Set | ε | Success | Discounted | Energy | Actions | Recharges | P(T>1000) | Members of | Evaluated as | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P1_minE | P1 |  | 1 | 0.8359 | 43.5 | 3.5 | 0.5 | 0 | P1/P2/P4 | own run | taken as P4_minA (P1's minimum-energy policies = P4's set) |
| P1_maxE | P1 |  | 1 | 0.8359 | 45 | 3.5 | 0.5 | 0 | P1/P2 | own run |  |
| P2_minE | P2 |  | 1 | 0.8145 | 42 | 4 | 1 | 0 | P2/P3 | own run | taken as P3_minA (P2's minimum-energy policies = P3's set) |
| P2_cycle | P2 | 0.1 | 1 | 0.3567 | 186 | 31 | 10 | 5.8e-16 | P2 | own run |  |
| P3_minA | P3 |  | 1 | 0.8145 | 42 | 4 | 1 | 0 | P2/P3 | same run as P2_minE | identical to P2_minE |
| P3_loop | P3 | 0.1 | 1 | 0.5617 | 42 | 13 | 10 | 2.4e-46 | P2/P3 | own run |  |
| P4_minA | P4 |  | 1 | 0.8359 | 43.5 | 3.5 | 0.5 | 0 | P1/P2/P4 | same run as P1_minE | identical to P1_minE |
| P4_maxA | P4 |  | 1 | 0.8359 | 43.5 | 3.5 | 0.5 | 0 | P1/P2/P4 | same run as P1_minE | coincides with P4_minA: expected actions are fixed (3.5) over P4's set |

### Routes

**P1_minE** (= P4_minA, P4_maxA)

- p = 0.5: `B > CH > G > F [OK]`
- p = 0.5: `B > CH +R > D > F [OK]`

**P1_maxE**

- p = 0.5: `B > CH > G > F [OK]`
- p = 0.5: `B > CH +R > G > F [OK]`

**P2_minE** (= P3_minA)

- p = 1: `B > CH +R > D > F [OK]`

**P2_cycle** (eps = 0.1): at <(CH, 100), q0> take move(B) w.p. 1-eps, then move(CH) / recharge back to CH (expected cycle energy 16), else follow the base policy

**P3_loop** (eps = 0.1): at <(CH, 100), q0> recharge again w.p. 1-eps (zero energy, same state), else follow the base policy

## Layout

```
mission.json        mission, initial conditions, discount, environment hash, product DFA
environment.yaml    environment configuration used
bXXX/theory/        ranges.md/.csv (P1-P4 ranges), selected_policies.csv, routes.md
bXXX/policies/      saved policies (one JSON per evaluated policy)
bXXX/results/       Monte Carlo results (empty)
bXXX/plots/         plots (empty)
```
