"""Planners: one module per planning formulation.

    P1  p1_discounted_reachability   max E[gamma^(T-1) 1{success}] (reward-based)      VALIDATED
    P2  p2_undiscounted_reachability max P(success) (gamma = 1)                      VALIDATED
    P3  p3_max_success_min_energy    max P(success), then min E[energy]              draft
    P4  p4_discounted_min_energy     max discounted reachability, then min E[energy] draft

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

from . import p1_discounted_reachability, p2_undiscounted_reachability, p3_max_success_min_energy
from . import p4_discounted_min_energy

PLANNERS: dict[str, ModuleType] = {
    "P1": p1_discounted_reachability,
    "P2": p2_undiscounted_reachability,
    "P3": p3_max_success_min_energy,
    "P4": p4_discounted_min_energy,
}
VALIDATED = ("P1", "P2")


def get_planner(name: str) -> ModuleType:
    """The module of planner `name` ("P1" ... "P4")."""
    try:
        return PLANNERS[name]
    except KeyError:
        raise ValueError(f"unknown planner {name!r}; expected one of {sorted(PLANNERS)}") from None
