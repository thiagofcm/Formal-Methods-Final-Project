# M1: `F at_CH2` from CH

Environment: `environment.yaml` (copy of `configs/grid_onediag.yaml`), discount γ = 0.95. Initial batteries: 100 (folders b100). Monte Carlo: 1000 episodes per distinct policy, results in `b100/results/`, plots in `b100/plots/`, overview in `../RESULTS.md`.

## Purpose

P1's set contains a single policy (the risky diagonal), so P4 coincides with P1: there is no energy to save.

## Navigation behaviour

CH > CH2 by the diagonal (one move, energy 17.55, success 0.97). The P1 planner returns the same policy.

## Selected policies

Deterministic boundary policies are stored in the `robot-env/product-policy` format (`robot_env/policies/deterministic.py`); randomized ones in `robot-env/stochastic-product-policy` (`robot_env/policies/stochastic.py`). Identical policies (same action distribution on every reachable state) are stored and evaluated once; the others point to them (`same_as`).

- **P4_minA**: P4 set: minimum expected actions (fewest expected actions)
- **P4_maxA**: P4 set: maximum expected actions (fewest expected actions among those)

P(T>1000) is the exact probability that an episode is still running after 1000 actions (it will be reported as truncated, not as a failure).

## Condition b100: initial state <(CH, 100), q0>

Start (CH, 100).

### Optimal policy-set ranges (exact)

| Metric | P4 |
|---|---|
| Success probability | 0.97 |
| Discounted value | 0.97 |
| Expected energy | 17.55 |
| Expected actions | 1 |
| Expected recharges | 0 |

### Selected policies (exact metrics)

| Policy | Set | ε | Success | Discounted | Energy | Actions | Recharges | P(T>1000) | Members of | Evaluated as | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P4_minA | P4 |  | 0.97 | 0.97 | 17.55 | 1 | 0 | 0 | P4 | own run | same policy as P1_minE |
| P4_maxA | P4 |  | 0.97 | 0.97 | 17.55 | 1 | 0 | 0 | P4 | same run as P4_minA | coincides with P4_minA: expected actions are fixed (1) over P4's set; same policy as P1_minE |

**Coincidences.** P4_minA = P4_maxA; P4_minA = P1_minE; P4_maxA = P1_minE; P4_minA = planner_policy; P4_maxA = planner_policy (same action distribution on every state reached from x₀).

### Routes

**P4_minA** (= P4_maxA)

- p = 0.97: `CH > CH2 [OK]`
- p = 0.03: `CH > CH2 [FAIL(battery)]`

## Layout

```
mission.json        mission, initial conditions, discount, environment hash, product DFA
environment.yaml    environment configuration used
bXXX/theory/        ranges.md/.csv (P4 ranges), selected_policies.csv, routes.md, coincidences.json
bXXX/policies/      saved policies (one JSON per evaluated policy)
bXXX/results/       Monte Carlo results (empty)
bXXX/plots/         plots (empty)
```
