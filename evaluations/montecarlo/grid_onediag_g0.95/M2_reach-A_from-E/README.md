# M2: `F at_A` from E

Environment: `environment.yaml` (copy of `configs/grid_onediag.yaml`), discount γ = 0.95. Initial batteries: 100 (folders b100). Monte Carlo: 1000 episodes per distinct policy, results in `b100/results/`, plots in `b100/plots/`, overview in `../RESULTS.md`.

## Purpose

Cleanest P1 vs P4 energy saving: three routes of equal length, so P1 (discounted reachability, which depends only on arrival time) is indifferent among them, while energy ranges from 24 to 45. Minimising energy (P4) selects the 24 route, which is also P3's unique minimum-energy route. The route passes a charger, so P3 still admits unbounded actions through the free recharge loop.

## Navigation behaviour

Routes from E to A with three moves: E > CH > B > A (8 + 8 + 8 = 24), E > C > B > A (15 + 22 + 8 = 45), E > CH > D > A (8 + 22 + 15 = 45). P1_maxE takes E > C > B > A; P1_minE = P3_minA = P4_minA take E > CH > B > A. The randomized families divert at CH: recharge there (w.p. 1-eps), then at (CH, 100) either loop (P3: recharge again; P2: CH > E > CH + recharge, 16 per round) or continue to B and A.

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

## Condition b100: initial state <(E, 100), q0>

Start (E, 100).

### Optimal policy-set ranges (exact)

| Metric | P1 | P2 | P3 | P4 |
|---|---|---|---|---|
| Success probability | 1 | 1 | 1 | 1 |
| Discounted reachability | 0.8574 | (0, 0.8574] | (0, 0.8574] | 0.8574 |
| Expected energy | [24, 45] | [24, ∞) | 24 | 24 |
| Expected actions | 3 | [3, ∞) | [3, ∞) | 3 |
| Expected recharges | 0 | [0, ∞) | [0, ∞) | 0 |

### Selected policies (exact metrics)

| Policy | Set | ε | Success | Discounted | Energy | Actions | Recharges | P(T>1000) | Members of | Evaluated as | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P1_minE | P1 |  | 1 | 0.8574 | 24 | 3 | 0 | 0 | P1/P2/P3/P4 | own run | taken as P4_minA (P1's minimum-energy policies = P4's set) |
| P1_maxE | P1 |  | 1 | 0.8574 | 45 | 3 | 0 | 0 | P1/P2 | own run |  |
| P2_minE | P2 |  | 1 | 0.8574 | 24 | 3 | 0 | 0 | P1/P2/P3/P4 | same run as P1_minE | taken as P3_minA (P2's minimum-energy policies = P3's set) |
| P2_cycle | P2 | 0.1 | 1 | 0.4067 | 153.6 | 28.2 | 9 | 5.2e-16 | P2 | own run |  |
| P3_minA | P3 |  | 1 | 0.8574 | 24 | 3 | 0 | 0 | P1/P2/P3/P4 | same run as P1_minE | identical to P1_minE |
| P3_loop | P3 | 0.1 | 1 | 0.5913 | 24 | 12 | 9 | 2.2e-46 | P2/P3 | own run |  |
| P4_minA | P4 |  | 1 | 0.8574 | 24 | 3 | 0 | 0 | P1/P2/P3/P4 | same run as P1_minE | identical to P1_minE |
| P4_maxA | P4 |  | 1 | 0.8574 | 24 | 3 | 0 | 0 | P1/P2/P3/P4 | same run as P1_minE | coincides with P4_minA: expected actions are fixed (3) over P4's set |

### Routes

**P1_minE** (= P2_minE, P3_minA, P4_minA, P4_maxA)

- p = 1: `E > CH > B > A [OK]`

**P1_maxE**

- p = 1: `E > C > B > A [OK]`

**P2_cycle** (eps = 0.1): divert w.p. 1-eps (else follow the base policy): recharge at <(CH, 90), q0>, recharge at <(CH, 94), q0>; at <(CH, 100), q0> take move(E) w.p. 1-eps, then move(CH) / recharge back to CH (expected cycle energy 16), else follow the base policy

**P3_loop** (eps = 0.1): divert w.p. 1-eps (else follow the base policy): recharge at <(CH, 90), q0>, recharge at <(CH, 94), q0>; at <(CH, 100), q0> recharge again w.p. 1-eps (zero energy, same state), else follow the base policy

## Layout

```
mission.json        mission, initial conditions, discount, environment hash, product DFA
environment.yaml    environment configuration used
bXXX/theory/        ranges.md/.csv (P1-P4 ranges), selected_policies.csv, routes.md
bXXX/policies/      saved policies (one JSON per evaluated policy)
bXXX/results/       Monte Carlo results (empty)
bXXX/plots/         plots (empty)
```
