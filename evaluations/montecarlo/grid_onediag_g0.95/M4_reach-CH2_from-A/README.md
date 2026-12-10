# M4: `F at_CH2` from A

Environment: `environment.yaml` (copy of `configs/grid_onediag.yaml`), discount γ = 0.95. Initial batteries: 100 (folders b100). Monte Carlo: 1000 episodes per distinct policy, results in `b100/results/`, plots in `b100/plots/`, overview in `../RESULTS.md`.

## Purpose

All four objectives differ with a single target. P1 risks the diagonal (success 0.97) and is indifferent between a cheap and an expensive approach to it (33.07 vs 53.44); P4 keeps the cheap one. P2 and P3 add one move to avoid the diagonal (success 1, energy 46); P2 also admits unbounded energy, P3 only unbounded actions and recharges.

## Navigation behaviour

P1_minE = P4_minA: A > B > CH > CH2. P1_maxE: A > D > CH > CH2 (21 more corridor energy, slightly offset because the 3% diagonal failure then drains a lower battery: 53.44 - 33.07 = 21 - 0.03 * 21). P2_minE = P3_minA: A > B > CH, then CH > G > CH2 or CH > E > CH2 (both 8 + 22 in some order), depending on the battery after the first two moves. The families divert at CH by recharging (w.p. 1-eps); P2_cycle repeats CH > D > CH + recharge (44 per round: the cheaper neighbours B, E and G are on the base or exit route), P3_loop repeats the free recharge.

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

## Condition b100: initial state <(A, 100), q0>

Start (A, 100).

### Optimal policy-set ranges (exact)

| Metric | P1 | P2 | P3 | P4 |
|---|---|---|---|---|
| Success probability | 0.97 | 1 | 1 | 0.97 |
| Discounted reachability | 0.8317 | (0, 0.8145] | (0, 0.8145] | 0.8317 |
| Expected energy | [33.07, 53.44] | [46, ∞) | 46 | 33.07 |
| Expected actions | 3 | [4, ∞) | [4, ∞) | 3 |
| Expected recharges | 0 | [0, ∞) | [0, ∞) | 0 |

### Selected policies (exact metrics)

| Policy | Set | ε | Success | Discounted | Energy | Actions | Recharges | P(T>1000) | Members of | Evaluated as | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P1_minE | P1 |  | 0.97 | 0.8317 | 33.07 | 3 | 0 | 0 | P1/P4 | own run | taken as P4_minA (P1's minimum-energy policies = P4's set) |
| P1_maxE | P1 |  | 0.97 | 0.8317 | 53.44 | 3 | 0 | 0 | P1 | own run |  |
| P2_minE | P2 |  | 1 | 0.8145 | 46 | 4 | 0 | 0 | P2/P3 | own run | taken as P3_minA (P2's minimum-energy policies = P3's set) |
| P2_cycle | P2 | 0.1 | 1 | 0.3864 | 402.4 | 29.2 | 9 | 5.8e-16 | P2 | own run |  |
| P3_minA | P3 |  | 1 | 0.8145 | 46 | 4 | 0 | 0 | P2/P3 | same run as P2_minE | identical to P2_minE |
| P3_loop | P3 | 0.1 | 1 | 0.5617 | 46 | 13 | 9 | 2.4e-46 | P2/P3 | own run |  |
| P4_minA | P4 |  | 0.97 | 0.8317 | 33.07 | 3 | 0 | 0 | P1/P4 | same run as P1_minE | identical to P1_minE |
| P4_maxA | P4 |  | 0.97 | 0.8317 | 33.07 | 3 | 0 | 0 | P1/P4 | same run as P1_minE | coincides with P4_minA: expected actions are fixed (3) over P4's set |

### Routes

**P1_minE** (= P4_minA, P4_maxA)

- p = 0.97: `A > B > CH > CH2 [OK]`
- p = 0.03: `A > B > CH > CH2 [FAIL(battery)]`

**P1_maxE**

- p = 0.97: `A > D > CH > CH2 [OK]`
- p = 0.03: `A > D > CH > CH2 [FAIL(battery)]`

**P2_minE** (= P3_minA)

- p = 0.75: `A > B > CH > G > CH2 [OK]`
- p = 0.25: `A > B > CH > E > CH2 [OK]`

**P2_cycle** (eps = 0.1): divert w.p. 1-eps (else follow the base policy): recharge at <(CH, 80), q0>, recharge at <(CH, 84), q0>, recharge at <(CH, 88), q0>; at <(CH, 100), q0> take move(D) w.p. 1-eps, then move(CH) / recharge back to CH (expected cycle energy 44), else follow the base policy

**P3_loop** (eps = 0.1): divert w.p. 1-eps (else follow the base policy): recharge at <(CH, 80), q0>, recharge at <(CH, 84), q0>, recharge at <(CH, 88), q0>; at <(CH, 100), q0> recharge again w.p. 1-eps (zero energy, same state), else follow the base policy

## Layout

```
mission.json        mission, initial conditions, discount, environment hash, product DFA
environment.yaml    environment configuration used
bXXX/theory/        ranges.md/.csv (P1-P4 ranges), selected_policies.csv, routes.md
bXXX/policies/      saved policies (one JSON per evaluated policy)
bXXX/results/       Monte Carlo results (empty)
bXXX/plots/         plots (empty)
```
