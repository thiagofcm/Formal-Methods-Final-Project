# M1: `F at_CH2` from CH

Environment: `environment.yaml` (copy of `configs/grid_onediag.yaml`), undiscounted (γ = 1); discounted metric reported at γ = 0.95. Initial batteries: 100 (folders b100). Monte Carlo: 1000 episodes per distinct policy, results in `b100/results/`, plots in `b100/plots/`, overview in `../RESULTS.md`.

## Purpose

P3 keeps P2's safe detour around the risky diagonal (success 1) and its minimum energy; the P2 planner's policy already has it.

## Navigation behaviour

CH > G > CH2 (22 + 8 = 30, two moves, success 1). Recharging at the full charger CH before leaving is a zero-energy loop, so actions and recharges stay unbounded over P3's set; the planner never takes it.

## Selected policies

Deterministic boundary policies are stored in the `robot-env/product-policy` format (`robot_env/policies/deterministic.py`); randomized ones in `robot-env/stochastic-product-policy` (`robot_env/policies/stochastic.py`). Identical policies (same action distribution on every reachable state) are stored and evaluated once; the others point to them (`same_as`).

- **P3_minA**: P3 set: minimum expected actions (fewest expected actions)
- **P3_loop**: P3 set: P3_minA diverted into a zero-energy loop (recharging at a full charger), repeated w.p. 1 - eps = 0.9 per visit (same success and energy, more actions; a representative of the unbounded part of the set, not a bound)

P(T>1000) is the exact probability that an episode is still running after 1000 actions (it will be reported as truncated, not as a failure).

## Condition b100: initial state <(CH, 100), q0>

Start (CH, 100).

### Optimal policy-set ranges (exact)

| Metric | P3 |
|---|---|
| Success probability | 1 |
| Discounted value | (0, 0.95] |
| Expected energy | 30 |
| Expected actions | [2, ∞) |
| Expected recharges | [0, ∞) |

### Selected policies (exact metrics)

| Policy | Set | ε | Success | Discounted | Energy | Actions | Recharges | P(T>1000) | Members of | Evaluated as | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P3_minA | P3 |  | 1 | 0.95 | 30 | 2 | 0 | 0 | P3 | own run | same policy as P2_minE |
| P3_loop | P3 | 0.1 | 1 | 0.6552 | 30 | 11 | 9 | 1.9e-46 | P3 | own run |  |

**P3_loop: constructed.** A zero-energy end component exists and the loop policy was built (1 zero-energy end component(s) of 1 in P3's set).
**Coincidences.** P3_minA = P2_minE: True; P3_minA = planner policy: False (same action distribution on every state reached from x₀).

### Routes

**P3_minA**

- p = 1: `CH > E > CH2 [OK]`

**P3_loop** (eps = 0.1): at <(CH, 100), q0> recharge again w.p. 1-eps (zero energy, same state), else follow the base policy

## Layout

```
mission.json        mission, initial conditions, discount, environment hash, product DFA
environment.yaml    environment configuration used
bXXX/theory/        ranges.md/.csv (P3 ranges), selected_policies.csv, routes.md, loop_status.json
bXXX/policies/      saved policies (one JSON per evaluated policy)
bXXX/results/       Monte Carlo results (empty)
bXXX/plots/         plots (empty)
```
