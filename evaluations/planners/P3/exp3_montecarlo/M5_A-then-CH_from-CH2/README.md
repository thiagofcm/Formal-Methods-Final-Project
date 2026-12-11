# M5: `F(at_A & F at_CH)` from CH2

Environment: `environment.yaml` (copy of `configs/grid_onediag.yaml`), undiscounted (γ = 1); discounted metric reported at γ = 0.95. Initial batteries: 25 (folders b025). Monte Carlo: 1000 episodes per distinct policy, results in `b025/results/`, plots in `b025/plots/`, overview in `../RESULTS.md`.

## Purpose

Two targets with a necessary recharge: P3 recharges once at CH2, avoids the diagonal and consumes 62, 21 units below the P2 planner's policy.

## Navigation behaviour

CH2 +R > G > CH > B > A > B > CH (62, seven actions, one recharge, success 1).

## Selected policies

Deterministic boundary policies are stored in the `robot-env/product-policy` format (`robot_env/policies/deterministic.py`); randomized ones in `robot-env/stochastic-product-policy` (`robot_env/policies/stochastic.py`). Identical policies (same action distribution on every reachable state) are stored and evaluated once; the others point to them (`same_as`).

- **P3_minA**: P3 set: minimum expected actions (fewest expected actions)
- **P3_loop**: P3 set: P3_minA diverted into a zero-energy loop (recharging at a full charger), repeated w.p. 1 - eps = 0.9 per visit (same success and energy, more actions; a representative of the unbounded part of the set, not a bound)

P(T>1000) is the exact probability that an episode is still running after 1000 actions (it will be reported as truncated, not as a failure).

## Condition b025: initial state <(CH2, 25), q0>

Start (CH2, 25).

### Optimal policy-set ranges (exact)

| Metric | P3 |
|---|---|
| Success probability | 1 |
| Discounted value | (0, 0.7351] |
| Expected energy | 62 |
| Expected actions | [7, ∞) |
| Expected recharges | [1, ∞) |

### Selected policies (exact metrics)

| Policy | Set | ε | Success | Discounted | Energy | Actions | Recharges | P(T>1000) | Members of | Evaluated as | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P3_minA | P3 |  | 1 | 0.7351 | 62 | 7 | 1 | 0 | P3 | own run | same policy as P2_minE |
| P3_loop | P3 | 0.1 | 1 | 0.507 | 62 | 16 | 10 | 3.3e-46 | P3 | own run |  |

**P3_loop: constructed.** A zero-energy end component exists and the loop policy was built (2 zero-energy end component(s) of 2 in P3's set).
**Coincidences.** P3_minA = P2_minE: True; P3_minA = planner policy: True (same action distribution on every state reached from x₀).

### Routes

**P3_minA**

- p = 1: `CH2 +R > G > CH > B > A > B > CH [OK]`

**P3_loop** (eps = 0.1): at <(CH2, 100), q0> recharge again w.p. 1-eps (zero energy, same state), else follow the base policy

## Layout

```
mission.json        mission, initial conditions, discount, environment hash, product DFA
environment.yaml    environment configuration used
bXXX/theory/        ranges.md/.csv (P3 ranges), selected_policies.csv, routes.md, loop_status.json
bXXX/policies/      saved policies (one JSON per evaluated policy)
bXXX/results/       Monte Carlo results (empty)
bXXX/plots/         plots (empty)
```
