"""Monte Carlo evaluation of a policy in the simulator (planner-independent).

The evaluator receives a ProductPolicy (a mission and an action per nonterminal
product state) or a StochasticProductPolicy (a probability distribution over
actions per nonterminal product state), executes it in RobotEnv over several episodes and computes the
same metrics whatever produced the policy (P1, P2, P3, P4, a file, or a hand-written
mapping). It knows nothing about planning objectives, values or certificates:
theoretical predictions are in analysis/exact_metrics.py, planner-specific checks in
each plan's verification().

Physical transitions are sampled by RobotEnv from the MDP; the DFA state is
tracked alongside with q' = delta(q, L(s')). A mission that is impossible from
the initial state (success unreachable) is rejected before execution
(MissionInfeasibleError). Episode termination uses the mission's classification
(the same terminal states as planning and analysis), checked after every action,
before the action limit:
    success     the product state is successful (accepting DFA state, no physical failure);
    failure     physical FAILURE ("battery"), a DFA trap ("trap"), or a state from
                which the mission has become impossible ("impossible"), e.g.
                because stochastic energy costs left too little battery;
    truncated   max_actions actions executed without success or failure.
max_actions is only an evaluation safeguard.

Randomness: physical transitions use the environment's RNG (seeded with seed);
the actions of a randomized policy are drawn from a separate RNG seeded with
policy_seed(seed). A deterministic policy never draws from it, so its episodes
are exactly those of the deterministic evaluator, and a randomized policy's
action choices do not shift the transition stream.

gamma is a reporting parameter (0 < gamma <= 1), independent of any planner's
objective: each episode records the reward-based discounted return
sum_t gamma^t r_t, i.e. gamma^(actions - 1) for a success after actions >= 1
actions (reward 1 on entering success) and 0 otherwise (including an episode
that starts already successful: no transition earns the reward). Its mean
estimates E[gamma^(T-1) 1{success}] up to truncation; gamma = 1 gives the
success indicator. It never affects execution.

Per episode: outcome, failure reason, number of actions, energy consumed,
recharges, discounted return. Energy on a failing transition is
min(cost, battery): the robot cannot draw more than it has.
"""

from __future__ import annotations

import csv
import math
import random
import re
import statistics
from dataclasses import asdict, dataclass, fields, replace
from pathlib import Path
from typing import Any, Mapping, Sequence

from ..environment.env import RobotEnv
from ..formal.mission import FAIL_BATTERY, FAIL_IMPOSSIBLE, FAIL_TRAP
from ..environment.model import RECHARGE, RobotMDP, State
from ..policies.deterministic import ProductPolicy
from ..formal.product_mdp import ProductState
from ..policies.stochastic import StochasticProductPolicy

AnyPolicy = ProductPolicy | StochasticProductPolicy

SUCCESS = "success"
FAILURE = "failure"
TRUNCATED = "truncated"

DEFAULT_EPISODES = 100
DEFAULT_MAX_ACTIONS = 1000


@dataclass(frozen=True)
class EpisodeResult:
    episode: int
    outcome: str               # success | failure | truncated
    failure_reason: str        # battery | trap | impossible | "" (not failed)
    actions: int
    energy: int                # sum of min(cost, battery before the action)
    recharges: int
    discounted_return: float   # gamma ** (actions - 1) on success after >= 1 action, else 0
    final_location: str        # room, or FAILURE
    final_battery: int
    final_q: int
    trajectory: str            # executed actions, space-separated


@dataclass(frozen=True)
class EvaluationConfig:
    initial_location: str
    initial_battery: int
    gamma: float                       # reporting discount, 0 < gamma <= 1
    episodes: int = DEFAULT_EPISODES
    max_actions: int = DEFAULT_MAX_ACTIONS
    seed: int | None = 0

    def __post_init__(self) -> None:
        if not 0.0 < self.gamma <= 1.0:
            raise ValueError(f"reporting gamma must satisfy 0 < gamma <= 1, got {self.gamma}")
        if self.episodes <= 0:
            raise ValueError("episodes must be positive")
        if self.max_actions <= 0:
            raise ValueError("max_actions must be positive")

    @property
    def initial_state(self) -> State:
        return State(self.initial_location, self.initial_battery)


