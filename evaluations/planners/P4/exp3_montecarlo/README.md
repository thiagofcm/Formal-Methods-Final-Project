# Monte Carlo experiments (P4, reward-based formulation): grid_onediag.yaml, γ = 0.95

Policies selected, extracted and verified; Monte Carlo completed (1,000 episodes per distinct policy): see `RESULTS.md` and `summary.csv`.
Action limit 1000. Reward R = 1 on entering the accepting set (accepting DFA state, no physical failure), zero terminal values: discounted return γ^(n−1) for a success after n actions.

Experiment id = `<mission>-<condition>-<policy>`, e.g. `M1-b100-P4_maxA`. `experiments.csv` lists every selected policy role with its exact metrics, set memberships, truncation probability and the experiment it is evaluated in (`same_as` for duplicates).

| Mission | Formula | Start | Condition | Selected roles | Distinct policies to evaluate | Folder |
|---|---|---|---|---|---|---|
| M1 | `F at_CH2` | CH | b100 | 2 | 1 | [M1_reach-CH2_from-CH](M1_reach-CH2_from-CH/README.md) |
| M2 | `F at_A` | E | b100 | 2 | 1 | [M2_reach-A_from-E](M2_reach-A_from-E/README.md) |
| M3 | `F at_F` | B | b050 | 2 | 1 | [M3_reach-F_from-B](M3_reach-F_from-B/README.md) |
| M4 | `F at_CH2` | A | b100 | 2 | 1 | [M4_reach-CH2_from-A](M4_reach-CH2_from-A/README.md) |
| M5 | `F(at_A & F at_CH)` | CH2 | b025 | 2 | 1 | [M5_A-then-CH_from-CH2](M5_A-then-CH_from-CH2/README.md) |

Total: 10 policy selections, 5 distinct policies to evaluate.

## Selections per mission

Each cell: exact expected energy / expected actions of the selection; `run` = evaluated in its own run, `= X` = identical to selection X (evaluated once, reported under both).

| Mission | P4_minA | P4_maxA |
|---|---|---|
| M1-b100 | 17.55 / 1 (run) | 17.55 / 1 (= P4_minA) |
| M2-b100 | 24 / 3 (run) | 24 / 3 (= P4_minA) |
| M3-b050 | 43.5 / 3.5 (run) | 43.5 / 3.5 (= P4_minA) |
| M4-b100 | 33.07 / 3 (run) | 33.07 / 3 (= P4_minA) |
| M5-b025 | 46.34 / 5.85 (run) | 46.34 / 5.85 (= P4_minA) |

## Policy roles

- **P4_minA**: P4 set: minimum expected actions (fewest expected actions)
- **P4_maxA**: P4 set: maximum expected actions (fewest expected actions among those)

Every policy was verified to belong to its set twice: by its support (only optimal actions of the set's pruned mask on the states it reaches, terminating with probability 1) and by its exact values (it attains the set's defining optimal values). `members_of` lists every set the policy belongs to.

## Coincidences

`coincidences.csv` records, per condition, whether the selections are the same policy (same action distribution on every state reached from x₀) as each other, as P1_minE (P1's minimum-energy selection, fewest actions among those) and as the P4 planner's own policy (the normalized optimal occupation measure from x₀).

| Mission | Condition | P4_minA = P4_maxA | P4_minA = P1_minE | P4_minA = planner policy | Actions fixed over P4's set |
|---|---|---|---|---|---|
| M1 | b100 | True | True | True | True |
| M2 | b100 | True | True | True | True |
| M3 | b050 | True | True | True | True |
| M4 | b100 | True | True | True | True |
| M5 | b025 | True | True | True | True |
