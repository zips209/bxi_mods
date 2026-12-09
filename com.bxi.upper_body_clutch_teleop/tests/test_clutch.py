from __future__ import annotations

import math

import numpy as np

from clutch import ArmClutch


def transform(xyz: tuple[float, float, float], yaw: float = 0.0) -> np.ndarray:
    result = np.eye(4)
    cosine = math.cos(yaw)
    sine = math.sin(yaw)
    result[:3, :3] = (
        (cosine, -sine, 0.0),
        (sine, cosine, 0.0),
        (0.0, 0.0, 1.0),
    )
    result[:3, 3] = xyz
    return result


def test_release_freezes_target_and_reengage_rebases_without_jump() -> None:
    clutch = ArmClutch(grip_threshold=0.5)
    robot = transform((0.4, 0.2, 0.8))
    hand = transform((0.1, 0.0, 1.0))

    released = clutch.update(hand, 0.0, robot)
    engaged = clutch.update(hand, 1.0, robot)
    moved = clutch.update(transform((0.2, 0.0, 1.0)), 1.0, robot)

    assert released.event is None
    assert engaged.event == "engaged"
    assert np.allclose(engaged.target, robot)
    assert np.allclose(moved.target[:3, 3], (0.5, 0.2, 0.8))

    frozen = clutch.update(transform((1.0, 1.0, 1.0)), 0.0, robot)
    assert frozen.event == "disengaged"
    assert np.allclose(frozen.target, moved.target)

    repositioned_hand = transform((-0.3, 0.4, 1.1))
    reengaged = clutch.update(repositioned_hand, 1.0, robot)
    assert reengaged.event == "engaged"
    assert np.allclose(reengaged.target, frozen.target)

    advanced = clutch.update(
        transform((-0.25, 0.4, 1.1)),
        1.0,
        robot,
    )
    assert np.allclose(advanced.target[:3, 3], (0.55, 0.2, 0.8))


def test_grip_held_on_startup_requires_release_before_engagement() -> None:
    clutch = ArmClutch()
    robot = transform((0.3, 0.0, 0.7))

    startup = clutch.update(transform((0.0, 0.0, 1.0)), 1.0, robot)
    assert not startup.engaged

    released = clutch.update(transform((0.0, 0.0, 1.0)), 0.0, robot)
    assert not released.engaged

    engaged = clutch.update(transform((0.0, 0.0, 1.0)), 1.0, robot)
    assert engaged.engaged


def test_target_tracks_measured_pose_until_first_engagement() -> None:
    clutch = ArmClutch()
    hand = transform((0.0, 0.0, 1.0))

    clutch.update(hand, 0.0, transform((0.3, 0.0, 0.7)))
    moved_robot = clutch.update(
        hand,
        0.0,
        transform((0.35, 0.0, 0.72)),
    )
    assert np.allclose(moved_robot.target, transform((0.35, 0.0, 0.72)))

    engaged = clutch.update(hand, 1.0, transform((0.4, 0.0, 0.75)))
    assert np.allclose(engaged.target, transform((0.4, 0.0, 0.75)))


def test_orientation_rebases_without_jump() -> None:
    clutch = ArmClutch()
    robot = transform((0.3, 0.0, 0.7), yaw=0.3)
    hand = transform((0.0, 0.0, 1.0), yaw=0.0)

    clutch.update(hand, 0.0, robot)
    engaged = clutch.update(hand, 1.0, robot)
    moved = clutch.update(transform((0.0, 0.0, 1.0), yaw=0.2), 1.0, robot)
    expected_yaw = 0.5
    actual_yaw = math.atan2(moved.target[1, 0], moved.target[0, 0])
    assert np.allclose(engaged.target, robot)
    assert math.isclose(actual_yaw, expected_yaw, abs_tol=1.0e-9)

    frozen = clutch.update(transform((0.0, 0.0, 1.0), yaw=-0.8), 0.0, robot)
    reengaged = clutch.update(
        transform((0.0, 0.0, 1.0), yaw=-0.8),
        1.0,
        robot,
    )
    assert np.allclose(reengaged.target, frozen.target)

    advanced = clutch.update(
        transform((0.0, 0.0, 1.0), yaw=-0.7),
        1.0,
        robot,
    )
    advanced_yaw = math.atan2(advanced.target[1, 0], advanced.target[0, 0])
    assert math.isclose(advanced_yaw, expected_yaw + 0.1, abs_tol=1.0e-9)


def test_translation_delta_is_not_rotated_by_robot_wrist_orientation() -> None:
    clutch = ArmClutch()
    robot = transform((0.3, 0.0, 0.7), yaw=math.pi / 2.0)
    hand = transform((0.0, 0.0, 1.0))

    clutch.update(hand, 0.0, robot)
    clutch.update(hand, 1.0, robot)
    moved = clutch.update(
        transform((0.1, 0.0, 1.0), yaw=math.pi / 2.0),
        1.0,
        robot,
    )

    assert np.allclose(moved.target[:3, 3], (0.4, 0.0, 0.7), atol=1.0e-9)


def test_force_disengage_requires_release() -> None:
    clutch = ArmClutch()
    robot = transform((0.3, 0.0, 0.7))
    hand = transform((0.0, 0.0, 1.0))

    clutch.update(hand, 0.0, robot)
    clutch.update(hand, 1.0, robot)
    assert clutch.force_disengage()

    still_pressed = clutch.update(hand, 1.0, robot)
    assert not still_pressed.engaged

    clutch.update(hand, 0.0, robot)
    reengaged = clutch.update(hand, 1.0, robot)
    assert reengaged.engaged
