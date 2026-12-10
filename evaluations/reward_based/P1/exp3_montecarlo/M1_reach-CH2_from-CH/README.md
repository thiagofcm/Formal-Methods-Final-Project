# M1: `F at_CH2` from CH

Environment: `environment.yaml` (copy of `configs/grid_onediag.yaml`), discount γ = 0.95. Initial batteries: 100 (folders b100). Monte Carlo: 1000 episodes per distinct policy, results in `b100/results/`, plots in `b100/plots/`, overview in `../RESULTS.md`.

## Purpose

Smallest example: one risky shortcut. The diagonal CH–CH2 reaches the target in one move, so the discounted value equals the success probability of that move.

## Navigation behaviour

The diagonal CH–CH2 costs 15 with probability 0.97 and 120 (more than the capacity, so the battery is depleted) with probability 0.03. P1's optimal set contains a single policy: take the diagonal (one move, success 0.97, discounted value 0.97 = 0.97 × γ⁰).

## Selected policies

Deterministic boundary policies are stored in the `robot-env/product-policy` format (`robot_env/policies/deterministic.py`); randomized ones in `robot-env/stochastic-product-policy` (`robot_env/policies/stochastic.py`). Identical policies (same action distribution on every reachable state) are stored and evaluated once; the others point to them (`same_as`).

- **P1_minE**: P1 set: minimum expected energy (fewest expected actions among those)
- **P1_maxE**: P1 set: maximum expected energy (fewest expected actions among those)

P(T>1000) is the exact probability that an episode is still running after 1000 actions (it will be reported as truncated, not as a failure).

## Condition b100: initial state <(CH, 100), q0>

Start (CH, 100).

### Optimal policy-set ranges (exact)

| Metric | P1 |
|---|---|
| Success probability | 0.97 |
| Discounted value | 0.97 |
| Expected energy | 17.55 |
| Expected actions | 1 |
| Expected recharges | 0 |

### Selected policies (exact metrics)

| Policy | Set | ε | Success | Discounted | Energy | Actions | Recharges | P(T>1000) | Members of | Evaluated as | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P1_minE | P1 |  | 0.97 | 0.97 | 17.55 | 1 | 0 | 0 | P1 | own run |  |
| P1_maxE | P1 |  | 0.97 | 0.97 | 17.55 | 1 | 0 | 0 | P1 | same run as P1_minE | coincides with P1_minE: energy is fixed (17.55) over P1's set |

### Routes

**P1_minE** (= P1_maxE)

- p = 0.97: `CH > CH2 [OK]`
- p = 0.03: `CH > CH2 [FAIL(battery)]`

## Layout

```
mission.json        mission, initial conditions, discount, environment hash, product DFA
environment.yaml    environment configuration used
bXXX/theory/        ranges.md/.csv (P1 ranges), selected_policies.csv, routes.md
bXXX/policies/      saved policies (one JSON per evaluated policy)
bXXX/results/       Monte Carlo results (empty)
bXXX/plots/         plots (empty)
```
