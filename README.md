# Battery-constrained robot navigation with LTL tasks

A robot moves between rooms with stochastic energy costs and can recharge at chargers. Tasks are
co-safe LTL formulas, translated to DFAs with Spot. Planning is done on the product MDP
(robot × DFA). Four planners are implemented and compared:

| Planner | Objective | Code |
|---|---|---|
| P1 | discounted reachability (value iteration) | [p1_discounted_reachability.py](robot_env/planners/p1_discounted_reachability.py) |
| P2 | maximum undiscounted reachability, then fewest expected actions | [p2_undiscounted_reachability.py](robot_env/planners/p2_undiscounted_reachability.py) |
| P3 | P2's success, then minimum expected energy (occupancy LP) | [p3_energy_undiscounted_reachability.py](robot_env/planners/p3_energy_undiscounted_reachability.py) |
| P4 | P1's value, then minimum expected energy (occupancy LP) | [p4_energy_discounted_reachability.py](robot_env/planners/p4_energy_discounted_reachability.py) |

## Structure
```
robot_env/
  environment/   MDP model, config loader, simulator, rollouts, video rendering
  formal/        LTL → DFA (Spot), product MDP, mission (terminal classification)
  planners/      P1–P4
  solvers/       action masks, Markov-chain metrics, occupancy-measure LPs (HiGHS)
  policies/      deterministic and stochastic policies on the product
  analysis/      exact policy metrics, optimal-policy sets, Monte Carlo evaluation
configs/         maps (grid_onediag.yaml is used for all results) and video scenarios
scripts/         planning, experiments, reports, plots
tests/           pytest suite
figures/         map figures
evaluations/planners/   results
```

## Results
Results are in [evaluations/planners/](evaluations/planners/), with one folder per planner (`P1/` to `P4/`). Each
folder contains:
- `README.md`: the formulation and how to reproduce the results
- `TABLES.md`: the report tables
- three experiments:
  - `exp1_tradeoff_ranges/`: exact ranges for five missions
  - `exp2_scenario_analysis/`: 8,820 scenarios
  - `exp3_montecarlo/`: 1,000 episodes per policy

## Setup
```bash
conda create -n formal-methods-robot -c conda-forge python=3.12 \
    pyyaml numpy scipy matplotlib imageio-ffmpeg pytest spot graphviz -y
conda activate formal-methods-robot
pip install -e . --no-deps
pytest -q
python scripts/plan.py "F(at_B & F at_D)" --planner P3
```
If `PYTHONPATH` points at another Python installation, run `unset PYTHONPATH` first.
