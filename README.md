# Battery-constrained robot navigation — environment

Stage 1: the original labeled MDP, a simulator, and headless MP4 rendering of
trajectories. Stage 2: co-safe LTL task specifications translated to DFAs with
Spot. Stage 3: the product MDP. No planning or optimization objective yet.

## Setup
```bash
source /apps/anaconda/settings          # makes conda available on this machine
conda create -n formal-methods-robot -c conda-forge python=3.12 \
    pyyaml matplotlib imageio-ffmpeg pytest spot graphviz -y   # first time only
conda activate formal-methods-robot
pip install -e . --no-deps
pytest -q
python scripts/draw_automata.py                 # example LTL formulas -> diagrams/
python scripts/draw_automata.py "F(at_B & F at_D)"
python scripts/make_videos.py                   # all scenarios -> videos/*.mp4
python scripts/make_videos.py --only 04_battery_depletion
```

## Model (`robot_env/model.py`)
- **States** `State(location, battery)`, battery ∈ {0..capacity}, plus absorbing `FAILURE`.
- **Actions** `Action.move(room)` to a neighbor; `RECHARGE` at a charger (full recharge).
- **Transitions** `move(v)` from `(u, b)` draws cost `c` from the corridor's distribution
  (symmetric): `(v, b-c)` if `c ≤ b`, else `FAILURE`. Arriving with 0 battery is allowed.
- **Labels** `at_<room>` and `failed`.

## Layout
| Module | Role |
|---|---|
| `robot_env/config.py` | YAML → validated `EnvConfig` |
| `robot_env/model.py`  | `RobotMDP`: pure model, no state/RNG — for planners |
| `robot_env/env.py`    | `RobotEnv`: seeded simulator, samples from `RobotMDP.transitions` |
| `robot_env/rollout.py` | random / scripted action sources, `run_episode` → `Trajectory` |
| `robot_env/automaton.py` | `TaskDFA`: pure-Python DFA over label sets (step/run/accepts, traps, minimization, DOT) |
| `robot_env/ltl.py` | co-safe LTL → `TaskDFA` via Spot (the only module importing Spot) |
| `robot_env/product_mdp.py` | `ProductMDP`: faithful product M × A of a `RobotMDP` and a `TaskDFA` |
| `robot_env/render/video.py` | headless MP4 renderer (matplotlib + ffmpeg) |
| `configs/four_rooms.yaml` | default environment |
| `configs/scenarios.yaml` | validation scenarios (seed, initial state, random or scripted actions) |

## Programmatic use
```python
from robot_env import RobotEnv, RobotMDP, load_config, Action, State

mdp = RobotMDP(load_config("configs/four_rooms.yaml"))
for s in mdp.states():
    for a in mdp.actions(s):
        for o in mdp.transitions(s, a):      # Outcome(probability, next_state, cost)
            ...
mdp.labels(State("B", 10))                   # frozenset({'at_B'})

env = RobotEnv(mdp, seed=0)
state, info = env.reset()
res = env.step(Action.move("B"))             # StepResult(state, cost, terminated, truncated, info)
```

## Validation videos
Each scenario in `configs/scenarios.yaml` fixes a seed and an initial state and
uses either a uniformly random policy or a scripted action sequence. The video
shows the layout with corridor cost distributions, the robot moving, the battery
bar, the current action, the realized cost and its probability, `L(s)`, and a
transition log. On depletion the robot stops where the battery reaches zero
(energy is drawn linearly along the corridor, for display only).

## Task automata (`robot_env/automaton.py`, `robot_env/ltl.py`)
```python
from robot_env.ltl import ltl_to_dfa

alphabet = {mdp.labels(s) for s in mdp.states()}   # the 6 possible label sets
dfa = ltl_to_dfa("F(at_B & F at_D)", alphabet)     # 3 states, q2 accepting
dfa.run([mdp.labels(State("A", 50)), mdp.labels(State("B", 30)), mdp.labels(State("D", 5))])
# -> [0, 0, 1, 2]
```
- Only **co-safe** formulas are accepted (Spot's Manna-Pnueli class `guarantee`
  or `bottom`); e.g. `G !failed` (safety) or `G F at_B` (recurrence) are rejected.
- The initial label L(s0) is read first, so the starting room counts.
- Accepting states are absorbing; *traps* are non-accepting states from which
  acceptance is unreachable. Battery failure is not part of the formula: it is
  handled separately (FAILURE is absorbing in the MDP).
- Translation: Spot builds a deterministic, complete, terminal Büchi automaton;
  states of accepting SCCs become DFA accepting states; edge conditions are
  evaluated on each letter of the MDP's alphabet; the result is minimized.

## Product MDP (`robot_env/product_mdp.py`)
```python
from robot_env.product_mdp import ProductMDP

prod = ProductMDP(mdp, ltl_to_dfa("F(at_B & F at_D)", alphabet))
prod.initial_state                       # <(A, 100), q0>  = (s0, delta(q_init, L(s0)))
prod.transitions(prod.initial_state, Action.move("B"))
# (ProductOutcome(0.6, <(B, 87), q1>, 13), ProductOutcome(0.4, <(B, 62), q1>, 38))
```
- States: the full Cartesian product S × Q (`states()`), plus `reachable_states()`.
- Actions are the MDP's; each physical outcome (p, s', cost) becomes
  (p, (s', delta(q, L(s'))), cost).
- Faithful construction: accepting and trap states keep their actions and
  FAILURE keeps none. `is_accepting`, `is_trap`, `is_failure` are separate;
  `is_terminal` (any of the three) tells execution logic where to stop.
- A new mission from the current physical state s: `ProductMDP(mdp, new_dfa).lift(s)`.
