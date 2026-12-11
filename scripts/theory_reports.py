"""Standardized reports of the theoretical experiments, one planner per run (reward-based formulation).

    python scripts/theory_reports.py --part ranges      # Experiment 1 (computes the five missions' ranges)
    python scripts/theory_reports.py --part scenarios   # Experiment 2 (reads the policy-set search)
    python scripts/theory_reports.py                    # both
    python scripts/theory_reports.py --planner P2       # the same for P2 (default P1); also P3, P4

Reward-based formulation: R = 1 on entering the accepting set (accepting DFA
state, no physical failure), 0 otherwise; every terminal state has zero
continuation value. P1: V^pi(x) = E[sum_t gamma^t r_t] = E[gamma^(T-1) 1{success}].
P2 (gamma = 1): V^pi(x) = P(success); its discounted metric uses the reporting
gamma = 0.95. P3 (P2's V2, then minimum expected energy) and P4 (P1's V*, then
minimum expected energy) add their comparison with P2 and P1 respectively.

Writes, under evaluations/planners/<planner>/ (P1 shown; P2 has the same layout):

  exp1_tradeoff_ranges/   Experiment 1: the five Monte Carlo missions. The exact ranges
                     over P1's optimal policy set are computed here
                     (robot_env.analysis.policy_sets.analyze_optimal_set): summary.csv (5 rows)
                     and RESULTS.md
  exp2_scenario_analysis/ Experiment 2: all 8,820 scenarios, read from the raw output of
                     scripts/explore_policy_sets.py
                     (evaluations/planners/P1/exp2_scenario_analysis/raw_search/):
                     scenarios.csv (standardized), summary.csv (global statistics),
                     breakdown.csv (by family and battery), RESULTS.md and plots/

Bounds are reported as lower / upper with a status each: attained, not attained
(infimum or supremum only approached) or unbounded (upper = inf, with the class
of the end components responsible: free_self_loop, zero_energy, energy_cycle). The five
missions' ranges are cross-checked against the scenario search (part
scenarios) and, when present, against the Monte Carlo theory files.
"""

from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import csv
import math
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from finalize_montecarlo import BLUE, GRID, INK, INK2, ORANGE  # noqa: E402  (same plot style)

AQUA = "#00b894"                       # categorical slot 3 of the reference palette
SETS = ("P1",)                         # the planner of this run (set by configure)
PLANNER = "P1"
METRICS = ("success", "discounted", "energy", "actions", "recharges")
METRIC_NAME = {"success": "Success probability", "discounted": "Discounted value",
               "energy": "Expected energy", "actions": "Expected actions", "recharges": "Expected recharges"}
FAMILIES = ("single", "ordered", "unordered", "delivery", "restricted")
FAMILY_DOC = {"single": "F at_X", "ordered": "F(at_X & F at_Y)", "unordered": "F at_X & F at_Y",
              "delivery": "F(at_X & F(at_Y & F at_CH))", "restricted": "!at_X U at_Y"}
BATTERIES = (25, 50, 75, 100)
STATUSES = ("comparative", "initially_satisfied", "initially_violated", "infeasible", "error")
TOL = 1e-9
GAMMA = 0.95
CONFIG = ROOT / "configs" / "grid_onediag.yaml"
MC_MISSIONS = [("M1", "F at_CH2", "CH", 100), ("M2", "F at_A", "E", 100), ("M3", "F at_F", "B", 50),
               ("M4", "F at_CH2", "A", 100), ("M5", "F(at_A & F at_CH)", "CH2", 25)]

# ================================================================== planner specs
# P1-specific descriptions of the five missions (routes are those of P1's optimal set)
NOTES_P1 = {
    "M1": {"purpose": "Smallest example: one risky shortcut. The diagonal CH–CH2 reaches the target in one move, so "
                      "the discounted value equals the success probability of that move.",
           "navigation": "The diagonal CH–CH2 costs 15 with probability 0.97 and 120 (more than the capacity, so the "
                         "battery is depleted) with probability 0.03. P1's optimal set contains a single policy: take "
                         "the diagonal (one move, success 0.97, discounted value 0.97 = 0.97 × γ⁰)."},
    "M2": {"purpose": "Three routes of equal length: P1, which only rewards arrival time, is indifferent among them, "
                      "while their energy ranges from 24 to 45.",
           "navigation": "Routes from E to A with three moves: E > CH > B > A (8 + 8 + 8 = 24), E > C > B > A "
                         "(15 + 22 + 8 = 45), E > CH > D > A (8 + 22 + 15 = 45). Success 1 after exactly three moves: "
                         "discounted value γ² = 0.9025."},
    "M3": {"purpose": "At battery 50 the volatile corridor D–F (5 w.p. 0.8, 40 w.p. 0.2) makes P1 plan around a "
                      "recharge whose need depends on the first corridor's cost.",
           "navigation": "Minimum energy (43.5): B > CH > G > F, recharging at CH first only when the first corridor "
                         "costs 10 (then B > CH +R > D > F). Maximum energy (45): G > F on both branches."},
    "M4": {"purpose": "P1 takes the risky diagonal (success 0.97) and is indifferent between a cheap and an expensive "
                      "approach to it (33.07 vs 53.44).",
           "navigation": "Minimum energy: A > B > CH > CH2. Maximum energy: A > D > CH > CH2 (21 more corridor energy, "
                         "slightly offset because the 3% diagonal failure then drains a lower battery: "
                         "53.44 − 33.07 = 21 − 0.03 × 21)."},
    "M5": {"purpose": "Two targets (visit A, then come back to CH) with a necessary recharge at low battery. P1 takes "
                      "the diagonal and recharges at CH after it, so its recharge count (0.97) depends on the "
                      "diagonal's outcome; P1's routes to A differ by 41 energy units.",
           "navigation": "Minimum energy: CH2 > CH (diagonal) +R > B > A > B > CH. Maximum energy: "
                         "CH2 > CH +R > D > A > D > CH (via the expensive corridors)."},
}

# (id, short label for plots, description, raw flag in the search output)
FINDINGS_P1 = [
    ("p1_success_variable", "Success varies within P1's set",
     "P1's optimal set contains policies with different success probabilities", "p1_success_variable"),
    ("p1_energy_variable", "Energy varies within P1's set",
     "P1's optimal set contains policies with different expected energy", "p1_energy_variable"),
    ("p1_energy_spread_material", "Material energy spread",
     "P1's max energy - min energy >= 1 unit and >= 2% of the max", "p1_energy_spread_material"),
    ("p1_actions_variable", "Actions vary", "P1's expected actions are not fixed", "p1_actions_variable"),
    ("p1_recharges_variable", "Recharges vary", "P1's expected recharges are not fixed", "p1_recharges_variable"),
    ("p1_energy_actions_tradeoff", "Trade-off: min energy vs min actions",
     "no P1 policy attains both the minimum energy and the minimum expected actions of P1's set",
     "p1_energy_actions_tradeoff"),
    ("p1_energy_success_tradeoff", "Trade-off: min energy vs max success",
     "no P1 policy attains both the minimum energy and the maximum success of P1's set",
     "p1_energy_success_tradeoff"),
    ("p1_recharges", "Some P1 policy recharges", "P1's maximum expected recharges are positive", "p1_recharges"),
    ("p1_necessary_recharges", "Every P1 policy recharges", "P1's minimum expected recharges are positive",
     "p1_necessary_recharges"),
    ("p1_success_below_one", "P1 accepts a failure risk",
     "P1's maximum success over its set is below 1 (whether the risk is avoidable is not assessed here)",
     "p1_success_below_one"),
    ("p1_bounded", "P1 bounded in every metric", "no metric is unbounded over P1's set", "p1_bounded"),
]
PREVALENCE_P1 = ["p1_energy_variable", "p1_energy_spread_material", "p1_success_variable", "p1_actions_variable",
              "p1_recharges_variable", "p1_energy_actions_tradeoff", "p1_energy_success_tradeoff",
              "p1_recharges", "p1_necessary_recharges", "p1_success_below_one"]
BREAKDOWN_P1 = [f[0] for f in FINDINGS_P1]
HEADLINE_P1 = [("p1_energy_spread_material", "Material energy spread", BLUE),
            ("p1_success_variable", "Success varies", ORANGE),
            ("p1_energy_actions_tradeoff", "Min energy vs min actions", AQUA)]
MAGNITUDES_P1 = [("p1_energy_spread", "Energy spread within P1's set (max - min, energy units)", "p1_energy_variable"),
              ("p1_energy_spread_pct", "Energy spread within P1's set (% of max)", "p1_energy_variable"),
              ("p1_success_spread", "Success spread within P1's set (max - min)", "p1_success_variable"),
              ("p1_actions_spread", "Expected-actions spread within P1's set (max - min)", "p1_actions_variable"),
              ("p1_energy_actions_gap", "Extra expected actions needed by the min-energy policies",
               "p1_energy_actions_tradeoff"),
              ("p1_energy_success_gap", "Success given up by the min-energy policies",
               "p1_energy_success_tradeoff")]
# breakdown median, magnitudes plot: (key, condition, x label, colour, panel title, empty-panel text, histogram bins)
SPREAD_MEDIAN_P1 = ("p1_energy_spread_pct", "p1_energy_variable")
MAG_PLOT_P1 = [("p1_energy_spread_pct", "P1 max − min energy (% of max)", BLUE, "Energy spread", "%", None,
                list(range(0, 105, 5))),
               ("p1_success_spread", "P1 max − min success probability", ORANGE, "Success spread", "",
                "success fixed over P1's set\nin every scenario", 20)]

# P2-specific descriptions of the five missions (routes are those of P2's optimal set; checked against the
# lower-bound policies of analyze_optimal_set)
NOTES_P2 = {
    "M1": {"purpose": "Smallest example of P2 ignoring time: it avoids the risky diagonal CH–CH2 (success 0.97) "
                      "and takes a two-move detour that always succeeds.",
           "navigation": "Minimum energy and minimum actions: CH > G > CH2 or CH > E > CH2 (22 + 8 = 30 in expectation, "
                         "two moves, success 1). Because P2 values only the success probability, inserting any number "
                         "of charger round trips (e.g. CH > B > CH, recharge) before the detour is equally optimal: "
                         "energy, actions and recharges are unbounded and the discounted value can be made arbitrarily "
                         "small."},
    "M2": {"purpose": "The three equally long routes of P1 are all reachability-optimal too, but P2 is also "
                      "indifferent to delays, so its set is no longer bounded.",
           "navigation": "Minimum energy: E > CH > B > A (8 + 8 + 8 = 24, three moves). The 45-unit routes and policies "
                         "that repeat round trips through CH (recharging there) are equally optimal: energy, actions "
                         "and recharges are unbounded."},
    "M3": {"purpose": "At battery 50 the volatile corridor D–F (5 w.p. 0.8, 40 w.p. 0.2) can deplete the battery; "
                      "P2's minimum-energy policies need more actions than its minimum-action ones (a trade-off "
                      "inside P2's set).",
           "navigation": "Minimum energy (42, 4 actions, 1 recharge): B > CH +R > D > F, always recharging before the "
                         "volatile corridor. Fewest expected actions (3.5): recharge at CH only when B–CH cost 10, "
                         "otherwise CH > G > F (energy 43.5)."},
    "M4": {"purpose": "P2 avoids the risky diagonal that P1 takes: success rises from 0.97 to 1 at the price of one "
                      "more move and more energy (P2's minimum 46 against P1's 33.07–53.44).",
           "navigation": "Minimum energy: A > B > CH > G > CH2 or A > B > CH > E > CH2 (8 + 8 + 22 + 8 = 46, four "
                         "moves). Charger round trips are also optimal: unbounded energy, actions and recharges."},
    "M5": {"purpose": "Two targets with a necessary recharge at low battery: P2 recharges at CH2 and avoids the "
                      "diagonal, so it always recharges once and succeeds with probability 1 (P1: 0.97).",
           "navigation": "Minimum energy (62, 7 actions, 1 recharge): CH2 +R > G > CH > B > A > B > CH. Two end "
                         "components (round trips before and after visiting A) make energy, actions and recharges "
                         "unbounded."},
}

FINDINGS_P2 = [
    ("p2_energy_variable", "Energy varies within P2's set",
     "P2's optimal set contains policies with different expected energy", "p2_energy_variable"),
    ("p2_energy_unbounded", "Energy unbounded",
     "P2's set contains policies with arbitrarily large expected energy", "p2_energy_unbounded"),
    ("p2_energy_variable_bounded", "Energy varies, bounded",
     "P2's expected energy varies but has a finite maximum", "p2_energy_variable_bounded"),
    ("p2_energy_spread_material", "Material energy spread",
     "P2's energy is unbounded, or its max - min >= 1 unit and >= 2% of the max", "p2_energy_spread_material"),
    ("p2_actions_variable", "Actions vary", "P2's expected actions are not fixed", "p2_actions_variable"),
    ("p2_actions_unbounded", "Actions unbounded", "P2's expected actions have no finite maximum",
     "p2_actions_unbounded"),
    ("p2_recharges_variable", "Recharges vary", "P2's expected recharges are not fixed", "p2_recharges_variable"),
    ("p2_recharges_unbounded", "Recharges unbounded", "P2's expected recharges have no finite maximum",
     "p2_recharges_unbounded"),
    ("p2_all_unbounded", "Energy, actions and recharges unbounded",
     "all three cost metrics are unbounded over P2's set", "p2_all_unbounded"),
    ("p2_energy_cycle_exists", "Energy-consuming loop available",
     "P2's set contains an end component that consumes energy (e.g. a charger round trip): the theoretical "
     "condition for a P2_cycle policy", "p2_energy_cycle_exists"),
    ("p2_energy_unbounded_by_energy_cycle", "Energy unbounded by an energy-consuming loop",
     "P2's energy is unbounded and an energy-consuming end component is responsible",
     "p2_energy_unbounded_by_energy_cycle"),
    ("p2_only_free_loops", "Only zero-energy loops",
     "P2's set has end components but none consumes energy (e.g. recharging at a full charger)",
     "p2_only_free_loops"),
    ("p2_energy_actions_tradeoff", "Trade-off: min energy vs min actions",
     "no P2 policy attains both the minimum energy and the minimum expected actions of P2's set",
     "p2_energy_actions_tradeoff"),
    ("p2_recharges", "Some P2 policy recharges", "P2's maximum expected recharges are positive", "p2_recharges"),
    ("p2_necessary_recharges", "Every P2 policy recharges", "P2's minimum expected recharges are positive",
     "p2_necessary_recharges"),
    ("p2_success_below_one", "Failure risk unavoidable",
     "V2(x0) < 1: the maximum success probability over all policies is below 1", "p2_success_below_one"),
    ("p2_disc_variable", "Discounted value varies",
     f"the reporting discounted value (γ = {GAMMA}) is not fixed over P2's set", "p2_disc_variable"),
    ("p2_disc_inf_zero", "Discounted value approaches 0",
     "the infimum of the discounted value over P2's set is 0 (arbitrary delays are optimal)", "p2_disc_inf_zero"),
    ("p2_bounded", "P2 bounded in every metric", "no metric is unbounded over P2's set", "p2_bounded"),
]
PREVALENCE_P2 = ["p2_energy_variable", "p2_energy_unbounded", "p2_energy_variable_bounded", "p2_actions_unbounded",
                 "p2_recharges_unbounded", "p2_energy_cycle_exists", "p2_only_free_loops",
                 "p2_energy_actions_tradeoff", "p2_recharges", "p2_necessary_recharges", "p2_success_below_one",
                 "p2_disc_inf_zero"]
