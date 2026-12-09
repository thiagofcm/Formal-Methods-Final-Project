"""Monte Carlo evaluation of a planned policy in the simulator.

The policy is computed once (planning.Plan) and executed in every episode;
physical transitions are sampled by RobotEnv from the MDP, and the DFA state
is tracked alongside with q' = delta(q, L(s')).

A mission that is impossible from the initial state (success unreachable) is
rejected before execution (MissionInfeasibleError). Episode termination uses the
plan's own classification (the same terminal states as planning), checked after
every action, before the action limit:
    success     the product state is successful (accepting DFA state, no physical failure);
    failure     physical FAILURE ("battery"), a DFA trap ("trap"), or a state from
                which the mission has become impossible ("impossible"), e.g.
                because stochastic energy costs left too little battery;
    truncated   max_actions actions executed without success or failure.

max_actions is only an evaluation safeguard: it plays no role in planning.

Per episode: outcome, number of actions, energy consumed, recharges, and the
discounted return gamma^actions for successes (0 otherwise), whose mean is the
empirical discounted reachability value, an unbiased estimate of V(x0) up to
truncation. Energy on a failing transition is min(cost, battery): the robot
cannot draw more than it has (the sampled cost and the dynamics are unchanged).
"""

from __future__ import annotations

import csv
import math
import re
import statistics
from dataclasses import asdict, dataclass, fields, replace
from pathlib import Path
from typing import Any, Sequence

from .env import RobotEnv
from .model import RECHARGE, RobotMDP, State
from .planning import Plan, policy_energy, require_feasible
from .product_mdp import ProductState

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
    discounted_return: float   # gamma ** actions on success, else 0
    final_location: str        # room, or FAILURE
    final_battery: int
    final_q: int
    trajectory: str            # executed actions, space-separated


@dataclass(frozen=True)
class EvaluationConfig:
    formula: str
    initial_location: str
    initial_battery: int
    gamma: float
    episodes: int = DEFAULT_EPISODES
    max_actions: int = DEFAULT_MAX_ACTIONS
    seed: int | None = 0

    def __post_init__(self) -> None:
        if self.episodes <= 0:
            raise ValueError("episodes must be positive")
        if self.max_actions <= 0:
            raise ValueError("max_actions must be positive")


@dataclass(frozen=True)
class Evaluation:
    config: EvaluationConfig
    episodes: tuple[EpisodeResult, ...]
    summary: dict[str, Any]


# ----------------------------------------------------------------------- episodes
def _status(plan: Plan, x: ProductState) -> tuple[str | None, str]:
    if plan.is_success(x):
        return SUCCESS, ""
    reason = plan.failure_reason(x)
    return (FAILURE, reason) if reason is not None else (None, "")


