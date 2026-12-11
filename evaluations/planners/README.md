# Reward-based formulation: results by planner

All results use `configs/grid_onediag.yaml` and discount γ = 0.95 (P2 and P3 are undiscounted, γ = 1; their
discounted metric is reported at γ = 0.95). A reward of 1 is given on entering the accepting
set, and every terminal state has value 0. The earlier results (terminal-value formulation) were removed from
this branch; they remain on `master` (`evaluations/theory/`, `evaluations/montecarlo/`).

| Planner | Folder | Status |
|---|---|---|
| P1: discounted reachability | [`P1/`](P1/) | done |
| P2: undiscounted reachability (maximum success probability) | [`P2/`](P2/) | done |
| P3: energy-optimal undiscounted reachability (P2 + minimum energy) | [`P3/`](P3/) | done |
| P4: energy-optimal discounted reachability (P1 + minimum energy) | [`P4/`](P4/) | done |

Each planner folder has the same layout:

| Path | Contents |
|---|---|
| `TABLES.md` | The three report tables (Experiments 1–3) with their source files |
| `README.md` | Formulation, how to reproduce, implementation checks |
| `exp1_tradeoff_ranges/` | Experiment 1: exact ranges for the five missions (`summary.csv`, `RESULTS.md`) |
| `exp2_scenario_analysis/` | Experiment 2: all 8,820 scenarios (`summary.csv`, `breakdown.csv`, `scenarios.csv`, `RESULTS.md`, `plots/`). The raw search output is in `raw_search/` |
| `exp3_montecarlo/` | Experiment 3: Monte Carlo, 1,000 episodes per policy (`summary.csv`, `RESULTS.md`, one folder per mission) |
