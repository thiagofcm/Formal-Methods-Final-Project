from pathlib import Path

import pytest

from robot_env import FAILURE, RECHARGE, Action, RobotEnv, State, load_config
from robot_env.environment.rollout import (
    END_DEPLETED,
    END_MAX_STEPS,
    END_SCRIPT,
    RandomPolicy,
    ScriptedPolicy,
    parse_action,
    run_episode,
)

CONFIG = Path(__file__).resolve().parents[1] / "configs" / "four_rooms.yaml"


@pytest.fixture
def env():
    return RobotEnv(load_config(CONFIG))


def test_parse_action(env):
    assert parse_action("recharge", env.model) == RECHARGE
    assert parse_action("B", env.model) == Action.move("B")
    assert parse_action("move(CH)", env.model) == Action.move("CH")
    with pytest.raises(ValueError):
        parse_action("Z", env.model)


def test_scripted_episode(env):
    pol = ScriptedPolicy([Action.move("C"), Action.move("CH"), RECHARGE])
    t = run_episode(env, pol, initial_state=State("A", 50), seed=0)
    assert t.end_reason == END_SCRIPT
    assert [r.action for r in t.records] == [Action.move("C"), Action.move("CH"), RECHARGE]
    assert t.final_state == State("CH", 100)
    assert t.total_energy == 50 - t.records[1].next_state.battery


def test_scripted_depletion_stops(env):
    pol = ScriptedPolicy([parse_action(a, env.model) for a in "B D C A B D C A".split()])
    t = run_episode(env, pol, initial_state=State("A", 75), seed=0)
    assert t.end_reason == END_DEPLETED and t.final_state == FAILURE


def test_random_episode_reproducible(env):
    def run(seed):
        t = run_episode(env, RandomPolicy(seed), initial_state=State("CH", 100), seed=seed, max_steps=6)
        return [(r.action, r.cost) for r in t.records], t.end_reason

    assert run(11) == run(11)
    steps, reason = run(11)
    assert reason in (END_MAX_STEPS, END_DEPLETED)
    assert len(steps) <= 6


def test_render_smoke(env, tmp_path):
    pytest.importorskip("matplotlib")
    pytest.importorskip("imageio_ffmpeg")
    from robot_env.environment.video import TrajectoryRenderer, VideoSettings

    pol = ScriptedPolicy([Action.move("B"), Action.move("CH"), RECHARGE])
    t = run_episode(env, pol, initial_state=State("A", 100), seed=0)
    fast = VideoSettings(fps=4, intro=0.25, announce=0.25, execute=0.5, result=0.25, outro=0.25)
    out = tmp_path / "t.mp4"
    frames = TrajectoryRenderer(env.model, fast).render(t, out, title="test", snapshot=tmp_path / "t.png")
    assert frames > 0 and out.stat().st_size > 0 and (tmp_path / "t.png").exists()
