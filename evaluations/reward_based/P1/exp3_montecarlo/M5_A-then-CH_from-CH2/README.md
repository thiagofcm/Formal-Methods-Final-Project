# M5: `F(at_A & F at_CH)` from CH2

Environment: `environment.yaml` (copy of `configs/grid_onediag.yaml`), discount γ = 0.95. Initial batteries: 25 (folders b025). Monte Carlo: 1000 episodes per distinct policy, results in `b025/results/`, plots in `b025/plots/`, overview in `../RESULTS.md`.

## Purpose

Two targets (visit A, then come back to CH) with a necessary recharge at low battery. P1 takes the diagonal and recharges at CH after it, so its recharge count (0.97) depends on the diagonal's outcome; P1's routes to A differ by 41 energy units.

## Navigation behaviour

Minimum energy: CH2 > CH (diagonal) +R > B > A > B > CH. Maximum energy: CH2 > CH +R > D > A > D > CH (via the expensive corridors).

## Selected policies

Deterministic boundary policies are stored in the `robot-env/product-policy` format (`robot_env/policies/deterministic.py`); randomized ones in `robot-env/stochastic-product-policy` (`robot_env/policies/stochastic.py`). Identical policies (same action distribution on every reachable state) are stored and evaluated once; the others point to them (`same_as`).

- **P1_minE**: P1 set: minimum expected energy (fewest expected actions among those)
- **P1_maxE**: P1 set: maximum expected energy (fewest expected actions among those)

P(T>1000) is the exact probability that an episode is still running after 1000 actions (it will be reported as truncated, not as a failure).

## Condition b025: initial state <(CH2, 25), q0>

Start (CH2, 25).

### Optimal policy-set ranges (exact)

| Metric | P1 |
|---|---|
| Success probability | 0.97 |
| Discounted value | 0.7506 |
| Expected energy | [46.34, 87.08] |
| Expected actions | [5.85, 5.88] |
| Expected recharges | [0.97, 1] |

### Selected policies (exact metrics)

| Policy | Set | ε | Success | Discounted | Energy | Actions | Recharges | P(T>1000) | Members of | Evaluated as | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P1_minE | P1 |  | 0.97 | 0.7506 | 46.34 | 5.85 | 0.97 | 0 | P1 | own run |  |
| P1_maxE | P1 |  | 0.97 | 0.7506 | 87.08 | 5.85 | 0.97 | 0 | P1 | own run |  |

### Routes

**P1_minE**

- p = 0.97: `CH2 > CH +R > B > A > B > CH [OK]`
- p = 0.03: `CH2 > CH [FAIL(battery)]`

**P1_maxE**

- p = 0.97: `CH2 > CH +R > D > A > D > CH [OK]`
- p = 0.03: `CH2 > CH [FAIL(battery)]`

## Layout

```
mission.json        mission, initial conditions, discount, environment hash, product DFA
environment.yaml    environment configuration used
bXXX/theory/        ranges.md/.csv (P1 ranges), selected_policies.csv, routes.md
bXXX/policies/      saved policies (one JSON per evaluated policy)
bXXX/results/       Monte Carlo results (empty)
bXXX/plots/         plots (empty)
```