@dataclass(frozen=True)
class Evaluation:
    config: EvaluationConfig
    episodes: tuple[EpisodeResult, ...]
    summary: dict[str, Any]


# ----------------------------------------------------------------------- episodes
def policy_seed(seed: int | None) -> int | None:
    """Seed of the action RNG of randomized policies (independent of the env stream)."""
    return None if seed is None else 0x5EED_0000 + 7919 * int(seed)


def _status(policy: AnyPolicy, x: ProductState) -> tuple[str | None, str]:
    m = policy.mission
    if m.is_success(x):
        return SUCCESS, ""
    reason = m.failure_reason(x)
    return (FAILURE, reason) if reason is not None else (None, "")


def run_policy_episode(env: RobotEnv, policy: AnyPolicy, initial_state: State, max_actions: int,
                       gamma: float, episode: int = 0, action_rng: random.Random | None = None) -> EpisodeResult:
    """Execute the policy from initial_state; the env's RNG stream (and action_rng,
    used only by randomized policies) continues."""
    if isinstance(policy, StochasticProductPolicy):
        if action_rng is None:
            raise ValueError("a randomized policy needs an action_rng")
        choose = lambda x: policy.sample(x, action_rng)  # noqa: E731
    else:
        choose = policy.action
    dfa, mdp = policy.mission.dfa, policy.mission.mdp
    s, _ = env.reset(initial_state=initial_state)
    x = policy.mission.lift(s)
    n = energy = recharges = 0
    taken: list[str] = []
    outcome, reason = _status(policy, x)
    while outcome is None and n < max_actions:
        a = choose(x)
        if a is None:
            raise RuntimeError(f"policy {policy.name!r} has no action at nonterminal state {x}")
        battery = env.state.battery
        res = env.step(a)
        n += 1
        energy += min(res.cost, battery)
        recharges += a == RECHARGE
        taken.append(str(a))
        x = ProductState(res.state, dfa.step(x.q, mdp.labels(res.state)))
        outcome, reason = _status(policy, x)
    if outcome is None:
        outcome = TRUNCATED
    return EpisodeResult(
        episode=episode,
        outcome=outcome,
        failure_reason=reason,
        actions=n,
        energy=energy,
        recharges=recharges,
        discounted_return=gamma ** (n - 1) if outcome == SUCCESS and n >= 1 else 0.0,
        final_location="FAILURE" if x.s.failed else str(x.s.location),
        final_battery=x.s.battery,
        final_q=x.q,
        trajectory=" ".join(taken),
    )


def _evaluation_env(mdp: RobotMDP, seed: int | None) -> RobotEnv:
    # The action limit belongs to the evaluation only: drop any env-level truncation.
    if mdp.config.max_steps is not None:
        mdp = RobotMDP(replace(mdp.config, max_steps=None))
    return RobotEnv(mdp, seed=seed)


# ----------------------------------------------------------------------- statistics
def _mean(xs: Sequence[float]) -> float | None:
    return statistics.fmean(xs) if xs else None


def _pstd(xs: Sequence[float]) -> float | None:
    return statistics.pstdev(xs) if xs else None


def _stderr(xs: Sequence[float]) -> float | None:
    return statistics.stdev(xs) / math.sqrt(len(xs)) if len(xs) > 1 else None


def _first_action(policy: AnyPolicy, x0: ProductState) -> str:
    if isinstance(policy, StochasticProductPolicy):
        d = policy.distribution(x0)
        return "" if d is None else " | ".join(f"{a}:{p:g}" for a, p in sorted(d.items(), key=lambda kv: str(kv[0])))
    a = policy.action(x0)
    return "" if a is None else str(a)


