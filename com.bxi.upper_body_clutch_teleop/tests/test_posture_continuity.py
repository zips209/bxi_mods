"""Real ELF3 kinematics with a fake bridge output; no ROS nodes or hardware."""
from pathlib import Path
from types import MethodType, SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pinocchio as pin
import pytest

from arm_bridge import ARM_JOINTS, ArmIkBridgeNode, SkeletonArmIk, _matrix_to_wxyz
from clutch import ArmClutch


INITIAL = np.array([0.2, 0.5, 0.2, 0.8, 0.1, 0.1, 0.1,
                    0.2, -0.5, -0.2, 0.8, -0.1, 0.1, -0.1], dtype=np.float32)
URDF = Path('/opt/bxi/mods/com.bxi.upper_body_clutch_teleop/assets/elf3-dof31.urdf')


def make_solver():
    solver = SkeletonArmIk(str(URDF), maximum_joint_step=0.12,
        joint_limit_margin=0.0, posture_weights=(.02, .1))
    assert solver.update_measured(ARM_JOINTS, INITIAL)
    return solver


@pytest.fixture
def bridge():
    node = SimpleNamespace(
        _solver=make_solver(),
        _clutches={side: ArmClutch() for side in ('left', 'right')},
        _engaged_sides=set(),
        _last_published_arm_positions=None,
        _maximum_reference_step=0.12,
        _publish_clutch_status=Mock(),
        _publish_clutch_event=Mock(),
        _publish_diagnostics=Mock(),
        _publish_joint_reference=Mock(),
        get_logger=lambda: SimpleNamespace(info=lambda *args: None),
    )
    for name in ('_publish_reference', '_publish_held_reference'):
        setattr(node, name, MethodType(getattr(ArmIkBridgeNode, name), node))
    return node


def hands_at_robot(bridge):
    poses = bridge._solver.wrist_poses()
    return [poses['left'], poses['right']]


def sample(bridge, hands, grips, elbows=None):
    poses = hands + [np.eye(4)]
    fields = {
        'vr_position': np.array([pose[:3, 3] for pose in poses]),
        'vr_orientation': np.array([_matrix_to_wxyz(pose) for pose in poses]),
        'left_grip': np.array(grips[0]), 'right_grip': np.array(grips[1]),
    }
    if elbows is not None:
        fields['arm_elbow'] = elbows
    return bridge._publish_reference(fields)


def arm_both(bridge, hands):
    sample(bridge, hands, (0, 0))
    result = sample(bridge, hands, (1, 1))
    assert result.reason == 'held' and result.iterations == 0


def test_both_released_skip_ik_and_keep_exact_published_joints(bridge):
    hands = hands_at_robot(bridge)
    arm_both(bridge, hands)
    hands[0][0, 3] += 0.02
    sample(bridge, hands, (1, 1))
    held = bridge._last_published_arm_positions.copy()
    bridge._solver.update_measured(ARM_JOINTS, held + 0.01)
    bridge._solver._solve_side = Mock(side_effect=AssertionError('released arm entered IK'))
    for _ in range(10):
        hands[0][1, 3] += 0.1
        hands[1][2, 3] -= 0.1
        result = sample(bridge, hands, (0, 0))
        assert result.reason == 'held' and result.iterations == 0
        np.testing.assert_array_equal(bridge._last_published_arm_positions, held)


@pytest.mark.parametrize('active', [0, 1])
def test_only_engaged_side_is_solved_and_other_joint_slice_is_exact(bridge, active):
    hands = hands_at_robot(bridge)
    arm_both(bridge, hands)
    baseline = bridge._last_published_arm_positions.copy()
    side = ('left', 'right')[active]
    inactive_slice = slice((1-active)*7, (2-active)*7)
    active_slice = slice(active*7, (active+1)*7)
    original = bridge._solver._solve_side
    bridge._solver._solve_side = Mock(wraps=original)
    perturbed = baseline.copy()
    perturbed[inactive_slice] += 0.02
    bridge._solver.update_measured(ARM_JOINTS, perturbed)
    hands[active][0, 3] += 0.015
    hands[1-active][:3, 3] += 0.5
    sample(bridge, hands, (active == 0, active == 1))
    assert [call.args[0] for call in bridge._solver._solve_side.call_args_list] == [side]
    np.testing.assert_array_equal(bridge._last_published_arm_positions[inactive_slice], baseline[inactive_slice])
    assert np.max(np.abs(bridge._last_published_arm_positions[active_slice] - baseline[active_slice])) > 1e-4
    assert np.max(np.abs(bridge._last_published_arm_positions - baseline)) <= 0.1200001


