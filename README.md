# Battery-constrained robot navigation — environment

Stage 1: the original labeled MDP, a simulator, and headless MP4 rendering of
trajectories. Stage 2: co-safe LTL task specifications translated to DFAs with
Spot. Stage 3: the product MDP. Stage 4: planners on the product MDP with Monte
Carlo policy evaluation — **P1** discounted reachability (value iteration, greedy
policy), **P2** undiscounted reachability then fewest expected actions, **P3**
undiscounted reachability then minimum expected energy (occupancy-measure LP),
and **P4** energy-aware discounted reachability (occupancy-measure LP), plus a
worst-case energy selection that represents every planner by one deterministic
policy for a unified comparison.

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
| `robot_env/mission.py` | `Mission`: product MDP + exact terminal classification (success / battery / trap / impossible), shared by planners, analysis and evaluation; fingerprinted descriptions of the DFA and environment |
| `robot_env/policy.py` | `ProductPolicy`: a deterministic policy on a mission's product states, independent of its planner; JSON save/load checked against the product MDP |
| `robot_env/policy_analysis.py` | `analyze(policy, x0, gamma)`: exact termination, success probability, discounted value, expected actions / energy / recharges of any policy |
| `robot_env/planning.py` | P1: value iteration, greedy policy, exact policy value, verification (`plan`, `Plan.as_policy`, `Plan.verification`, `policy_energy`) |
| `robot_env/reachability_planning.py` | P2: certified maximum undiscounted reachability, then fewest expected actions (`plan_reachability`) |
| `robot_env/energy_planning.py` | P4: A* from P1's values, occupancy-measure LP (SciPy HiGHS), deterministic policy (`plan_energy`) |
| `robot_env/occupancy.py` | shared undiscounted occupancy-measure LPs (min or max, extra rows, dual certificate) and deterministic extraction by progress ranking (P3, selection) |
| `robot_env/reachability_energy_planning.py` | P3: P2's certified V₂ as the success constraint of a minimum-energy LP (`plan_reachability_energy`) |
| `robot_env/energy_selection.py` | worst-case expected energy among a planner's optimal policies (`select_worst_case_energy`) |
| `robot_env/evaluation.py` | planner-independent Monte Carlo rollouts of a `ProductPolicy` in `RobotEnv`, metrics, CSV output |
| `scripts/plan.py`, `scripts/evaluate_policy.py` | command-line planner (`--save-policy`) and evaluator (`--planner P1\|P2\|P3\|P4`, `--selection`, or `--policy FILE`) |
| `scripts/compare_planners.py` | planners (`--planners`, default P1,P4) on the same mission, start and seed |
| `configs/grid_*.yaml` | 3×3 grid maps with two chargers and 0–2 risky diagonals |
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
evaluation (`Mission.is_terminal`, `Mission.failure_reason`; `Plan` delegates to the same arrays):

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

## Policies, analysis and evaluation
Planning, exact analysis and Monte Carlo evaluation are separate:

| Step | Input | Output |
|---|---|---|
| planner (P1, P4, …) | mission, planner parameters | `Plan`; `plan.as_policy()` → `ProductPolicy`; `plan.verification(x0)` → planner-specific checks |
| `policy_analysis.analyze` | any `ProductPolicy`, x0, γ | exact predictions (no planner information) |
| `evaluation.evaluate` | any `ProductPolicy`, `EvaluationConfig` | Monte Carlo episodes and metrics (no planner information) |

All three use the same `Mission` (`plan.mission`), so success / failure /
impossible states are classified identically everywhere.

```python
from robot_env.evaluation import EvaluationConfig, evaluate
from robot_env.policy import ProductPolicy
from robot_env.policy_analysis import analyze

policy = plan("F(at_B & F at_D)", mdp, gamma=0.95).as_policy()
policy.save("policy.json")                       # mission + environment metadata
policy = ProductPolicy.load("policy.json")       # no planner, no Spot needed
ev = evaluate(policy, EvaluationConfig("A", 100, gamma=0.95, episodes=100, seed=0))
an = analyze(policy, State("A", 100), gamma=0.95)
```

