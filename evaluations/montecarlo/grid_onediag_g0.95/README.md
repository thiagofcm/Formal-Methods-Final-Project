# Monte Carlo experiments: grid_onediag.yaml, γ = 0.95

Policies selected, extracted and verified; Monte Carlo completed (1,000 episodes per distinct policy): see `RESULTS.md` and `summary.csv`.
Action limit 1000; exit probability of the loop policies ε = 0.1.

Experiment id = `<mission>-<condition>-<policy>`, e.g. `M1-b100-P2_cycle`. `experiments.csv` lists every selected policy role with its exact metrics, set memberships, truncation probability and the experiment it is evaluated in (`same_as` for duplicates).

| Mission | Formula | Start | Condition | Selected roles | Distinct policies to evaluate | Folder |
|---|---|---|---|---|---|---|
| M1 | `F at_CH2` | CH | b100 | 8 | 4 | [M1_reach-CH2_from-CH](M1_reach-CH2_from-CH/README.md) |
| M2 | `F at_A` | E | b100 | 8 | 4 | [M2_reach-A_from-E](M2_reach-A_from-E/README.md) |
| M3 | `F at_F` | B | b050 | 8 | 5 | [M3_reach-F_from-B](M3_reach-F_from-B/README.md) |
| M4 | `F at_CH2` | A | b100 | 8 | 5 | [M4_reach-CH2_from-A](M4_reach-CH2_from-A/README.md) |
| M5 | `F(at_A & F at_CH)` | CH2 | b025 | 8 | 5 | [M5_A-then-CH_from-CH2](M5_A-then-CH_from-CH2/README.md) |

Total: 40 policy selections, 23 distinct policies to evaluate.

## Selections per mission

Each cell: exact expected energy / expected actions of the selection; `run` = evaluated in its own run, `= X` = identical to selection X (evaluated once, reported under both).

| Mission | P1_minE | P1_maxE | P2_minE | P2_cycle | P3_minA | P3_loop | P4_minA | P4_maxA |
|---|---|---|---|---|---|---|---|---|
| M1-b100 | 17.55 / 1 (run) | 17.55 / 1 (= P1_minE) | 30 / 2 (run) | 174 / 29 (run) | 30 / 2 (= P2_minE) | 30 / 11 (run) | 17.55 / 1 (= P1_minE) | 17.55 / 1 (= P1_minE) |
| M2-b100 | 24 / 3 (run) | 45 / 3 (run) | 24 / 3 (= P1_minE) | 153.6 / 28.2 (run) | 24 / 3 (= P1_minE) | 24 / 12 (run) | 24 / 3 (= P1_minE) | 24 / 3 (= P1_minE) |
| M3-b050 | 43.5 / 3.5 (run) | 45 / 3.5 (run) | 42 / 4 (run) | 186 / 31 (run) | 42 / 4 (= P2_minE) | 42 / 13 (run) | 43.5 / 3.5 (= P1_minE) | 43.5 / 3.5 (= P1_minE) |
| M4-b100 | 33.07 / 3 (run) | 53.44 / 3 (run) | 46 / 4 (run) | 402.4 / 29.2 (run) | 46 / 4 (= P2_minE) | 46 / 13 (run) | 33.07 / 3 (= P1_minE) | 33.07 / 3 (= P1_minE) |
| M5-b025 | 46.34 / 5.85 (run) | 87.08 / 5.85 (run) | 62 / 7 (run) | 458 / 34 (run) | 62 / 7 (= P2_minE) | 62 / 16 (run) | 46.34 / 5.85 (= P1_minE) | 46.34 / 5.85 (= P1_minE) |

## Policy roles

- **P1_minE**: P1 set: minimum expected energy; taken as P4_minA, since P1's minimum-energy policies are exactly P4's set
- **P1_maxE**: P1 set: maximum expected energy (fewest expected actions among those)
- **P2_minE**: P2 set: minimum expected energy; taken as P3_minA, since P2's minimum-energy policies are exactly P3's set
- **P2_cycle**: P2 set: P2_minE + an energy-consuming charger cycle, left w.p. eps = 0.1 per visit
- **P3_minA**: P3 set: minimum expected actions
- **P3_loop**: P3 set: P3_minA + the free recharge self-loop at a full charger, left w.p. eps = 0.1 per visit
- **P4_minA**: P4 set: minimum expected actions
- **P4_maxA**: P4 set: maximum expected actions

Every policy was verified to belong to its set twice: by its support (only optimal actions of the set's pruned mask on the states it reaches, terminating with probability 1) and by its exact values (it attains the set's defining optimal values). `members_of` lists every set the policy belongs to.
