# M4: `F at_CH2` from A

Environment: `environment.yaml` (copy of `configs/grid_onediag.yaml`), undiscounted (γ = 1); discounted metric reported at γ = 0.95. Initial batteries: 100 (folders b100). Monte Carlo: 1000 episodes per distinct policy, results in `b100/results/`, plots in `b100/plots/`, overview in `../RESULTS.md`.

## Purpose

P2 avoids the risky diagonal that P1 takes: success rises from 0.97 to 1 at the price of one more move and more energy (P2's minimum 46 against P1's 33.07–53.44).

## Navigation behaviour

Minimum energy: A > B > CH > G > CH2 or A > B > CH > E > CH2 (8 + 8 + 22 + 8 = 46, four moves). Charger round trips are also optimal: unbounded energy, actions and recharges.

## Selected policies

Deterministic boundary policies are stored in the `robot-env/product-policy` format (`robot_env/policies/deterministic.py`); randomized ones in `robot-env/stochastic-product-policy` (`robot_env/policies/stochastic.py`). Identical policies (same action distribution on every reachable state) are stored and evaluated once; the others point to them (`same_as`).

- **P2_minE**: P2 set: minimum expected energy (fewest expected actions among those)
- **P2_cycle**: P2 set: P2_minE diverted into an energy-consuming charger cycle, left w.p. eps = 0.1 per visit (terminates almost surely; a representative of the unbounded part of the set, not a bound)

P(T>1000) is the exact probability that an episode is still running after 1000 actions (it will be reported as truncated, not as a failure).

## Condition b100: initial state <(A, 100), q0>

Start (A, 100).

### Optimal policy-set ranges (exact)

| Metric | P2 |
|---|---|
| Success probability | 1 |
| Discounted value | (0, 0.8574] |
| Expected energy | [46, ∞) |
| Expected actions | [4, ∞) |
| Expected recharges | [0, ∞) |

### Selected policies (exact metrics)

| Policy | Set | ε | Success | Discounted | Energy | Actions | Recharges | P(T>1000) | Members of | Evaluated as | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P2_minE | P2 |  | 1 | 0.8574 | 46 | 4 | 0 | 0 | P2 | own run |  |
| P2_cycle | P2 | 0.1 | 1 | 0.4067 | 402.4 | 29.2 | 9 | 5.8e-16 | P2 | own run |  |

**P2_cycle: constructed.** An energy-consuming end component exists and the cycle policy was built (1 energy-consuming end component(s) of 1 in P2's set).

### Routes

**P2_minE**

- p = 0.75: `A > B > CH > G > CH2 [OK]`
- p = 0.25: `A > B > CH > E > CH2 [OK]`

**P2_cycle** (eps = 0.1): divert w.p. 1-eps (else follow the base policy): recharge at <(CH, 80), q0>, recharge at <(CH, 84), q0>, recharge at <(CH, 88), q0>; at <(CH, 100), q0> take move(D) w.p. 1-eps, then move(CH) / recharge back to CH (expected cycle energy 44), else follow the base policy

## Layout

```
mission.json        mission, initial conditions, discount, environment hash, product DFA
environment.yaml    environment configuration used
bXXX/theory/        ranges.md/.csv (P2 ranges), selected_policies.csv, routes.md, cycle_status.json
bXXX/policies/      saved policies (one JSON per evaluated policy)
bXXX/results/       Monte Carlo results (empty)
bXXX/plots/         plots (empty)
```
