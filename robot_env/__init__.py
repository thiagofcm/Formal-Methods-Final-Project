"""Battery-constrained robot navigation with co-safe LTL missions.

    environment/  map, battery MDP, simulator, rollouts, videos
    formal/       LTL -> DFA, product MDP, mission (terminal classification)
    policies/     deterministic and randomized policies (JSON)
    solvers/      Markov chains, occupancy LPs, optimal action masks
    planners/     P1-P4, one module per formulation
    analysis/     exact metrics, optimal policy sets, Monte Carlo
"""

from .environment.config import ConfigError, CorridorConfig, EnvConfig, RoomConfig, load_config
from .environment.env import RobotEnv, StepRecord, StepResult
from .environment.model import FAILED_PROP, FAILURE, RECHARGE, Action, Outcome, RobotMDP, State, at_prop

__all__ = [
    "Action",
    "ConfigError",
    "CorridorConfig",
    "EnvConfig",
    "FAILED_PROP",
    "FAILURE",
    "Outcome",
    "RECHARGE",
    "RobotEnv",
    "RobotMDP",
    "RoomConfig",
    "State",
    "StepRecord",
    "StepResult",
    "at_prop",
    "load_config",
]
