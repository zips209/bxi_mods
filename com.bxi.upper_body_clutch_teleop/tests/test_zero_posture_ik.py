"""Real-URDF offline behavior checks for zero-posture candidate selection."""
import numpy as np
import pytest

from test_skeleton_ik import INITIAL, ROOT, target
from skeleton_ik import ARM_JOINTS, SkeletonArmIk


def make_solver():
    ik = SkeletonArmIk(str(ROOT/'assets/elf3-dof31.urdf'), posture_weights=(.02, .1))
    ik.update_measured(ARM_JOINTS, INITIAL)
    return ik


def test_stationary_wrist_relaxes_posture_without_moving_the_wrist():
    ik = make_solver()
    p, o, _, _ = target(ik, INITIAL)
    q = INITIAL.copy()
    for _ in range(120):
        result = ik.solve(p, o, reference_positions=q)
        assert result.success, result
        assert result.position_error_m < 2.e-7
        assert result.orientation_error_rad < 1.e-6
        assert result.maximum_joint_delta_rad <= .120001
        assert np.sum(result.positions**2) <= np.sum(q**2) + 1.e-6
        q = result.positions
    assert np.sum(q**2) < .99*np.sum(INITIAL**2)


def test_zero_posture_stays_put_and_human_elbow_input_has_no_effect():
    ik = make_solver()
    zero = np.zeros(14)
    p, o, _, _ = target(ik, zero)
    result = ik.solve(p, o, reference_positions=zero)
    np.testing.assert_allclose(result.positions, zero, atol=1.e-7)
    p, o, _, _ = target(ik, INITIAL)
    expected = ik.solve(p, o, reference_positions=INITIAL).positions
    for refs in (np.zeros((2, 3)), np.ones((2, 3)), np.full((2, 3), np.nan), [1, 2]):
        result = ik.solve(p, o, reference_positions=INITIAL, elbow_references=refs)
        np.testing.assert_array_equal(result.positions, expected)


def test_random_poses_with_rotated_waist_keep_wrist_and_improve_posture():
    ik = make_solver()
    rng = np.random.default_rng(8123)
    for _ in range(200):
        q = rng.uniform(ik._soft_lower + .001, ik._soft_upper - .001)
        ik.update_measured(('waist_y_joint', 'waist_x_joint', 'waist_z_joint'),
                           rng.uniform(-.15, .15, 3))
        p, o, _, _ = target(ik, q)
        result = ik.solve(p, o, reference_positions=q)
        assert result.success, result
        assert result.position_error_m < 2.e-7
        assert result.orientation_error_rad < 1.e-6
        assert result.maximum_joint_delta_rad <= .120001
        assert result.minimum_limit_margin_rad > -1.e-6
        assert np.sum(result.positions**2) <= np.sum(q**2) + 1.e-5


@pytest.mark.parametrize('amplitude', [.12, .35])
def test_closed_loops_do_not_accumulate_posture_drift(amplitude):
    ik = make_solver()
    p0, o0, _, _ = target(ik, INITIAL)
    q = INITIAL.copy()
    for _ in range(150):
        q = ik.solve(p0, o0, reference_positions=q).positions
    settled = q.copy()
    ends = []
    for frame in range(1, 240*5+1):
        phase = 2*np.pi*(frame % 240)/240
        wanted = INITIAL.copy()
        wanted[[0, 7]] += amplitude*np.sin(phase)
        wanted[[1, 8]] += .6*amplitude*(1-np.cos(phase))*np.array([1., -1.])
        wanted[[3, 10]] += .5*amplitude*np.sin(phase)
        p, o, _, _ = target(ik, wanted)
        result = ik.solve(p, o, reference_positions=q)
        assert result.success, result
        assert result.position_error_m < 2.e-7
        assert result.orientation_error_rad < 1.e-6
        assert result.maximum_joint_delta_rad <= .120001
        q = result.positions
        if frame % 240 == 0:
            ends.append(q.copy())
    # Returning while moving has a small smoothing lag; it must not accumulate.
    np.testing.assert_allclose(ends[-1], ends[0], atol=.001)
    for _ in range(150):
        q = ik.solve(p0, o0, reference_positions=q).positions
    np.testing.assert_allclose(q, settled, atol=.001)


@pytest.mark.parametrize('elbow', [np.pi/2, np.pi/2-1.e-6, np.pi/2+1.e-6])
def test_straight_and_shoulder_singular_pose_remains_finite_and_continuous(elbow):
    ik = make_solver()
    q = INITIAL.copy()
    q[[1, 8]] = [np.pi/2, -np.pi/2]
    q[[3, 10]] = elbow
    p, o, _, _ = target(ik, q)
    for _ in range(20):
        result = ik.solve(p, o, reference_positions=q)
        assert result.success, result
        assert result.maximum_joint_delta_rad <= .120001
        assert result.minimum_limit_margin_rad > -1.e-6
        q = result.positions