### Saved policies (`robot_env/policy.py`)
JSON with the policy's name and metadata (`info`, e.g. planner, planning γ, and
P4's initial state), the mission (formula, the DFA itself, the full environment
configuration) with SHA-256 fingerprints, and one `[room, battery, q, action]`
row per nonterminal product state. Loading rebuilds the product from the stored
DFA and environment, or checks a given environment (`mdp=`) or mission
(`mission=`) against the fingerprints; the environment fingerprint covers rooms,
chargers, capacity and corridor cost distributions (not drawing positions, the
initial state or `max_steps`). Every action is checked to be enabled.

### Exact analysis (`robot_env/policy_analysis.py`)
On the product states the policy reaches from x0: whether it terminates with
probability 1, the probabilities of success, failure and never terminating
(they sum to 1), E[γ^T 1{success}], and E[actions], E[energy], E[recharges]
(infinite, reported as undefined, if it may not terminate), by sparse linear
solves. Non-termination is not zero reachability: a policy that loops forever
on some runs can still succeed on the others, and that success probability is
reported. The analysis models the infinite-horizon process (no `max_actions`
truncation); in Monte Carlo, non-terminating runs appear as truncated episodes.

### Monte Carlo evaluation (`robot_env/evaluation.py`, `scripts/evaluate_policy.py`)
The policy is executed for N episodes in `RobotEnv` (one seeded RNG stream
across episodes); the DFA state is tracked with q' = δ(q, L(s')). Missions
impossible from the initial state are rejected. After each action the episode
ends with **success** or **failure** (`battery`, `trap`, or `impossible`: the
mission became impossible mid-run), using the mission's terminal states, checked
before **truncation** (`--max-actions` actions executed). The action limit is
only an evaluation safeguard and plays no part in planning. The evaluator is the
same for every policy: it imports no planner.

γ in `EvaluationConfig` is a **reporting** discount (0 < γ ≤ 1), independent of
any planner's objective; it only defines the discounted return γ^actions of
successful episodes (γ = 1: the success indicator) and never affects execution.

```bash
python scripts/evaluate_policy.py "F(at_B & F at_D)" --location A --battery 100 \
    --gamma 0.95 --episodes 100 --max-actions 1000 --seed 0
python scripts/evaluate_policy.py --policy evaluations/<run>/policy.json --report-gamma 1.0
```
Options: `--planner P1|P4` (default P1) with planning discount `--gamma`, or
`--policy FILE` to evaluate a saved policy without planning (`--config` then
checks the environment); `--report-gamma` (default: the planning γ),
`--accuracy`, `--out-root evaluations`, `--out <folder>`. Defaults: 100
episodes, 1000 actions, seed 0; location and battery default to the
environment's initial state. Output: `evaluations/<run>/` (suffix `__<name>`
unless the policy is P1), `<run> = <formula slug>__<room><battery>__g<γ>__seed<seed>`
with the reporting γ:

- `episodes.csv`: outcome, failure reason (`battery` / `trap` / `impossible`), actions, energy,
  recharges, discounted return, final state, executed actions.
- `summary.csv` (Monte Carlo only, the same columns for every policy): policy name,
  configuration, success / failure / truncation rates (%), failure rates by reason,
  empirical success probability and discounted value with standard errors, and
  mean / population std of actions, energy and recharges over successful
  episodes (`_success`, empty if none succeeded) and over all episodes (`_all`).
- `analysis.csv`: the exact predictions of `analyze` at the reporting γ.
- `verification.csv` (when planned in the same run): the planner's own checks
  (P1: VI iterations, residual, error bound, policy gap, V(x0), V^π(x0); P4 adds
  τ, the LP and its energy checks).
- `policy.json`: the evaluated policy.

Energy of a failing transition is counted as min(cost, battery): the robot
cannot draw more than it has (the sampled cost and dynamics are unchanged).
Truncated episodes count as unsuccessful, so heavy truncation biases the
empirical values downwards relative to the exact analysis.

## P2 — undiscounted reachability, then fewest actions (`robot_env/reachability_planning.py`)
Two objectives in strict lexicographic order (no weighted sum): (1) maximize the
probability of completing the mission, V₂(x) = max_π P^π_x(success); (2) among
the policies attaining V₂, minimize the expected number of actions until a
terminal state. Terminal states are those of P1 (`Mission`).

