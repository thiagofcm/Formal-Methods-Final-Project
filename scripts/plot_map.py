"""Static figures of the grid map and of a robot executing a mission.

  map.{png,pdf}         the 3x3 map: rooms, chargers and every corridor's energy-cost
                        distribution {cost: probability}, coloured by cost class
  navigation_M4.{png,pdf}  mission M4 (F at_CH2 from (A, 100)): one sampled episode of
                        P1_minE (risky diagonal) next to one of P2_minE (safe detour),
                        with the battery after every action. Policies are read from
                        evaluations/planners/P{1,2}/exp3_montecarlo/; the figure is
                        skipped until P2's results exist there.

Reads the configuration and the stored Monte Carlo policies only; it does not
modify any result. Usage:
  python scripts/plot_map.py [--out figures]
"""

from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import matplotlib

matplotlib.use("Agg")
# bold math for the cost labels (c, p): readable on both floor colours without a halo
matplotlib.rcParams.update({"mathtext.fontset": "custom", "mathtext.it": "DejaVu Sans:italic:bold",
                            "mathtext.rm": "DejaVu Sans:bold", "mathtext.bf": "DejaVu Sans:bold"})
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import FancyArrowPatch  # noqa: E402

from robot_env.environment.config import load_config  # noqa: E402
from robot_env.environment.env import RobotEnv  # noqa: E402
from robot_env.analysis.monte_carlo import run_policy_episode  # noqa: E402
from robot_env.environment.model import RECHARGE, RobotMDP, State  # noqa: E402
from robot_env.policies.deterministic import ProductPolicy  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs" / "grid_onediag.yaml"
M4_POLICIES = ROOT / "evaluations" / "planners" / "{planner}" / "exp3_montecarlo" / "M4_reach-CH2_from-A" / "b100" / "policies"

INK, MUTED, BG = "#282a30", "#6b6e76", "#ffffff"
FLOOR, WALL = "#fbf8f2", "#2f2b27"
CHARGER_FILL, CHARGER_EDGE = "#e3f5ee", "#0f8a68"
ARROW = "#5f636b"
CLASS_COLOR = {  # cost class -> (colour, legend text)
    "CHEAP": ("#3a9b5c", "cheap:  cost 6 or 10, p = 0.5 each   (mean 8)"),
    "VOL": ("#8e6bbf", "volatile:  cost 5 w.p. 0.8, cost 40 w.p. 0.2   (mean 12)"),
    "MED": ("#257de0", "medium:  cost 12 or 18, p = 0.5 each   (mean 15)"),
    "EXP": ("#f47230", "expensive:  cost 18 or 26, p = 0.5 each   (mean 22)"),
    "RISKY": ("#d1343a", "risky:  cost 15 w.p. 0.97, cost 120 w.p. 0.03 (> battery → FAILURE)   (mean 18.15)"),
}
PATH_COLOR = {"P1": "#d1343a", "P2": "#257de0"}
H = 0.25        # room half-size: rooms are 0.5 x 0.5 cells that share their walls
DOOR = 0.13     # half-width of a doorway
CUT = 0.06      # how far the corner passage cuts into the walls meeting at the corner
WALL_LW = 6
XLIM, YLIM = (-0.3, 1.3), (-1.3, 0.3)

# label placement next to each doorway (overrides of the defaults in door_label_pos)
LABEL_SHIFT: dict = {}
RISKY_LABEL_AT = (0.625, -0.64)  # just above the upper-left end of the red arrow


def cost_class(dist) -> str:
    d = dict(dist)
    if 120 in d:
        return "RISKY"
    if 40 in d:
        return "VOL"
    return {6: "CHEAP", 12: "MED", 18: "EXP"}[min(d)]


def fmt_dist(dist) -> str:
    return "\n".join(f"cost {c}, p = {p:g}" for c, p in dist)


def pos(cfg) -> dict[str, tuple[float, float]]:
    return {r.name: (r.pos[0], -r.pos[1]) for r in cfg.rooms}  # y grows downward in the yaml


def corridors(cfg):
    for c in cfg.corridors:
        yield c.endpoints, c.cost_distribution


def _edges(P):
    """Every wall: (p, q, rooms) with rooms the frozenset of rooms on both sides (one for an
    outer wall). Room cells are axis-aligned squares of side 2H."""
    walls: dict[tuple, set] = {}
    for name, (x, y) in P.items():
        for seg in (((x - H, y + H), (x + H, y + H)), ((x - H, y - H), (x + H, y - H)),
                    ((x - H, y - H), (x - H, y + H)), ((x + H, y - H), (x + H, y + H))):
            key = tuple(tuple(round(v, 6) for v in pt) for pt in seg)
            walls.setdefault(key, set()).add(name)
    return [(p, q, frozenset(r)) for (p, q), r in walls.items()]


