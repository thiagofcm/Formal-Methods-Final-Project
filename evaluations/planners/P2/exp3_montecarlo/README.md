# Monte Carlo experiments (P2, reward-based formulation): grid_onediag.yaml, γ = 1 (discounted metric at γ = 0.95)

Policies selected, extracted and verified; Monte Carlo completed (1,000 episodes per distinct policy): see `RESULTS.md` and `summary.csv`.
Action limit 1000. Reward R = 1 on entering the accepting set (accepting DFA state, no physical failure), zero terminal values: discounted return γ^(n−1) for a success after n actions.

Experiment id = `<mission>-<condition>-<policy>`, e.g. `M1-b100-P2_cycle`. `experiments.csv` lists every selected policy role with its exact metrics, set memberships, truncation probability and the experiment it is evaluated in (`same_as` for duplicates).

| Mission | Formula | Start | Condition | Selected roles | Distinct policies to evaluate | Folder |
|---|---|---|---|---|---|---|
| M1 | `F at_CH2` | CH | b100 | 2 | 2 | [M1_reach-CH2_from-CH](M1_reach-CH2_from-CH/README.md) |
| M2 | `F at_A` | E | b100 | 2 | 2 | [M2_reach-A_from-E](M2_reach-A_from-E/README.md) |
| M3 | `F at_F` | B | b050 | 2 | 2 | [M3_reach-F_from-B](M3_reach-F_from-B/README.md) |
| M4 | `F at_CH2` | A | b100 | 2 | 2 | [M4_reach-CH2_from-A](M4_reach-CH2_from-A/README.md) |
| M5 | `F(at_A & F at_CH)` | CH2 | b025 | 2 | 2 | [M5_A-then-CH_from-CH2](M5_A-then-CH_from-CH2/README.md) |

Total: 10 policy selections, 10 distinct policies to evaluate.

## Selections per mission

Each cell: exact expected energy / expected actions of the selection; `run` = evaluated in its own run, `= X` = identical to selection X (evaluated once, reported under both).

| Mission | P2_minE | P2_cycle |
|---|---|---|
| M1-b100 | 30 / 2 (run) | 174 / 29 (run) |
| M2-b100 | 24 / 3 (run) | 153.6 / 28.2 (run) |
| M3-b050 | 42 / 4 (run) | 186 / 31 (run) |
| M4-b100 | 46 / 4 (run) | 402.4 / 29.2 (run) |
| M5-b025 | 62 / 7 (run) | 458 / 34 (run) |

## Policy roles

- **P2_minE**: P2 set: minimum expected energy (fewest expected actions among those)
- **P2_cycle**: P2 set: P2_minE diverted into an energy-consuming charger cycle, left w.p. eps = 0.1 per visit (terminates almost surely; a representative of the unbounded part of the set, not a bound)

Every policy was verified to belong to its set twice: by its support (only optimal actions of the set's pruned mask on the states it reaches, terminating with probability 1) and by its exact values (it attains the set's defining optimal values). `members_of` lists every set the policy belongs to.

## P2_cycle availability

`cycle_status.csv` records, per condition, whether P2_cycle was built, distinguishing the two reasons it may be missing:

- `constructed`: an energy-consuming end component exists and the cycle policy was built.
- `none_theoretical`: P2's set has no energy-consuming end component: no policy of the set can exploit a cycle.
- `construction_failed`: an energy-consuming end component exists, but the current construction (full charger -> neighbour -> charger -> recharge, entered from the P2_minE route) finds none.

| Mission | Condition | Status | Energy-consuming end components | Cycle |
|---|---|---|---|---|
| M1 | b100 | constructed | 1 | at <(CH, 100), q0> take move(B) w.p. 1-eps, then move(CH) / recharge back to CH (expected cycle energy 16), else follow the base policy |
| M2 | b100 | constructed | 1 | divert w.p. 1-eps (else follow the base policy): recharge at <(CH, 90), q0>, recharge at <(CH, 94), q0>; at <(CH, 100), q0> take move(E) w.p. 1-eps, then move(CH) / recharge back to CH (expected cycle energy 16), else follow the base policy |
| M3 | b050 | constructed | 1 | at <(CH, 100), q0> take move(B) w.p. 1-eps, then move(CH) / recharge back to CH (expected cycle energy 16), else follow the base policy |
| M4 | b100 | constructed | 1 | divert w.p. 1-eps (else follow the base policy): recharge at <(CH, 80), q0>, recharge at <(CH, 84), q0>, recharge at <(CH, 88), q0>; at <(CH, 100), q0> take move(D) w.p. 1-eps, then move(CH) / recharge back to CH (expected cycle energy 44), else follow the base policy |
| M5 | b025 | constructed | 2 | at <(CH2, 100), q0> take move(E) w.p. 1-eps, then move(CH2) / recharge back to CH2 (expected cycle energy 44), else follow the base policy |
