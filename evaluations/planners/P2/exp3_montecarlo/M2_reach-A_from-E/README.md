# M2: `F at_A` from E

Environment: `environment.yaml` (copy of `configs/grid_onediag.yaml`), undiscounted (γ = 1); discounted metric reported at γ = 0.95. Initial batteries: 100 (folders b100). Monte Carlo: 1000 episodes per distinct policy, results in `b100/results/`, plots in `b100/plots/`, overview in `../RESULTS.md`.

## Purpose

The three equally long routes of P1 are all reachability-optimal too, but P2 is also indifferent to delays, so its set is no longer bounded.

## Navigation behaviour

Minimum energy: E > CH > B > A (8 + 8 + 8 = 24, three moves). The 45-unit routes and policies that repeat round trips through CH (recharging there) are equally optimal: energy, actions and recharges are unbounded.

## Selected policies

Deterministic boundary policies are stored in the `robot-env/product-policy` format (`robot_env/policies/deterministic.py`); randomized ones in `robot-env/stochastic-product-policy` (`robot_env/policies/stochastic.py`). Identical policies (same action distribution on every reachable state) are stored and evaluated once; the others point to them (`same_as`).

- **P2_minE**: P2 set: minimum expected energy (fewest expected actions among those)
- **P2_cycle**: P2 set: P2_minE diverted into an energy-consuming charger cycle, left w.p. eps = 0.1 per visit (terminates almost surely; a representative of the unbounded part of the set, not a bound)

P(T>1000) is the exact probability that an episode is still running after 1000 actions (it will be reported as truncated, not as a failure).

## Condition b100: initial state <(E, 100), q0>

Start (E, 100).

### Optimal policy-set ranges (exact)

| Metric | P2 |
|---|---|
| Success probability | 1 |
| Discounted value | (0, 0.9025] |
| Expected energy | [24, ∞) |
| Expected actions | [3, ∞) |
| Expected recharges | [0, ∞) |

### Selected policies (exact metrics)

| Policy | Set | ε | Success | Discounted | Energy | Actions | Recharges | P(T>1000) | Members of | Evaluated as | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P2_minE | P2 |  | 1 | 0.9025 | 24 | 3 | 0 | 0 | P2 | own run |  |
| P2_cycle | P2 | 0.1 | 1 | 0.4282 | 153.6 | 28.2 | 9 | 5.2e-16 | P2 | own run |  |

**P2_cycle: constructed.** An energy-consuming end component exists and the cycle policy was built (1 energy-consuming end component(s) of 1 in P2's set).

### Routes

**P2_minE**

- p = 1: `E > CH > B > A [OK]`

**P2_cycle** (eps = 0.1): divert w.p. 1-eps (else follow the base policy): recharge at <(CH, 90), q0>, recharge at <(CH, 94), q0>; at <(CH, 100), q0> take move(E) w.p. 1-eps, then move(CH) / recharge back to CH (expected cycle energy 16), else follow the base policy

## Layout

```
mission.json        mission, initial conditions, discount, environment hash, product DFA
environment.yaml    environment configuration used
bXXX/theory/        ranges.md/.csv (P2 ranges), selected_policies.csv, routes.md, cycle_status.json
bXXX/policies/      saved policies (one JSON per evaluated policy)
bXXX/results/       Monte Carlo results (empty)
bXXX/plots/         plots (empty)
```