BREAKDOWN_P2 = [f[0] for f in FINDINGS_P2]
HEADLINE_P2 = [("p2_energy_unbounded", "Energy unbounded", BLUE),
               ("p2_energy_variable_bounded", "Energy varies, bounded", ORANGE),
               ("p2_energy_actions_tradeoff", "Min energy vs min actions", AQUA)]
MAGNITUDES_P2 = [("p2_energy_spread", "Bounded energy spread within P2's set (max - min, energy units)",
                  "p2_energy_variable_bounded"),
                 ("p2_energy_spread_pct", "Bounded energy spread within P2's set (% of max)",
                  "p2_energy_variable_bounded"),
                 ("p2_actions_spread", "Bounded expected-actions spread within P2's set (max - min)",
                  "p2_actions_variable_bounded"),
                 ("p2_energy_actions_gap", "Extra expected actions needed by the min-energy policies",
                  "p2_energy_actions_tradeoff"),
                 ("p2_max_success", "Maximum success probability V2(x0), where below 1", "p2_success_below_one")]
SPREAD_MEDIAN_P2 = ("p2_energy_spread_pct", "p2_energy_variable_bounded")
MAG_PLOT_P2 = [("p2_energy_spread_pct", "P2 max − min energy (% of max; bounded ranges)", BLUE,
                "Bounded energy spread", "%", "energy never varies within\na bounded range",
                list(range(0, 105, 5))),
               ("p2_actions_spread", "P2 max − min expected actions (bounded ranges)", ORANGE,
                "Bounded actions spread", "", "actions never vary within\na bounded range", 20)]

# P4-specific descriptions of the five missions (P4's set = P1's minimum-energy policies)
NOTES_P4 = {
    "M1": {"purpose": "P1's set contains a single policy (the risky diagonal), so P4 coincides with P1: there is no "
                      "energy to save.",
           "navigation": "CH > CH2 by the diagonal (one move, energy 17.55, success 0.97). The P1 planner returns "
                         "the same policy."},
    "M2": {"purpose": "Three equally fast routes: P1 is indifferent among them, P4 takes the cheapest. This is the "
                      "one mission where the policy the P1 planner returns is not energy-optimal.",
           "navigation": "E > CH > B > A (8 + 8 + 8 = 24, three moves, success 1). The P1 planner returns "
                         "E > C > B > A (45): P4 saves 21 energy units without changing the discounted value."},
    "M3": {"purpose": "At battery 50, P4 keeps P1's minimum-energy plan around the volatile corridor D–F.",
           "navigation": "B > CH > G > F, recharging at CH first only when the first corridor costs 10 (then "
                         "B > CH +R > D > F): energy 43.5, 3.5 expected actions, 0.5 recharges. The P1 planner "
                         "returns a policy with the same energy."},
    "M4": {"purpose": "P4 keeps P1's risky diagonal (success 0.97) and its cheap approach: energy 33.07 against "
                      "53.44 for P1's most expensive optimal policy.",
           "navigation": "A > B > CH > CH2 (diagonal). The P1 planner returns the same route."},
    "M5": {"purpose": "Two targets with a necessary recharge: P4 keeps the diagonal and the cheap corridors to A, "
                      "41 energy units below P1's most expensive optimal policy.",
           "navigation": "CH2 > CH (diagonal) +R > B > A > B > CH: energy 46.34, 5.85 expected actions, 0.97 "
                         "recharges. The P1 planner returns a policy with the same energy."},
}

FINDINGS_P4 = [
    ("p4_success_variable", "Success varies within P4's set",
     "P4's optimal set contains policies with different success probabilities", "p4_success_variable"),
    ("p4_energy_variable", "Energy varies within P4's set",
     "P4's optimal set contains policies with different expected energy (impossible by definition)",
     "p4_energy_variable"),
    ("p4_actions_variable", "Actions vary", "P4's expected actions are not fixed", "p4_actions_variable"),
    ("p4_recharges_variable", "Recharges vary", "P4's expected recharges are not fixed", "p4_recharges_variable"),
    ("p4_energy_actions_tradeoff", "Trade-off: min energy vs min actions",
     "no P4 policy attains both the minimum energy and the minimum expected actions of P4's set",
     "p4_energy_actions_tradeoff"),
    ("p4_energy_success_tradeoff", "Trade-off: min energy vs max success",
     "no P4 policy attains both the minimum energy and the maximum success of P4's set",
     "p4_energy_success_tradeoff"),
    ("p4_recharges", "Some P4 policy recharges", "P4's maximum expected recharges are positive", "p4_recharges"),
    ("p4_necessary_recharges", "Every P4 policy recharges", "P4's minimum expected recharges are positive",
     "p4_necessary_recharges"),
    ("p4_success_below_one", "P4 accepts a failure risk",
     "P4's maximum success over its set is below 1 (whether the risk is avoidable is not assessed here)",
     "p4_success_below_one"),
    ("p4_bounded", "P4 bounded in every metric", "no metric is unbounded over P4's set", "p4_bounded"),
    ("p4_saves_vs_p1_returned", "P4 saves energy vs P1's returned policy",
     "P4's energy is below that of the policy the P1 planner returns (relative tolerance 1e-6)",
     "p4_saves_vs_p1_returned"),
    ("p4_saves_material_vs_p1_returned", "Material saving vs P1's returned policy",
     "the saving against P1's returned policy is >= 1 unit and >= 2% of that policy's energy",
     "p4_saves_material_vs_p1_returned"),
    ("p1_returned_energy_optimal", "P1's returned policy is already energy-optimal",
     "the policy the P1 planner returns has P4's (minimum) energy", "p1_returned_energy_optimal"),
    ("p4_saves_vs_p1_worst", "P4 saves energy vs P1's worst optimal policy",
     "P4's energy is below the maximum energy over P1's optimal set", "p4_saves_vs_p1_worst"),
    ("p4_saves_material_vs_p1_worst", "Material saving vs P1's worst optimal policy",
     "the saving against P1's most expensive optimal policy is >= 1 unit and >= 2% of its energy",
     "p4_saves_material_vs_p1_worst"),
    ("p4_success_differs_p1_returned", "Success differs from P1's returned policy",
     "P4's success probability differs from that of the policy the P1 planner returns",
     "p4_success_differs_p1_returned"),
]
PREVALENCE_P4 = ["p4_saves_vs_p1_worst", "p4_saves_material_vs_p1_worst", "p4_saves_vs_p1_returned",
                 "p4_saves_material_vs_p1_returned", "p1_returned_energy_optimal", "p4_success_variable",
                 "p4_actions_variable", "p4_recharges_variable", "p4_energy_actions_tradeoff",
                 "p4_recharges", "p4_necessary_recharges", "p4_success_below_one"]
BREAKDOWN_P4 = [f[0] for f in FINDINGS_P4]
HEADLINE_P4 = [("p4_saves_material_vs_p1_worst", "Material saving vs P1's worst", BLUE),
               ("p4_saves_material_vs_p1_returned", "Material saving vs P1's returned policy", ORANGE),
               ("p4_necessary_recharges", "Every P4 policy recharges", AQUA)]
MAGNITUDES_P4 = [("p4_saving_vs_p1_worst", "Energy saved vs P1's worst optimal policy (energy units)",
                  "p4_saves_vs_p1_worst"),
                 ("p4_saving_vs_p1_worst_pct", "Energy saved vs P1's worst optimal policy (% of its energy)",
                  "p4_saves_vs_p1_worst"),
                 ("p4_saving_vs_p1_returned", "Energy saved vs P1's returned policy (energy units)",
                  "p4_saves_vs_p1_returned"),
                 ("p4_saving_vs_p1_returned_pct", "Energy saved vs P1's returned policy (% of its energy)",
                  "p4_saves_vs_p1_returned"),
                 ("p4_actions_spread", "Expected-actions spread within P4's set (max - min)", "p4_actions_variable")]
SPREAD_MEDIAN_P4 = ("p4_saving_vs_p1_worst_pct", "p4_saves_vs_p1_worst")
MAG_PLOT_P4 = [("p4_saving_vs_p1_worst_pct", "Energy saved vs P1's worst optimal policy (% of its energy)", BLUE,
                "Saving vs P1's worst", "%", "P4 never saves energy\nagainst P1's worst", list(range(0, 105, 5))),
               ("p4_saving_vs_p1_returned_pct", "Energy saved vs P1's returned policy (% of its energy)", ORANGE,
                "Saving vs P1's returned policy", "%", "P1's returned policy is always\nenergy-optimal",
                list(range(0, 105, 5)))]

# P3-specific descriptions of the five missions (P3's set = P2's minimum-energy policies)
NOTES_P3 = {
    "M1": {"purpose": "P3 keeps P2's safe detour around the risky diagonal (success 1) and its minimum energy; "
                      "the P2 planner's policy already has it.",
           "navigation": "CH > G > CH2 (22 + 8 = 30, two moves, success 1). Recharging at the full charger CH "
                         "before leaving is a zero-energy loop, so actions and recharges stay unbounded over P3's "
                         "set; the planner never takes it."},
    "M2": {"purpose": "P3 removes the 45-unit routes and the charger round trips that P2 allows: energy is fixed at "
                      "24 (the P2 planner returns E > C > B > A, 45).",
           "navigation": "E > CH > B > A (8 + 8 + 8 = 24). The LP vertex recharges at CH when it arrives with 90 "
                         "(a zero-energy recharge that leaves the energy unchanged): 3.5 expected actions, 0.5 "
                         "recharges, against P3's minimum of 3 actions."},
    "M3": {"purpose": "At battery 50 the only minimum-energy way through the volatile corridor D–F recharges first: "
                      "every P3 policy recharges (P2's returned policy consumes 49).",
           "navigation": "B > CH +R > D > F (energy 42 in expectation, four actions, one recharge, success 1)."},
    "M4": {"purpose": "P3 keeps P2's safe approach (success 1, no diagonal) at its minimum energy, 21 units below "
                      "the P2 planner's policy.",
           "navigation": "A > B > CH > G > CH2 or A > B > CH > E > CH2 (46). The LP vertex recharges at CH when it "
                         "arrives with 88 (zero energy): 4.25 expected actions, 0.25 recharges."},
    "M5": {"purpose": "Two targets with a necessary recharge: P3 recharges once at CH2, avoids the diagonal and "
                      "consumes 62, 21 units below the P2 planner's policy.",
           "navigation": "CH2 +R > G > CH > B > A > B > CH (62, seven actions, one recharge, success 1)."},
}

FINDINGS_P3 = [
    ("p3_success_variable", "Success varies within P3's set",
     "P3's optimal set contains policies with different success probabilities (impossible: success = V2)",
     "p3_success_variable"),
    ("p3_energy_variable", "Energy varies within P3's set",
     "P3's optimal set contains policies with different expected energy (impossible by definition)",
     "p3_energy_variable"),
    ("p3_actions_variable", "Actions vary", "P3's expected actions are not fixed", "p3_actions_variable"),
    ("p3_actions_unbounded", "Actions unbounded", "P3's expected actions have no finite maximum",
     "p3_actions_unbounded"),
    ("p3_recharges_variable", "Recharges vary", "P3's expected recharges are not fixed", "p3_recharges_variable"),
    ("p3_recharges_unbounded", "Recharges unbounded", "P3's expected recharges have no finite maximum",
     "p3_recharges_unbounded"),
    ("p3_energy_unbounded", "Energy unbounded", "P3's expected energy has no finite maximum (impossible: fixed)",
     "p3_energy_unbounded"),
    ("p3_end_component", "Loops in P3's set", "P3's set has an end component", "p3_end_component"),
    ("p3_free_self_loop_exists", "Recharge at a full charger available",
     "P3's set contains the zero-energy self-loop of recharging at a full charger", "p3_free_self_loop_exists"),
    ("p3_zero_energy_loop_exists", "Other zero-energy loop available",
     "P3's set contains a zero-energy end component other than a full-charger recharge",
     "p3_zero_energy_loop_exists"),
    ("p3_energy_cycle_exists", "Energy-consuming loop available",
     "P3's set contains an energy-consuming end component (impossible: it would raise the energy)",
     "p3_energy_cycle_exists"),
    ("p3_actions_unbounded_by_free_loop", "Actions unbounded by a full-charger recharge",
     "P3's actions are unbounded and recharging at a full charger is responsible",
     "p3_actions_unbounded_by_free_loop"),
    ("p3_energy_actions_tradeoff", "Trade-off: min energy vs min actions",
     "no P3 policy attains both the minimum energy and the minimum expected actions of P3's set "
     "(impossible: every P3 policy has minimum energy)", "p3_energy_actions_tradeoff"),
    ("p3_recharges", "Some P3 policy recharges", "P3's maximum expected recharges are positive", "p3_recharges"),
    ("p3_necessary_recharges", "Every P3 policy recharges", "P3's minimum expected recharges are positive",
     "p3_necessary_recharges"),
    ("p3_success_below_one", "Failure risk unavoidable",
     "V2(x0) < 1: the maximum success probability over all policies is below 1", "p3_success_below_one"),
    ("p3_disc_variable", "Discounted value varies",
     f"the reporting discounted value (γ = {GAMMA}) is not fixed over P3's set", "p3_disc_variable"),
    ("p3_disc_inf_zero", "Discounted value approaches 0",
     "the infimum of the discounted value over P3's set is 0 (arbitrary zero-energy delays are optimal)",
     "p3_disc_inf_zero"),
    ("p3_bounded", "P3 bounded in every metric", "no metric is unbounded over P3's set", "p3_bounded"),
    ("p3_saves_vs_p2_returned", "P3 saves energy vs P2's returned policy",
     "P3's energy is below that of the policy the P2 planner returns (relative tolerance 1e-6)",
     "p3_saves_vs_p2_returned"),
    ("p3_saves_material_vs_p2_returned", "Material saving vs P2's returned policy",
     "the saving against P2's returned policy is >= 1 unit and >= 2% of that policy's energy",
     "p3_saves_material_vs_p2_returned"),
    ("p2_returned_energy_optimal", "P2's returned policy is already energy-optimal",
     "the policy the P2 planner returns has P3's (minimum) energy", "p2_returned_energy_optimal"),
    ("p2_set_energy_unbounded", "P2's energy unbounded",
     "the expected energy is unbounded over P2's optimal set (P3 fixes it)", "p2_set_energy_unbounded"),
    ("p3_saves_vs_p2_worst", "P3 saves energy vs P2's worst optimal policy",
     "P3's energy is below the supremum of the energy over P2's optimal set", "p3_saves_vs_p2_worst"),
    ("p3_success_differs_p2_returned", "Success differs from P2's returned policy",
     "P3's success probability differs from that of the policy the P2 planner returns (impossible: both V2)",
     "p3_success_differs_p2_returned"),
]
PREVALENCE_P3 = ["p3_saves_vs_p2_returned", "p3_saves_material_vs_p2_returned", "p2_returned_energy_optimal",
                 "p2_set_energy_unbounded", "p3_actions_variable", "p3_actions_unbounded",
                 "p3_actions_unbounded_by_free_loop", "p3_recharges", "p3_necessary_recharges",
                 "p3_success_below_one", "p3_disc_inf_zero", "p3_bounded"]