def summarize(policy: AnyPolicy, config: EvaluationConfig,
              results: Sequence[EpisodeResult]) -> dict[str, Any]:
    n = len(results)
    ok = [r for r in results if r.outcome == SUCCESS]
    failed = [r for r in results if r.outcome == FAILURE]
    n_trunc = sum(r.outcome == TRUNCATED for r in results)
    successes = [float(r.outcome == SUCCESS) for r in results]
    returns = [r.discounted_return for r in results]
    x0 = policy.mission.lift(config.initial_state)

    summary: dict[str, Any] = {
        # configuration
        "policy": policy.name,
        "policy_type": "randomized" if isinstance(policy, StochasticProductPolicy) else "deterministic",
        "formula": policy.mission.formula,
        "initial_location": config.initial_location,
        "initial_battery": config.initial_battery,
        "gamma": config.gamma,
        "episodes": config.episodes,
        "max_actions": config.max_actions,
        "seed": config.seed,
        "initial_product_state": str(x0),
        "dfa_states": policy.mission.dfa.num_states,
        "product_states": policy.mission.product.num_states,
        "first_action": _first_action(policy, x0),
        # outcomes
        "success_rate_pct": 100.0 * len(ok) / n,
        "failure_rate_pct": 100.0 * len(failed) / n,
        "truncation_rate_pct": 100.0 * n_trunc / n,
    }
    for reason in (FAIL_BATTERY, FAIL_TRAP, FAIL_IMPOSSIBLE):
        summary[f"failure_{reason}_pct"] = 100.0 * sum(r.failure_reason == reason for r in failed) / n
    summary.update({
        "empirical_success_probability": statistics.fmean(successes),
        "empirical_success_stderr": _stderr(successes),
        "empirical_discounted_value": statistics.fmean(returns),
        "empirical_value_stderr": _stderr(returns),
    })
    for name in ("actions", "energy", "recharges"):
        succ = [getattr(r, name) for r in ok]
        every = [getattr(r, name) for r in results]
        summary[f"{name}_mean_success"] = _mean(succ)
        summary[f"{name}_std_success"] = _pstd(succ)
        summary[f"{name}_mean_all"] = _mean(every)
        summary[f"{name}_std_all"] = _pstd(every)
    return summary


# ----------------------------------------------------------------------- driver
def evaluate(policy: AnyPolicy, config: EvaluationConfig) -> Evaluation:
    """Run config.episodes episodes of the (fixed) policy from the configured start.
    Raises MissionInfeasibleError if the mission is impossible from the start."""
    mdp = policy.mission.mdp
    start = config.initial_state
    if not mdp.is_valid_state(start) or start.failed:
        raise ValueError(f"invalid initial state {start}")
    policy.mission.require_feasible(policy.mission.lift(start))
    env = _evaluation_env(mdp, config.seed)
    action_rng = random.Random(policy_seed(config.seed))
    results = tuple(
        run_policy_episode(env, policy, start, config.max_actions, config.gamma, episode=i, action_rng=action_rng)
        for i in range(config.episodes)
    )
    return Evaluation(config, results, summarize(policy, config, results))


# ----------------------------------------------------------------------- output
def slug(formula: str) -> str:
    s = formula.replace("!", "not_").replace("&", "and").replace("|", "or").replace("(", "_of_")
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")


def run_name(formula: str, config: EvaluationConfig) -> str:
    """e.g. F_of_at_B_and_F_at_D__A100__g0.95__seed0 (g = reporting gamma)"""
    return (f"{slug(formula)}__{config.initial_location}{config.initial_battery}"
            f"__g{config.gamma:g}__seed{config.seed}")


def _cell(v: Any) -> Any:
    return "" if v is None else v  # undefined statistics -> empty cell


def write_row_csv(row: Mapping[str, Any], path: str | Path) -> Path:
    """One-row CSV (summary, analysis, verification); None -> empty cell."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(row))
        w.writeheader()
        w.writerow({k: _cell(v) for k, v in row.items()})
    return path


def write_csv(evaluation: Evaluation, folder: str | Path) -> tuple[Path, Path]:
    """Write episodes.csv (one row per episode) and summary.csv (one row)."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    episodes_path = folder / "episodes.csv"
    with open(episodes_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=[f.name for f in fields(EpisodeResult)])
        w.writeheader()
        for r in evaluation.episodes:
            w.writerow(asdict(r))
    return episodes_path, write_row_csv(evaluation.summary, folder / "summary.csv")
