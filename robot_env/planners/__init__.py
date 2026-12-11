"""Planners: one module per planning formulation.

    P1  p1_discounted_reachability   max E[gamma^(T-1) 1{success}] (reward-based)      VALIDATED
    P2  p2_undiscounted_reachability max P(success) (gamma = 1)                      VALIDATED
    P3  p3_energy_undiscounted_reachability    max P(success), then min E[energy] (LP)    VALIDATED
    P4  p4_energy_discounted_reachability  discounted reachability = V*, then min E[energy] (LP)  VALIDATED

Every module states its mathematical problem in its docstring and exposes
    NAME                               "P1", ...
    plan(...) / plan_*_from(...)       solve; returns a planners.base.Plan
    optimal_set(plan, start)           the pruned action mask of its optimal policy set from x0
    set_identities(ranges, plan, opt)  identities the theory implies for the set's metric ranges
so that the shared pipeline (analysis/, scripts/) works for every planner.
Drafts are the original implementations, kept as starting points: they are not
validated under the reward-based formulation (see each module's status line).
"""

from types import ModuleType

from . import p1_discounted_reachability, p2_undiscounted_reachability, p3_energy_undiscounted_reachability
from . import p4_energy_discounted_reachability

PLANNERS: dict[str, ModuleType] = {
    "P1": p1_discounted_reachability,
    "P2": p2_undiscounted_reachability,
    "P3": p3_energy_undiscounted_reachability,
    "P4": p4_energy_discounted_reachability,
}
VALIDATED = ("P1", "P2", "P3", "P4")


def get_planner(name: str) -> ModuleType:
    """The module of planner `name` ("P1" ... "P4")."""
    try:
        return PLANNERS[name]
    except KeyError:
        raise ValueError(f"unknown planner {name!r}; expected one of {sorted(PLANNERS)}") from None
