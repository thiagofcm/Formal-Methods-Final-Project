# Battery-constrained robot navigation — environment

Stage 1: the original labeled MDP, a simulator, and headless MP4 rendering of
trajectories. Stage 2: co-safe LTL task specifications translated to DFAs with
Spot. Stage 3: the product MDP. Stage 4: planners on the product MDP with Monte
Carlo policy evaluation — **P1** discounted reachability (value iteration, greedy
policy) and **P4** energy-aware discounted reachability (occupancy-measure LP).
P2 (undiscounted reachability) and P3 (energy-aware undiscounted) are not yet implemented.

## Setup
```bash
source /apps/anaconda/settings          # makes conda available on this machine
conda create -n formal-methods-robot -c conda-forge python=3.12 \
    pyyaml numpy scipy matplotlib imageio-ffmpeg pytest spot graphviz -y   # first time only
conda activate formal-methods-robot
pip install -e . --no-deps
pytest -q
python scripts/draw_automata.py                 # example LTL formulas -> diagrams/
python scripts/draw_automata.py "F(at_B & F at_D)"
python scripts/make_videos.py                   # all scenarios -> videos/*.mp4
python scripts/make_videos.py --only 04_battery_depletion
python scripts/plan.py "F(at_B & F at_D)" --gamma 0.95          # values + policy
python scripts/evaluate_policy.py "F(at_B & F at_D)" --location A --battery 100 --gamma 0.95
python scripts/plan.py "F(at_B & F at_D)" --gamma 0.95 --planner P4
python scripts/compare_planners.py "F(at_B & F at_D)" --location A --battery 100 --gamma 0.95
```
If `PYTHONPATH` points at another Python installation (e.g. ROS), clear it
(`unset PYTHONPATH`) before running pytest. `PYTHONDONTWRITEBYTECODE=1` avoids
writing `__pycache__` files.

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
| `robot_env/planning.py` | P1: value iteration, greedy policy, exact policy value, terminal classification, exact energy/termination (`plan`, `policy_energy`) |
| `robot_env/energy_planning.py` | P4: A* from P1's values, occupancy-measure LP (SciPy HiGHS), deterministic policy (`plan_energy`) |
| `robot_env/evaluation.py` | Monte Carlo rollouts of a `Plan` in `RobotEnv`, metrics, CSV output |
| `scripts/plan.py`, `scripts/evaluate_policy.py` | command-line planner and evaluator (`--planner P1\|P4`) |
| `scripts/compare_planners.py` | P1 vs P4 on the same mission, start and seed |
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

## P1 — discounted reachability (`robot_env/planning.py`)
Product states are x = (ℓ, b, q). Terminal states, shared by planning and
evaluation (`Plan.is_terminal`, `Plan.failure_reason`):

- **success**: q is accepting *and* the robot has not failed;
- **failure**: physical `FAILURE` (even with an accepting q) — reason `battery`;
  a DFA trap — `trap`; or a state from which success is unreachable — `impossible`
  (e.g. stochastic energy costs left too little battery to ever finish).

Impossibility is decided **exactly**, by backward graph reachability from the
successful states over positive-probability transitions: for γ < 1, V*(x) = 0 iff
success is unreachable, so genuinely zero reachability is never confused with a
small positive value (which value iteration may round to 0.0 when it lies below
the accuracy, e.g. for γ = 0.01). A mission that is impossible from the initial
state is rejected before execution (`MissionInfeasibleError`). For 0 < γ < 1 the
objective is

    V^π(x) = E^π_x[ γ^T · 1{success} ],   T = number of actions until success,

