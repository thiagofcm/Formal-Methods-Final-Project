# M5: `F(at_A & F at_CH)` from CH2

Environment: `environment.yaml` (copy of `configs/grid_onediag.yaml`), discount γ = 0.95. Initial batteries: 25 (folders b025). Monte Carlo: 1000 episodes per distinct policy, results in `b025/results/`, plots in `b025/plots/`, overview in `../RESULTS.md`.

## Purpose

Two targets with a necessary recharge: P4 keeps the diagonal and the cheap corridors to A, 41 energy units below P1's most expensive optimal policy.

## Navigation behaviour

CH2 > CH (diagonal) +R > B > A > B > CH: energy 46.34, 5.85 expected actions, 0.97 recharges. The P1 planner returns a policy with the same energy.

## Selected policies

Deterministic boundary policies are stored in the `robot-env/product-policy` format (`robot_env/policies/deterministic.py`); randomized ones in `robot-env/stochastic-product-policy` (`robot_env/policies/stochastic.py`). Identical policies (same action distribution on every reachable state) are stored and evaluated once; the others point to them (`same_as`).

- **P4_minA**: P4 set: minimum expected actions (fewest expected actions)
- **P4_maxA**: P4 set: maximum expected actions (fewest expected actions among those)

P(T>1000) is the exact probability that an episode is still running after 1000 actions (it will be reported as truncated, not as a failure).

## Condition b025: initial state <(CH2, 25), q0>

Start (CH2, 25).

### Optimal policy-set ranges (exact)

| Metric | P4 |
|---|---|
| Success probability | 0.97 |
| Discounted value | 0.7506 |
| Expected energy | 46.34 |
| Expected actions | 5.85 |
| Expected recharges | 0.97 |

### Selected policies (exact metrics)

| Policy | Set | ε | Success | Discounted | Energy | Actions | Recharges | P(T>1000) | Members of | Evaluated as | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P4_minA | P4 |  | 0.97 | 0.7506 | 46.34 | 5.85 | 0.97 | 0 | P4 | own run | same policy as P1_minE |
| P4_maxA | P4 |  | 0.97 | 0.7506 | 46.34 | 5.85 | 0.97 | 0 | P4 | same run as P4_minA | coincides with P4_minA: expected actions are fixed (5.85) over P4's set; same policy as P1_minE |

**Coincidences.** P4_minA = P4_maxA; P4_minA = P1_minE; P4_maxA = P1_minE; P4_minA = planner_policy; P4_maxA = planner_policy (same action distribution on every state reached from x₀).

### Routes

**P4_minA** (= P4_maxA)

- p = 0.97: `CH2 > CH +R > B > A > B > CH [OK]`
- p = 0.03: `CH2 > CH [FAIL(battery)]`

## Layout

```
mission.json        mission, initial conditions, discount, environment hash, product DFA
environment.yaml    environment configuration used
bXXX/theory/        ranges.md/.csv (P4 ranges), selected_policies.csv, routes.md, coincidences.json
bXXX/policies/      saved policies (one JSON per evaluated policy)
bXXX/results/       Monte Carlo results (empty)
bXXX/plots/         plots (empty)
```
