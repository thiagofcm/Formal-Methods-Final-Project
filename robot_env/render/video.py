"""Headless rendering of trajectories to MP4 (matplotlib Agg + ffmpeg).

No display is required. The renderer only reads the model (layout and cost
distributions) and a recorded Trajectory; it never steps the environment.

Each transition is animated in three phases:
  announce  the chosen action is shown and the corridor is highlighted,
  execute   the robot travels along the corridor while the battery drains
            linearly with the distance covered (on depletion the robot stops
            where the battery hits zero), or the battery refills (recharge),
  result    the realized cost, its probability and the new state are shown.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from pathlib import Path

import imageio_ffmpeg
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import Circle, Rectangle

from ..model import RobotMDP, State
from ..rollout import END_DEPLETED, Trajectory

# ----------------------------------------------------------------------- colors
BG = "#f6f6f3"
INK = "#282a30"
MUTED = "#7d8087"
EDGE = "#aaabad"
EDGE_NEAR = "#8fa6d4"
EDGE_ACTIVE = "#3d6fd1"
EDGE_DONE = "#eb8c32"
ROOM_FILL = "#e9eaee"
ROOM_STROKE = "#1c1c1f"
CHARGER_FILL = "#ddf2ec"
CHARGER_STROKE = "#159a76"
ROBOT = "#2850aa"
OK = "#46a05f"
WARN = "#e1a532"
BAD = "#cd463c"

ROOM_R = 0.065
ROBOT_R = 0.026
MONO = "DejaVu Sans Mono"


@dataclass(frozen=True)
class VideoSettings:
    width: int = 1280
    height: int = 720
    fps: int = 24
    intro: float = 1.2     # seconds
    announce: float = 0.5
    execute: float = 0.9
    result: float = 0.9
    outro: float = 2.5
    log_rows: int = 13


@dataclass(frozen=True)
class _View:
    """Everything that is drawn in one frame."""

    state: State                     # state shown in the panel
    room: str | None                 # room the robot is in/leaving (None while failed)
    robot_xy: tuple[float, float]
    battery: float
    step: int = 0
    action: str = "-"
    status: str = "initial state"
    edge: frozenset | None = None
    edge_mode: str | None = None     # "active" | "done"
    note: str | None = None          # floating annotation above the robot
    n_log: int = 0
    failed: bool = False
    banner: str | None = None


class TrajectoryRenderer:
    def __init__(self, model: RobotMDP, settings: VideoSettings = VideoSettings()) -> None:
        self.model = model
        self.s = settings
        self.pos = self._layout()
        self._build_figure()

    # ------------------------------------------------------------------- layout
    def _layout(self) -> dict[str, tuple[float, float]]:
        rooms = self.model.config.rooms
        pos = {}
        for i, r in enumerate(rooms):
            if r.pos is not None:
                pos[r.name] = r.pos
            else:  # fallback: rooms on a circle
                ang = 2 * math.pi * i / len(rooms)
                pos[r.name] = (0.5 + 0.4 * math.cos(ang), 0.5 + 0.4 * math.sin(ang))
        return pos

    def _anchor(self, room: str) -> tuple[float, float]:
        """Where the robot marker sits when it is in a room."""
        x, y = self.pos[room]
        return (x + 0.75 * ROOM_R, y - 0.75 * ROOM_R)

    # ------------------------------------------------------------------- figure
    def _build_figure(self) -> None:
        s = self.s
        dpi = 100
        self.fig = Figure(figsize=(s.width / dpi, s.height / dpi), dpi=dpi, facecolor=BG)
        self.canvas = FigureCanvasAgg(self.fig)

        # --- environment graph
        g = self.ax = self.fig.add_axes([0.0, 0.0, 0.6, 1.0])
        g.set_facecolor(BG)
        # fit the room positions with a margin, keeping an equal aspect ratio
        xs = [x for x, _ in self.pos.values()]
        ys = [y for _, y in self.pos.values()]
        pad = 0.2
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        x_span, y_span = max(xs) - min(xs) + 2 * pad, max(ys) - min(ys) + 2 * pad
        px_ratio = (0.6 * s.width) / s.height
        if x_span / y_span < px_ratio:
            x_span = y_span * px_ratio
        else:
            y_span = x_span / px_ratio
        g.set_xlim(cx - x_span / 2, cx + x_span / 2)
        g.set_ylim(cy + y_span / 2, cy - y_span / 2)  # config y grows downward
        g.axis("off")

        self.edge_lines: dict[frozenset, object] = {}
        self.edge_labels: dict[frozenset, object] = {}
        for c in self.model.config.corridors:
            a, b = c.endpoints
            key = frozenset((a, b))
            (pa, pb) = self.pos[a], self.pos[b]
            (line,) = g.plot([pa[0], pb[0]], [pa[1], pb[1]], color=EDGE, lw=3, zorder=1,
                             solid_capstyle="round")
            self.edge_lines[key] = line
            mid = ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2)
            text = "\n".join(f"{cost} : {p:.2f}" for cost, p in c.cost_distribution)
            self.edge_labels[key] = g.text(
                *mid, text, ha="center", va="center", fontsize=9.5, family=MONO, color=MUTED, zorder=3,
                bbox=dict(boxstyle="round,pad=0.3", fc=BG, ec=EDGE, lw=1),
            )

        self.room_patches: dict[str, Circle] = {}
        for r in self.model.config.rooms:
            x, y = self.pos[r.name]
            fill, stroke = (CHARGER_FILL, CHARGER_STROKE) if r.charger else (ROOM_FILL, ROOM_STROKE)
            patch = Circle((x, y), ROOM_R, fc=fill, ec=stroke, lw=2, zorder=4)
            g.add_patch(patch)
            self.room_patches[r.name] = patch
            g.text(x, y, r.name, ha="center", va="center",
                   fontsize=17, fontweight="bold", color=stroke, zorder=5)
            if r.charger:
                g.text(x, y + ROOM_R + 0.012, "Charger", ha="center", va="top", fontsize=10,
                       color=INK, zorder=5)
        self.start_label = g.text(0, 0, "start", ha="center", va="top", fontsize=10,
                                  color=ROBOT, zorder=5)

        self.robot = Circle((0, 0), ROBOT_R, fc=ROBOT, ec="white", lw=2, zorder=8)
        g.add_patch(self.robot)
        self.note = g.text(0, 0, "", ha="center", va="bottom", fontsize=14, fontweight="bold",
                           color=EDGE_DONE, zorder=9,
                           bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="none", alpha=0.85))
        self.banner = g.text(0.5, 0.035, "", transform=g.transAxes, ha="center", va="bottom",
                             fontsize=13, fontweight="bold", color="white", zorder=10,
                             bbox=dict(boxstyle="round,pad=0.6", fc=BAD, ec="none"))

        # --- info panel
        p = self.fig.add_axes([0.6, 0.0, 0.4, 1.0])
        p.set_xlim(0, 1)
        p.set_ylim(0, 1)
        p.axis("off")
        p.add_patch(Rectangle((0, 0), 1, 1, fc="white", ec="none", zorder=0))
        p.plot([0, 0], [0, 1], color=EDGE, lw=2)
        x = 0.06
        self.t_title = p.text(x, 0.955, "", fontsize=16, fontweight="bold", color=INK, va="center")
        self.t_sub = p.text(x, 0.915, "", fontsize=10, color=MUTED, va="center")
        self.t_step = p.text(x, 0.855, "", fontsize=11, color=MUTED, va="center")
        self.t_action = p.text(x, 0.815, "", fontsize=16, fontweight="bold", color=INK, va="center")
        self.t_status = p.text(x, 0.775, "", fontsize=12, color=INK, va="center")

        p.text(x, 0.715, "Battery", fontsize=11, color=MUTED, va="center")
        bar_w = 0.88
        p.add_patch(Rectangle((x, 0.655), bar_w, 0.042, fc="#e8e8e8", ec=MUTED, lw=1, zorder=1))
        self.bar = Rectangle((x, 0.655), 0, 0.042, fc=OK, ec="none", zorder=2)
        p.add_patch(self.bar)
        self.bar_w = bar_w
        self.t_batt = p.text(x + bar_w / 2, 0.676, "", ha="center", va="center", fontsize=12,
                             fontweight="bold", color=INK, zorder=3)

        self.t_state = p.text(x, 0.605, "", fontsize=12, color=INK, va="center", family=MONO)
        self.t_labels = p.text(x, 0.57, "", fontsize=12, color=INK, va="center", family=MONO)

        p.text(x, 0.51, f"{'#':>3}  {'action':<11}{'cost':>5}{'p':>7}   next state",
               fontsize=10, color=MUTED, va="center", family=MONO, fontweight="bold")
        p.plot([x, x + bar_w], [0.493, 0.493], color=EDGE, lw=1)
        self.log_rows = [
            p.text(x, 0.47 - 0.033 * i, "", fontsize=10, color=INK, va="center", family=MONO)
            for i in range(self.s.log_rows)
        ]
        self.t_total = p.text(x, 0.03, "", fontsize=10, color=MUTED, va="center")

    # ------------------------------------------------------------------ drawing
    def _prob(self, rec) -> float:
        if rec.action.kind != "move":
            return 1.0
        return dict(self.model.cost_distribution(rec.state.location, rec.action.target))[rec.cost]

    def _log_line(self, i: int, rec) -> str:
        return (f"{i + 1:>3}  {str(rec.action):<11}{rec.cost:>5}{self._prob(rec):>7.2f}"
                f"   {rec.next_state}")

    def _draw(self, v: _View, records) -> None:
        cap = self.model.capacity
        near = set() if v.failed or v.room is None else {
            frozenset((v.room, n)) for n in self.model.neighbors(v.room)
        }
        for key, line in self.edge_lines.items():
            if key == v.edge:
                color, lw = (EDGE_ACTIVE if v.edge_mode == "active" else EDGE_DONE), 6
            elif key in near:
                color, lw = EDGE_NEAR, 3.5
            else:
                color, lw = EDGE, 3
            line.set_color(color)
            line.set_linewidth(lw)
            label = self.edge_labels[key]
            label.set_color(INK if key == v.edge or key in near else MUTED)
            label.get_bbox_patch().set_edgecolor(color)

        for name, patch in self.room_patches.items():
            patch.set_linewidth(4.5 if name == v.room and not v.failed else 2)

        self.robot.center = v.robot_xy
        self.robot.set_facecolor(BAD if v.failed else ROBOT)
        if v.note:
            self.note.set_text(v.note)
            self.note.set_position((v.robot_xy[0], v.robot_xy[1] - ROBOT_R - 0.01))
            self.note.set_color(CHARGER_STROKE if v.note.startswith("+") else
                                BAD if v.failed else EDGE_DONE)
            self.note.set_visible(True)
        else:
            self.note.set_visible(False)

        if v.banner:
            self.banner.set_text(v.banner)
            self.banner.get_bbox_patch().set_facecolor(BAD if v.failed else MUTED)
            self.banner.set_visible(True)
        else:
            self.banner.set_visible(False)

        self.t_step.set_text(f"Step {v.step} / {len(records)}")
        self.t_action.set_text(f"Action: {v.action}")
        self.t_status.set_text(v.status)
        self.t_status.set_color(BAD if v.failed else INK)

        frac = max(0.0, min(1.0, v.battery / cap))
        self.bar.set_width(self.bar_w * frac)
        self.bar.set_facecolor(OK if frac > 0.5 else WARN if frac > 0.25 else BAD)
        self.t_batt.set_text(f"{v.battery:.0f} / {cap}" if not v.failed else f"0 / {cap}  (depleted)")

        self.t_state.set_text(f"s    = {v.state}")
        self.t_labels.set_text("L(s) = {" + ", ".join(sorted(self.model.labels(v.state))) + "}")

        first = max(0, v.n_log - len(self.log_rows))
        shown = list(range(first, v.n_log))
        for row, text in enumerate(self.log_rows):
            if row < len(shown):
                i = shown[row]
                rec = records[i]
                text.set_text(self._log_line(i, rec))
                text.set_color(BAD if rec.next_state.failed else INK if i == v.n_log - 1 else MUTED)
                text.set_fontweight("bold" if i == v.n_log - 1 else "normal")
            else:
                text.set_text("")
        used = sum(r.cost for r in records[: v.n_log])
        self.t_total.set_text(f"total energy consumed: {used}")

    # ------------------------------------------------------------------- frames
    def _frames(self, traj: Trajectory):
        fps = self.s.fps
        n = lambda seconds: max(1, round(seconds * fps))  # noqa: E731
        s0 = traj.initial_state
        v = _View(state=s0, room=s0.location, robot_xy=self._anchor(s0.location), battery=s0.battery)
        for _ in range(n(self.s.intro)):
            yield v

        for i, rec in enumerate(traj.records):
            b, c = rec.state.battery, rec.cost
            u = rec.state.location
            v = replace(v, step=i + 1, action=str(rec.action), note=None, edge=None, edge_mode=None,
                        room=u, state=rec.state)
            if rec.action.kind == "move":
                w = rec.action.target
                dist = self.model.cost_distribution(u, w)
                v = replace(v, edge=frozenset((u, w)), edge_mode="active",
                            status=f"traversing {u} -> {w}   (cost {{" +
                            ", ".join(f"{k}: {p:.2f}" for k, p in dist) + "})")
                for _ in range(n(self.s.announce)):
                    yield v
                failed = rec.next_state.failed
                stop = 1.0 if not failed else (b / c if c > 0 else 0.0)
                pa, pb = self._anchor(u), self._anchor(w)
                k_max = n(self.s.execute * max(stop, 0.25))
                for k in range(1, k_max + 1):
                    t = stop * k / k_max
                    xy = (pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t)
                    v = replace(v, robot_xy=xy, battery=b - c * t)
                    yield v
                p = self._prob(rec)
                if failed:
                    v = replace(v, state=rec.next_state, room=None, battery=0, failed=True,
                                edge_mode="done", n_log=i + 1, note=f"-{c}",
                                status=f"realized cost {c} (p = {p:.2f}) > battery {b}: DEPLETED",
                                banner=f"BATTERY DEPLETED between {u} and {w}: needed {c}, had {b}")
                else:
                    v = replace(v, state=rec.next_state, room=w, battery=rec.next_state.battery,
                                edge_mode="done", n_log=i + 1, note=f"-{c}",
                                status=f"realized cost {c}  (p = {p:.2f})")
            else:  # recharge
                gain = self.model.capacity - b
                v = replace(v, status=f"recharging at {u}")
                for _ in range(n(self.s.announce)):
                    yield v
                k_max = n(self.s.execute)
                for k in range(1, k_max + 1):
                    v = replace(v, battery=b + gain * k / k_max)
                    yield v
                v = replace(v, state=rec.next_state, battery=rec.next_state.battery, n_log=i + 1,
                            note=f"+{gain}", status=f"recharged: +{gain}  (p = 1.00)")
            for _ in range(n(self.s.result)):
                yield v

        if traj.end_reason != END_DEPLETED:
            v = replace(v, note=None, edge=None, edge_mode=None,
                        banner=f"End of trajectory ({len(traj.records)} steps): {traj.end_reason}")
        for _ in range(n(self.s.outro)):
            yield v

    # ------------------------------------------------------------------- output
    def render(self, traj: Trajectory, path: str | Path, title: str = "", subtitle: str = "",
               snapshot: str | Path | None = None) -> int:
        """Write the trajectory as an MP4. Returns the number of frames.

        If `snapshot` is given, the final frame is also saved there as PNG.
        """
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        x0, y0 = self.pos[traj.initial_state.location]
        self.start_label.set_position((x0, y0 + ROOM_R + 0.012))
        self.t_title.set_text(title)
        self.t_sub.set_text(subtitle)
        records = traj.records

        writer = imageio_ffmpeg.write_frames(
            str(path), (self.s.width, self.s.height), fps=self.s.fps, codec="libx264",
            pix_fmt_in="rgba", pix_fmt_out="yuv420p", quality=8, ffmpeg_log_level="error",
        )
        writer.send(None)
        count = 0
        try:
            for v in self._frames(traj):
                self._draw(v, records)
                self.canvas.draw()
                writer.send(bytes(self.canvas.buffer_rgba()))
                count += 1
        finally:
            writer.close()
        if snapshot is not None:
            self.fig.savefig(snapshot, facecolor=BG)
        return count
