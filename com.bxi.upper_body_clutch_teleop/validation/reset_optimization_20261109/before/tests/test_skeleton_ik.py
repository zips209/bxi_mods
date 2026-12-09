"""Offline FK verification; never creates a robot publisher or SDK connection."""
import ast
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pinocchio as pin
import pytest
from scipy.spatial.transform import Rotation

from skeleton_ik import SkeletonArmIk, ARM_JOINTS
from skeleton_reference import elbow_references
from arm_bridge import _decode_packed_message

ROOT = Path(__file__).resolve().parents[1]
INITIAL = np.array([-.4, -.2, .2, .5, 0., 0., 0.,
                    -.4, .2, -.2, .5, 0., 0., 0.])


def solver(step=.12):
    result = SkeletonArmIk(str(ROOT/'assets/elf3-dof31.urdf'), maximum_joint_step=step)
    result.update_measured(ARM_JOINTS, INITIAL)
    return result


def target(ik, q):
    poses = ik.wrist_poses(q)
    positions = np.array([poses[s][:3, 3] for s in ('left', 'right')])
    orientations = np.array([pin.Quaternion(poses[s][:3, :3]).coeffs()[[3, 0, 1, 2]]
                             for s in ('left', 'right')])
    anchor = ik.data.oMf[ik._anchor_frame]
    references = []
    elbows = []
    for side, prefix in (('left', 'l'), ('right', 'r')):
        shoulder = (anchor.inverse()*ik.data.oMf[ik.model.getFrameId(prefix+'_shoulder_y_link')]).translation
        elbow = (anchor.inverse()*ik.data.oMf[ik.model.getFrameId(prefix+'_elbow_y_link')]).translation
        axis = poses[side][:3, 3] - shoulder
        axis /= np.linalg.norm(axis)
        radial = elbow - shoulder
        references.append(radial-axis*np.dot(axis, radial))
        elbows.append(elbow.copy())
    return positions, orientations, np.array(references), np.array(elbows)


def test_random_urdf_poses_reconstructed_including_rotated_waist():
    ik = solver(7.)
    rng = np.random.default_rng(8123)
    for _ in range(400):
        q = rng.uniform(ik._soft_lower + .001, ik._soft_upper - .001)
        ik.update_measured(('waist_y_joint', 'waist_x_joint', 'waist_z_joint'), rng.uniform(-.15, .15, 3))
        positions, orientations, references, _ = target(ik, q)
        result = ik.solve(positions, orientations, reference_positions=INITIAL, elbow_references=references)
        assert result.success, result
        assert result.position_error_m < 2.e-7
        assert result.orientation_error_rad < 1.e-6
        assert result.minimum_limit_margin_rad >= -2.e-7
        # Either Euler branch is legitimate; compare physical elbow locations.
        if np.min(np.linalg.norm(references, axis=1)) >= .02:
            actual_references = target(ik, result.positions)[2]
            cosines = np.sum(actual_references*references, axis=1)/(
                np.linalg.norm(actual_references, axis=1)*np.linalg.norm(references, axis=1))
            assert np.min(cosines) > .999


@pytest.mark.parametrize('elbow', [np.pi/2, np.pi/2-1.e-6, np.pi/2+1.e-6, 1.64])
@pytest.mark.parametrize('shoulder_x', [.4, np.pi/2, np.pi/2-1.e-6])
def test_straight_elbow_and_shoulder_gimbal(elbow, shoulder_x):
    ik = solver()
    q = INITIAL.copy()
    q[[1, 8]] = [shoulder_x, -shoulder_x]
    q[[3, 10]] = elbow
    p, o, refs, _ = target(ik, q)
    result = ik.solve(p, o, reference_positions=q, elbow_references=refs)
    assert result.success, result
    assert result.position_error_m < 1.e-6
    assert result.orientation_error_rad < 1.e-6
    assert result.maximum_joint_delta_rad < 1.e-5


def test_stationary_wrists_elbows_move_outward_without_changing_wrist_pose():
    ik = solver()
    outward = np.array([-.588155194458, .349196791767, -.868006355621, .5,
                        -.979508134246, -.278908096982, .514938524773])
    desired = np.r_[outward, outward*np.array([1., -1., -1., 1., -1., 1., -1.])]
    p, o, _, old_elbows = target(ik, INITIAL)
    _, _, refs, desired_elbows = target(ik, desired)
    q = INITIAL.copy()
    for _ in range(45):
        result = ik.solve(p, o, reference_positions=q, elbow_references=refs)
        assert result.success, result
        assert result.maximum_joint_delta_rad <= .120001
        assert result.position_error_m < 2.e-7
        assert result.orientation_error_rad < 1.e-6
        q = result.positions
    _, _, _, elbows = target(ik, q)
    assert old_elbows[0, 1] < .178 and old_elbows[1, 1] > -.178
    assert elbows[0, 1] > .25 and elbows[1, 1] < -.25
    np.testing.assert_allclose(elbows, desired_elbows, atol=.001)


