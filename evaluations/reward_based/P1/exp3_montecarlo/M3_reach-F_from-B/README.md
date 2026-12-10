# M3: `F at_F` from B

Environment: `environment.yaml` (copy of `configs/grid_onediag.yaml`), discount γ = 0.95. Initial batteries: 50 (folders b050). Monte Carlo: 1000 episodes per distinct policy, results in `b050/results/`, plots in `b050/plots/`, overview in `../RESULTS.md`.

## Purpose

At battery 50 the volatile corridor D–F (5 w.p. 0.8, 40 w.p. 0.2) makes P1 plan around a recharge whose need depends on the first corridor's cost.

## Navigation behaviour

Minimum energy (43.5): B > CH > G > F, recharging at CH first only when the first corridor costs 10 (then B > CH +R > D > F). Maximum energy (45): G > F on both branches.

## Selected policies

Deterministic boundary policies are stored in the `robot-env/product-policy` format (`robot_env/policies/deterministic.py`); randomized ones in `robot-env/stochastic-product-policy` (`robot_env/policies/stochastic.py`). Identical policies (same action distribution on every reachable state) are stored and evaluated once; the others point to them (`same_as`).

- **P1_minE**: P1 set: minimum expected energy (fewest expected actions among those)
- **P1_maxE**: P1 set: maximum expected energy (fewest expected actions among those)

P(T>1000) is the exact probability that an episode is still running after 1000 actions (it will be reported as truncated, not as a failure).

## Condition b050: initial state <(B, 50), q0>

Start (B, 50).

### Optimal policy-set ranges (exact)

| Metric | P1 |
|---|---|
| Success probability | 1 |
| Discounted value | 0.8799 |
| Expected energy | [43.5, 45] |
| Expected actions | 3.5 |
| Expected recharges | 0.5 |

### Selected policies (exact metrics)

| Policy | Set | ε | Success | Discounted | Energy | Actions | Recharges | P(T>1000) | Members of | Evaluated as | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P1_minE | P1 |  | 1 | 0.8799 | 43.5 | 3.5 | 0.5 | 0 | P1 | own run |  |
| P1_maxE | P1 |  | 1 | 0.8799 | 45 | 3.5 | 0.5 | 0 | P1 | own run |  |

### Routes

**P1_minE**

- p = 0.5: `B > CH > G > F [OK]`
- p = 0.5: `B > CH +R > D > F [OK]`

**P1_maxE**

- p = 0.5: `B > CH > G > F [OK]`
- p = 0.5: `B > CH +R > G > F [OK]`

## Layout

```
mission.json        mission, initial conditions, discount, environment hash, product DFA
environment.yaml    environment configuration used
bXXX/theory/        ranges.md/.csv (P1 ranges), selected_policies.csv, routes.md
bXXX/policies/      saved policies (one JSON per evaluated policy)
bXXX/results/       Monte Carlo results (empty)
bXXX/plots/         plots (empty)
```