BREAKDOWN_P3 = [f[0] for f in FINDINGS_P3]
HEADLINE_P3 = [("p3_saves_material_vs_p2_returned", "Material saving vs P2's returned policy", BLUE),
               ("p3_actions_unbounded", "Actions unbounded (free recharge)", ORANGE),
               ("p3_necessary_recharges", "Every P3 policy recharges", AQUA)]
MAGNITUDES_P3 = [("p3_saving_vs_p2_returned", "Energy saved vs P2's returned policy (energy units)",
                  "p3_saves_vs_p2_returned"),
                 ("p3_saving_vs_p2_returned_pct", "Energy saved vs P2's returned policy (% of its energy)",
                  "p3_saves_vs_p2_returned"),
                 ("p3_saving_vs_p2_worst_bounded", "Energy saved vs P2's worst optimal policy, where P2's energy "
                  "is bounded (energy units)", "p3_saves_vs_p2_worst"),
                 ("p3_actions_spread", "Bounded expected-actions spread within P3's set (max - min)",
                  "p3_actions_variable_bounded"),
                 ("p3_max_success", "Maximum success probability V2(x0), where below 1", "p3_success_below_one")]
SPREAD_MEDIAN_P3 = ("p3_saving_vs_p2_returned_pct", "p3_saves_vs_p2_returned")
MAG_PLOT_P3 = [("p3_saving_vs_p2_returned_pct", "Energy saved vs P2's returned policy (% of its energy)", BLUE,
                "Saving vs P2's returned policy", "%", "P2's returned policy is always\nenergy-optimal",
                list(range(0, 105, 5))),
               ("p3_actions_spread", "P3 max − min expected actions (bounded ranges)", ORANGE,
                "Bounded actions spread", "", "actions never vary within\na bounded range", 20)]

NOTES = NOTES_P1
FINDINGS = FINDINGS_P1
PREVALENCE = PREVALENCE_P1
BREAKDOWN = BREAKDOWN_P1
HEADLINE = HEADLINE_P1
MAGNITUDES = MAGNITUDES_P1
SPREAD_MEDIAN = SPREAD_MEDIAN_P1
MAG_PLOT = MAG_PLOT_P1


def configure(planner: str) -> None:
    """Select the planner of this run (module-level spec, like explore_policy_sets.py)."""
    global SETS, PLANNER, NOTES, FINDINGS, PREVALENCE, BREAKDOWN, HEADLINE, MAGNITUDES, SPREAD_MEDIAN, MAG_PLOT
    spec = globals()
    PLANNER, SETS = planner, (planner,)
    NOTES, FINDINGS, PREVALENCE = spec[f"NOTES_{planner}"], spec[f"FINDINGS_{planner}"], spec[f"PREVALENCE_{planner}"]
    BREAKDOWN, HEADLINE, MAGNITUDES = (spec[f"BREAKDOWN_{planner}"], spec[f"HEADLINE_{planner}"],
                                       spec[f"MAGNITUDES_{planner}"])
    SPREAD_MEDIAN, MAG_PLOT = spec[f"SPREAD_MEDIAN_{planner}"], spec[f"MAG_PLOT_{planner}"]


# ------------------------------------------------------------------ helpers
def b(x) -> bool:
    return x is True or x == "True"


def num(x) -> float | None:
    return None if x in ("", None) else float(x)


def status_upper(r: dict, s: str, m: str) -> str:
    if b(r[f"{s}_{m}_unbounded"]):
        return "unbounded"
    return "attained" if b(r[f"{s}_{m}_hi_att"]) else "not attained"


def status_lower(r: dict, s: str, m: str) -> str:
    return "attained" if b(r[f"{s}_{m}_lo_att"]) else "not attained"


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def read_csv(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def pct(k: int, n: int) -> float | None:
    return round(100.0 * k / n, 2) if n else None


def q(xs: list[float], p: float) -> float:
    xs = sorted(xs)
    i = (len(xs) - 1) * p
    lo, hi = math.floor(i), math.ceil(i)
    return xs[lo] + (xs[hi] - xs[lo]) * (i - lo)


def g(x, d: int = 4) -> str:
    if x is None or x == "":
        return "–"
    if isinstance(x, float) and math.isinf(x):
        return "∞"
    return f"{x:.{d}g}"


def close(x: float, y: float, rtol: float = 1e-9) -> bool:
    return x == y or abs(x - y) <= rtol * max(1.0, abs(x), abs(y))


# ------------------------------------------------------------------ part 1: five missions (computed)
def range_row(mid: str, formula: str, loc: str, battery: int, s, capacity: int = 100, extra: dict | None = None) -> dict:
    from explore_policy_sets import ec_kind
    row = {"mission": mid, "formula": formula, "initial_state": f"({loc}, {battery})", "planner": PLANNER}
    for m in METRICS:
        r = s.ranges[m]
        row[f"{m}_range"] = r.text()
        row[f"{m}_lower"] = r.lower
        row[f"{m}_lower_status"] = "attained" if r.lower_attained else "not attained"
        row[f"{m}_upper"] = r.upper
        row[f"{m}_upper_status"] = ("unbounded" if r.unbounded else
                                    "attained" if r.upper_attained else "not attained")
        row[f"{m}_unbounded_by"] = "+".join(sorted({ec_kind(ec, capacity) for ec in r.unbounded_by}))
    row["end_components"] = len(s.end_components)
    row["certified"] = s.mask.separated
    row["mask_min_excluded_gap"] = s.mask.min_excluded_gap if s.mask.min_excluded_gap is not None else ""
    row["mask_max_included_deficit"] = s.mask.max_included_deficit
    row["minE_actions_min"] = s.checks["minE_actions_min"]
    row["minE_success_max"] = s.checks["minE_success_max"]
    if extra:
        kinds = Counter(ec_kind(ec, capacity) for ec in s.end_components)
        row.update({f"ec_{k}": kinds.get(k, 0) for k in ("free_self_loop", "zero_energy", "energy_cycle")})
        row.update(extra)
    return row


def tradeoff_ranges(out: Path, mc_root: Path) -> list[dict]:
    return {"P1": tradeoff_ranges_p1, "P2": tradeoff_ranges_p2, "P3": tradeoff_ranges_p3,
            "P4": tradeoff_ranges_p4}[PLANNER](out, mc_root)


def mc_cross_check(rows: list[dict], mc_root: Path) -> int:
    """Ranges must agree with the Monte Carlo theory files (if produced already); returns missions checked."""
    checked = 0
    if mc_root.exists():
        mc_dirs = {p.name.split("_")[0]: p for p in mc_root.iterdir() if p.is_dir()}
        for row, (mid, _, _, battery) in zip(rows, MC_MISSIONS):
            f = mc_dirs.get(mid, Path("-")) / f"b{battery:03d}" / "theory" / "ranges.csv"
            if f.exists():
                mc = {x["set"]: x for x in read_csv(f)}[PLANNER]
                for m in METRICS:
                    for k in ("lower", "upper"):
                        if not close(float(mc[f"{m}_{k}"]), float(row[f"{m}_{k}"])):
                            raise RuntimeError(f"{mid} {m}_{k}: Monte Carlo theory {mc[f'{m}_{k}']} != {row[f'{m}_{k}']}")
                checked += 1
    return checked


def tradeoff_ranges_p1(out: Path, mc_root: Path) -> list[dict]:
    from robot_env import RobotMDP, State, load_config
    from robot_env.planners.p1_discounted_reachability import plan
    from robot_env.analysis.policy_sets import analyze_optimal_set

    mdp = RobotMDP(load_config(str(CONFIG)))
    rows = []
    md = ["# Theoretical trade-off ranges: five selected missions (P1, reward-based formulation)", "",
          "Exact ranges of the five metrics over P1's full set of discounted-reachability-optimal stationary "
          "(randomized) policies, infinite horizon (`robot_env/analysis/policy_sets.py`, `analyze_optimal_set`). Environment "
          f"`grid_onediag.yaml`, discount γ = {GAMMA}. These are the missions of the Monte Carlo experiments "
          "(`evaluations/planners/P1/exp3_montecarlo/`).", "",
          "**Formulation.** Reward R = 1 on entering the accepting set (accepting DFA state, no physical failure), "
          "0 otherwise; every terminal state has zero continuation value. The discounted value of a policy is "
          "V^π(x₀) = E[Σ_t γ^t r_t] = E[γ^(T−1) 1{success}]: a success after n actions is worth γ^(n−1).", "",
          "**Notation.** A single value: the metric is the same for every optimal policy. `[a, b]`: both bounds "
          "attained by some optimal policy. `(a, …`: infimum approached but not attained. `…, ∞)`: unbounded.", "",
          "**Trade-off probes.** `minE_actions_min` is the smallest expected number of actions among P1's "
          "minimum-energy policies, `minE_success_max` their largest success probability (exact LPs over the "
          "minimum-energy face). If the first exceeds P1's minimum actions, or the second is below P1's maximum "
          "success, no single P1 policy is best in both metrics.", ""]
    for mid, formula, loc, battery in MC_MISSIONS:
        p1 = plan(formula, mdp, GAMMA)
        x0 = p1.lift(State(loc, battery))
        if p1.is_terminal(x0) or not p1.is_feasible(x0):
            raise RuntimeError(f"{mid}: initial state is not comparative")
        s = analyze_optimal_set(p1, State(loc, battery), GAMMA)["P1"]
        if not s.mask.separated:
            raise RuntimeError(f"{mid}: P1 mask not certified")
        row = range_row(mid, formula, loc, battery, s)
        rows.append(row)
        md += [f"## {mid}: `{formula}` from ({loc}, {battery})", "", NOTES[mid]["purpose"], "",
               "| Metric | P1 |", "|---|---|"]
        md += [f"| {METRIC_NAME[m]} | {row[f'{m}_range']} |" for m in METRICS]
        tr = []
        if row["minE_actions_min"] > row["actions_lower"] + TOL * max(1.0, row["actions_lower"]):
            tr.append(f"minimum energy needs {g(row['minE_actions_min'])} expected actions against P1's minimum "
                      f"{g(row['actions_lower'])}")
        if row["minE_success_max"] < row["success_upper"] - TOL:
            tr.append(f"minimum energy reaches success {g(row['minE_success_max'])} at most, against P1's maximum "
                      f"{g(row['success_upper'])}")
        md += ["", "All metrics bounded; P1's set has no end component (as the theory requires).",
               "Trade-off probes: " + ("; ".join(tr) + "." if tr else
                                       "the minimum-energy policies also attain P1's minimum actions and maximum "
                                       "success (no trade-off among these metrics)."), "",
               f"*Behaviour.* {NOTES[mid]['navigation']}", ""]
    # cross-check against the Monte Carlo theory files, if they exist already
    checked = mc_cross_check(rows, mc_root)
    md += ["## Trade-offs across the five missions", ""]
    var = {m: [r["mission"] for r in rows if r[f"{m}_range"].startswith("[")] for m in METRICS}
    md += ["- **Fixed over P1's set in every mission:** "
           + ", ".join(METRIC_NAME[m].lower() for m in METRICS if not var[m]) + ".",
           "- **Varying:** " + "; ".join(f"{METRIC_NAME[m].lower()} in {', '.join(var[m])}"
                                         for m in METRICS if var[m]) + ".",
           "- **Energy.** Discounted reachability only rewards arrival time (and success), so P1 is indifferent "
           "between equally fast and equally safe routes of different cost: "
           + ", ".join(f"{r['mission']}: {g(r['energy_lower'])} vs {g(r['energy_upper'])}"
                       for r in rows if r["energy_range"].startswith("[")) + ".",
           "", f"**Numerical certification.** All {len(rows)} P1 sets are certified (`certified = True`): every "
           "excluded action is worse than the optimum by more than 1,000 times the tolerance. "
           + (f"Ranges agree with the Monte Carlo theory files of {checked} missions." if checked else
              "Monte Carlo theory files not produced yet (cross-checked when they are)."), ""]
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "summary.csv", rows)
    (out / "RESULTS.md").write_text("\n".join(md))
    return rows


MECH_DOC = {"energy_cycle": "an energy-consuming loop (charger round trip)",
            "zero_energy": "a zero-energy loop", "free_self_loop": "recharging at a full charger"}


