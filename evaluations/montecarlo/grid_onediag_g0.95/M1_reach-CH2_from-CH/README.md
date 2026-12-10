# M1: `F at_CH2` from CH

Environment: `environment.yaml` (copy of `configs/grid_onediag.yaml`), discount γ = 0.95. Initial batteries: 100 (folders b100). Monte Carlo: 1000 episodes per distinct policy, results in `b100/results/`, plots in `b100/plots/`, overview in `../RESULTS.md`.

## Purpose

Smallest example of the trade-off between discounted reachability (P1) and success probability (P2): one risky shortcut against a two-move detour. Also shows that P3 fixes the expected energy but not the number of actions, because the robot starts on a charger and recharging at full battery is free.

## Navigation behaviour

The diagonal CH-CH2 costs 15 with probability 0.97 and 120 (more than the capacity, so the battery is depleted) with probability 0.03. P1 = P4 takes it: one move, success 0.97. P1's and P4's sets contain a single policy here, so their two boundaries coincide. P2 and P3 avoid the diagonal with CH > E > CH2 or CH > G > CH2 (a cheap corridor plus an expensive one, expected 30). P2_cycle repeats CH > B > CH followed by a recharge (16 energy units per round); P3_loop repeats the zero-energy recharge at (CH, 100).

## Selected policies

Deterministic boundary policies are stored in the `robot-env/product-policy` format (`robot_env/policy.py`); randomized ones in `robot-env/stochastic-product-policy` (`robot_env/stochastic_policy.py`). Identical policies (same action distribution on every reachable state) are stored and evaluated once; the others point to them (`same_as`).

- **P1_minE**: P1 set: minimum expected energy; taken as P4_minA, since P1's minimum-energy policies are exactly P4's set
- **P1_maxE**: P1 set: maximum expected energy (fewest expected actions among those)
- **P2_minE**: P2 set: minimum expected energy; taken as P3_minA, since P2's minimum-energy policies are exactly P3's set
- **P2_cycle**: P2 set: P2_minE + an energy-consuming charger cycle, left w.p. eps = 0.1 per visit
- **P3_minA**: P3 set: minimum expected actions
- **P3_loop**: P3 set: P3_minA + the free recharge self-loop at a full charger, left w.p. eps = 0.1 per visit
- **P4_minA**: P4 set: minimum expected actions
- **P4_maxA**: P4 set: maximum expected actions

Exit probability ε = 0.1; P(T>1000) is the exact probability that an episode is still running after 1000 actions (it will be reported as truncated, not as a failure).

## Condition b100: initial state <(CH, 100), q0>

Start (CH, 100).

### Optimal policy-set ranges (exact)

| Metric | P1 | P2 | P3 | P4 |
|---|---|---|---|---|
| Success probability | 0.97 | 1 | 1 | 0.97 |
| Discounted reachability | 0.9215 | (0, 0.9025] | (0, 0.9025] | 0.9215 |
| Expected energy | 17.55 | [30, ∞) | 30 | 17.55 |
| Expected actions | 1 | [2, ∞) | [2, ∞) | 1 |
| Expected recharges | 0 | [0, ∞) | [0, ∞) | 0 |

### Selected policies (exact metrics)

| Policy | Set | ε | Success | Discounted | Energy | Actions | Recharges | P(T>1000) | Members of | Evaluated as | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P1_minE | P1 |  | 0.97 | 0.9215 | 17.55 | 1 | 0 | 0 | P1/P4 | own run | taken as P4_minA (P1's minimum-energy policies = P4's set) |
| P1_maxE | P1 |  | 0.97 | 0.9215 | 17.55 | 1 | 0 | 0 | P1/P4 | same run as P1_minE | coincides with P1_minE: energy is fixed (17.55) over P1's set |
| P2_minE | P2 |  | 1 | 0.9025 | 30 | 2 | 0 | 0 | P2/P3 | own run | taken as P3_minA (P2's minimum-energy policies = P3's set) |
| P2_cycle | P2 | 0.1 | 1 | 0.3952 | 174 | 29 | 9 | 5.8e-16 | P2 | own run |  |
| P3_minA | P3 |  | 1 | 0.9025 | 30 | 2 | 0 | 0 | P2/P3 | same run as P2_minE | identical to P2_minE |
| P3_loop | P3 | 0.1 | 1 | 0.6224 | 30 | 11 | 9 | 1.9e-46 | P2/P3 | own run |  |
| P4_minA | P4 |  | 0.97 | 0.9215 | 17.55 | 1 | 0 | 0 | P1/P4 | same run as P1_minE | identical to P1_minE |
| P4_maxA | P4 |  | 0.97 | 0.9215 | 17.55 | 1 | 0 | 0 | P1/P4 | same run as P1_minE | coincides with P4_minA: expected actions are fixed (1) over P4's set |

### Routes

**P1_minE** (= P1_maxE, P4_minA, P4_maxA)

- p = 0.97: `CH > CH2 [OK]`
- p = 0.03: `CH > CH2 [FAIL(battery)]`

**P2_minE** (= P3_minA)

- p = 1: `CH > E > CH2 [OK]`

**P2_cycle** (eps = 0.1): at <(CH, 100), q0> take move(B) w.p. 1-eps, then move(CH) / recharge back to CH (expected cycle energy 16), else follow the base policy

**P3_loop** (eps = 0.1): at <(CH, 100), q0> recharge again w.p. 1-eps (zero energy, same state), else follow the base policy

## Layout

```
mission.json        mission, initial conditions, discount, environment hash, product DFA
environment.yaml    environment configuration used
bXXX/theory/        ranges.md/.csv (P1-P4 ranges), selected_policies.csv, routes.md
bXXX/policies/      saved policies (one JSON per evaluated policy)
bXXX/results/       Monte Carlo results (empty)
bXXX/plots/         plots (empty)
```