def test_release_and_regrip_rebase_from_published_fk_not_unreached_target(bridge):
    hands = hands_at_robot(bridge)
    arm_both(bridge, hands)
    hands[0][0, 3] += 0.3
    sample(bridge, hands, (1, 1))
    held = bridge._last_published_arm_positions.copy()
    unreachable_target = bridge._clutches['left'].target
    command_poses = bridge._solver.wrist_poses(held)
    assert np.linalg.norm(unreachable_target[:3, 3] - command_poses['left'][:3, 3]) > 0.01
    bridge._solver.update_measured(ARM_JOINTS, INITIAL)
    hands[0][:3, 3] += (0.4, -0.2, 0.3)
    hands[0][:3, :3] = pin.exp3(np.array([0.4, -0.5, 0.7]))
    sample(bridge, hands, (0, 0))
    np.testing.assert_allclose(bridge._clutches['left'].target, command_poses['left'], atol=1e-12)
    sample(bridge, hands, (1, 1))
    np.testing.assert_array_equal(bridge._last_published_arm_positions, held)
    np.testing.assert_allclose(bridge._clutches['left'].robot_anchor, command_poses['left'], atol=1e-12)
    # No human motion after regrip must not resume the unreachable old target.
    result = sample(bridge, hands, (1, 1))
    actual = bridge._solver.wrist_poses(bridge._last_published_arm_positions)
    np.testing.assert_allclose(actual['left'], command_poses['left'], atol=1.e-6)
    assert result.maximum_joint_delta_rad <= .120001


def test_fifty_regrip_first_frames_ignore_feedback_error(bridge):
    hands = hands_at_robot(bridge)
    arm_both(bridge, hands)
    expected = bridge._last_published_arm_positions.copy()
    rng = np.random.default_rng(42)
    for _ in range(50):
        bridge._solver.update_measured(ARM_JOINTS, expected + rng.uniform(-0.015, 0.015, 14))
        for hand in hands:
            hand[:3, 3] += rng.uniform(-0.1, 0.1, 3)
            hand[:3, :3] = pin.exp3(rng.uniform(-0.5, 0.5, 3))
        sample(bridge, hands, (0, 0))
        sample(bridge, hands, (1, 1))
        np.testing.assert_array_equal(bridge._last_published_arm_positions, expected)
    assert 'left' in bridge._engaged_sides
    assert 'right' in bridge._engaged_sides


def test_zero_posture_optimization_starts_after_regrip_first_frame(bridge):
    hands = hands_at_robot(bridge)
    arm_both(bridge, hands)
    reference = np.array([[0., .15, -.08], [0., -.15, -.08]])
    initial = bridge._last_published_arm_positions.copy()
    for _ in range(20):
        held = bridge._last_published_arm_positions.copy()
        sample(bridge, hands, (0, 0), reference)
        np.testing.assert_array_equal(bridge._last_published_arm_positions, held)
        sample(bridge, hands, (1, 1), reference)
        np.testing.assert_array_equal(bridge._last_published_arm_positions, held)
        result = sample(bridge, hands, (1, 1), reference)
        assert result.success
        assert np.max(np.abs(result.positions-held)) <= .120001
    assert np.max(np.abs(bridge._last_published_arm_positions-initial)) > .01
    assert np.sum(bridge._last_published_arm_positions**2) < np.sum(initial**2)


def test_bridge_does_not_pass_skeleton_into_ik(bridge):
    hands = hands_at_robot(bridge)
    arm_both(bridge, hands)
    bridge._solver.solve = Mock(wraps=bridge._solver.solve)
    sample(bridge, hands, (1, 1), np.full((2, 3), np.nan))
    assert 'elbow_references' not in bridge._solver.solve.call_args.kwargs


def test_takeover_recorded_per_side_and_kept_across_stale_rearm(bridge):
    hands = hands_at_robot(bridge)
    sample(bridge, hands, (0, 0))
    sample(bridge, hands, (1, 0))
    assert set(bridge._engaged_sides) == {'left'}
    measured = INITIAL.copy()
    measured[7:] += 0.03
    bridge._solver.update_measured(ARM_JOINTS, measured)
    sample(bridge, hands, (1, 1))
    assert 'right' in bridge._engaged_sides
    held = bridge._last_published_arm_positions.copy()
    for clutch in bridge._clutches.values():
        clutch.force_disengage()
    sample(bridge, hands, (1, 1))
    np.testing.assert_array_equal(bridge._last_published_arm_positions, held)
    sample(bridge, hands, (0, 0))
    sample(bridge, hands, (1, 1))
    np.testing.assert_array_equal(bridge._last_published_arm_positions, held)
    assert 'left' in bridge._engaged_sides
    assert 'right' in bridge._engaged_sides


