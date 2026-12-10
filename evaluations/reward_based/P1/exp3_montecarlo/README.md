# Monte Carlo experiments (P1, reward-based formulation): grid_onediag.yaml, γ = 0.95

Policies selected, extracted and verified; Monte Carlo completed (1,000 episodes per distinct policy): see `RESULTS.md` and `summary.csv`.
Action limit 1000. Reward R = 1 on entering the accepting set (accepting DFA state, no physical failure), zero terminal values: discounted return γ^(n−1) for a success after n actions.

Experiment id = `<mission>-<condition>-<policy>`, e.g. `M1-b100-P1_maxE`. `experiments.csv` lists every selected policy role with its exact metrics, set memberships, truncation probability and the experiment it is evaluated in (`same_as` for duplicates).

| Mission | Formula | Start | Condition | Selected roles | Distinct policies to evaluate | Folder |
|---|---|---|---|---|---|---|
| M1 | `F at_CH2` | CH | b100 | 2 | 1 | [M1_reach-CH2_from-CH](M1_reach-CH2_from-CH/README.md) |
| M2 | `F at_A` | E | b100 | 2 | 2 | [M2_reach-A_from-E](M2_reach-A_from-E/README.md) |
| M3 | `F at_F` | B | b050 | 2 | 2 | [M3_reach-F_from-B](M3_reach-F_from-B/README.md) |
| M4 | `F at_CH2` | A | b100 | 2 | 2 | [M4_reach-CH2_from-A](M4_reach-CH2_from-A/README.md) |
| M5 | `F(at_A & F at_CH)` | CH2 | b025 | 2 | 2 | [M5_A-then-CH_from-CH2](M5_A-then-CH_from-CH2/README.md) |

Total: 10 policy selections, 9 distinct policies to evaluate.

## Selections per mission

Each cell: exact expected energy / expected actions of the selection; `run` = evaluated in its own run, `= X` = identical to selection X (evaluated once, reported under both).

| Mission | P1_minE | P1_maxE |
|---|---|---|
| M1-b100 | 17.55 / 1 (run) | 17.55 / 1 (= P1_minE) |
| M2-b100 | 24 / 3 (run) | 45 / 3 (run) |
| M3-b050 | 43.5 / 3.5 (run) | 45 / 3.5 (run) |
| M4-b100 | 33.07 / 3 (run) | 53.44 / 3 (run) |
| M5-b025 | 46.34 / 5.85 (run) | 87.08 / 5.85 (run) |

## Policy roles

- **P1_minE**: P1 set: minimum expected energy (fewest expected actions among those)
- **P1_maxE**: P1 set: maximum expected energy (fewest expected actions among those)

Every policy was verified to belong to its set twice: by its support (only optimal actions of the set's pruned mask on the states it reaches, terminating with probability 1) and by its exact values (it attains the set's defining optimal values). `members_of` lists every set the policy belongs to.