def run_policy_episode(env: RobotEnv, plan: Plan, initial_state: State, max_actions: int,
                       episode: int = 0) -> EpisodeResult:
    """Execute the plan's policy from initial_state; the env's RNG stream continues."""
    dfa, mdp = plan.dfa, plan.product.mdp
    s, _ = env.reset(initial_state=initial_state)
    x = plan.lift(s)
    n = energy = recharges = 0
    taken: list[str] = []
    outcome, reason = _status(plan, x)
    while outcome is None and n < max_actions:
        a = plan.action(x)
        if a is None:
            raise RuntimeError(f"{plan.planner} has no action at nonterminal state {x}")
        battery = env.state.battery
        res = env.step(a)
        n += 1
        energy += min(res.cost, battery)
        recharges += a == RECHARGE
        taken.append(str(a))
        x = ProductState(res.state, dfa.step(x.q, mdp.labels(res.state)))
        outcome, reason = _status(plan, x)
    if outcome is None:
        outcome = TRUNCATED
    return EpisodeResult(
        episode=episode,
        outcome=outcome,
        failure_reason=reason,
        actions=n,
        energy=energy,
        recharges=recharges,
        discounted_return=plan.gamma ** n if outcome == SUCCESS else 0.0,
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


def summarize(plan: Plan, config: EvaluationConfig, results: Sequence[EpisodeResult]) -> dict[str, Any]:
    n = len(results)
    ok = [r for r in results if r.outcome == SUCCESS]
    n_fail = sum(r.outcome == FAILURE for r in results)
    n_trunc = sum(r.outcome == TRUNCATED for r in results)
    returns = [r.discounted_return for r in results]
    x0 = plan.lift(State(config.initial_location, config.initial_battery))
    predicted = plan.value(x0)
    empirical = statistics.fmean(returns)
    stderr = statistics.stdev(returns) / math.sqrt(n) if n > 1 else None
    energy = policy_energy(plan, x0)

    summary: dict[str, Any] = {
        # configuration
        "planner": plan.planner,
        "formula": config.formula,
        "initial_location": config.initial_location,
        "initial_battery": config.initial_battery,
        "gamma": config.gamma,
        "episodes": config.episodes,
        "max_actions": config.max_actions,
        "seed": config.seed,
        # planning
        "initial_product_state": str(x0),
        "dfa_states": plan.dfa.num_states,
        "product_states": plan.product.num_states,
        "vi_accuracy": plan.vi.accuracy,
        "vi_iterations": plan.vi.iterations,
        "vi_bellman_residual": plan.vi.bellman_residual,
        "vi_error_bound": plan.vi.error_bound,
        "policy_max_gap": plan.check.max_gap,
        "policy_suboptimality_bound": plan.check.suboptimality_bound,
        "predicted_value": predicted,
        "policy_value": plan.policy_value(x0),
        "first_action": str(plan.action(x0)) if plan.action(x0) is not None else "",
        "policy_terminates": energy.terminates,
        "predicted_energy": energy.expected_energy,  # exact; undefined if not terminating
        # outcomes
        "success_rate_pct": 100.0 * len(ok) / n,
        "failure_rate_pct": 100.0 * n_fail / n,
        "truncation_rate_pct": 100.0 * n_trunc / n,
        "empirical_discounted_value": empirical,
        "empirical_value_stderr": stderr,
        "value_difference": empirical - predicted,
    }
    for name in ("actions", "energy", "recharges"):
        succ = [getattr(r, name) for r in ok]
        every = [getattr(r, name) for r in results]
        summary[f"{name}_mean_success"] = _mean(succ)
        summary[f"{name}_std_success"] = _pstd(succ)
        summary[f"{name}_mean_all"] = _mean(every)
        summary[f"{name}_std_all"] = _pstd(every)
    return summary


# ----------------------------------------------------------------------- driver
def evaluate(plan: Plan, config: EvaluationConfig) -> Evaluation:
    """Run config.episodes episodes of the (fixed) policy from the configured start.
    Raises MissionInfeasibleError if the mission is impossible from the start."""
    if config.gamma != plan.gamma:
        raise ValueError(f"config gamma {config.gamma} differs from the plan's gamma {plan.gamma}")
    mdp = plan.product.mdp
    start = State(config.initial_location, config.initial_battery)
    if not mdp.is_valid_state(start) or start.failed:
        raise ValueError(f"invalid initial state {start}")
    require_feasible(plan, plan.lift(start))
    env = _evaluation_env(mdp, config.seed)
    results = tuple(
        run_policy_episode(env, plan, start, config.max_actions, episode=i)
        for i in range(config.episodes)
    )
    return Evaluation(config, results, summarize(plan, config, results))


# ----------------------------------------------------------------------- output
def slug(formula: str) -> str:
    s = formula.replace("!", "not_").replace("&", "and").replace("|", "or").replace("(", "_of_")
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")


def run_name(config: EvaluationConfig) -> str:
    """e.g. F_of_at_B_and_F_at_D__A100__g0.95__seed0"""
    return (f"{slug(config.formula)}__{config.initial_location}{config.initial_battery}"
            f"__g{config.gamma:g}__seed{config.seed}")


def _cell(v: Any) -> Any:
    return "" if v is None else v  # undefined statistics -> empty cell


def write_csv(evaluation: Evaluation, folder: str | Path) -> tuple[Path, Path]:
    """Write episodes.csv (one row per episode) and summary.csv (one row)."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    episodes_path, summary_path = folder / "episodes.csv", folder / "summary.csv"
    with open(episodes_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=[f.name for f in fields(EpisodeResult)])
        w.writeheader()
        for r in evaluation.episodes:
            w.writerow(asdict(r))
    with open(summary_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(evaluation.summary))
        w.writeheader()
        w.writerow({k: _cell(v) for k, v in evaluation.summary.items()})
    return episodes_path, summary_path