i.e. the probability of completing the mission, discounted so that earlier
completion is worth more. There are no immediate rewards or energy penalties.
The optimal value V* is the unique fixed point of

    V(x) = 1                                   x successful         (fixed)
    V(x) = 0                                   x failure            (fixed)
    V(x) = max_a γ Σ_x' P(x'|x,a) V(x')        otherwise

- **Value iteration**: synchronous updates from V₀ = 1 on successful states and 0
  elsewhere, over the whole product S × Q (one plan serves every initial state).
- **Convergence**: the Bellman operator is a γ-contraction, so with
  `bellman_residual` = ‖V_{k+1} − V_k‖∞, `error_bound = bellman_residual / (1 − γ)`
  bounds ‖V − V*‖∞; iteration stops when `error_bound ≤ accuracy` (default 1e-8).
- **Policy**: greedy, π(x) = argmax_a γ Σ P(x'|x,a) V(x'), ties broken by the
  MDP's action order. Only γ < 1 is supported: there a self-loop (e.g. recharging
  at full battery) is worth γV < V, so greedy ties cannot hide non-progressing
  cycles. Standard reachability (γ = 1) would need extra care and is not implemented.
- **Verification**: the policy's exact value V^π is obtained by solving the linear
  system (I − γP_π)v = γP_π 1_success; `plan()` raises if ‖V^π − V‖∞ exceeds the
  theoretical bound `error_bound·(1+γ)/(1−γ)`. `plan.check.suboptimality_bound`
  certifies max(V* − V^π).
- **Energy and termination** (`policy_energy(plan, x0)`): checks on the policy
  graph that a terminal state is reached with probability 1 from x0, then solves
  (I − P_π)C = c_π exactly, with c(x,a) = Σ p·min(cost, battery) (energy actually
  drawn). A non-terminating policy is reported as such (`terminates=False`),
  without an energy value: non-termination need not mean infinite energy here
  (recharging forever costs nothing).

```python
from robot_env import RobotMDP, State, load_config
from robot_env.planning import plan

mdp = RobotMDP(load_config("configs/four_rooms.yaml"))
p = plan("F(at_B & F at_D)", mdp, gamma=0.95)      # LTL -> DFA -> product -> VI -> policy
x0 = p.lift(State("A", 100))                       # <(A, 100), q0>
p.value(x0), p.action(x0), p.q_values(x0)          # 0.9025, move(B), {...}
p.vi.iterations, p.vi.error_bound, p.check.max_gap
```

## Policy evaluation (`robot_env/evaluation.py`, `scripts/evaluate_policy.py`)
The policy is computed once, then executed for N episodes in `RobotEnv` (one
seeded RNG stream across episodes); the DFA state is tracked with q' = δ(q, L(s')).
Missions impossible from the initial state are rejected. After each action the
episode ends with **success** or **failure** (`battery`, `trap`, or `impossible`:
the mission became impossible mid-run), using the plan's own terminal states,
checked before **truncation** (`--max-actions` actions executed). The action
limit is only an evaluation safeguard and plays no part in planning.

```bash
python scripts/evaluate_policy.py "F(at_B & F at_D)" --location A --battery 100 \
    --gamma 0.95 --episodes 100 --max-actions 1000 --seed 0
```
Options: `--planner P1|P4` (default P1), `--config`, `--accuracy`,
`--out-root evaluations`, `--out <folder>`. Defaults: 100 episodes, 1000 actions,
seed 0; location and battery default to the config's initial state. Output:
`evaluations/<run>/` (P1) or `evaluations/<run>__P4/`, with
`<run> = <formula slug>__<room><battery>__g<γ>__seed<seed>`:

- `episodes.csv`: outcome, failure reason (`battery` / `trap` / `impossible`), actions, energy,
  recharges, discounted return, final state, executed actions.
- `summary.csv` (one row): planner, configuration, planning diagnostics (VI iterations,
  residual, error bound, policy gap), predicted V(x0) and V^π(x0), whether the
  policy terminates and its exact expected energy (`predicted_energy`), success /
  failure / truncation rates (%), empirical discounted value (mean of γ^actions
  over successes, 0 otherwise) with its standard error, and mean / population
  std of actions, energy and recharges over successful episodes (`_success`,
  empty if none succeeded) and over all episodes (`_all`).

