# M4: `F at_CH2` from A

Environment: `environment.yaml` (copy of `configs/grid_onediag.yaml`), discount γ = 0.95. Initial batteries: 100 (folders b100). Monte Carlo: 1000 episodes per distinct policy, results in `b100/results/`, plots in `b100/plots/`, overview in `../RESULTS.md`.

## Purpose

P1 takes the risky diagonal (success 0.97) and is indifferent between a cheap and an expensive approach to it (33.07 vs 53.44).

## Navigation behaviour

Minimum energy: A > B > CH > CH2. Maximum energy: A > D > CH > CH2 (21 more corridor energy, slightly offset because the 3% diagonal failure then drains a lower battery: 53.44 − 33.07 = 21 − 0.03 × 21).

## Selected policies

Deterministic boundary policies are stored in the `robot-env/product-policy` format (`robot_env/policies/deterministic.py`); randomized ones in `robot-env/stochastic-product-policy` (`robot_env/policies/stochastic.py`). Identical policies (same action distribution on every reachable state) are stored and evaluated once; the others point to them (`same_as`).

- **P1_minE**: P1 set: minimum expected energy (fewest expected actions among those)
- **P1_maxE**: P1 set: maximum expected energy (fewest expected actions among those)

P(T>1000) is the exact probability that an episode is still running after 1000 actions (it will be reported as truncated, not as a failure).

## Condition b100: initial state <(A, 100), q0>

Start (A, 100).

### Optimal policy-set ranges (exact)

| Metric | P1 |
|---|---|
| Success probability | 0.97 |
| Discounted value | 0.8754 |
| Expected energy | [33.07, 53.44] |
| Expected actions | 3 |
| Expected recharges | 0 |

### Selected policies (exact metrics)

| Policy | Set | ε | Success | Discounted | Energy | Actions | Recharges | P(T>1000) | Members of | Evaluated as | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P1_minE | P1 |  | 0.97 | 0.8754 | 33.07 | 3 | 0 | 0 | P1 | own run |  |
| P1_maxE | P1 |  | 0.97 | 0.8754 | 53.44 | 3 | 0 | 0 | P1 | own run |  |

### Routes

**P1_minE**

- p = 0.97: `A > B > CH > CH2 [OK]`
- p = 0.03: `A > B > CH > CH2 [FAIL(battery)]`

**P1_maxE**

- p = 0.97: `A > D > CH > CH2 [OK]`
- p = 0.03: `A > D > CH > CH2 [FAIL(battery)]`

## Layout

```
mission.json        mission, initial conditions, discount, environment hash, product DFA
environment.yaml    environment configuration used
bXXX/theory/        ranges.md/.csv (P1 ranges), selected_policies.csv, routes.md
bXXX/policies/      saved policies (one JSON per evaluated policy)
bXXX/results/       Monte Carlo results (empty)
bXXX/plots/         plots (empty)
```