def test_closed_trajectory_uses_skeleton_not_previous_bad_robot_posture():
    ik = solver()
    q = INITIAL.copy()
    for frame in range(161):
        phase = 2*np.pi*frame/80
        wanted = INITIAL.copy()
        wanted[[0, 7]] += .12*np.sin(phase)
        wanted[[1, 8]] += .06*(1-np.cos(phase))*np.array([1., -1.])
        wanted[[3, 10]] += .08*np.sin(phase)
        p, o, refs, _ = target(ik, wanted)
        ik.update_measured(ARM_JOINTS, q + .006*np.sin(np.arange(14)*.7 + frame*.13))
        result = ik.solve(p, o, reference_positions=q, elbow_references=refs)
        assert result.success, result
        assert result.maximum_joint_delta_rad <= .120001
        q = result.positions
    np.testing.assert_allclose(q, INITIAL, atol=1.e-4)


def test_missing_invalid_reference_does_not_jump_and_unreachable_stays_bounded():
    ik = solver()
    p, o, _, _ = target(ik, INITIAL)
    for refs in (None, np.zeros((2, 3)), np.full((2, 3), np.nan)):
        result = ik.solve(p, o, reference_positions=INITIAL, elbow_references=refs)
        assert result.success
        np.testing.assert_allclose(result.positions, INITIAL, atol=1.e-7)
    with pytest.raises(ValueError):
        ik.solve(p, o, reference_positions=INITIAL, elbow_references=[1., 2.])
    p += 10.
    q = INITIAL.copy()
    for _ in range(20):
        result = ik.solve(p, o, reference_positions=q)
        assert np.isfinite(result.positions).all()
        assert result.maximum_joint_delta_rad <= .120001
        assert result.minimum_limit_margin_rad >= -1.e-7
        assert not result.success
        q = result.positions


def manager_definitions():
    """Load pure conversion functions without importing SDK/service startup."""
    path = ROOT/'pico/gear_sonic/scripts/pico_manager_thread_server.py'
    tree = ast.parse(path.read_text())
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef)
             and n.name in ('_compute_rel_transform', '_process_3pt_pose')]
    nodes += [n for n in tree.body if isinstance(n, ast.Assign)
              and any(isinstance(t, ast.Name) and t.id == 'OFFSETS' for t in n.targets)]
    namespace = {'np': np, 'sRot': Rotation}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), 'exec'), namespace)
    return namespace, tree


def test_same_frame_coordinate_mapping_and_input_not_mutated():
    functions, _ = manager_definitions()
    rng = np.random.default_rng(70)
    for _ in range(30):
        body = np.column_stack((rng.uniform(-1, 1, (24, 3)),
                                Rotation.random(24, random_state=rng).as_quat()))
        original = body.copy()
        functions['_process_3pt_pose'](body)
        np.testing.assert_array_equal(body, original)
        calib = Rotation.random(random_state=rng)
        reference = elbow_references(body, calib.as_quat()[[3, 0, 1, 2]])
        # Use the actual wrist pipeline as an independent frame conversion.
        transformed = []
        for joint in (16, 18, 20, 17, 19, 21):
            probe = body.copy()
            probe[22] = body[joint]
            pose = functions['_process_3pt_pose'](probe)
            transformed.append(calib.apply(pose[0, :3]))
        for side in range(2):
            shoulder, elbow, wrist = transformed[side*3:side*3+3]
            axis = wrist - shoulder
            axis /= np.linalg.norm(axis)
            expected = elbow-shoulder-axis*np.dot(axis, elbow-shoulder)
            np.testing.assert_allclose(reference[side], expected, atol=5.e-7)


