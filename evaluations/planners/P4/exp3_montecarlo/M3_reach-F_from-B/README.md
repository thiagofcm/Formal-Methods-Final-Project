# M3: `F at_F` from B

Environment: `environment.yaml` (copy of `configs/grid_onediag.yaml`), discount γ = 0.95. Initial batteries: 50 (folders b050). Monte Carlo: 1000 episodes per distinct policy, results in `b050/results/`, plots in `b050/plots/`, overview in `../RESULTS.md`.

## Purpose

At battery 50, P4 keeps P1's minimum-energy plan around the volatile corridor D–F.

## Navigation behaviour

B > CH > G > F, recharging at CH first only when the first corridor costs 10 (then B > CH +R > D > F): energy 43.5, 3.5 expected actions, 0.5 recharges. The P1 planner returns a policy with the same energy.

## Selected policies

Deterministic boundary policies are stored in the `robot-env/product-policy` format (`robot_env/policies/deterministic.py`); randomized ones in `robot-env/stochastic-product-policy` (`robot_env/policies/stochastic.py`). Identical policies (same action distribution on every reachable state) are stored and evaluated once; the others point to them (`same_as`).

- **P4_minA**: P4 set: minimum expected actions (fewest expected actions)
- **P4_maxA**: P4 set: maximum expected actions (fewest expected actions among those)

P(T>1000) is the exact probability that an episode is still running after 1000 actions (it will be reported as truncated, not as a failure).

## Condition b050: initial state <(B, 50), q0>

Start (B, 50).

### Optimal policy-set ranges (exact)

| Metric | P4 |
|---|---|
| Success probability | 1 |
| Discounted value | 0.8799 |
| Expected energy | 43.5 |
| Expected actions | 3.5 |
| Expected recharges | 0.5 |

### Selected policies (exact metrics)

| Policy | Set | ε | Success | Discounted | Energy | Actions | Recharges | P(T>1000) | Members of | Evaluated as | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P4_minA | P4 |  | 1 | 0.8799 | 43.5 | 3.5 | 0.5 | 0 | P4 | own run | same policy as P1_minE |
| P4_maxA | P4 |  | 1 | 0.8799 | 43.5 | 3.5 | 0.5 | 0 | P4 | same run as P4_minA | coincides with P4_minA: expected actions are fixed (3.5) over P4's set; same policy as P1_minE |

**Coincidences.** P4_minA = P4_maxA; P4_minA = P1_minE; P4_maxA = P1_minE; P4_minA = planner_policy; P4_maxA = planner_policy (same action distribution on every state reached from x₀).

### Routes

**P4_minA** (= P4_maxA)

- p = 0.5: `B > CH > G > F [OK]`
- p = 0.5: `B > CH +R > D > F [OK]`

## Layout

```
mission.json        mission, initial conditions, discount, environment hash, product DFA
environment.yaml    environment configuration used
bXXX/theory/        ranges.md/.csv (P4 ranges), selected_policies.csv, routes.md, coincidences.json
bXXX/policies/      saved policies (one JSON per evaluated policy)
bXXX/results/       Monte Carlo results (empty)
bXXX/plots/         plots (empty)
```