Energy of a failing transition is counted as min(cost, battery): the robot
cannot draw more than it has (the sampled cost and dynamics are unchanged).
The empirical discounted value estimates V^π(x0) = V(x0); truncated episodes
count 0, so heavy truncation biases it downwards.

## P4 — energy-aware discounted reachability (`robot_env/energy_planning.py`)
P4 keeps P1's optimal discounted reachability and, among the policies achieving
it, minimizes the expected total energy from the initial state x0 = lift(s0).

1. **Optimal actions** from P1's values: A*(x) = {a : γ Σ P(x'|x,a) V*(x') = V*(x)},
   implemented as Q(x,a) ≥ V(x) − τ with τ = (1+γ)·error_bound + 1e-12. Since
   ‖V − V*‖ ≤ error_bound, no truly optimal action is dropped; any policy using
   A* only loses at most τ/(1−γ) reachability (checked exactly). P1's action is in A*.
2. **Occupancy-measure LP** (undiscounted, unnormalized d(x,a)), over the
   nonterminal states reachable from x0 with A* actions:

       min_d  Σ d(x,a) c(x,a)
       s.t.   Σ_a d(x,a) − Σ_{x',a'} P(x|x',a') d(x',a') = μ(x)    x nonterminal
              d(x,a) = 0 for a ∉ A*(x),   d ≥ 0

   with μ = point mass at x0 and c(x,a) = Σ p·min(cost, battery). Terminal states
   (success and all failures) have no flow constraint. Solved with SciPy's HiGHS
   dual simplex. The LP is feasible because P1's policy is an A*-policy that
   terminates: in a closed class of nonterminal states using only A* actions,
   V = γE[V] would force V = 0, but every nonterminal state has V* > 0.
3. **Deterministic policy**: each state with positive flow takes its action of
   largest d (a simplex vertex uses one action per state). Any support action is
   optimal: it has zero reduced cost w.r.t. the optimal dual cost-to-go, and
   support actions only lead to states with positive flow, so the deterministic
   policy has C^π(x0) = LP*. States without flow (never visited from x0) keep
   P1's action.
4. **Checks** (raise on violation): π₄ terminates with probability 1;
   |V^{π₄}(x0) − V^{π₁}(x0)| ≤ τ/(1−γ) + 1e-9; C^{π₄}(x0) = LP*; and
   C^{π₄}(x0) ≤ C^{π₁}(x0) when P1 terminates.

```python
from robot_env.energy_planning import plan_energy_from
from robot_env.planning import plan

p1 = plan("F(at_B & F(at_D & F at_CH))", mdp, gamma=0.95)
p4 = plan_energy_from(p1, State("A", 100))     # same value iteration as P1
p4.lp.objective, p4.energy.expected_energy, p4.reference_energy.expected_energy
p4.action(p4.initial_state), p4.policy_value(p4.initial_state)
```
Unlike P1, P4 depends on the initial state (through μ).

### Comparing P1 and P4
```bash
python scripts/compare_planners.py "F(at_B & F(at_D & F at_CH))" --location A --battery 100 \
    --gamma 0.95 --episodes 100 --max-actions 1000 --seed 0
```
Both policies are evaluated with the same seed (identical policies therefore
produce identical episodes). Output in `evaluations/comparisons/<run>/`:
`P1/` and `P4/` (episodes.csv, summary.csv) and `comparison.csv` (one row per
planner: predicted and empirical reachability, success / failure / truncation
rates, exact and empirical energy, actions and recharges, LP size, number of
states where the policies differ, and the two checks).

On the current four-rooms map, every state reachable from (A, 100) with optimal
actions has a single optimal action for the missions tested, so P4 returns P1's
policy; the map will be redesigned to expose the trade-offs. The unit tests
use small test-only maps with genuine ties (`tests/test_energy_planning.py`),
where P4 keeps the reachability and lowers the expected energy (15 → 12).