def test_packet_with_actual_publisher_field_set_fits_and_decodes():
    import importlib.util
    spec = importlib.util.spec_from_file_location('pose_sender', ROOT/'pico/gear_sonic/utils/teleop/zmq/zmq_planner_sender.py')
    sender = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sender)
    _, tree = manager_definitions()
    assignment = next(n for n in ast.walk(tree) if isinstance(n, ast.Assign)
                      and any(isinstance(t, ast.Name) and t.id == 'numpy_data' for t in n.targets))
    body = np.zeros((24, 7)); body[:, 6] = 1.
    buffers = {k: [np.zeros(s)]*10 for k, s in (
        ('smpl_pose', (24, 3)), ('smpl_joints', (24, 3)), ('body_quat_w', (4,)),
        ('joint_pos', (29,)), ('head_joint_pos', (2,)), ('frame_index', ()))}
    node = SimpleNamespace(frame_buffer=buffers,
        three_point=SimpleNamespace(_calibration_neck_quat_inv=np.array([1., 0., 0., 0.]), is_calibrated=True),
        yaw_accumulator=SimpleNamespace(yaw_angle_change=lambda: 0.))
    env = dict(np=np, self=node, N=10, vr_3pt_pose=np.zeros((3, 7)),
        sample={'body_poses_np': body}, elbow_references=elbow_references,
        left_trigger=0., right_trigger=0., left_grip=0., right_grip=0., pico_dt=.02, pico_fps=50.,
        rx=0., ry=0., right_click=False,
        left_hand_joints=np.zeros(26), right_hand_joints=np.zeros(26),
        toggle_data_collection=False, toggle_data_abort=False, StreamMode=SimpleNamespace(POSE=SimpleNamespace(value=1)))
    data = eval(compile(ast.Expression(assignment.value), '<publisher fields>', 'eval'), env)
    message = sender.pack_pose_message(data)
    decoded = _decode_packed_message(message, 'pose')
    np.testing.assert_array_equal(decoded['arm_elbow'], data['arm_elbow'])
    assert set(decoded) == set(data)
    assert len(message[4:1284].rstrip(b'\x00')) <= 1280


def test_invalid_skeleton_is_unavailable_per_side():
    body = np.zeros((24, 7)); body[:, 6] = 1.
    body[[17, 19, 21], :3] = [[0, 0, 0], [.1, .2, 0], [.4, 0, 0]]
    body[18, 0] = np.nan
    refs = elbow_references(body, [1, 0, 0, 0])
    assert np.linalg.norm(refs[1]) == pytest.approx(.2)
    np.testing.assert_array_equal(refs[0], 0.)
    np.testing.assert_array_equal(elbow_references(body, None), 0.)


def test_cached_old_manifest_arguments_cannot_reenable_old_solver():
    from arm_bridge import _argument_parser, _validated_params, DEFAULTS
    import yaml
    original = ROOT.parent/'original/mod.yaml'
    # The archived manifest is available in the offline checkout; use a
    # representative cached launch after installation as well.
    args = (yaml.safe_load(original.read_text())['nodes']['arm_ik_bridge']['arguments']
            if original.exists() else ['--ik-iterations', '24', '--ik-damping', '.001',
                                       '--swivel-continuity-gain', '.02'])
    params = _validated_params(vars(_argument_parser().parse_args(args)))
    assert set(params) == set(DEFAULTS)
    assert 'ik_iterations' not in params


def test_unsupported_arm_geometry_fails_at_startup(tmp_path):
    import xml.etree.ElementTree as ET
    tree = ET.parse(ROOT/'assets/elf3-dof31.urdf')
    joint = tree.getroot().find("joint[@name='l_wrist_z_joint']")
    joint.find('origin').set('xyz', '.01 0 0')
    path = tmp_path/'unsupported.urdf'
    tree.write(path)
    with pytest.raises(ValueError, match='intersecting'):
        SkeletonArmIk(str(path))


def test_small_wrist_motion_near_singularities_has_no_joint_jump():
    ik = solver()
    q = INITIAL.copy()
    q[[1, 8]] = [np.pi/2-1.e-6, -np.pi/2+1.e-6]
    q[[3, 10]] = np.pi/2-1.e-6
    for frame in range(80):
        wanted = q.copy()
        wanted[[0, 7]] += .001*np.cos(frame*.1)
        wanted[[3, 10]] -= .002
        p, o, refs, _ = target(ik, wanted)
        result = ik.solve(p, o, reference_positions=q, elbow_references=refs)
        assert result.maximum_joint_delta_rad <= .120001
        assert result.minimum_limit_margin_rad > -1.e-6
        assert result.position_error_m < .003
        assert result.orientation_error_rad < .03
        q = result.positions
