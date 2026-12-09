from pathlib import Path
import importlib.util
import itertools

import numpy as np
import pytest
import yaml

import arm_pose
from arm_pose import ARM_JOINTS, PoseTarget, ResetTrajectory, load_target, save_pose
from clutch import ArmClutch


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "reset_face_combo", ROOT / "pico/gear_sonic/utils/teleop/face_combo.py"
)
face_combo = importlib.util.module_from_spec(spec)
# dataclasses resolves the defining module through sys.modules.
import sys
sys.modules[spec.name] = face_combo
spec.loader.exec_module(face_combo)
SingleXPressDetector = face_combo.SingleXPressDetector


def test_save_by_id_preserves_selection_other_poses_and_named_order(tmp_path):
    path = tmp_path / "arm_poses.yaml"
    save_pose(path, 3, ARM_JOINTS, np.zeros(14))
    save_pose(path, 9, ARM_JOINTS[::-1], np.arange(14)[::-1] * 0.01)
    config = arm_pose.read_config(path)
    assert config["pose_id"] == 3
    assert set(config["poses"]) == {3, 9}
    config["pose_id"] = 9
    config["reset_duration_s"] = 4
    path.write_text(yaml.safe_dump(config))
    target = load_target(path)
    assert target.pose_id == 9 and target.duration == 4
    np.testing.assert_allclose(target.positions, np.arange(14) * 0.01)
    save_pose(path, 3, ARM_JOINTS, np.ones(14) * 0.1)
    assert arm_pose.read_config(path)["pose_id"] == 9
    np.testing.assert_allclose(load_target(path).positions, target.positions)


@pytest.mark.parametrize("change", [
    lambda c: c.update(pose_id=99),
    lambda c: c.update(pose_id=True),
    lambda c: c.update(pose_id="1"),
    lambda c: c.update(reset_duration_s=0),
    lambda c: c.update(reset_duration_s=float("nan")),
    lambda c: c.update(reset_duration_s=True),
    lambda c: c["poses"][1]["joints"].pop(ARM_JOINTS[0]),
    lambda c: c["poses"][1]["joints"].update(extra_joint=0),
    lambda c: c["poses"][1]["joints"].update({ARM_JOINTS[0]: float("inf")}),
    lambda c: c["poses"][1]["joints"].update({ARM_JOINTS[0]: 10}),
    lambda c: c["poses"][1]["joints"].update({ARM_JOINTS[0]: "0.1"}),
])
def test_invalid_yaml_target_is_rejected(tmp_path, change):
    path = tmp_path / "arm_poses.yaml"
    save_pose(path, 1, ARM_JOINTS, np.zeros(14))
    config = arm_pose.read_config(path)
    change(config)
    path.write_text(yaml.safe_dump(config))
    with pytest.raises(ValueError):
        load_target(path)


def test_duplicate_yaml_ids_and_invalid_save_do_not_overwrite(tmp_path):
    path = tmp_path / "arm_poses.yaml"
    path.write_text("pose_id: 1\nreset_duration_s: 3\nposes:\n  1: {}\n  1: {}\n")
    original = path.read_bytes()
    with pytest.raises(ValueError, match="duplicate"):
        load_target(path)
    with pytest.raises(ValueError):
        save_pose(path, 2, ARM_JOINTS, np.zeros(14))
    assert path.read_bytes() == original


def test_atomic_write_failure_preserves_original(tmp_path, monkeypatch):
    path = tmp_path / "poses.yaml"
    save_pose(path, 1, ARM_JOINTS, np.zeros(14))
    original = path.read_bytes()

    def fail(*args):
        raise OSError("write failed")

    monkeypatch.setattr(arm_pose.os, "replace", fail)
    with pytest.raises(OSError):
        save_pose(path, 2, ARM_JOINTS, np.zeros(14))
    assert path.read_bytes() == original
    assert list(tmp_path.iterdir()) == [path]