def tradeoff_ranges_p2(out: Path, mc_root: Path) -> list[dict]:
    import numpy as np
    from robot_env import RobotMDP, State, load_config
    from robot_env.planners.p2_undiscounted_reachability import plan
    from robot_env.analysis.policy_sets import analyze_optimal_set
    from robot_env.solvers.occupancy import solve_occupancy_lp, success_coefficients

    mdp = RobotMDP(load_config(str(CONFIG)))
    rows = []
    md = ["# Theoretical trade-off ranges: five selected missions (P2, reward-based formulation)", "",
          "Exact ranges of the five metrics over P2's full set of reachability-optimal stationary (randomized) "
          "policies, infinite horizon (`robot_env/analysis/policy_sets.py`, `analyze_optimal_set`). Environment "
          "`grid_onediag.yaml`. These are the missions of the Monte Carlo experiments "
          "(`evaluations/planners/P2/exp3_montecarlo/`).", "",
          "**Formulation.** Reward R = 1 on entering the accepting set (accepting DFA state, no physical failure), "
          "0 otherwise; every terminal state has zero continuation value; no discount (γ = 1). The value of a "
          "policy is its success probability, V^π(x₀) = P^π(success), and V2 is the least fixed point of the "
          "Bellman operator (value iteration from 0, certified). P2's optimal set is every stationary randomized "
          "policy that uses only reachability-optimal actions (A2) and keeps the success probability at V2(x₀): "
          "policies that loop for a while (end components) are included, since a loop that is eventually left "
          "does not change the success probability.", "",
          f"**Discounted value.** Reported with γ = {GAMMA} for comparison with P1: E[γ^(T−1) 1{{success}}]. P2 "
          "does not optimize it.", "",
          "**Notation.** A single value: the metric is the same for every optimal policy. `[a, b]`: both bounds "
          "attained by some optimal policy. `(a, …`: infimum approached but not attained. `…, ∞)`: unbounded "
          "(the end components responsible are classified as `energy_cycle`, `zero_energy` or `free_self_loop`).",
          "",
          "**Trade-off probe.** `minE_actions_min` is the smallest expected number of actions among P2's "
          "minimum-energy policies (exact LP over the minimum-energy face). If it exceeds P2's minimum actions, no "
          "single P2 policy is best in both. Success is fixed at V2 over the whole set, so `minE_success_max` = "
          "V2 by construction.", "",
          "**Independent check.** `V2_lp` is the maximum success probability over the occupancy measures of all "
          "terminating policies from x₀ (every action allowed; no value iteration); it must equal V2(x₀).", ""]
    for mid, formula, loc, battery in MC_MISSIONS:
        p2 = plan(formula, mdp)
        x0 = p2.lift(State(loc, battery))
        if p2.is_terminal(x0) or not p2.is_feasible(x0):
            raise RuntimeError(f"{mid}: initial state is not comparative")
        s = analyze_optimal_set(p2, State(loc, battery), GAMMA)["P2"]
        if not s.mask.separated:
            raise RuntimeError(f"{mid}: P2 mask not certified")
        c = p2._c
        v2 = p2.policy_value(x0)
        lp = solve_occupancy_lp(c, c.index[x0], np.ones(c.num_pairs, dtype=bool), success_coefficients(c), "max")
        if abs(lp.objective - v2) > 1e-9:
            raise RuntimeError(f"{mid}: max-success LP {lp.objective} != V2 {v2}")
        row = range_row(mid, formula, loc, battery, s, mdp.capacity,
                        extra={"V2": v2, "V2_lp": lp.objective, "V2_lp_gap": abs(lp.objective - v2)})
        rows.append(row)
        md += [f"## {mid}: `{formula}` from ({loc}, {battery})", "", NOTES[mid]["purpose"], "",
               "| Metric | P2 |", "|---|---|"]
        md += [f"| {METRIC_NAME[m]} | {row[f'{m}_range']} |" for m in METRICS]
        unb = [m for m in METRICS if row[f"{m}_upper_status"] == "unbounded"]
        mech = sorted({k for m in unb for k in row[f"{m}_unbounded_by"].split("+") if k})
        ecs = ", ".join(f"{row[f'ec_{k}']} {k}" for k in ("energy_cycle", "zero_energy", "free_self_loop")
                        if row[f"ec_{k}"])
        tr = ("minimum energy needs {} expected actions against P2's minimum {}".format(
            g(row["minE_actions_min"]), g(row["actions_lower"]))
              if row["minE_actions_min"] > row["actions_lower"] + TOL * max(1.0, row["actions_lower"]) else "")
        md += ["", f"V2(x₀) = {g(v2, 6)} (independent LP: {g(lp.objective, 6)}). End components in P2's set: "
               f"{row['end_components']}" + (f" ({ecs})" if ecs else "") + ".",
               ("Unbounded: " + ", ".join(METRIC_NAME[m].lower() for m in unb) + ", by "
                + " and ".join(MECH_DOC[k] for k in mech) + "." if unb else "All metrics bounded."),
               "Trade-off probe: " + (tr + "." if tr else "the minimum-energy policies also attain P2's minimum "
                                      "actions (no trade-off between these metrics)."), "",
               f"*Behaviour.* {NOTES[mid]['navigation']}", ""]
    checked = mc_cross_check(rows, mc_root)
    var = {m: [r["mission"] for r in rows if not r[f"{m}_range"][:1].isdigit()] for m in METRICS}
    unb_all = [r["mission"] for r in rows if r["energy_upper_status"] == "unbounded"]
    md += ["## Trade-offs across the five missions", "",
           "- **Fixed over P2's set in every mission:** "
           + (", ".join(METRIC_NAME[m].lower() for m in METRICS if not var[m]) or "none") + " (success = V2 = "
           + ", ".join(f"{r['mission']}: {g(r['V2'], 4)}" for r in rows) + ").",
           "- **Varying:** " + "; ".join(f"{METRIC_NAME[m].lower()} in {', '.join(var[m])}"
                                         for m in METRICS if var[m]) + ".",
           f"- **Unbounded costs.** Energy is unbounded over P2's set in {len(unb_all)} of {len(rows)} missions "
           f"({', '.join(unb_all) or 'none'}): with γ = 1 a loop that is eventually left does not lower the "
           "success probability, so P2 cannot exclude repeated charger round trips. The cheapest P2 policies "
           "consume " + ", ".join(f"{r['mission']}: {g(r['energy_lower'])}" for r in rows) + ".",
           f"- **Discounted value.** P2's set reaches the reporting discounted value at most "
           + ", ".join(f"{r['mission']}: {g(r['discounted_upper'])}" for r in rows)
           + "; its infimum is 0 wherever arbitrary delays are optimal.",
           "", f"**Numerical certification.** All {len(rows)} P2 sets are certified (`certified = True`): every "
           "excluded action is worse than the optimum by more than 1,000 times the tolerance; V2 agrees with the "
           "independent LP in every mission (largest gap "
           f"{max(r['V2_lp_gap'] for r in rows):.1e}). "
           + (f"Ranges agree with the Monte Carlo theory files of {checked} missions." if checked else
              "Monte Carlo theory files not produced yet (cross-checked when they are)."), ""]
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "summary.csv", rows)
    (out / "RESULTS.md").write_text("\n".join(md))
    return rows


def tradeoff_ranges_p3(out: Path, mc_root: Path) -> list[dict]:
    import numpy as np
    from robot_env import RobotMDP, State, load_config
    from robot_env.planners.p2_undiscounted_reachability import plan
    from robot_env.planners.p3_energy_undiscounted_reachability import plan_reachability_energy_from
    from robot_env.planners.base import policy_energy
    from robot_env.analysis.exact_metrics import analyze
    from robot_env.analysis.policy_sets import analyze_optimal_set
    from robot_env.solvers.occupancy import ExtraRow, solve_occupancy_lp, success_coefficients

    mdp = RobotMDP(load_config(str(CONFIG)))
    rows = []
    md = ["# Theoretical trade-off ranges: five selected missions (P3, reward-based formulation)", "",
          "Exact ranges of the five metrics over P3's full set of optimal stationary (randomized) policies, "
          "infinite horizon (`robot_env/analysis/policy_sets.py`, `analyze_optimal_set`). Environment "
          "`grid_onediag.yaml`. These are the missions of the Monte Carlo experiments "
          "(`evaluations/planners/P3/exp3_montecarlo/`).", "",
          "**Formulation.** P3 keeps P2's maximum success probability V2 (reward R = 1 on entering the accepting "
          "set, zero terminal values, γ = 1) and, among those policies, minimizes the expected total energy from "
          "x₀: an LP over the undiscounted occupation measure with flow conservation from x₀, restricted to P2's "
          "certified optimal actions A*_u = A2. A finite feasible occupation measure excludes policies that stay "
          "forever in a loop, so the LP's feasible points are exactly the reachability-optimal terminating "
          "policies. P3's optimal set is the set of the LP's optimal solutions, i.e. P2's minimum-energy "
          "policies; the planner's policy is the normalized optimal occupation measure (P2's action on states "
          "with zero occupation).", "",
          f"**Discounted value.** Reported with γ = {GAMMA} for comparison with P1: E[γ^(T−1) 1{{success}}]. P3 "
          "does not optimize it.", "",
          "**Notation.** A single value: the metric is the same for every optimal policy. `[a, b]`: both bounds "
          "attained. `(a, …`: infimum approached but not attained. `…, ∞)`: unbounded (the end components "
          "responsible are classified as `energy_cycle`, `zero_energy` or `free_self_loop`).", "",
          "**Comparison with P2.** `P2 returned` is the energy of the policy the P2 planner returns; `P2 set` is "
          "the energy range over P2's whole optimal set. P3's energy equals P2's minimum energy by construction.",
          "",
          "**Independent check.** `indep_lp` is the minimum expected energy over the occupancy measures of all "
          "terminating policies from x₀ with success ≥ V2(x₀) − 1e-9 (every action allowed; neither V2's action "
          "set nor value iteration is used); it must agree with P3's LP within |λ|·1e-9 (λ: the success row's "
          "dual).", ""]
    for mid, formula, loc, battery in MC_MISSIONS:
        p2 = plan(formula, mdp)
        x0 = p2.lift(State(loc, battery))
        if p2.is_terminal(x0) or not p2.is_feasible(x0):
            raise RuntimeError(f"{mid}: initial state is not comparative")
        p3 = plan_reachability_energy_from(p2, x0)
        s = analyze_optimal_set(p3, State(loc, battery), GAMMA)["P3"]
        s2 = analyze_optimal_set(p2, State(loc, battery), GAMMA)["P2"]
        if not s.mask.separated:
            raise RuntimeError(f"{mid}: P3 mask not certified")
        c = p2._c
        v2 = p2.policy_value(x0)
        ind = solve_occupancy_lp(c, c.index[x0], np.ones(c.num_pairs, dtype=bool), c.pair_energy, "min",
                                 extra=(ExtraRow("success", success_coefficients(c), ">=", v2 - 1e-9),))
        lam = abs(ind.extra_duals["success"])
        if not -1e-6 <= p3.lp.objective - ind.objective <= lam * 1e-9 + 1e-6:
            raise RuntimeError(f"{mid}: P3 LP {p3.lp.objective} vs independent LP {ind.objective}")
        a = analyze(p3.as_policy(), State(loc, battery), GAMMA)
        e2, e3 = policy_energy(p2, x0).expected_energy, p3.expected_energy(x0)
        extra = {"V2": v2, "lp_objective": p3.lp.objective, "lp_split_states": p3.lp.split_states,
                 "lp_occupied_states": p3.lp.occupied_states, "indep_lp": ind.objective,
                 "indep_lp_success_dual": lam, "planner_energy": e3, "planner_actions": a.expected_actions,
                 "planner_recharges": a.expected_recharges, "planner_discounted": a.discounted_value,
                 "P2_returned_energy": e2, "P2_set_energy_lo": s2.ranges["energy"].lower,
                 "P2_set_energy_hi": s2.ranges["energy"].upper, "saving_vs_P2_returned": max(0.0, e2 - e3)}
        for k, v in (("lp_objective", p3.lp.objective), ("P2_set_energy_lo", extra["P2_set_energy_lo"])):
            if not close(v, s.ranges["energy"].lower, 1e-6):
                raise RuntimeError(f"{mid}: P3 energy {s.ranges['energy'].lower} != {k} {v}")
        row = range_row(mid, formula, loc, battery, s, mdp.capacity, extra=extra)
        rows.append(row)
        md += [f"## {mid}: `{formula}` from ({loc}, {battery})", "", NOTES[mid]["purpose"], "",
               "| Metric | P3 |", "|---|---|"]
        md += [f"| {METRIC_NAME[m]} | {row[f'{m}_range']} |" for m in METRICS]
        unb = [m for m in METRICS if row[f"{m}_upper_status"] == "unbounded"]
        mech = sorted({k for m in unb for k in row[f"{m}_unbounded_by"].split("+") if k})
        ecs = ", ".join(f"{row[f'ec_{k}']} {k}" for k in ("energy_cycle", "zero_energy", "free_self_loop")
                        if row[f"ec_{k}"])
        md += ["", f"V2(x₀) = {g(v2, 6)}. Energy: P3 {g(e3)} (LP {g(p3.lp.objective)}, independent LP "
               f"{g(ind.objective)}); P2 returned {g(e2)} (saving {g(extra['saving_vs_P2_returned'])}); P2 set "
               f"{s2.ranges['energy'].text()}.",
               f"End components in P3's set: {row['end_components']}" + (f" ({ecs})" if ecs else "") + ". "
               + ("Unbounded: " + ", ".join(METRIC_NAME[m].lower() for m in unb) + ", by "
                  + " and ".join(MECH_DOC[k] for k in mech) + "." if unb else "All metrics bounded."),
               f"Planner policy (normalized LP vertex, deterministic on all {p3.lp.occupied_states} occupied "
               f"states): energy {g(e3)}, {g(a.expected_actions)} expected actions, {g(a.expected_recharges)} "
               f"recharges, discounted value {g(a.discounted_value)}.", "",
               f"*Behaviour.* {NOTES[mid]['navigation']}", ""]
    checked = mc_cross_check(rows, mc_root)
    fixed = [m for m in METRICS if all(r[f"{m}_range"][:1].isdigit() for r in rows)]
    var = {m: [r["mission"] for r in rows if not r[f"{m}_range"][:1].isdigit()] for m in METRICS}
    md += ["## Across the five missions", "",
           "- **Fixed over P3's set in every mission:** " + (", ".join(METRIC_NAME[m].lower() for m in fixed)
                                                             or "none") + ".",
           "- **Varying:** " + "; ".join(f"{METRIC_NAME[m].lower()} in {', '.join(var[m])}"
                                         for m in METRICS if var[m]) + ".",
           "- **Why actions stay unbounded.** Recharging at a full charger consumes no energy and keeps the "
           "success probability, so a P3 policy may repeat it any number of times before leaving (an end "
           "component of zero energy). Energy-consuming loops (charger round trips), which make P2's energy "
           "unbounded, are excluded by the energy minimization.",
           "- **Energy saved against the policy the P2 planner returns:** "
           + ", ".join(f"{r['mission']}: {g(r['saving_vs_P2_returned'])}" for r in rows) + ".",
           "- **P2's energy range:** " + ", ".join(f"{r['mission']}: [{g(r['P2_set_energy_lo'])}, "
                                                   f"{g(r['P2_set_energy_hi'])}" + (")" if r['P2_set_energy_hi'] == math.inf else "]")
                                                   for r in rows) + ".",
           "", f"**Numerical certification.** All {len(rows)} P3 sets are certified (`certified = True`): the "
           "minimum-energy face is separated (excluded actions have reduced cost above 1,000 times the tolerance), "
           "on top of P2's certified A2. P3's energy equals the LP optimum, P2's minimum energy and the "
           "independent success-constrained LP in every mission. "
           + (f"Ranges agree with the Monte Carlo theory files of {checked} missions." if checked else
              "Monte Carlo theory files not produced yet (cross-checked when they are)."), ""]
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "summary.csv", rows)
    (out / "RESULTS.md").write_text("\n".join(md))
    return rows


