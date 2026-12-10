# M3: `F at_F` from B

Environment: `environment.yaml` (copy of `configs/grid_onediag.yaml`), undiscounted (γ = 1); discounted metric reported at γ = 0.95. Initial batteries: 50 (folders b050). Monte Carlo: 1000 episodes per distinct policy, results in `b050/results/`, plots in `b050/plots/`, overview in `../RESULTS.md`.

## Purpose

At battery 50 the volatile corridor D–F (5 w.p. 0.8, 40 w.p. 0.2) can deplete the battery; P2's minimum-energy policies need more actions than its minimum-action ones (a trade-off inside P2's set).

## Navigation behaviour

Minimum energy (42, 4 actions, 1 recharge): B > CH +R > D > F, always recharging before the volatile corridor. Fewest expected actions (3.5): recharge at CH only when B–CH cost 10, otherwise CH > G > F (energy 43.5).

## Selected policies

Deterministic boundary policies are stored in the `robot-env/product-policy` format (`robot_env/policies/deterministic.py`); randomized ones in `robot-env/stochastic-product-policy` (`robot_env/policies/stochastic.py`). Identical policies (same action distribution on every reachable state) are stored and evaluated once; the others point to them (`same_as`).

- **P2_minE**: P2 set: minimum expected energy (fewest expected actions among those)
- **P2_cycle**: P2 set: P2_minE diverted into an energy-consuming charger cycle, left w.p. eps = 0.1 per visit (terminates almost surely; a representative of the unbounded part of the set, not a bound)

P(T>1000) is the exact probability that an episode is still running after 1000 actions (it will be reported as truncated, not as a failure).

## Condition b050: initial state <(B, 50), q0>

Start (B, 50).

### Optimal policy-set ranges (exact)

| Metric | P2 |
|---|---|
| Success probability | 1 |
| Discounted value | (0, 0.8799] |
| Expected energy | [42, ∞) |
| Expected actions | [3.5, ∞) |
| Expected recharges | [0.25, ∞) |

### Selected policies (exact metrics)

| Policy | Set | ε | Success | Discounted | Energy | Actions | Recharges | P(T>1000) | Members of | Evaluated as | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P2_minE | P2 |  | 1 | 0.8574 | 42 | 4 | 1 | 0 | P2 | own run |  |
| P2_cycle | P2 | 0.1 | 1 | 0.3754 | 186 | 31 | 10 | 5.8e-16 | P2 | own run |  |

**P2_cycle: constructed.** An energy-consuming end component exists and the cycle policy was built (1 energy-consuming end component(s) of 1 in P2's set).

### Routes

**P2_minE**

- p = 1: `B > CH +R > D > F [OK]`

**P2_cycle** (eps = 0.1): at <(CH, 100), q0> take move(B) w.p. 1-eps, then move(CH) / recharge back to CH (expected cycle energy 16), else follow the base policy

## Layout

```
mission.json        mission, initial conditions, discount, environment hash, product DFA
environment.yaml    environment configuration used
bXXX/theory/        ranges.md/.csv (P2 ranges), selected_policies.csv, routes.md, cycle_status.json
bXXX/policies/      saved policies (one JSON per evaluated policy)
bXXX/results/       Monte Carlo results (empty)
bXXX/plots/         plots (empty)
```
