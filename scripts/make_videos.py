"""Generate trajectories and render them as MP4 videos (headless).

    python scripts/make_videos.py                        # all scenarios -> videos/
    python scripts/make_videos.py --only 04_battery_depletion
    python scripts/make_videos.py --scenarios configs/scenarios.yaml --out videos --fps 30
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from robot_env import RobotEnv, State, load_config  # noqa: E402
from robot_env.environment.video import TrajectoryRenderer, VideoSettings  # noqa: E402
from robot_env.environment.rollout import RandomPolicy, ScriptedPolicy, parse_action, run_episode  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenarios", default=str(ROOT / "configs" / "scenarios.yaml"))
    ap.add_argument("--out", default=str(ROOT / "videos"))
    ap.add_argument("--only", nargs="*", help="scenario names to render (default: all)")
    ap.add_argument("--fps", type=int, default=VideoSettings.fps)
    ap.add_argument("--no-snapshots", action="store_true", help="do not save a PNG of the last frame")
    args = ap.parse_args()

    spec_path = Path(args.scenarios)
    spec = yaml.safe_load(spec_path.read_text())
    config = load_config(spec_path.parent / spec["env_config"])
    env = RobotEnv(config)
    renderer = TrajectoryRenderer(env.model, VideoSettings(fps=args.fps))
    out = Path(args.out)

    scenarios = spec["scenarios"]
    if args.only:
        unknown = set(args.only) - {s["name"] for s in scenarios}
        if unknown:
            sys.exit(f"unknown scenario(s): {', '.join(sorted(unknown))}")
        scenarios = [s for s in scenarios if s["name"] in args.only]

    for sc in scenarios:
        seed = sc.get("seed")
        init = sc.get("initial")
        initial = State(init["location"], init["battery"]) if init else None
        kind = sc.get("policy", "random")
        if kind == "random":
            policy = RandomPolicy(seed)
        elif kind == "scripted":
            policy = ScriptedPolicy([parse_action(a, env.model) for a in sc["actions"]])
        else:
            sys.exit(f"{sc['name']}: unknown policy {kind!r}")

        traj = run_episode(env, policy, initial_state=initial, seed=seed, max_steps=sc.get("max_steps"))

        print(f"\n== {sc['name']}  (seed {seed}, {kind}, start {traj.initial_state})")
        for i, r in enumerate(traj.records):
            print(f"  {i + 1:>2}. {str(r.state):<10} {str(r.action):<10} cost {r.cost:>3}  -> {r.next_state}")
        print(f"  end: {traj.end_reason}; total energy {traj.total_energy}")

        subtitle = f"seed {seed}  ·  {kind} policy  ·  start {traj.initial_state}"
        mp4 = out / f"{sc['name']}.mp4"
        png = None if args.no_snapshots else out / f"{sc['name']}_final.png"
        frames = renderer.render(traj, mp4, title=sc.get("title", sc["name"]), subtitle=subtitle,
                                 snapshot=png)
        print(f"  wrote {mp4} ({frames} frames, {frames / args.fps:.1f}s)")


if __name__ == "__main__":
    main()