1. **Maximum reachability, certified.** With γ = 1 the Bellman operator is not a
   contraction: value-preserving cycles (recharging at full battery, charger
   round trips) give it several fixed points, and V₂ is the *least* one, so a
   small residual is not an error bound.
   - Value iteration from below (V₀ = 1 on success) increases monotonically to V₂.
   - A **progress ranking** over near-greedy actions extracts a policy that is
     proper by construction: each state takes the first action (MDP order) with
     positive probability of moving to a lower rank, i.e. closer to success.
   - The policy's exact success probability v_π solves (I − P_π)v_π = P_π 1_success.
   - **Certificate:** if max_a Q(x,a)[v_π] ≤ v_π(x) + 1e-10 everywhere, then v_π
     is a pre-fixed point of the Bellman operator; V₂ is the least one and
     v_π ≤ V₂, so v_π = V₂ (Knaster–Tarski). Otherwise value iteration restarts
     from v_π (a valid lower bound) with a tighter accuracy and the steps repeat.
2. **Fewest expected actions.** Restrict to A₂(x) = {a : Q(x,a)[V₂] ≥ V₂(x) − 1e-10}.
   Under A₂ actions V₂(X_t) is a martingale, so every A₂-policy that terminates
   almost surely succeeds with probability exactly V₂ (optional stopping); one
   that loops forever has infinite expected length. Minimizing E[actions] over A₂
   is therefore a stochastic shortest path problem, solved exactly by policy
   iteration from the ranking policy (switching only on strict improvement; ties
   follow the MDP's action order). It removes unnecessary recharges and detours
   but keeps necessary recharges. The result is optimal from every state at once
   (no dependence on the initial state) and deterministic.
3. **Checks** (RuntimeError if violated): the final policy terminates with
   probability 1 from every nonterminal state, its exact success probability
   equals V₂ everywhere, the certificate holds for it, and its expected number of
   actions equals the shortest-path optimum. `verification()` also reports the
   smallest Q-gap of a non-optimal action (`min_excluded_gap`): a genuinely
   suboptimal action within 1e-10 of optimal would be indistinguishable.

```python
from robot_env.reachability_planning import plan_reachability

p2 = plan_reachability("F at_CH2", RobotMDP(load_config("configs/grid_onediag.yaml")))
x0 = p2.lift(State("CH", 100))
p2.value(x0), p2.expected_actions(x0), p2.action(x0)     # 1.0, 2.0, move(E)
p2.verification(x0)                                       # certificate, SSP iterations, gaps
```
```bash
python scripts/plan.py "F at_CH2" --config configs/grid_onediag.yaml --location CH --planner P2
python scripts/compare_planners.py "F at_CH2" --config configs/grid_onediag.yaml \
    --location CH --battery 100 --gamma 0.95 --planners P1,P2
```
On `grid_onediag.yaml`, mission F at_CH2 from (CH, 100): P1 (γ = 0.95) takes the
risky CH–CH2 diagonal (success 0.97, discounted value 0.97·0.95 = 0.9215, one
action), while P2 takes the safe two-action route CH→E→CH2 (success 1, value
0.95² = 0.9025). The two safe routes (via E or G) tie on probability and length;
P2 takes the first in action order.

## P3 — undiscounted reachability, then minimum energy (`robot_env/reachability_energy_planning.py`)
Lexicographic: (1) maximize the probability of completing the mission, (2) among
the policies attaining it from x0, minimize the expected total energy. P2's
minimum number of actions is **not** a constraint: P3 may take more actions to
save energy.

1. **V₂** is P2's certified maximum success probability.
2. **Occupancy-measure LP** from x0 over *all* actions (`occupancy.py`, separate
   from P4's LP):

       min_d  Σ d(x,a) c(x,a)
       s.t.   flow conservation from x0 (as in P4)
              Σ d(x,a) P(success | x,a) ≥ V₂(x0) − 1e-9
              d ≥ 0

   The left side of the success row is the success probability of d's policy.
   Feasible (P2's policy), bounded (c ≥ 0), and since V₂(x0) is the maximum,
   every feasible policy is reachability-optimal. The LP's dual values give an
   optimality certificate checked independently of the solver (reduced costs,
   duality gap).
3. **Deterministic policy**: among the positive-flow actions that keep V₂
   (A₂), states are ranked toward the terminal states; each takes the first
   action that can lower its rank. A zero-energy self-loop (recharging at full
   battery) or any other cycle never lowers the rank, so it is never chosen,
   and the policy terminates. Every such action has zero reduced cost, so the
   policy's energy is h(x0) + λ·V₂(x0) = LP* (strong duality). States not
   visited from x0 keep P2's action. P3 has no tie-break below energy: among
   equal-energy policies (e.g. a free but unnecessary recharge), the LP vertex
   and the action order decide.
4. **Checks** (raise on violation): terminates from every state; success
   probability = V₂ everywhere; C^{π₃}(x0) = LP*; C^{π₃}(x0) ≤ C^{π₂}(x0).

```python
from robot_env.reachability_energy_planning import plan_reachability_energy_from

p3 = plan_reachability_energy_from(p2, State("CH", 100))    # reuses P2's certified values
p3.policy_value(p3.initial_state), p3.expected_energy(p3.initial_state), p3.lp.objective
p3.verification(p3.initial_state)                            # LP size, duals, certificate
```
```bash
python scripts/plan.py "F at_CH2" --config configs/grid_onediag.yaml --location CH --planner P3
```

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

### Comparing planners
```bash
python scripts/compare_planners.py "F(at_B & F(at_D & F at_CH))" --location A --battery 100 \
    --gamma 0.95 --episodes 100 --max-actions 1000 --seed 0
```
Both policies go through the same evaluator and analysis with the same seed
(identical policies therefore produce identical episodes); `--report-gamma`
defaults to `--gamma`. Output in `evaluations/comparisons/<run>/`: `P1/` and
`P4/` (episodes.csv, summary.csv, analysis.csv, verification.csv, policy.json)
and `comparison.csv` (one row per planner: exact and empirical success
probability and discounted value, success / failure / truncation rates, exact
and empirical energy, actions and recharges, LP size, number of states where the
policies differ, and the two checks). Results written before the evaluator
became planner-independent have the older layout (predictions in summary.csv).

On the current four-rooms map, every state reachable from (A, 100) with optimal
actions has a single optimal action for the missions tested, so P4 returns P1's
policy; the map will be redesigned to expose the trade-offs. The unit tests
use small test-only maps with genuine ties (`tests/test_energy_planning.py`),
where P4 keeps the reachability and lowers the expected energy (15 → 12).

### Worst-case energy selection (`robot_env/energy_selection.py`)
For a unified comparison, each planner is represented by one deterministic
policy: among the policies satisfying its own objectives, the one with the
**largest** expected energy from x0.

| planner | hierarchy |
|---|---|
| P1 | max discounted reachability → max expected energy |
| P2 | max success probability → min expected actions → max expected energy |
| P3 | max success probability → min expected energy (selection redundant) |
| P4 | max discounted reachability → min expected energy (selection redundant) |

For P1 and P2 the optimal policies from x0 are those using, at every visited
state, an action of the optimal face: A* for P1; the A₂ actions with
1 + Σ P h = h (h = P2's minimum expected actions) for P2. The worst case is a
max-energy occupancy LP over that face, bounded because every policy over it
terminates (an unbounded LP is reported as an error); the min-energy LP over
the same face gives the planner's energy range (for P1 its minimum is P4's
energy). The selected policies are checked exactly against their planner's
objectives. P3 and P4 are returned unchanged.

```bash
python scripts/compare_planners.py "F at_CH2" --config configs/grid_onediag.yaml --location CH \
    --battery 100 --gamma 0.95 --planners P1,P2,P3,P4 --selection worst-case-energy
```
`comparison.csv` then also has the selection rule, the planner's own policy's
energy and the [min, max] energy range of its optimal policies, and the checks
P3 success = P2 success, C^{π₃} ≤ C^{π₂}, C^{π₄} = P1's minimum ≤ P1's worst case.
The default `--selection planner` evaluates each planner's own policy (outputs
unchanged).