def tradeoff_ranges_p4(out: Path, mc_root: Path) -> list[dict]:
    from robot_env import RobotMDP, State, load_config
    from robot_env.planners.p1_discounted_reachability import plan
    from robot_env.planners.p4_energy_discounted_reachability import plan_energy_from
    from robot_env.analysis.policy_sets import analyze_optimal_set

    mdp = RobotMDP(load_config(str(CONFIG)))
    rows = []
    md = ["# Theoretical trade-off ranges: five selected missions (P4, reward-based formulation)", "",
          "Exact ranges of the five metrics over P4's full set of optimal stationary (randomized) policies, "
          "infinite horizon (`robot_env/analysis/policy_sets.py`, `analyze_optimal_set`). Environment "
          f"`grid_onediag.yaml`, discount γ = {GAMMA}. These are the missions of the Monte Carlo experiments "
          "(`evaluations/planners/P4/exp3_montecarlo/`).", "",
          "**Formulation.** P4 keeps P1's optimal discounted reachability V* (reward R = 1 on entering the "
          "accepting set, zero terminal values) and, among those policies, minimizes the expected total energy "
          "from x₀: an LP over the undiscounted occupation measure, restricted to P1's certified optimal actions "
          "A*_d. γ enters only through V* and A*_d. P4's optimal set is the set of the LP's optimal solutions, "
          "i.e. P1's minimum-energy policies; the planner's policy is the normalized optimal occupation measure.",
          "",
          "**Notation.** A single value: the metric is the same for every optimal policy. `[a, b]`: both bounds "
          "attained by some optimal policy.", "",
          "**Comparison with P1.** `P1 returned` is the energy of the policy the P1 planner returns (its greedy "
          "tie-break); `P1 set` is the energy range over P1's whole optimal set. P4's energy equals P1's minimum "
          "energy by construction; the savings are the differences.", ""]
    for mid, formula, loc, battery in MC_MISSIONS:
        p1 = plan(formula, mdp, GAMMA)
        x0 = p1.lift(State(loc, battery))
        if p1.is_terminal(x0) or not p1.is_feasible(x0):
            raise RuntimeError(f"{mid}: initial state is not comparative")
        p4 = plan_energy_from(p1, x0)
        s = analyze_optimal_set(p4, State(loc, battery), GAMMA)["P4"]
        s1 = analyze_optimal_set(p1, State(loc, battery), GAMMA)["P1"]
        if not s.mask.separated:
            raise RuntimeError(f"{mid}: P4 mask not certified")
        e1, e4 = p4.reference_energy.expected_energy, p4.energy.expected_energy
        extra = {"V_star": p1.policy_value(x0), "lp_objective": p4.lp.objective, "lp_split_states": p4.lp.split_states,
                 "planner_energy": e4, "P1_returned_energy": e1,
                 "P1_set_energy_lo": s1.ranges["energy"].lower, "P1_set_energy_hi": s1.ranges["energy"].upper,
                 "saving_vs_P1_returned": max(0.0, e1 - e4),
                 "saving_vs_P1_worst": max(0.0, s1.ranges["energy"].upper - e4)}
        for k, v in (("lp_objective", p4.lp.objective), ("P1_set_energy_lo", extra["P1_set_energy_lo"])):
            if not close(v, s.ranges["energy"].lower, 1e-6):
                raise RuntimeError(f"{mid}: P4 energy {s.ranges['energy'].lower} != {k} {v}")
        row = range_row(mid, formula, loc, battery, s, mdp.capacity)
        row.update(extra)
        rows.append(row)
        md += [f"## {mid}: `{formula}` from ({loc}, {battery})", "", NOTES[mid]["purpose"], "",
               "| Metric | P4 |", "|---|---|"]
        md += [f"| {METRIC_NAME[m]} | {row[f'{m}_range']} |" for m in METRICS]
        md += ["", f"Energy: P4 {g(e4)}; P1 returned {g(e1)} (saving {g(extra['saving_vs_P1_returned'])}); P1 set "
               f"{s1.ranges['energy'].text()} (saving against the worst {g(extra['saving_vs_P1_worst'])}). "
               f"LP optimum {g(p4.lp.objective)}; normalized policy deterministic on all "
               f"{p4.lp.occupied_states} occupied states.", "",
               f"*Behaviour.* {NOTES[mid]['navigation']}", ""]
    checked = mc_cross_check(rows, mc_root)
    fixed = [m for m in METRICS if all(r[f"{m}_range"][:1] not in "[(" for r in rows)]
    md += ["## Across the five missions", "",
           "- **Fixed over P4's set in every mission:** " + (", ".join(METRIC_NAME[m].lower() for m in fixed) or "none")
           + ": every P4 optimal policy has the same metrics, so P4 determines the behaviour that P1 left open.",
           "- **Energy saved against P1's worst optimal policy:** "
           + ", ".join(f"{r['mission']}: {g(r['saving_vs_P1_worst'])}" for r in rows) + ".",
           "- **Energy saved against the policy the P1 planner returns:** "
           + ", ".join(f"{r['mission']}: {g(r['saving_vs_P1_returned'])}" for r in rows)
           + " (P1's tie-break happens to pick a minimum-energy policy wherever the saving is 0).",
           "", f"**Numerical certification.** All {len(rows)} P4 sets are certified (`certified = True`): the "
           "minimum-energy face is separated (excluded actions have reduced cost above 1,000 times the tolerance), "
           "on top of P1's certified A*_d. P4's energy equals the LP optimum and P1's minimum energy in every "
           "mission. " + (f"Ranges agree with the Monte Carlo theory files of {checked} missions." if checked else
                          "Monte Carlo theory files not produced yet (cross-checked when they are)."), ""]
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "summary.csv", rows)
    (out / "RESULTS.md").write_text("\n".join(md))
    return rows


# ------------------------------------------------------------------ part 2: global statistics
def derived(r: dict) -> dict:
    out = {f[0]: b(r[f[3]]) for f in FINDINGS}
    if PLANNER == "P2":
        rel = num(r["p2_energy_spread_rel"])
        out["p2_actions_variable_bounded"] = b(r["p2_actions_variable_bounded"])
        out["p2_energy_spread"] = num(r["p2_energy_spread"])
        out["p2_energy_spread_pct"] = None if rel is None else 100.0 * rel
        out["p2_actions_spread"] = num(r["p2_actions_spread"])
        out["p2_energy_actions_gap"] = float(r["p2_energy_actions_gap"])
        out["p2_max_success"] = float(r["V2"])
        return out
    if PLANNER == "P3":
        out["p3_actions_variable_bounded"] = b(r["p3_actions_variable_bounded"])
        out["p3_saving_vs_p2_returned"] = float(r["p3_saving_vs_p2_returned"])
        out["p3_saving_vs_p2_returned_pct"] = 100.0 * float(r["p3_saving_vs_p2_returned_rel"])
        out["p3_saving_vs_p2_worst_bounded"] = num(r["p3_saving_vs_p2_worst_bounded"])
        out["p3_actions_spread"] = num(r["p3_actions_spread"])
        out["p3_max_success"] = float(r["V2"])
        return out
    if PLANNER == "P4":
        for key in ("returned", "worst"):
            out[f"p4_saving_vs_p1_{key}"] = float(r[f"p4_saving_vs_p1_{key}"])
            out[f"p4_saving_vs_p1_{key}_pct"] = 100.0 * float(r[f"p4_saving_vs_p1_{key}_rel"])
        out["p4_actions_spread"] = float(r["p4_actions_spread"])
        return out
    out["p1_energy_spread"] = float(r["p1_energy_spread"])
    out["p1_energy_spread_pct"] = 100.0 * float(r["p1_energy_spread_rel"])
    out["p1_success_spread"] = float(r["p1_success_spread"])
    out["p1_actions_spread"] = float(r["p1_actions_spread"])
    out["p1_energy_actions_gap"] = float(r["p1_energy_actions_gap"])
    out["p1_energy_success_gap"] = float(r["p1_energy_success_gap"])
    return out


def standard_row(r: dict) -> dict:
    out = {"family": r["family"], "formula": r["formula"], "location": r["location"],
           "battery": int(r["battery"]), "status": r["status"], "product_states": r["product_states"]}
    comp = r["status"] == "comparative"
    out["certified"] = b(r["all_certain"]) if comp else ""
    if PLANNER == "P2":
        for k in ("V2", "V2_lp", "V2_lp_gap"):
            out[k] = num(r[k]) if comp else ""
    elif PLANNER == "P3":
        for k in ("V2", "P3_lp_objective", "P3_planner_energy", "P3_lp_occupied_states", "P3_lp_split_states",
                  "P3_lp_zero_cost_support", "P3_indep_lp_objective", "P3_indep_lp_success_dual",
                  "P3_indep_lp_gap", "P2_returned_energy", "P2_returned_success", "P2_set_energy_lo",
                  "P2_set_energy_hi"):
            out[k] = num(r[k]) if comp else ""
    else:
        out["V_star"] = num(r["V_star"]) if comp else ""
    if PLANNER == "P4":
        for k in ("P4_lp_objective", "P4_planner_energy", "P1_returned_energy", "P1_returned_success",
                  "P1_set_energy_lo", "P1_set_energy_hi"):
            out[k] = num(r[k]) if comp else ""
    for s in SETS:
        for m in METRICS:
            out[f"{s}_{m}_range"] = r[f"{s}_{m}"] if comp else ""
            out[f"{s}_{m}_lower"] = num(r[f"{s}_{m}_lo"]) if comp else ""
            out[f"{s}_{m}_lower_status"] = status_lower(r, s, m) if comp else ""
            out[f"{s}_{m}_upper"] = num(r[f"{s}_{m}_hi"]) if comp else ""
            out[f"{s}_{m}_upper_status"] = status_upper(r, s, m) if comp else ""
            out[f"{s}_{m}_unbounded_by"] = r[f"{s}_{m}_mechanism"] if comp else ""
        out[f"{s}_certified"] = b(r[f"{s}_mask_separated"]) if comp else ""
        out[f"{s}_mask_min_excluded_gap"] = r[f"{s}_mask_min_excluded_gap"] if comp else ""
        out[f"{s}_mask_max_included_deficit"] = r[f"{s}_mask_max_included_deficit"] if comp else ""
        out[f"{s}_end_components"] = r[f"{s}_end_components"] if comp else ""
        if PLANNER in ("P2", "P3"):
            for kind in ("free_self_loop", "zero_energy", "energy_cycle"):
                out[f"{s}_ec_{kind}"] = r[f"{s}_ec_{kind}"] if comp else ""
        out[f"{s}_minE_actions_min"] = num(r[f"{s}_minE_actions_min"]) if comp else ""
        out[f"{s}_minE_success_max"] = num(r[f"{s}_minE_success_max"]) if comp else ""
    d = derived(r) if comp else {}
    for f in FINDINGS:
        out[f[0]] = d.get(f[0], "")
    for k, _, _ in MAGNITUDES:
        out[k] = d.get(k, "")
    return out


STATUS_DOC = {"comparative": "the mission is neither satisfied nor violated at the start and success is reachable",
              "initially_satisfied": "the initial state already satisfies the mission (trivially satisfied; "
                                     "reported separately)",
              "initially_violated": "the initial state already violates it (DFA trap, e.g. !at_X U ... from X)",
              "infeasible": "success is unreachable from the initial state",
              "error": "a consistency check failed"}


def global_stats(raw: list[dict]) -> tuple[list[dict], dict]:
    comp = [r for r in raw if r["status"] == "comparative"]
    d = {id(r): derived(r) for r in comp}
    rows = []
    n_all, n_comp = len(raw), len(comp)
    for s in STATUSES:
        k = sum(r["status"] == s for r in raw)
        rows.append({"id": f"status_{s}", "finding": f"Status: {s}", "description": STATUS_DOC[s],
                     "count": k, "denominator": n_all, "percent": pct(k, n_all)})
    k = sum(b(r["all_certain"]) for r in comp)
    rows.append({"id": "certified", "finding": f"Certified ({PLANNER} mask separated)",
                 "description": "no near-optimal action could have been misclassified (see certification)",
                 "count": k, "denominator": n_comp, "percent": pct(k, n_comp)})
    if PLANNER == "P2":
        k = sum(float(r["V2_lp_gap"]) <= 1e-9 for r in comp)
        rows.append({"id": "v2_lp_check", "finding": "V2 = independent max-success LP",
                     "description": "the certified V2(x0) equals the maximum success over the occupancy measures "
                                    "of all terminating policies (|gap| <= 1e-9)",
                     "count": k, "denominator": n_comp, "percent": pct(k, n_comp)})
    if PLANNER == "P3":
        k = sum(float(r["P3_indep_lp_gap"]) <= float(r["P3_indep_lp_success_dual"]) * 1e-9
                + 1e-6 * max(1.0, float(r["P3_lp_objective"])) for r in comp)
        rows.append({"id": "p3_indep_lp_check", "finding": "P3 LP = independent success-constrained LP",
                     "description": "P3's LP optimum agrees with the minimum energy over the occupancy measures of "
                                    "all terminating policies with success >= V2 - 1e-9 (every action allowed), "
                                    "within |lambda| 1e-9",
                     "count": k, "denominator": n_comp, "percent": pct(k, n_comp)})
    for fid, label, desc, _ in FINDINGS:
        k = sum(d[id(r)][fid] for r in comp)
        rows.append({"id": fid, "finding": label, "description": desc, "count": k, "denominator": n_comp,
                     "percent": pct(k, n_comp)})
    mags = {}
    for mid, label, cond in MAGNITUDES:
        xs = [d[id(r)][mid] for r in comp if d[id(r)][cond] and d[id(r)][mid] is not None]
        mags[mid] = xs
        row = {"id": mid, "finding": label, "description": f"over scenarios with {cond}",
               "count": len(xs), "denominator": n_comp, "percent": pct(len(xs), n_comp)}
        if xs:
            row.update({"min": min(xs), "median": statistics.median(xs), "p90": q(xs, 0.9), "max": max(xs),
                        "mean": statistics.fmean(xs)})
        rows.append(row)
    for row in rows:
        for c in ("min", "median", "p90", "max", "mean"):
            row.setdefault(c, "")
    return rows, {"comp": comp, "d": d, "mags": mags}


def breakdown(raw: list[dict]) -> list[dict]:
    keys = ([("all", "all")] + [(f, "all") for f in FAMILIES] + [("all", bb) for bb in BATTERIES]
            + [(f, bb) for f in FAMILIES for bb in BATTERIES])
    out = []
    for fam, bat in keys:
        sub = [r for r in raw if fam in ("all", r["family"]) and bat in ("all", int(r["battery"]))]
        comp = [r for r in sub if r["status"] == "comparative"]
        d = [derived(r) for r in comp]
        row = {"family": fam, "battery": bat, "scenarios": len(sub),
               **{s: sum(r["status"] == s for r in sub) for s in STATUSES},
               "certified": sum(b(r["all_certain"]) for r in comp)}
        for f in BREAKDOWN:
            row[f"{f}_pct"] = pct(sum(x[f] for x in d), len(comp))
        key, cond = SPREAD_MEDIAN
        sp = [x[key] for x in d if x[cond] and x[key] is not None]
        row[f"{key}_median"] = statistics.median(sp) if sp else ""
        out.append(row)
    return out


