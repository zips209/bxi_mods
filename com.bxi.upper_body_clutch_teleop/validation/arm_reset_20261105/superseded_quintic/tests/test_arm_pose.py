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


def test_timed_trajectory_reaches_exact_target_with_smooth_endpoints():
    target = PoseTarget(1, 3.0, np.ones(14) * 0.2)
    trajectory = ResetTrajectory(np.zeros(14), target, 10.0, np.ones(14))
    np.testing.assert_array_equal(trajectory.sample(10)[0], np.zeros(14))
    assert not trajectory.sample(12.99)[1]
    np.testing.assert_allclose(trajectory.sample(11.5)[0], target.positions / 2)
    q, done = trajectory.sample(13)
    assert done
    np.testing.assert_array_equal(q, target.positions)
    np.testing.assert_array_equal(trajectory.sample(20)[0], target.positions)
    np.testing.assert_allclose(trajectory.sample(10.15)[0], target.positions * 0.001158125)
    assert np.max(trajectory.sample(10.001)[0]) < 1e-7
    assert np.max(target.positions - trajectory.sample(12.999)[0]) < 1e-7


def test_too_short_duration_is_rejected_instead_of_silently_extended():
    with pytest.raises(ValueError, match="too short"):
        ResetTrajectory(np.zeros(14), PoseTarget(1, 0.01, np.ones(14) * 0.2),
                        0, np.ones(14))


def test_quintic_trajectory_checks_its_peak_joint_speed():
    target = PoseTarget(1, 3.0, np.ones(14) * 0.2)
    ResetTrajectory(np.zeros(14), target, 0, np.ones(14) * 0.126)
    with pytest.raises(ValueError, match="too short"):
        ResetTrajectory(np.zeros(14), target, 0, np.ones(14) * 0.124)


def test_five_second_trajectory_starts_smoothly_and_reaches_target():
    target = PoseTarget(1, 5.0, np.full(14, 0.2))
    trajectory = ResetTrajectory(np.zeros(14), target, 10.0, np.ones(14))
    np.testing.assert_allclose(trajectory.sample(10.5)[0], target.positions * 0.00856)
    assert not trajectory.sample(14.99)[1]
    position, complete = trajectory.sample(15.0)
    assert complete
    np.testing.assert_allclose(position, target.positions)


def test_trajectory_velocity_matches_position_derivative_and_stops_at_boundaries():
    trajectory = ResetTrajectory(np.zeros(14), PoseTarget(1, 3., np.full(14,.2)),
                                 10., np.ones(14))
    for now in (10.1, 10.7, 11.5, 12.4, 12.9):
        h = 1e-5
        numerical = (trajectory.sample(now+h)[0]-trajectory.sample(now-h)[0])/(2*h)
        np.testing.assert_allclose(trajectory.sample_with_velocity(now)[1], numerical, atol=1e-9)
    for now in (9., 10., 13., 20.):
        np.testing.assert_array_equal(trajectory.sample_with_velocity(now)[1], np.zeros(14))
    # Endpoint acceleration tends to zero rather than jumping from rest.
    h = 1e-5
    for now in (10., 13.):
        dv = (trajectory.sample_with_velocity(now+h)[1]
              - trajectory.sample_with_velocity(now-h)[1])/(2*h)
        assert np.max(np.abs(dv)) < 1e-5


def test_reset_acceleration_limit_rejects_short_fast_motion():
    with pytest.raises(ValueError, match="acceleration"):
        ResetTrajectory(np.zeros(14), PoseTarget(1, .5, np.full(14,.2)),
                        0., np.ones(14)*6.)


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
