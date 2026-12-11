# M2: `F at_A` from E

Environment: `environment.yaml` (copy of `configs/grid_onediag.yaml`), discount γ = 0.95. Initial batteries: 100 (folders b100). Monte Carlo: 1000 episodes per distinct policy, results in `b100/results/`, plots in `b100/plots/`, overview in `../RESULTS.md`.

## Purpose

Three equally fast routes: P1 is indifferent among them, P4 takes the cheapest. This is the one mission where the policy the P1 planner returns is not energy-optimal.

## Navigation behaviour

E > CH > B > A (8 + 8 + 8 = 24, three moves, success 1). The P1 planner returns E > C > B > A (45): P4 saves 21 energy units without changing the discounted value.

## Selected policies

Deterministic boundary policies are stored in the `robot-env/product-policy` format (`robot_env/policies/deterministic.py`); randomized ones in `robot-env/stochastic-product-policy` (`robot_env/policies/stochastic.py`). Identical policies (same action distribution on every reachable state) are stored and evaluated once; the others point to them (`same_as`).

- **P4_minA**: P4 set: minimum expected actions (fewest expected actions)
- **P4_maxA**: P4 set: maximum expected actions (fewest expected actions among those)

P(T>1000) is the exact probability that an episode is still running after 1000 actions (it will be reported as truncated, not as a failure).

## Condition b100: initial state <(E, 100), q0>

Start (E, 100).

### Optimal policy-set ranges (exact)

| Metric | P4 |
|---|---|
| Success probability | 1 |
| Discounted value | 0.9025 |
| Expected energy | 24 |
| Expected actions | 3 |
| Expected recharges | 0 |

### Selected policies (exact metrics)

| Policy | Set | ε | Success | Discounted | Energy | Actions | Recharges | P(T>1000) | Members of | Evaluated as | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P4_minA | P4 |  | 1 | 0.9025 | 24 | 3 | 0 | 0 | P4 | own run | same policy as P1_minE |
| P4_maxA | P4 |  | 1 | 0.9025 | 24 | 3 | 0 | 0 | P4 | same run as P4_minA | coincides with P4_minA: expected actions are fixed (3) over P4's set; same policy as P1_minE |

**Coincidences.** P4_minA = P4_maxA; P4_minA = P1_minE; P4_maxA = P1_minE; P4_minA = planner_policy; P4_maxA = planner_policy (same action distribution on every state reached from x₀).

### Routes

**P4_minA** (= P4_maxA)

- p = 1: `E > CH > B > A [OK]`

## Layout

```
mission.json        mission, initial conditions, discount, environment hash, product DFA
environment.yaml    environment configuration used
bXXX/theory/        ranges.md/.csv (P4 ranges), selected_policies.csv, routes.md, coincidences.json
bXXX/policies/      saved policies (one JSON per evaluated policy)
bXXX/results/       Monte Carlo results (empty)
bXXX/plots/         plots (empty)
```