def cross_check_missions(raw: list[dict], tr_path: Path) -> int:
    """The five Experiment-1 missions must have identical ranges in the scenario search."""
    if not tr_path.exists():
        return 0
    index = {(r["formula"], r["location"], int(r["battery"])): r for r in raw}
    n = 0
    for t in read_csv(tr_path):
        loc, bat = t["initial_state"].strip("()").split(", ")
        r = index[(t["formula"], loc, int(bat))]
        if r["status"] != "comparative":
            raise RuntimeError(f"{t['mission']}: not comparative in the scenario search")
        for m in METRICS:
            for k, raw_k in (("lower", "lo"), ("upper", "hi")):
                if not close(float(t[f"{m}_{k}"]), float(r[f"{PLANNER}_{m}_{raw_k}"])):
                    raise RuntimeError(f"{t['mission']} {m}_{k}: Experiment 1 {t[f'{m}_{k}']} != search "
                                       f"{r[f'{PLANNER}_{m}_{raw_k}']}")
        n += 1
    return n


# ------------------------------------------------------------------ plots
def _style():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": INK2,
                         "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2})
    return plt


def _clean(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.set_axisbelow(True)


def _save(fig, folder: Path, name: str, n: int):
    setting = f"γ = {GAMMA}" if PLANNER == "P1" else f"γ = 1, discounted metric at γ = {GAMMA}"
    fig.text(0.01, -0.01, f"Exact theoretical analysis of {n:,} comparable scenarios (grid_onediag, {setting}; "
             f"{PLANNER}, reward-based formulation).", fontsize=6.5, color=INK2)
    for ext in ("png", "pdf"):
        fig.savefig(folder / f"{name}.{ext}", dpi=200 if ext == "png" else None, bbox_inches="tight")


def plots(summary: list[dict], br: list[dict], ctx: dict, folder: Path) -> None:
    plt = _style()
    folder.mkdir(parents=True, exist_ok=True)
    n = len(ctx["comp"])
    by_id = {r["id"]: r for r in summary}
    label = {f[0]: f[1] for f in FINDINGS}

    # 1. prevalence
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    ids = PREVALENCE[::-1]
    vals = [by_id[i]["percent"] for i in ids]
    ax.barh(range(len(ids)), vals, height=0.62, color=BLUE, zorder=2)
    for y, v in enumerate(vals):
        ax.text(v + 1, y, f"{v:.1f}%", va="center", fontsize=7.5, color=INK)
    ax.set_yticks(range(len(ids)))
    ax.set_yticklabels([label[i] for i in ids], fontsize=8, color=INK)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, 108)
    ax.set_xlabel("Share of comparable scenarios (%)")
    ax.xaxis.grid(True, color=GRID, linewidth=0.8, zorder=0)
    ax.set_title(f"How often each property of {PLANNER}'s optimal set occurs", fontsize=10, color=INK, loc="left")
    _clean(ax)
    fig.tight_layout()
    _save(fig, folder, "prevalence", n)
    plt.close(fig)

    # 2-3. by battery and by family
    for name, groups, key, xl in (("by_battery", BATTERIES, "battery", "Initial battery level"),
                                  ("by_family", FAMILIES, "family", "Mission family")):
        rows = {(r[key] if key == "family" else r["battery"]): r for r in br
                if (key == "battery" and r["family"] == "all" and r["battery"] != "all")
                or (key == "family" and r["battery"] == "all" and r["family"] != "all")}
        fig, ax = plt.subplots(figsize=(7.2, 4.0))
        w, gap = 0.26, 0.02
        top = 0.0
        for j, (fid, lab, col) in enumerate(HEADLINE):
            xs = [i + (j - 1) * (w + gap) for i in range(len(groups))]
            ys = [rows[gk][f"{fid}_pct"] or 0.0 for gk in groups]
            top = max(top, *ys)
            ax.bar(xs, ys, w, color=col, label=lab, zorder=2)
            for x, y in zip(xs, ys):
                ax.text(x, y + 0.8, f"{y:.0f}", ha="center", va="bottom", fontsize=6.5, color=INK)
        ax.set_xticks(range(len(groups)))
        ax.set_xticklabels([str(gk) for gk in groups], fontsize=9, color=INK)
        ax.tick_params(axis="x", length=0)
        ax.set_xlabel(xl)
        ax.set_ylabel("Share of comparable scenarios (%)")
        ax.set_ylim(0, min(105, max(10, 1.15 * top + 5)))
        ax.yaxis.grid(True, color=GRID, linewidth=0.8, zorder=0)
        ax.set_title(f"Trade-offs within {PLANNER}'s optimal set by {xl.lower()}", fontsize=10, color=INK, loc="left")
        ax.legend(fontsize=7.5, frameon=False, loc="upper center", ncol=3, bbox_to_anchor=(0.5, -0.2))
        _clean(ax)
        fig.tight_layout()
        _save(fig, folder, name, n)
        plt.close(fig)

    # 4. magnitudes
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.4))
    for ax, (key, xlabel, col, title, unit, empty, bins) in zip(axes, MAG_PLOT):
        xs = ctx["mags"][key]
        if xs:
            med = f"{statistics.median(xs):.1f}{unit}" if unit else f"{statistics.median(xs):.3g}"
            ax.hist(xs, bins=bins, color=col, edgecolor="white", linewidth=1.0, zorder=2)
            ax.set_title(f"{title} ({len(xs):,} scenarios)\nmedian {med}", fontsize=9, color=INK, loc="left")
        elif empty:
            ax.text(0.5, 0.5, empty, ha="center", va="center", fontsize=8.5, color=INK2, transform=ax.transAxes)
        ax.set_xlabel(xlabel)
    axes[0].set_ylabel("Scenarios")
    for ax in axes:
        ax.yaxis.grid(True, color=GRID, linewidth=0.8, zorder=0)
        _clean(ax)
    fig.tight_layout()
    _save(fig, folder, "magnitudes", n)
    plt.close(fig)


# ------------------------------------------------------------------ RESULTS.md (part 2)
def results_md(summary: list[dict], br: list[dict], ctx: dict, raw: list[dict], out: Path, checked: int) -> None:
    {"P1": results_md_p1, "P2": results_md_p2, "P3": results_md_p3,
     "P4": results_md_p4}[PLANNER](summary, br, ctx, raw, out, checked)


