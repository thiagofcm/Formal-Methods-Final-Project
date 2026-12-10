"""Translate co-safe LTL formulas to DFAs and draw them (Graphviz).

    python scripts/draw_automata.py                              # built-in examples
    python scripts/draw_automata.py "F(at_B & F at_D)" "!at_C U at_D"

The alphabet is taken from the environment's labeling function. Diagrams are
written to diagrams/ as PNG and SVG (plus the .dot source).
Legend: double circle = accepting, red = rejecting trap, 'else' = every other letter.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from robot_env import RobotMDP, load_config  # noqa: E402
from robot_env.formal.ltl import ltl_to_dfa  # noqa: E402

EXAMPLES = [
    "F(at_B & F at_D)",
    "F at_B & F at_D",
    "F at_B | F at_C",
    "!at_C U at_D",
    "(!at_D U at_B) & F at_D",
    "F(at_B & F(at_D & F at_CH))",
    "F(at_B & X at_CH)",
]


def slug(formula: str) -> str:
    s = formula.replace("!", "not_").replace("&", "and").replace("|", "or").replace("(", "_of_")
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("formulas", nargs="*", help="co-safe LTL formulas (default: built-in examples)")
    ap.add_argument("--config", default=str(ROOT / "configs" / "four_rooms.yaml"))
    ap.add_argument("--out", default=str(ROOT / "diagrams"))
    args = ap.parse_args()

    mdp = RobotMDP(load_config(args.config))
    alphabet = {mdp.labels(s) for s in mdp.states()}
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    for i, formula in enumerate(args.formulas or EXAMPLES, start=1):
        dfa = ltl_to_dfa(formula, alphabet)
        name = f"{i:02d}_{slug(formula)}"
        dot = out / f"{name}.dot"
        dot.write_text(dfa.to_dot())
        for fmt in ("png", "svg"):
            subprocess.run(["dot", f"-T{fmt}", "-Gdpi=150", str(dot), "-o", str(out / f"{name}.{fmt}")],
                           check=True)
        print(f"{formula:32} {dfa.num_states} states, accepting {sorted(dfa.accepting)}, "
              f"traps {sorted(dfa.traps)}  -> {out / name}.png")


if __name__ == "__main__":
    main()
