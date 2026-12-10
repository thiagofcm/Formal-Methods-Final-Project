# Evaluations

All results use the environment `configs/grid_onediag.yaml` and discount γ = 0.95.

## Final results (main reference for analysis and the report)

| Experiment | Directory | Contents |
|---|---|---|
| 1. Theoretical trade-off ranges | [`theory/grid_onediag_g0.95/tradeoff_ranges/`](theory/grid_onediag_g0.95/tradeoff_ranges/) | Exact ranges of the five metrics over the optimal policy sets of P1–P4, for the five selected missions: `summary.csv` (20 rows), `RESULTS.md` |
| 2. Global theoretical scenario analysis | [`theory/grid_onediag_g0.95/scenario_search/`](theory/grid_onediag_g0.95/scenario_search/) | All 8,820 scenarios: `scenarios.csv`, `summary.csv`, `breakdown.csv`, `RESULTS.md`, `plots/` |
| 3. Monte Carlo evaluation | [`montecarlo/grid_onediag_g0.95/`](montecarlo/grid_onediag_g0.95/) | Five missions, 40 policy selections (23 distinct policies), 1,000 episodes each: `summary.csv`, `RESULTS.md`, and one folder per mission (specification, theory, saved policies, per-policy `episodes.csv`, plots) |

Start with each directory's `RESULTS.md`.

## Raw data (kept for reproducibility)

| Directory | What it is | Processed into |
|---|---|---|
| [`policy_set_search/grid_onediag_g0.95/`](policy_set_search/grid_onediag_g0.95/) | Original output of the optimal policy-set scenario search (`scripts/explore_policy_sets.py`): raw `scenarios.csv`, earlier summaries (`summary.md`, `frequencies.csv`, `distributions.csv`, `representatives.csv`), `progress.log` | Experiments 1 and 2 (`scripts/theory_reports.py`) |

Experiment 3 has no separate raw folder. Its selected policies and theory files (`montecarlo/.../<mission>/bXXX/policies/`, `theory/`) and its per-episode results (`results/<policy>/episodes.csv`) are inside the experiment directory itself. They were produced by `scripts/prepare_montecarlo.py`, `scripts/run_montecarlo.py` and `scripts/finalize_montecarlo.py`.

## Earlier results (superseded; not used in the final analysis)

| Directory | What it is |
|---|---|
| [`scenario_search/`](scenario_search/) | First scenario search, comparing single planner policies rather than optimal policy sets |
| [`policy_sets/`](policy_sets/) | First policy-set range tables, for eight exploratory missions |
| [`comparisons/`](comparisons/), [`F_of_at_B_and_F_at_D__A100__g0.95__seed0/`](F_of_at_B_and_F_at_D__A100__g0.95__seed0/) | Early Monte Carlo evaluations of single planner policies |
