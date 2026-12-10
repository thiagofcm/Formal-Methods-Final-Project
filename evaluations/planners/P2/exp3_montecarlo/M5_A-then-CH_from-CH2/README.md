# M5: `F(at_A & F at_CH)` from CH2

Environment: `environment.yaml` (copy of `configs/grid_onediag.yaml`), undiscounted (γ = 1); discounted metric reported at γ = 0.95. Initial batteries: 25 (folders b025). Monte Carlo: 1000 episodes per distinct policy, results in `b025/results/`, plots in `b025/plots/`, overview in `../RESULTS.md`.

## Purpose

Two targets with a necessary recharge at low battery: P2 recharges at CH2 and avoids the diagonal, so it always recharges once and succeeds with probability 1 (P1: 0.97).

## Navigation behaviour

Minimum energy (62, 7 actions, 1 recharge): CH2 +R > G > CH > B > A > B > CH. Two end components (round trips before and after visiting A) make energy, actions and recharges unbounded.

## Selected policies

Deterministic boundary policies are stored in the `robot-env/product-policy` format (`robot_env/policies/deterministic.py`); randomized ones in `robot-env/stochastic-product-policy` (`robot_env/policies/stochastic.py`). Identical policies (same action distribution on every reachable state) are stored and evaluated once; the others point to them (`same_as`).

- **P2_minE**: P2 set: minimum expected energy (fewest expected actions among those)
- **P2_cycle**: P2 set: P2_minE diverted into an energy-consuming charger cycle, left w.p. eps = 0.1 per visit (terminates almost surely; a representative of the unbounded part of the set, not a bound)

P(T>1000) is the exact probability that an episode is still running after 1000 actions (it will be reported as truncated, not as a failure).

## Condition b025: initial state <(CH2, 25), q0>

Start (CH2, 25).

### Optimal policy-set ranges (exact)

| Metric | P2 |
|---|---|
| Success probability | 1 |
| Discounted value | (0, 0.7351] |
| Expected energy | [62, ∞) |
| Expected actions | [7, ∞) |
| Expected recharges | [1, ∞) |

### Selected policies (exact metrics)

| Policy | Set | ε | Success | Discounted | Energy | Actions | Recharges | P(T>1000) | Members of | Evaluated as | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P2_minE | P2 |  | 1 | 0.7351 | 62 | 7 | 1 | 0 | P2 | own run |  |
| P2_cycle | P2 | 0.1 | 1 | 0.3219 | 458 | 34 | 10 | 6.4e-16 | P2 | own run |  |

**P2_cycle: constructed.** An energy-consuming end component exists and the cycle policy was built (2 energy-consuming end component(s) of 2 in P2's set).

### Routes

**P2_minE**

- p = 1: `CH2 +R > G > CH > B > A > B > CH [OK]`

**P2_cycle** (eps = 0.1): at <(CH2, 100), q0> take move(E) w.p. 1-eps, then move(CH2) / recharge back to CH2 (expected cycle energy 44), else follow the base policy

## Layout

```
mission.json        mission, initial conditions, discount, environment hash, product DFA
environment.yaml    environment configuration used
bXXX/theory/        ranges.md/.csv (P2 ranges), selected_policies.csv, routes.md, cycle_status.json
bXXX/policies/      saved policies (one JSON per evaluated policy)
bXXX/results/       Monte Carlo results (empty)
bXXX/plots/         plots (empty)
```