def draw_plan(ax, cfg, P, door_colour, corner_colour, names_extra=None, name_size=None,
              corner_name_low=False):
    """Top view: room floors, walls with a doorway for every corridor between side-neighbours,
    and a corner passage for the diagonal corridor."""
    pairs = {frozenset(e): d for e, d in corridors(cfg)}
    chargers = {r.name for r in cfg.rooms if r.charger}
    for r in cfg.rooms:
        x, y = P[r.name]
        ax.add_patch(plt.Rectangle((x - H, y - H), 2 * H, 2 * H, lw=0, zorder=0.5,
                                   facecolor=CHARGER_FILL if r.charger else FLOOR))
    # diagonal corridors: the shared corner and the room pair
    corners = {}
    for pair in pairs:
        a, b = tuple(pair)
        (xa, ya), (xb, yb) = P[a], P[b]
        if xa != xb and ya != yb:
            corners[(round((xa + xb) / 2, 6), round((ya + yb) / 2, 6))] = pair
    for p, q, rooms in _edges(P):
        (x1, y1), (x2, y2) = p, q
        segs = [((x1, y1), (x2, y2))]
        if rooms in pairs:  # doorway in the middle of the shared wall
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            ux, uy = (x2 - x1) / (2 * H), (y2 - y1) / (2 * H)
            d1 = (mx - DOOR * ux, my - DOOR * uy)
            d2 = (mx + DOOR * ux, my + DOOR * uy)
            segs = [((x1, y1), d1), (d2, (x2, y2))]
            if door_colour(pairs[rooms]) is not None:
                ax.plot([d1[0], d2[0]], [d1[1], d2[1]], color=door_colour(pairs[rooms]),
                        lw=WALL_LW + 1, solid_capstyle="butt", zorder=3)
        out = []
        for (sx, sy), (ex, ey) in segs:  # trim walls at a corner passage
            for c in corners:
                ln = ((ex - sx) ** 2 + (ey - sy) ** 2) ** 0.5
                ux, uy = (ex - sx) / ln, (ey - sy) / ln
                if (round(sx, 6), round(sy, 6)) == c:
                    sx, sy = sx + CUT * ux, sy + CUT * uy
                if (round(ex, 6), round(ey, 6)) == c:
                    ex, ey = ex - CUT * ux, ey - CUT * uy
            out.append(((sx, sy), (ex, ey)))
        for (sx, sy), (ex, ey) in out:
            ax.plot([sx, ex], [sy, ey], color=WALL, lw=WALL_LW, solid_capstyle="projecting", zorder=2)
    for (cx, cy), pair in corners.items():
        a, b = tuple(pair)
        (xa, ya), (xb, yb) = P[a], P[b]
        ux, uy = (xb - xa) / abs(xb - xa), (yb - ya) / abs(yb - ya)
        k = CUT * 0.75
        if corner_colour(pairs[pair]) is None:
            continue
        ax.plot([cx - k * ux, cx + k * ux], [cy - k * uy, cy + k * uy],
                color=corner_colour(pairs[pair]), lw=WALL_LW + 4, solid_capstyle="round", zorder=3)
    for r in cfg.rooms:
        x, y = P[r.name]
        left = (round(x - H, 6), round(y + H, 6)) not in corners
        tx, ha = (x - H + 0.035, "left") if left else (x + H - 0.035, "right")
        # top-left corner taken by a corner passage: name top-right, or (map) right and below
        # the arrow tips, where the larger name fits
        ty = y + 0.02 if (corner_name_low and not left) else y + H - 0.06
        ax.text(tx, ty, f"Room {r.name}", ha=ha, va="top",
                fontsize=(name_size or {}).get(r.name, 11.5),
                weight="bold", color=INK, zorder=6)
        sub = (["charging station"] if r.name in chargers else []) + \
              ([names_extra[r.name]] if names_extra and r.name in names_extra else [])
        if sub:
            ax.text(tx, ty - 0.06, "\n".join(sub), ha=ha, va="top", fontsize=8,
                    color=CHARGER_EDGE if r.name in chargers else MUTED, zorder=6, linespacing=1.25)


def door_label_pos(P, a, b):
    """Label on the middle of the doorway (between the two heads of its arrow)."""
    (x1, y1), (x2, y2) = P[a], P[b]
    dx, dy = LABEL_SHIFT.get(frozenset({a, b}), (0.0, 0.0))
    return (x1 + x2) / 2 + dx, (y1 + y2) / 2 + dy


