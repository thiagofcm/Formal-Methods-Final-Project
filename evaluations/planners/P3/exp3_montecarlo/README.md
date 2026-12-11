# Monte Carlo experiments (P3, reward-based formulation): grid_onediag.yaml, γ = 1 (discounted metric at γ = 0.95)

Policies selected, extracted and verified; Monte Carlo completed (1,000 episodes per distinct policy): see `RESULTS.md` and `summary.csv`.
Action limit 1000. Reward R = 1 on entering the accepting set (accepting DFA state, no physical failure), zero terminal values: discounted return γ^(n−1) for a success after n actions.

Experiment id = `<mission>-<condition>-<policy>`, e.g. `M1-b100-P3_loop`. `experiments.csv` lists every selected policy role with its exact metrics, set memberships, truncation probability and the experiment it is evaluated in (`same_as` for duplicates).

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

| Mission | P3_minA | P3_loop |
|---|---|---|
| M1-b100 | 30 / 2 (run) | 30 / 11 (run) |
| M2-b100 | 24 / 3 (run) | 24 / 12 (run) |
| M3-b050 | 42 / 4 (run) | 42 / 13 (run) |
| M4-b100 | 46 / 4 (run) | 46 / 13 (run) |
| M5-b025 | 62 / 7 (run) | 62 / 16 (run) |

## Policy roles

- **P3_minA**: P3 set: minimum expected actions (fewest expected actions)
- **P3_loop**: P3 set: P3_minA diverted into a zero-energy loop (recharging at a full charger), repeated w.p. 1 - eps = 0.9 per visit (same success and energy, more actions; a representative of the unbounded part of the set, not a bound)

Every policy was verified to belong to its set twice: by its support (only optimal actions of the set's pruned mask on the states it reaches, terminating with probability 1) and by its exact values (it attains the set's defining optimal values). `members_of` lists every set the policy belongs to.

## P3_loop availability and coincidences

`loop_status.csv` records, per condition, whether P3_loop was built, distinguishing the two reasons it may be missing, and whether P3_minA is the same policy (same action distribution on every state reached from x₀) as P2_minE (P2's minimum-energy selection, fewest actions among those) and as the P3 planner's own policy (the normalized optimal occupation measure from x₀).

- `constructed`: a zero-energy end component exists and the loop policy was built.
- `none_theoretical`: P3's set has no zero-energy end component: every P3 policy has the same expected actions as far as loops are concerned, and no loop policy exists.
- `construction_failed`: a zero-energy end component exists, but the current construction (recharge self-loop at a full charger, entered surely from the P3_minA route) finds none.

| Mission | Condition | Status | Zero-energy end components | P3_minA = P2_minE | P3_minA = planner policy | Loop |
|---|---|---|---|---|---|---|
| M1 | b100 | constructed | 1 | True | False | at <(CH, 100), q0> recharge again w.p. 1-eps (zero energy, same state), else follow the base policy |
| M2 | b100 | constructed | 1 | True | False | divert w.p. 1-eps (else follow the base policy): recharge at <(CH, 90), q0>, recharge at <(CH, 94), q0>; at <(CH, 100), q0> recharge again w.p. 1-eps (zero energy, same state), else follow the base policy |
| M3 | b050 | constructed | 1 | True | True | at <(CH, 100), q0> recharge again w.p. 1-eps (zero energy, same state), else follow the base policy |
| M4 | b100 | constructed | 1 | False | False | divert w.p. 1-eps (else follow the base policy): recharge at <(CH, 80), q0>, recharge at <(CH, 84), q0>, recharge at <(CH, 88), q0>; at <(CH, 100), q0> recharge again w.p. 1-eps (zero energy, same state), else follow the base policy |
| M5 | b025 | constructed | 2 | True | True | at <(CH2, 100), q0> recharge again w.p. 1-eps (zero energy, same state), else follow the base policy |
