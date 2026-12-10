# M2: `F at_A` from E

Environment: `environment.yaml` (copy of `configs/grid_onediag.yaml`), discount γ = 0.95. Initial batteries: 100 (folders b100). Monte Carlo: 1000 episodes per distinct policy, results in `b100/results/`, plots in `b100/plots/`, overview in `../RESULTS.md`.

## Purpose

Three routes of equal length: P1, which only rewards arrival time, is indifferent among them, while their energy ranges from 24 to 45.

## Navigation behaviour

Routes from E to A with three moves: E > CH > B > A (8 + 8 + 8 = 24), E > C > B > A (15 + 22 + 8 = 45), E > CH > D > A (8 + 22 + 15 = 45). Success 1 after exactly three moves: discounted value γ² = 0.9025.

## Selected policies

Deterministic boundary policies are stored in the `robot-env/product-policy` format (`robot_env/policies/deterministic.py`); randomized ones in `robot-env/stochastic-product-policy` (`robot_env/policies/stochastic.py`). Identical policies (same action distribution on every reachable state) are stored and evaluated once; the others point to them (`same_as`).

- **P1_minE**: P1 set: minimum expected energy (fewest expected actions among those)
- **P1_maxE**: P1 set: maximum expected energy (fewest expected actions among those)

P(T>1000) is the exact probability that an episode is still running after 1000 actions (it will be reported as truncated, not as a failure).

## Condition b100: initial state <(E, 100), q0>

Start (E, 100).

### Optimal policy-set ranges (exact)

| Metric | P1 |
|---|---|
| Success probability | 1 |
| Discounted value | 0.9025 |
| Expected energy | [24, 45] |
| Expected actions | 3 |
| Expected recharges | 0 |

### Selected policies (exact metrics)

| Policy | Set | ε | Success | Discounted | Energy | Actions | Recharges | P(T>1000) | Members of | Evaluated as | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P1_minE | P1 |  | 1 | 0.9025 | 24 | 3 | 0 | 0 | P1 | own run |  |
| P1_maxE | P1 |  | 1 | 0.9025 | 45 | 3 | 0 | 0 | P1 | own run |  |

### Routes

**P1_minE**

- p = 1: `E > CH > B > A [OK]`

**P1_maxE**

- p = 1: `E > C > B > A [OK]`

## Layout

```
mission.json        mission, initial conditions, discount, environment hash, product DFA
environment.yaml    environment configuration used
bXXX/theory/        ranges.md/.csv (P1 ranges), selected_policies.csv, routes.md
bXXX/policies/      saved policies (one JSON per evaluated policy)
bXXX/results/       Monte Carlo results (empty)
bXXX/plots/         plots (empty)
```