def fmt_move(dist) -> str:
    """One line per outcome, in math notation: '$c = 6,\\ p = 0.5$'."""
    return "\n".join(rf"$c = {c},\; p = {p:g}$" for c, p in dist)


def fmt_short(dist, sep=" / ") -> str:
    """Costs only when equally likely ("6 / 10"); with percentages otherwise ("5 (80%) / 40 (20%)")."""
    if len({p for _, p in dist}) == 1:
        return sep.join(str(c) for c, _ in dist)
    return sep.join(f"{c} ({p:.0%})" for c, p in dist)


def draw_map(cfg, mdp, out: Path):
    P = pos(cfg)
    fig, ax = plt.subplots(figsize=(9.6, 10.6))
    sizes = {r.name: 14.5 for r in cfg.rooms}  # larger room names (map only)
    draw_plan(ax, cfg, P, lambda d: None, lambda d: None, name_size=sizes,
              corner_name_low=True)  # doorways: plain openings
    red = CLASS_COLOR["RISKY"][0]
    for (a, b), dist in corridors(cfg):  # two-headed arrow through every doorway (both directions)
        (xa, ya), (xb, yb) = P[a], P[b]
        mx, my = (xa + xb) / 2, (ya + yb) / 2
        ux, uy = (xb - xa) / 0.5, (yb - ya) / 0.5   # unit steps along the move (rooms 0.5 apart)
        risky = cost_class(dist) == "RISKY"
        L = 0.1 if ux and uy else 0.2
        ax.add_patch(FancyArrowPatch((mx - L * ux, my - L * uy), (mx + L * ux, my + L * uy),
                                     arrowstyle="<|-|>", mutation_scale=22, lw=3.6,
                                     color=red if risky else ARROW, shrinkA=0, shrinkB=0, zorder=5))
        if risky:
            ax.text(RISKY_LABEL_AT[0], RISKY_LABEL_AT[1], fmt_move(dist), ha="center",
                    va="bottom", fontsize=8.6, color=red, zorder=7, linespacing=1.25,)
        elif ya == yb:   # horizontal move: costs above the arrow, in the doorway
            ax.text(mx, my + 0.02, fmt_move(dist), ha="center", va="bottom", fontsize=8.6,
                    color=INK, zorder=7, linespacing=1.25)
        else:            # vertical move: costs right of the arrow, just above the doorway
            left = frozenset({a, b}) == frozenset({"CH", "G"})  # keep clear of the diagonal arrow
            ax.text(mx - 0.025 if left else mx + 0.025, my + 0.085,
                    fmt_move(dist), ha="right" if left else "left",
                    va="center",
                    fontsize=8.6, color=INK, zorder=7, linespacing=1.25)
    style(ax, ylim=(-1.27, 0.27))  # plan only: no title, no note (those go in the caption)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(out / f"map.{ext}", dpi=200, facecolor=BG, bbox_inches="tight")
    plt.close(fig)


def episode(policy, mdp, start, want_success=True, max_seed=500):
    for seed in range(max_seed):
        env = RobotEnv(mdp, seed=seed)
        res = run_policy_episode(env, policy, start, 1000, 0.95, action_rng=random.Random(seed))
        if (res.outcome == "success") == want_success:
            return seed, res, list(env.history)
    raise RuntimeError("no episode found")


