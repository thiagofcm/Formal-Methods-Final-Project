# M2: `F at_A` from E

Environment: `environment.yaml` (copy of `configs/grid_onediag.yaml`), undiscounted (γ = 1); discounted metric reported at γ = 0.95. Initial batteries: 100 (folders b100). Monte Carlo: 1000 episodes per distinct policy, results in `b100/results/`, plots in `b100/plots/`, overview in `../RESULTS.md`.

## Purpose

P3 removes the 45-unit routes and the charger round trips that P2 allows: energy is fixed at 24 (the P2 planner returns E > C > B > A, 45).

## Navigation behaviour

E > CH > B > A (8 + 8 + 8 = 24). The LP vertex recharges at CH when it arrives with 90 (a zero-energy recharge that leaves the energy unchanged): 3.5 expected actions, 0.5 recharges, against P3's minimum of 3 actions.

## Selected policies

Deterministic boundary policies are stored in the `robot-env/product-policy` format (`robot_env/policies/deterministic.py`); randomized ones in `robot-env/stochastic-product-policy` (`robot_env/policies/stochastic.py`). Identical policies (same action distribution on every reachable state) are stored and evaluated once; the others point to them (`same_as`).

- **P3_minA**: P3 set: minimum expected actions (fewest expected actions)
- **P3_loop**: P3 set: P3_minA diverted into a zero-energy loop (recharging at a full charger), repeated w.p. 1 - eps = 0.9 per visit (same success and energy, more actions; a representative of the unbounded part of the set, not a bound)

P(T>1000) is the exact probability that an episode is still running after 1000 actions (it will be reported as truncated, not as a failure).

## Condition b100: initial state <(E, 100), q0>

Start (E, 100).

### Optimal policy-set ranges (exact)

| Metric | P3 |
|---|---|
| Success probability | 1 |
| Discounted value | (0, 0.9025] |
| Expected energy | 24 |
| Expected actions | [3, ∞) |
| Expected recharges | [0, ∞) |

### Selected policies (exact metrics)

| Policy | Set | ε | Success | Discounted | Energy | Actions | Recharges | P(T>1000) | Members of | Evaluated as | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P3_minA | P3 |  | 1 | 0.9025 | 24 | 3 | 0 | 0 | P3 | own run | same policy as P2_minE |
| P3_loop | P3 | 0.1 | 1 | 0.6224 | 24 | 12 | 9 | 2.2e-46 | P3 | own run |  |

**P3_loop: constructed.** A zero-energy end component exists and the loop policy was built (1 zero-energy end component(s) of 1 in P3's set).
**Coincidences.** P3_minA = P2_minE: True; P3_minA = planner policy: False (same action distribution on every state reached from x₀).

### Routes

**P3_minA**

- p = 1: `E > CH > B > A [OK]`

**P3_loop** (eps = 0.1): divert w.p. 1-eps (else follow the base policy): recharge at <(CH, 90), q0>, recharge at <(CH, 94), q0>; at <(CH, 100), q0> recharge again w.p. 1-eps (zero energy, same state), else follow the base policy

## Layout

```
mission.json        mission, initial conditions, discount, environment hash, product DFA
environment.yaml    environment configuration used
bXXX/theory/        ranges.md/.csv (P3 ranges), selected_policies.csv, routes.md, loop_status.json
bXXX/policies/      saved policies (one JSON per evaluated policy)
bXXX/results/       Monte Carlo results (empty)
bXXX/plots/         plots (empty)
```