def results_md_p1(summary: list[dict], br: list[dict], ctx: dict, raw: list[dict], out: Path, checked: int) -> None:
    by_id = {r["id"]: r for r in summary}
    n_formulas = {f: len({r["formula"] for r in raw if r["family"] == f}) for f in FAMILIES}
    n_comp = len(ctx["comp"])
    errors = [r for r in raw if r["status"] == "error"]

    def line(i):
        r = by_id[i]
        return f"| {r['finding']} | {r['count']:,} / {r['denominator']:,} | {r['percent']:.1f}% |"

    def p(i):
        return f"{by_id[i]['percent']:.1f}%"

    md = ["# Global theoretical scenario analysis (P1, reward-based formulation)", "",
          f"All {len(raw):,} scenarios of the optimal policy-set search: environment `grid_onediag.yaml`, γ = {GAMMA}, "
          f"{sum(n_formulas.values())} LTL formulas × 9 initial locations × 4 initial battery levels (25, 50, 75, 100). "
          "For each scenario, the exact range of each metric over P1's set of discounted-reachability-optimal "
          "stationary (randomized) policies (infinite horizon; no simulation). Raw source: "
          "`evaluations/planners/P1/exp2_scenario_analysis/raw_search/`.", "",
          "**Formulation.** Reward R = 1 on entering the accepting set (accepting DFA state, no physical failure), "
          "0 otherwise; zero terminal continuation values; V^π = E[Σ_t γ^t r_t] = E[γ^(T−1) 1{success}].",
          "", "| Family | Template | Formulas |", "|---|---|---|"]
    md += [f"| {f} | `{FAMILY_DOC[f]}` | {n_formulas[f]} |" for f in FAMILIES]
    md += ["", "## Scenario status", "", "| Status | Scenarios | Share |", "|---|---|---|"]
    md += [line(f"status_{s}") for s in STATUSES]
    md += ["", "Initially satisfied, initially violated and infeasible scenarios are reported separately and "
           f"excluded from the analysis. All findings below are over the {n_comp:,} comparable scenarios.", "",
           "## Main findings", "", "| Finding | Scenarios | Share |", "|---|---|---|"]
    md += [line(f[0]) for f in FINDINGS]
    md += ["", "### Magnitudes", "", "| Quantity | Scenarios | Median | 90th pct | Max |", "|---|---|---|---|---|"]
    for mid, label, _ in MAGNITUDES:
        r = by_id[mid]
        md.append(f"| {label} | {r['count']:,} | {g(r['median'])} | {g(r['p90'])} | {g(r['max'])} |")
    md += ["", "## By family and initial battery", "",
           "Share of comparable scenarios (%). Full table: `breakdown.csv`.", "",
           "| Group | Comparable | Energy varies | Material energy spread | Success varies | Actions vary | "
           "Min E vs min actions | Min E vs max success | Every policy recharges | Median energy spread (%) |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for r in br:
        if (r["family"] == "all") != (r["battery"] == "all") or (r["family"] == r["battery"] == "all"):
            grp = "all" if r["family"] == "all" and r["battery"] == "all" else (
                r["family"] if r["battery"] == "all" else f"battery {r['battery']}")
            md.append(f"| {grp} | {r['comparative']:,} | {r['p1_energy_variable_pct']} | "
                      f"{r['p1_energy_spread_material_pct']} | {r['p1_success_variable_pct']} | "
                      f"{r['p1_actions_variable_pct']} | {r['p1_energy_actions_tradeoff_pct']} | "
                      f"{r['p1_energy_success_tradeoff_pct']} | {r['p1_necessary_recharges_pct']} | "
                      f"{g(r['p1_energy_spread_pct_median'], 3)} |")
    es = by_id["p1_energy_spread_pct"]
    md += ["", "## Interpretation", "",
           f"1. **P1 does not determine energy.** In {p('p1_energy_variable')} of comparable scenarios, equally optimal "
           f"P1 policies consume different expected energy ({p('p1_energy_spread_material')} with a material spread, "
           f"≥ 1 unit and ≥ 2%). Where energy varies, the spread is a median {g(es['median'], 3)}% of the "
           f"most expensive optimal policy's energy (90th percentile {g(es['p90'], 3)}%, up to "
           f"{g(es['max'], 3)}%).",
           f"2. **Other metrics.** Success varies within P1's set in {p('p1_success_variable')} of scenarios, expected "
           f"actions in {p('p1_actions_variable')}, expected recharges in {p('p1_recharges_variable')}. The discounted "
           "value is fixed by definition.",
           f"3. **Lexicographic trade-offs.** In {p('p1_energy_actions_tradeoff')} of scenarios no P1 policy attains "
           f"both P1's minimum energy and its minimum expected actions; in {p('p1_energy_success_tradeoff')} none "
           "attains both the minimum energy and the maximum success.",
           f"4. **Boundedness.** P1 is bounded in every metric in {p('p1_bounded')} of scenarios: its optimal set has "
           "no end component, as the theory requires (a closed nonterminal class earns no reward, so it would have "
           "value 0).",
           f"5. **Recharges and risk.** Some P1 policy recharges in {p('p1_recharges')} of scenarios, every one does in "
           f"{p('p1_necessary_recharges')}; P1's maximum success is below 1 in {p('p1_success_below_one')} "
           "(this does not say whether the risk could be avoided: maximum success probability is not computed here).",
           "", "## Plots", "",
           "- `plots/prevalence`: share of scenarios showing each property of P1's optimal set.",
           "- `plots/by_battery`, `plots/by_family`: the three headline trade-offs by initial battery and mission family.",
           "- `plots/magnitudes`: distributions of the energy spread and of the success spread within P1's set.",
           "PNG and PDF versions of each.", "",
           "## Definitions and numerical certification", "",
           "**Bounds** (`scenarios.csv`, per metric): `lower`, `upper` and their status. `attained`: some optimal "
           "policy achieves it. `not attained`: approached arbitrarily closely but never reached. `unbounded` "
           "(upper = inf): no finite bound.", "",
           "**Certification.** `P1_certified` (raw `mask_separated`): the set of optimal actions is separated, i.e. "
           "every excluded action is worse than the optimum by more than 1,000 times the numerical tolerance, so no "
           "near-optimal action could have been misclassified. `P1_mask_min_excluded_gap` is the smallest such gap "
           f"and `P1_mask_max_included_deficit` the largest deficit of an included action. {by_id['certified']['count']:,} "
           f"of {n_comp:,} comparable scenarios are certified.", "",
           "**Consistency.** Every comparable scenario passed four identities implied by the definitions (P1's "
           "discounted value is fixed and equals V*, its minimum energy equals the minimum-energy face LP, every "
           "metric is bounded, and the discounted value does not exceed the success probability); "
           + (f"{len(errors)} scenario(s) raised an error." if errors else "there were no errors.")
           + (f" The five Experiment-1 missions have identical ranges here ({checked} checked)." if checked else ""),
           "", "**Flag definitions** (column names in `scenarios.csv`, rows of `summary.csv`):", ""]
    md += [f"- `{f[0]}`: {f[2]}." for f in FINDINGS]
    md += [f"- `{k}`: {lab.lower()}." for k, lab, _ in MAGNITUDES]
    md += [f"- Tolerance for strict comparisons: {TOL:g}.", ""]
    (out / "RESULTS.md").write_text("\n".join(md))


def results_md_p2(summary: list[dict], br: list[dict], ctx: dict, raw: list[dict], out: Path, checked: int) -> None:
    by_id = {r["id"]: r for r in summary}
    n_formulas = {f: len({r["formula"] for r in raw if r["family"] == f}) for f in FAMILIES}
    n_comp = len(ctx["comp"])
    errors = [r for r in raw if r["status"] == "error"]
    gaps = [float(r["V2_lp_gap"]) for r in ctx["comp"]]

    def line(i):
        r = by_id[i]
        return f"| {r['finding']} | {r['count']:,} / {r['denominator']:,} | {r['percent']:.1f}% |"

    def p(i):
        return f"{by_id[i]['percent']:.1f}%"

    md = ["# Global theoretical scenario analysis (P2, reward-based formulation)", "",
          f"All {len(raw):,} scenarios of the optimal policy-set search: environment `grid_onediag.yaml`, "
          f"{sum(n_formulas.values())} LTL formulas × 9 initial locations × 4 initial battery levels (25, 50, 75, 100). "
          "For each scenario, the exact range of each metric over P2's set of reachability-optimal stationary "
          "(randomized) policies (undiscounted, infinite horizon; no simulation). Raw source: "
          "`evaluations/planners/P2/exp2_scenario_analysis/raw_search/`.", "",
          "**Formulation.** Reward R = 1 on entering the accepting set (accepting DFA state, no physical failure), "
          "0 otherwise; zero terminal continuation values; γ = 1, so V^π = P^π(success) and V2 = max success "
          "probability (least fixed point, certified). P2's set contains every stationary randomized policy that "
          "uses only reachability-optimal actions and keeps the success probability at V2(x₀); loops that are "
          "eventually left (end components) are allowed. The discounted metric is reported at "
          f"γ = {GAMMA} for comparison with P1; P2 does not optimize it.",
          "", "| Family | Template | Formulas |", "|---|---|---|"]
    md += [f"| {f} | `{FAMILY_DOC[f]}` | {n_formulas[f]} |" for f in FAMILIES]
    md += ["", "## Scenario status", "", "| Status | Scenarios | Share |", "|---|---|---|"]
    md += [line(f"status_{s}") for s in STATUSES]
    md += ["", "Initially satisfied, initially violated and infeasible scenarios are reported separately and "
           f"excluded from the analysis. All findings below are over the {n_comp:,} comparable scenarios.", "",
           "## Main findings", "", "| Finding | Scenarios | Share |", "|---|---|---|"]
    md += [line(f[0]) for f in FINDINGS]
    md += ["", "### Magnitudes", "", "| Quantity | Scenarios | Median | 90th pct | Max |", "|---|---|---|---|---|"]
    for mid, label, _ in MAGNITUDES:
        r = by_id[mid]
        md.append(f"| {label} | {r['count']:,} | {g(r['median'])} | {g(r['p90'])} | {g(r['max'])} |")
    md += ["", "## By family and initial battery", "",
           "Share of comparable scenarios (%). Full table: `breakdown.csv`.", "",
           "| Group | Comparable | Energy varies | Energy unbounded | Energy-consuming loop | Energy varies, bounded | "
           "Min E vs min actions | Every policy recharges | Failure unavoidable | Median bounded energy spread (%) |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for r in br:
        if (r["family"] == "all") != (r["battery"] == "all") or (r["family"] == r["battery"] == "all"):
            grp = "all" if r["family"] == "all" and r["battery"] == "all" else (
                r["family"] if r["battery"] == "all" else f"battery {r['battery']}")
            md.append(f"| {grp} | {r['comparative']:,} | {r['p2_energy_variable_pct']} | "
                      f"{r['p2_energy_unbounded_pct']} | {r['p2_energy_cycle_exists_pct']} | "
                      f"{r['p2_energy_variable_bounded_pct']} | {r['p2_energy_actions_tradeoff_pct']} | "
                      f"{r['p2_necessary_recharges_pct']} | {r['p2_success_below_one_pct']} | "
                      f"{g(r['p2_energy_spread_pct_median'], 3)} |")
    es = by_id["p2_energy_spread_pct"]
    no_cycle = by_id["p2_energy_cycle_exists"]["denominator"] - by_id["p2_energy_cycle_exists"]["count"]
    md += ["", "## Interpretation", "",
           f"1. **P2 does not determine energy, and usually does not bound it.** In {p('p2_energy_variable')} of "
           f"comparable scenarios equally optimal P2 policies consume different expected energy; in "
           f"{p('p2_energy_unbounded')} the expected energy is unbounded (expected actions: "
           f"{p('p2_actions_unbounded')}, recharges: {p('p2_recharges_unbounded')}; all three: "
           f"{p('p2_all_unbounded')}). With γ = 1 a loop that is eventually left does not change the success "
           "probability, so P2 cannot rule out repeated detours such as charger round trips.",
           f"2. **Mechanism.** P2's set contains an energy-consuming end component in {p('p2_energy_cycle_exists')} "
           f"of scenarios, and such a loop is responsible for the unbounded energy in "
           f"{p('p2_energy_unbounded_by_energy_cycle')}. In {p('p2_only_free_loops')} the only loops consume no "
           "energy (e.g. recharging at a full charger), which makes actions unbounded but not energy.",
           f"3. **Bounded variation.** Where energy varies but stays bounded ({p('p2_energy_variable_bounded')}), "
           + (f"the spread is a median {g(es['median'], 3)}% of the most expensive optimal policy's energy "
              f"(90th percentile {g(es['p90'], 3)}%, up to {g(es['max'], 3)}%)." if es["count"] else
              "there is no such scenario."),
           f"4. **Lexicographic trade-off.** In {p('p2_energy_actions_tradeoff')} of scenarios no P2 policy attains "
           "both P2's minimum energy and its minimum expected actions. Success is fixed at V2 over the whole set, "
           "so there is no energy–success trade-off within P2.",
           f"5. **Time.** The reporting discounted value varies within P2's set in {p('p2_disc_variable')} of "
           f"scenarios; its infimum is 0 in {p('p2_disc_inf_zero')} (arbitrarily long delays are optimal).",
           f"6. **Recharges and risk.** Some P2 policy recharges in {p('p2_recharges')} of scenarios, every one does in "
           f"{p('p2_necessary_recharges')}. Failure is unavoidable (V2 < 1) in {p('p2_success_below_one')}: since V2 "
           "is the maximum success probability over all policies, this risk is intrinsic to the scenario.",
           f"7. **P2_cycle (Experiment 3).** A policy that exploits an energy-consuming cycle while terminating "
           f"almost surely exists in P2's set exactly when it has an energy-consuming end component: "
           f"{by_id['p2_energy_cycle_exists']['count']:,} of {n_comp:,} scenarios. In the other {no_cycle:,} no such "
           "policy exists theoretically.",
           "", "## Plots", "",
           "- `plots/prevalence`: share of scenarios showing each property of P2's optimal set.",
           "- `plots/by_battery`, `plots/by_family`: unbounded energy, bounded energy variation and the energy–actions "
           "trade-off by initial battery and mission family.",
           "- `plots/magnitudes`: distributions of the bounded energy spread and of the bounded actions spread within "
           "P2's set.",
           "PNG and PDF versions of each.", "",
           "## Definitions and numerical certification", "",
           "**Bounds** (`scenarios.csv`, per metric): `lower`, `upper` and their status. `attained`: some optimal "
           "policy achieves it. `not attained`: approached arbitrarily closely but never reached. `unbounded` "
           "(upper = inf): no finite bound; `unbounded_by` names the classes of the end components responsible "
           "(`energy_cycle`: consumes energy; `zero_energy`: any other zero-energy loop; `free_self_loop`: "
           "recharging at a full charger).", "",
           "**Certification.** `P2_certified` (raw `mask_separated`): the set of optimal actions is separated, i.e. "
           "every excluded action is worse than the optimum by more than 1,000 times the numerical tolerance. "
           f"{by_id['certified']['count']:,} of {n_comp:,} comparable scenarios are certified. V2 itself carries a "
           "Knaster–Tarski certificate (the Bellman operator does not increase the exact value of the extracted "
           "policy, so it is the least fixed point).", "",
           f"**Independent optimality check.** In {by_id['v2_lp_check']['count']:,} of {n_comp:,} scenarios the "
           "certified V2(x₀) equals the maximum success probability over the occupancy measures of all terminating "
           f"policies (every action allowed, no value iteration; largest gap {max(gaps) if gaps else 0:.1e}).", "",
           "**Consistency.** Every comparable scenario passed the identities implied by the definitions (success "
           "is fixed over P2's set and equals V2, the minimum energy equals the minimum-energy face LP, and the "
           "discounted value does not exceed the success probability); "
           + (f"{len(errors)} scenario(s) raised an error." if errors else "there were no errors.")
           + (f" The five Experiment-1 missions have identical ranges here ({checked} checked)." if checked else ""),
           "", "**Flag definitions** (column names in `scenarios.csv`, rows of `summary.csv`):", ""]
    md += [f"- `{f[0]}`: {f[2]}." for f in FINDINGS]
    md += [f"- `{k}`: {lab[0].lower() + lab[1:]}." for k, lab, _ in MAGNITUDES]
    md += [f"- Tolerance for strict comparisons: {TOL:g}.", ""]
    (out / "RESULTS.md").write_text("\n".join(md))


def results_md_p3(summary: list[dict], br: list[dict], ctx: dict, raw: list[dict], out: Path, checked: int) -> None:
    by_id = {r["id"]: r for r in summary}
    n_formulas = {f: len({r["formula"] for r in raw if r["family"] == f}) for f in FAMILIES}
    n_comp = len(ctx["comp"])
    errors = [r for r in raw if r["status"] == "error"]
    splits = sum(int(r["P3_lp_split_states"]) > 0 for r in ctx["comp"])
    zero_supp = sum(int(r["P3_lp_zero_cost_support"]) > 0 for r in ctx["comp"])
    gaps = [float(r["P3_indep_lp_gap"]) for r in ctx["comp"]]
    unc = [r for r in ctx["comp"] if not b(r["all_certain"])]
    own = {"p3_saves", "p2_returned", "p2_set", "p3_success_differs"}

    def line(i):
        r = by_id[i]
        return f"| {r['finding']} | {r['count']:,} / {r['denominator']:,} | {r['percent']:.1f}% |"

    def p(i):
        return f"{by_id[i]['percent']:.1f}%"

    def n(i):
        return f"{by_id[i]['count']:,}"

    def mag(i):
        r = by_id[i]
        return (f"median {g(r['median'], 3)}, 90th percentile {g(r['p90'], 3)}, max {g(r['max'], 3)}"
                if r["count"] else "no such scenario")

    md = ["# Global theoretical scenario analysis (P3, reward-based formulation)", "",
          f"All {len(raw):,} scenarios of the optimal policy-set search: environment `grid_onediag.yaml`, "
          f"{sum(n_formulas.values())} LTL formulas × 9 initial locations × 4 initial battery levels (25, 50, 75, 100). "
          "For each scenario, the exact range of each metric over P3's set of optimal stationary (randomized) "
          "policies (undiscounted, infinite horizon; no simulation), and P3's energy against P2's. Raw source: "
          "`evaluations/planners/P3/exp2_scenario_analysis/raw_search/`.", "",
          "**Formulation.** P3 keeps P2's maximum success probability V2 (γ = 1) and minimizes the expected total "
          "energy from x₀ over the undiscounted occupation measures with flow conservation, restricted to P2's "
          "certified optimal actions A2. A finite occupation measure excludes never-ending loops, so the LP ranges "
          "exactly over the reachability-optimal terminating policies. Its optimal set is P2's minimum-energy face; "
          "its policy is the normalized optimal occupation measure (computed per scenario from x₀). The discounted "
          f"metric is reported at γ = {GAMMA} for comparison with P1; P3 does not optimize it.",
          "", "| Family | Template | Formulas |", "|---|---|---|"]
    md += [f"| {f} | `{FAMILY_DOC[f]}` | {n_formulas[f]} |" for f in FAMILIES]
    md += ["", "## Scenario status", "", "| Status | Scenarios | Share |", "|---|---|---|"]
    md += [line(f"status_{s}") for s in STATUSES]
    md += ["", "Initially satisfied, initially violated and infeasible scenarios are reported separately and "
           f"excluded from the analysis. All findings below are over the {n_comp:,} comparable scenarios.", "",
           "## Main findings", "", "### Within P3's optimal set (same protocol as P1, P2 and P4)", "",
           "| Finding | Scenarios | Share |", "|---|---|---|"]
    md += [line(f[0]) for f in FINDINGS if not f[0].startswith(tuple(own))]
    md += ["", "### P3 against P2 (additional results)", "", "| Finding | Scenarios | Share |", "|---|---|---|"]
    md += [line(f[0]) for f in FINDINGS if f[0].startswith(tuple(own))]
    md += ["", "### Magnitudes", "", "| Quantity | Scenarios | Median | 90th pct | Max |", "|---|---|---|---|---|"]
    for mid, label, _ in MAGNITUDES:
        r = by_id[mid]
        md.append(f"| {label} | {r['count']:,} | {g(r['median'])} | {g(r['p90'])} | {g(r['max'])} |")
    md += ["", "## By family and initial battery", "",
           "Share of comparable scenarios (%). Full table: `breakdown.csv`.", "",
           "| Group | Comparable | Actions unbounded | Every policy recharges | Failure unavoidable | P2 energy "
           "unbounded | Saves vs P2 returned | Material vs P2 returned | Median saving vs P2 returned (%) |",
           "|---|---|---|---|---|---|---|---|---|"]
    for r in br:
        if (r["family"] == "all") != (r["battery"] == "all") or (r["family"] == r["battery"] == "all"):
            grp = "all" if r["family"] == "all" and r["battery"] == "all" else (
                r["family"] if r["battery"] == "all" else f"battery {r['battery']}")
            md.append(f"| {grp} | {r['comparative']:,} | {r['p3_actions_unbounded_pct']} | "
                      f"{r['p3_necessary_recharges_pct']} | {r['p3_success_below_one_pct']} | "
                      f"{r['p2_set_energy_unbounded_pct']} | {r['p3_saves_vs_p2_returned_pct']} | "
                      f"{r['p3_saves_material_vs_p2_returned_pct']} | "
                      f"{g(r['p3_saving_vs_p2_returned_pct_median'], 3)} |")
    md += ["", "## Interpretation", "",
           "1. **P3 determines success and energy.** Over P3's optimal set, success varies in "
           f"{p('p3_success_variable')} of scenarios (it is V2 by construction) and energy in "
           f"{p('p3_energy_variable')}; energy is unbounded in {p('p3_energy_unbounded')} and an energy-consuming "
           f"loop survives in {p('p3_energy_cycle_exists')}. The energy minimization removes every charger round "
           "trip that makes P2's energy unbounded.",
           f"2. **Actions and recharges stay open.** Expected actions vary in {p('p3_actions_variable')} of "
           f"scenarios and are unbounded in {p('p3_actions_unbounded')} (recharges: "
           f"{p('p3_recharges_unbounded')}), always because recharging at a full charger is a zero-energy loop "
           f"({p('p3_actions_unbounded_by_free_loop')}; other zero-energy loops: "
           f"{p('p3_zero_energy_loop_exists')}). Such delays leave success and energy unchanged, so P3 cannot "
           f"exclude them; the reporting discounted value therefore has infimum 0 in {p('p3_disc_inf_zero')}. "
           f"P3 is bounded in every metric in {p('p3_bounded')}.",
           f"3. **No lexicographic trade-off.** Every P3 policy has the minimum energy, so the energy–actions probe "
           f"finds no trade-off ({p('p3_energy_actions_tradeoff')}).",
           f"4. **Energy saved against the policy P2 returns.** P2's returned policy is already energy-optimal in "
           f"{p('p2_returned_energy_optimal')} of scenarios; P3 saves energy in {p('p3_saves_vs_p2_returned')} "
           f"({p('p3_saves_material_vs_p2_returned')} materially, ≥ 1 unit and ≥ 2%), by "
           f"{mag('p3_saving_vs_p2_returned_pct')} % of the returned policy's energy where it does.",
           f"5. **Energy saved against P2's set.** P2's energy is unbounded in {p('p2_set_energy_unbounded')} of "
           f"scenarios; P3 consumes less than P2's most expensive (or unbounded) optimal policies in "
           f"{p('p3_saves_vs_p2_worst')}. Success is the same as P2's returned policy everywhere "
           f"({n('p3_success_differs_p2_returned')} scenario(s) differ).",
           f"6. **Recharges and risk.** Some P3 policy recharges in {p('p3_recharges')} of scenarios, every one does "
           f"in {p('p3_necessary_recharges')}. Failure is unavoidable (V2 < 1) in {p('p3_success_below_one')}.",
           "", "## Plots", "",
           "- `plots/prevalence`: share of scenarios showing each property (within P3's set and against P2).",
           "- `plots/by_battery`, `plots/by_family`: material savings against P2's returned policy, unbounded "
           "actions and necessary recharges, by initial battery and mission family.",
           "- `plots/magnitudes`: distributions of the relative energy saved against P2's returned policy and of the "
           "bounded actions spread within P3's set.",
           "PNG and PDF versions of each.", "",
           "## Definitions and numerical certification", "",
           "**Bounds** (`scenarios.csv`, per metric): `lower`, `upper` and their status, as for P2; `unbounded_by` "
           "names the classes of the end components responsible.", "",
           "**Certification.** `P3_certified` (raw `mask_separated`): P3's minimum-energy face is separated (every "
           "excluded A2 action has a reduced cost above 1,000 times the tolerance), on top of P2's certified A2. "
           f"{by_id['certified']['count']:,} of {n_comp:,} comparable scenarios are certified"
           + (f". The {len(unc)} uncertain set(s) keep this criterion and were verified independently "
              "(`scripts/verify_uncertain_sets.py`, `uncertain_sets.csv`): forcing flow through each near-threshold "
              "excluded action and evaluating the resulting policy exactly raises the energy at a strictly positive "
              "rate, so the excluded actions are not optimal and the sets are exact." if unc else ".")
           + "", "",
           f"**Independent optimality check.** In {by_id['p3_indep_lp_check']['count']:,} of {n_comp:,} scenarios "
           "P3's LP optimum agrees with the minimum energy over the occupancy measures of all terminating policies "
           "with success ≥ V2(x₀) − 1e-9 (every action allowed; P2's action set is not used), within |λ|·1e-9 "
           f"(largest difference {max(gaps) if gaps else 0:.1e}; the difference is exactly the success slack's "
           "worth, |λ|·1e-9, where the relaxed LP uses the slack).", "",
           "**Consistency.** In every comparable scenario the planner was run from x₀ and its own checks passed "
           "(its normalized policy uses only A2, terminates from every state, its success equals V2 everywhere, and "
           "its exact energy equals the LP optimum and does not exceed that of P2's returned policy); the LP optimum "
           "equals P2's minimum energy (computed independently over P2's set), and the identities of P3's set hold "
           "(success fixed = V2, energy fixed and finite, minimum energy = face LP = the planner's LP and policy "
           f"energy, discounted value ≤ success). The normalized policy randomized at some state in {splits} "
           f"scenario(s); the LP vertex used a zero-energy action (a recharge) in {zero_supp:,} scenarios. "
           + (f"{len(errors)} scenario(s) raised an error." if errors else "There were no errors.")
           + (f" The five Experiment-1 missions have identical ranges here ({checked} checked)." if checked else ""),
           "", "**Flag definitions** (column names in `scenarios.csv`, rows of `summary.csv`):", ""]
    md += [f"- `{f[0]}`: {f[2]}." for f in FINDINGS]
    md += [f"- `{k}`: {lab[0].lower() + lab[1:]}." for k, lab, _ in MAGNITUDES]
    md += [f"- Tolerance for strict comparisons: {TOL:g}.", ""]
    (out / "RESULTS.md").write_text("\n".join(md))


def results_md_p4(summary: list[dict], br: list[dict], ctx: dict, raw: list[dict], out: Path, checked: int) -> None:
    by_id = {r["id"]: r for r in summary}
    n_formulas = {f: len({r["formula"] for r in raw if r["family"] == f}) for f in FAMILIES}
    n_comp = len(ctx["comp"])
    errors = [r for r in raw if r["status"] == "error"]
    splits = sum(int(r["P4_lp_split_states"]) > 0 for r in ctx["comp"])

    def line(i):
        r = by_id[i]
        return f"| {r['finding']} | {r['count']:,} / {r['denominator']:,} | {r['percent']:.1f}% |"

    def p(i):
        return f"{by_id[i]['percent']:.1f}%"

    def mag(i):
        r = by_id[i]
        return (f"median {g(r['median'], 3)}, 90th percentile {g(r['p90'], 3)}, max {g(r['max'], 3)}"
                if r["count"] else "no such scenario")

    md = ["# Global theoretical scenario analysis (P4, reward-based formulation)", "",
          f"All {len(raw):,} scenarios of the optimal policy-set search: environment `grid_onediag.yaml`, γ = {GAMMA}, "
          f"{sum(n_formulas.values())} LTL formulas × 9 initial locations × 4 initial battery levels (25, 50, 75, 100). "
          "For each scenario, the exact range of each metric over P4's set of optimal stationary (randomized) "
          "policies (infinite horizon; no simulation), and P4's energy against P1's. Raw source: "
          "`evaluations/planners/P4/exp2_scenario_analysis/raw_search/`.", "",
          "**Formulation.** P4 keeps P1's optimal discounted reachability V* and minimizes the expected total "
          "energy from x₀ over the undiscounted occupation measures restricted to P1's certified optimal actions "
          "A*_d. Its optimal set is P1's minimum-energy face; its policy is the normalized optimal occupation "
          "measure (computed per scenario from x₀).",
          "", "| Family | Template | Formulas |", "|---|---|---|"]
    md += [f"| {f} | `{FAMILY_DOC[f]}` | {n_formulas[f]} |" for f in FAMILIES]
    md += ["", "## Scenario status", "", "| Status | Scenarios | Share |", "|---|---|---|"]
    md += [line(f"status_{s}") for s in STATUSES]
    md += ["", "Initially satisfied, initially violated and infeasible scenarios are reported separately and "
           f"excluded from the analysis. All findings below are over the {n_comp:,} comparable scenarios.", "",
           "## Main findings", "", "### Within P4's optimal set (same protocol as P1 and P2)", "",
           "| Finding | Scenarios | Share |", "|---|---|---|"]
    md += [line(f[0]) for f in FINDINGS if not f[0].startswith(("p4_saves", "p1_returned", "p4_success_differs"))]
    md += ["", "### P4 against P1 (additional results)", "", "| Finding | Scenarios | Share |", "|---|---|---|"]
    md += [line(f[0]) for f in FINDINGS if f[0].startswith(("p4_saves", "p1_returned", "p4_success_differs"))]
    md += ["", "### Magnitudes", "", "| Quantity | Scenarios | Median | 90th pct | Max |", "|---|---|---|---|---|"]
    for mid, label, _ in MAGNITUDES:
        r = by_id[mid]
        md.append(f"| {label} | {r['count']:,} | {g(r['median'])} | {g(r['p90'])} | {g(r['max'])} |")
    md += ["", "## By family and initial battery", "",
           "Share of comparable scenarios (%). Full table: `breakdown.csv`.", "",
           "| Group | Comparable | Actions vary | Every policy recharges | Success < 1 | Saves vs P1 worst | "
           "Material vs P1 worst | Saves vs P1 returned | Material vs P1 returned | Median saving vs P1 worst (%) |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for r in br:
        if (r["family"] == "all") != (r["battery"] == "all") or (r["family"] == r["battery"] == "all"):
            grp = "all" if r["family"] == "all" and r["battery"] == "all" else (
                r["family"] if r["battery"] == "all" else f"battery {r['battery']}")
            md.append(f"| {grp} | {r['comparative']:,} | {r['p4_actions_variable_pct']} | "
                      f"{r['p4_necessary_recharges_pct']} | {r['p4_success_below_one_pct']} | "
                      f"{r['p4_saves_vs_p1_worst_pct']} | {r['p4_saves_material_vs_p1_worst_pct']} | "
                      f"{r['p4_saves_vs_p1_returned_pct']} | {r['p4_saves_material_vs_p1_returned_pct']} | "
                      f"{g(r['p4_saving_vs_p1_worst_pct_median'], 3)} |")
    md += ["", "## Interpretation", "",
           "1. **P4 determines the behaviour.** Over P4's optimal set, success varies in "
           f"{p('p4_success_variable')} of scenarios, energy in {p('p4_energy_variable')}, expected actions in "
           f"{p('p4_actions_variable')} and recharges in {p('p4_recharges_variable')}; the minimum-energy policies "
           f"miss P4's minimum actions in {p('p4_energy_actions_tradeoff')} and its maximum success in "
           f"{p('p4_energy_success_tradeoff')}. P4 is bounded in every metric in {p('p4_bounded')}.",
           f"2. **Energy saved against P1's set.** P4 consumes less than P1's most expensive optimal policy in "
           f"{p('p4_saves_vs_p1_worst')} of scenarios ({p('p4_saves_material_vs_p1_worst')} materially, ≥ 1 unit "
           f"and ≥ 2%); where it does, the saving is {mag('p4_saving_vs_p1_worst_pct')} % of that policy's energy. "
           "This equals P1's energy spread (Experiment 2 of P1).",
           f"3. **Energy saved against the policy P1 returns.** P1's greedy tie-break happens to return a "
           f"minimum-energy policy in {p('p1_returned_energy_optimal')} of scenarios; P4 saves energy in "
           f"{p('p4_saves_vs_p1_returned')} ({p('p4_saves_material_vs_p1_returned')} materially), by "
           f"{mag('p4_saving_vs_p1_returned_pct')} % of the returned policy's energy where it does.",
           f"4. **Same reachability, same risk.** P4 keeps P1's discounted value V* in every scenario. Its success "
           f"probability differs from that of P1's returned policy in {by_id['p4_success_differs_p1_returned']['count']:,} "
           "scenario(s) (where success varies within P1's set, discounted value being equal); P4's maximum success "
           f"is below 1 in {p('p4_success_below_one')}, as for P1.",
           f"5. **Recharges.** Some P4 policy recharges in {p('p4_recharges')} of scenarios, every one does in "
           f"{p('p4_necessary_recharges')}.",
           "", "## Plots", "",
           "- `plots/prevalence`: share of scenarios showing each property (within P4's set and against P1).",
           "- `plots/by_battery`, `plots/by_family`: material savings against P1's worst and returned policies, "
           "and necessary recharges, by initial battery and mission family.",
           "- `plots/magnitudes`: distributions of the relative energy saved against P1's worst and returned "
           "policies.",
           "PNG and PDF versions of each.", "",
           "## Definitions and numerical certification", "",
           "**Bounds** (`scenarios.csv`, per metric): `lower`, `upper` and their status, as for P1.", "",
           "**Certification.** `P4_certified` (raw `mask_separated`): P4's minimum-energy face is separated (every "
           "excluded A*_d action has a reduced cost above 1,000 times the tolerance), on top of P1's certified "
           f"A*_d. {by_id['certified']['count']:,} of {n_comp:,} comparable scenarios are certified.", "",
           "**Consistency.** In every comparable scenario the planner was run from x₀ and its own checks passed "
           "(its normalized policy uses only A*_d, terminates, keeps V*(x₀), and its exact energy equals the LP "
           "optimum and does not exceed that of P1's returned policy); the LP optimum equals P1's minimum energy "
           "(computed independently over P1's set), and the identities of P4's set hold (energy and discounted "
           "value fixed, discounted value = V*, every metric bounded, discounted value ≤ success, minimum energy "
           f"= the planner's LP and policy energy). The normalized policy randomized at some state in {splits} "
           "scenario(s); "
           + (f"{len(errors)} scenario(s) raised an error." if errors else "there were no errors.")
           + (f" The five Experiment-1 missions have identical ranges here ({checked} checked)." if checked else ""),
           "", "**Flag definitions** (column names in `scenarios.csv`, rows of `summary.csv`):", ""]
    md += [f"- `{f[0]}`: {f[2]}." for f in FINDINGS]
    md += [f"- `{k}`: {lab[0].lower() + lab[1:]}." for k, lab, _ in MAGNITUDES]
    md += [f"- Tolerance for strict comparisons: {TOL:g}.", ""]
    (out / "RESULTS.md").write_text("\n".join(md))


def scenario_search(source: Path, out: Path) -> None:
    raw = read_csv(source)
    checked = cross_check_missions(raw, out / "exp1_tradeoff_ranges" / "summary.csv")
    sdir = out / "exp2_scenario_analysis"
    write_csv(sdir / "scenarios.csv", [standard_row(r) for r in raw])
    summary, ctx = global_stats(raw)
    write_csv(sdir / "summary.csv", summary)
    br = breakdown(raw)
    write_csv(sdir / "breakdown.csv", br)
    plots(summary, br, ctx, sdir / "plots")
    results_md(summary, br, ctx, raw, sdir, checked)
    print(f"scenario_search: {len(raw)} scenarios ({dict(Counter(r['status'] for r in raw))}), {len(summary)} "
          f"statistics, {len(br)} groups; Experiment-1 missions cross-checked: {checked}; wrote {sdir}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--planner", choices=("P1", "P2", "P3", "P4"), default="P1")
    ap.add_argument("--part", choices=("ranges", "scenarios", "all"), default="all")
    ap.add_argument("--source", default=None, help="default: <out>/exp2_scenario_analysis/raw_search/scenarios.csv")
    ap.add_argument("--mc", default=None, help="default: evaluations/planners/<planner>/exp3_montecarlo")
    ap.add_argument("--out", default=None, help="default: evaluations/planners/<planner>")
    args = ap.parse_args()
    configure(args.planner)
    base = ROOT / "evaluations" / "planners" / args.planner
    args.out = args.out or str(base)
    args.source = args.source or str(base / "exp2_scenario_analysis" / "raw_search" / "scenarios.csv")
    args.mc = args.mc or str(base / "exp3_montecarlo")
    out = Path(args.out)
    if args.part in ("ranges", "all"):
        tr = tradeoff_ranges(out / "exp1_tradeoff_ranges", Path(args.mc))
        print(f"tradeoff_ranges: {len(tr)} rows; wrote {out / 'exp1_tradeoff_ranges'}")
    if args.part in ("scenarios", "all"):
        scenario_search(Path(args.source), out)


if __name__ == "__main__":
    main()