def draw_route(ax, cfg, mdp, P, hist, colour, title, note):
    s0 = hist[0].state
    draw_plan(ax, cfg, P, lambda d: None, lambda d: None)  # doorways: plain openings, as in the map
    off = (0.05, -0.05)  # path waypoint relative to the room centre: clear of the room names,
                         # and on the diagonal through the shared corner of diagonal neighbours
    x0, y0 = P[s0.location]
    ax.add_patch(plt.Circle((x0 + off[0], y0 + off[1]), 0.035, facecolor=colour, edgecolor="white",
                            lw=2, zorder=8))
    ax.text(x0 + off[0], y0 + off[1] - 0.06, f"start: battery {s0.battery}", ha="center", va="top",
            fontsize=8.5, color=INK, weight="bold", zorder=8)
    for k, rec in enumerate(hist, 1):
        u = rec.state.location
        (xu, yu) = P[u]
        if rec.action == RECHARGE:
            ax.text(xu, yu - 0.16, f"{k}. recharge → b = {rec.next_state.battery}", ha="center",
                    fontsize=8.5, color=colour, weight="bold", zorder=8)
            continue
        v = rec.action.target
        (xv, yv) = P[v]
        a = (xu + off[0], yu + off[1])
        b = (xv + off[0], yv + off[1])
        ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=22, lw=3.5, color=colour,
                                     shrinkA=5, shrinkB=5, zorder=5))
        end = "FAILURE" if rec.next_state.failed else f"b = {rec.next_state.battery}"
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        if yu == yv:      # horizontal move: label above the doorway
            lx, ly = mx, my + 0.075
        elif xu == xv:    # vertical move: label left of the arrow, inside the room it leaves
            lx, ly = mx - 0.135, a[1] + 0.22 * (b[1] - a[1])
        else:             # corner passage: label below-left of it
            lx, ly = mx - 0.17, my - 0.07
        ax.text(lx, ly, f"{k}. cost {rec.cost}\n{end}", ha="center", va="center", linespacing=1.2,
                fontsize=8.5, color=INK, zorder=7,
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=colour, lw=1.5))
    if any(r.action != RECHARGE and {r.state.location, r.action.target} == {"CH", "CH2"} for r in hist):
        red = CLASS_COLOR["RISKY"][0]
        ax.annotate("corner passage CH–CH2:\ncost 15, p = 0.97\ncost 120, p = 0.03 (→ FAILURE)",
                    xy=(0.77, -0.73), xytext=(1.0, -0.5), ha="center", va="center", fontsize=8,
                    color=red, zorder=8, linespacing=1.2,
                    bbox=dict(boxstyle="round,pad=0.3", fc="white", ec=red, lw=1),
                    arrowprops=dict(arrowstyle="->", color=red, lw=1.2, connectionstyle="arc3,rad=-0.2"))
    ax.set_title(title, fontsize=11.5, color=INK, pad=8)
    ax.text(0.5, -1.33, note, ha="center", va="top", fontsize=8.5, color=MUTED, linespacing=1.4)
    style(ax, ylim=(-1.55, YLIM[1]))


def draw_navigation(cfg, mdp, out: Path):
    P = pos(cfg)
    start = State("A", 100)
    f1 = Path(str(M4_POLICIES).format(planner="P1")) / "P1_minE.json"
    f2 = Path(str(M4_POLICIES).format(planner="P2")) / "P2_minE.json"
    missing = [str(f) for f in (f1, f2) if not f.exists()]
    if missing:
        print("skipped navigation_M4 (policies not available yet: " + ", ".join(missing) + ")")
        return None
    p1 = ProductPolicy.load(f1, mdp=mdp)
    p2 = ProductPolicy.load(f2, mdp=mdp)
    s1, r1, h1 = episode(p1, mdp, start)
    s2, r2, h2 = episode(p2, mdp, start)
    fig, axes = plt.subplots(1, 2, figsize=(15, 8.4))
    draw_route(axes[0], cfg, mdp, P, h1, PATH_COLOR["P1"],
               "P1 (max discounted reachability): A → B → CH → CH2",
               "Takes the risky corner passage CH–CH2: 3 actions, success 0.97\n"
               "(3% chance the crossing costs 120 > battery → FAILURE).\n"
               f"Exact: E[energy] = 33.07, E[actions] = 3.   Shown: episode seed {s1}, "
               f"{r1.actions} actions, energy {r1.energy}.")
    draw_route(axes[1], cfg, mdp, P, h2, PATH_COLOR["P2"],
               "P2 (max success probability): detour avoiding the corner passage",
               "Avoids CH–CH2: success 1, one extra action.\n"
               "From CH it goes via G or E depending on the battery left.\n"
               f"Exact: E[energy] = 46, E[actions] = 4.   Shown: episode seed {s2}, "
               f"{r2.actions} actions, energy {r2.energy}.")
    fig.suptitle("Mission M4:  F at_CH2  (eventually reach Room CH2), starting in Room A with battery 100",
                 fontsize=13.5, color=INK, y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    for ext in ("png", "pdf"):
        fig.savefig(out / f"navigation_M4.{ext}", dpi=200, facecolor=BG, bbox_inches="tight")
    plt.close(fig)
    return (s1, r1), (s2, r2)


def style(ax, ylim=YLIM):
    ax.set_aspect("equal")
    ax.set_xlim(*XLIM)
    ax.set_ylim(*ylim)
    ax.axis("off")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(ROOT / "figures"))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    cfg = load_config(CONFIG)
    mdp = RobotMDP(cfg)
    draw_map(cfg, mdp, out)
    print(f"wrote {out}/map.{{png,pdf}}")
    nav = draw_navigation(cfg, mdp, out)
    if nav is not None:
        (s1, r1), (s2, r2) = nav
        print(f"wrote {out}/navigation_M4.{{png,pdf}}")
        print(f"P1 seed {s1}: {r1.trajectory}  energy {r1.energy}")
        print(f"P2 seed {s2}: {r2.trajectory}  energy {r2.energy}")


if __name__ == "__main__":
    main()