def test_reset_keeps_last_command_at_entry_and_reaches_target_on_time():
    target = PoseTarget(1, 4.0, np.full(14, .2))
    trajectory = ResetTrajectory(np.zeros(14), target, 10., np.ones(14))
    np.testing.assert_array_equal(trajectory.sample(10.)[0], np.zeros(14))
    np.testing.assert_allclose(trajectory.sample(10.+trajectory.motion_duration/2)[0], .1)
    assert trajectory.motion_duration < target.duration
    assert not trajectory.sample(10.+trajectory.motion_duration-.01)[1]
    for now in (14., 20.):
        q, done = trajectory.sample(now)
        assert done
        np.testing.assert_array_equal(q, target.positions)


def test_too_short_duration_is_rejected_instead_of_silently_extended():
    with pytest.raises(ValueError, match="too short"):
        ResetTrajectory(np.zeros(14), PoseTarget(1, .01, np.full(14, .2)),
                        0., np.ones(14))


def test_small_joints_finish_early_with_bounded_speed_and_acceleration():
    goal = np.zeros(14)
    goal[:4] = [.07, .3, 1., 0.]
    trajectory = ResetTrajectory(np.zeros(14), PoseTarget(1, 4., goal),
                                 0., np.ones(14) * 6.)
    assert .4 <= trajectory.durations[0] < 1.
    assert trajectory.durations[0] < trajectory.durations[1] < trajectory.durations[2] <= 4.
    assert trajectory.durations[3] == 0.
    t = np.linspace(0., 4., 4001)
    samples = [trajectory.sample_state(now) for now in t]
    q = np.array([s[0] for s in samples])
    v = np.array([s[1] for s in samples])
    assert np.max(np.abs(v)) <= .3 + 1e-6
    assert np.max(np.abs(np.diff(v, axis=0) / .001)) <= 1.5 + 1e-6
    assert np.all(np.diff(q, axis=0) >= -1e-12)
    np.testing.assert_array_equal(q[t >= 1., 0], .07)
    np.testing.assert_array_equal(v[t >= 1., 0], 0.)
    np.testing.assert_array_equal(q[-1], goal)


def test_head_only_reset_does_not_complete_when_stationary_arms_finish():
    target = PoseTarget(1, 4., np.zeros(14), np.array([.3, -.2]))
    trajectory = ResetTrajectory(np.zeros(14), target, 0., np.ones(14),
                                 head_start=np.zeros(2))
    assert not trajectory.sample(0.)[1]
    assert trajectory.sample(4.)[1]
    head, velocity = trajectory.sample_head(4.)
    np.testing.assert_array_equal(head, target.head_positions)
    np.testing.assert_array_equal(velocity, 0.)


def test_x_is_release_triggered_and_held_startup_or_long_press_is_ignored():
    detector = SingleXPressDetector()
    assert not detector.update(False, False, True, False, 0)
    assert not detector.update(False, False, False, False, 0.1)
    assert not detector.update(False, False, True, False, 1)
    assert detector.update(False, False, False, False, 1.1)
    assert not detector.update(False, False, False, False, 1.2)
    assert not detector.update(False, False, True, False, 2)
    assert not detector.update(False, False, False, False, 3)


def test_every_abxy_press_and_release_order_suppresses_x():
    for press_order in itertools.permutations(range(4)):
        for release_order in itertools.permutations(range(4)):
            detector = SingleXPressDetector()
            buttons = [False] * 4
            detector.update(*buttons, now=0)
            now = 0.01
            for index in press_order:
                buttons[index] = True
                assert not detector.update(*buttons, now=now)
                now += 0.01
            for index in release_order:
                buttons[index] = False
                assert not detector.update(*buttons, now=now)
                now += 0.01
            detector.update(False, False, True, False, now)
            assert detector.update(False, False, False, False, now + 0.1)


def test_clutch_external_reset_rebases_and_requires_release():
    clutch = ArmClutch()
    hand = np.eye(4)
    old = np.eye(4)
    old[0, 3] = 0.3
    clutch.update(hand, 0, old)
    clutch.update(hand, 1, old)
    target = old.copy()
    target[0, 3] = 0.5
    clutch.rebase(target)
    assert not clutch.update(hand, 1, old).engaged
    np.testing.assert_array_equal(clutch.target, target)
    clutch.update(hand, 0, old)
    reengaged = clutch.update(hand, 1, old)
    assert reengaged.engaged
    np.testing.assert_array_equal(reengaged.target, target)
