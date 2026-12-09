"""Head + controller input with no body/leg tracking, using mocked SDK/ROS IO."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest
from scipy.spatial.transform import Rotation

import controller_pose as cp
from arm_bridge import SourceGate, _decode_packed_message, _pose_to_matrix
from clutch import ArmClutch
from test_posture_continuity import bridge


def poses():
    # Raw PXR: -Z forward, +X right, +Y up; identity orientation looks forward.
    return np.array([[-.2, 1.2, -.3, 0., 0., 0., 1.],
                     [.2, 1.2, -.3, 0., 0., 0., 1.],
                     [0., 1.6, 0., 0., 0., 0., 1.]])


def sdk_for(raw):
    return SimpleNamespace(
        get_time_stamp_ns=Mock(return_value=1_000_000_000),
        get_left_controller_pose=Mock(side_effect=lambda: raw[0].copy()),
        get_right_controller_pose=Mock(side_effect=lambda: raw[1].copy()),
        get_headset_pose=Mock(side_effect=lambda: raw[2].copy()),
        is_body_data_available=Mock(side_effect=AssertionError('body tracking must not be queried')),
        get_body_joints_pose=Mock(side_effect=AssertionError('no leg trackers/body data')))


def test_reader_accepts_controller_frames_without_body_and_preserves_device_freshness():
    raw = poses()
    sdk = sdk_for(raw)
    reader = cp.ControllerReader(sdk)
    reader.read_once()
    first = reader.get_latest()
    np.testing.assert_array_equal(first['controller_poses'], raw)
    raw[0, 0] += .1
    reader.read_once()  # cached device frame must not acquire a new receive time
    assert reader.get_latest() is first
    sdk.get_time_stamp_ns.return_value += 20_000_000
    reader.read_once()
    assert reader.get_latest()['dt'] == pytest.approx(.02)
    assert reader.get_latest()['fps'] == pytest.approx(50.)
    sdk.is_body_data_available.assert_not_called()
    sdk.get_body_joints_pose.assert_not_called()
    sdk.get_time_stamp_ns.return_value = 1  # device reconnect/clock restart
    reader.read_once()
    assert reader.get_latest()['timestamp_ns'] == 1
    assert reader.get_latest()['dt'] == 0.


@pytest.mark.parametrize('bad', [np.zeros((3, 7)), np.ones((2, 7)), np.full((3, 7), np.nan)])
def test_invalid_pose_cannot_calibrate(bad):
    assert not cp.ControllerPose().calibrate_now(bad)


def test_invalid_sdk_frame_does_not_refresh_last_valid_sample():
    raw = poses()
    sdk = sdk_for(raw)
    reader = cp.ControllerReader(sdk)
    reader.read_once()
    first = reader.get_latest()
    sdk.get_time_stamp_ns.return_value += 1
    raw[0, 3:] = 0.
    with pytest.raises(ValueError):
        reader.read_once()
    assert reader.get_latest() is first


@pytest.mark.parametrize('heading', [0., .8, -1.4, np.pi])
def test_operation_axes_follow_calibration_heading_but_not_head_pitch_or_later_head_motion(heading):
    raw = poses()
    yaw = Rotation.from_rotvec([0., heading, 0.])
    raw[:, :3] = yaw.apply(raw[:, :3])
    raw[:, 3:] = yaw.as_quat()
    raw[2, 3:] = (yaw * Rotation.from_rotvec([.3, 0., 0.])).as_quat()
    mapper = cp.ControllerPose()
    assert mapper.calibrate_now(raw)
    initial = mapper.process(raw)
    for displacement, expected in (([0., 0., -.1], [.1, 0., 0.]),
                                   ([-.1, 0., 0.], [0., .1, 0.]),
                                   ([0., .1, 0.], [0., 0., .1])):
        moved = raw.copy()
        moved[0, :3] += yaw.apply(displacement)
        actual = mapper.process(moved)
        np.testing.assert_allclose(actual[0, :3]-initial[0, :3], expected, atol=1.e-12)
        np.testing.assert_array_equal(actual[1], initial[1])
    raw[2, :3] += [1., .2, -.3]
    raw[2, 3:] = Rotation.from_rotvec([.1, -.7, .2]).as_quat()
    np.testing.assert_array_equal(mapper.process(raw)[:2], initial[:2])


@pytest.mark.parametrize('axis', np.eye(3))
def test_controller_local_rotation_maps_to_same_robot_wrist_axis(axis):
    raw = poses()
    initial_rotation = Rotation.from_euler('xyz', [.3, -.5, .2])
    raw[0, 3:] = initial_rotation.as_quat()
    mapper = cp.ControllerPose()
    assert mapper.calibrate_now(raw)
    initial = mapper.process(raw)
    wrist = np.eye(4)
    wrist[:3, :3] = Rotation.from_euler('xyz', [-.2, .1, .7]).as_matrix()
    clutch = ArmClutch()
    hand = _pose_to_matrix(initial[0, :3], initial[0, 3:])
    clutch.update(hand, 0., wrist)
    first = clutch.update(hand, 1., wrist)
    np.testing.assert_allclose(first.target, wrist, atol=1.e-12)
    raw_axis = cp.PXR_TO_ROBOT.T @ axis
    raw[0, 3:] = (initial_rotation * Rotation.from_rotvec(.2*raw_axis)).as_quat()
    moved = mapper.process(raw)
    result = clutch.update(_pose_to_matrix(moved[0, :3], moved[0, 3:]), 1., wrist)
    np.testing.assert_allclose(result.target[:3, :3],
                               wrist[:3, :3] @ Rotation.from_rotvec(.2*axis).as_matrix(), atol=1.e-12)
    np.testing.assert_allclose(result.target[:3, 3], wrist[:3, 3], atol=1.e-12)


@pytest.fixture
def manager(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/'pico'))
    from gear_sonic.scripts import pico_manager_thread_server as runtime
    # Use real wire-format helpers but no SDK connection, ROS publisher or service.
    manager = SimpleNamespace(
        StreamMode=runtime.StreamMode, pack_pose_message=runtime.pack_pose_message,
        PICO_BODY_SAMPLE_MAX_AGE_SECONDS=runtime.PICO_BODY_SAMPLE_MAX_AGE_SECONDS,
        get_controller_inputs=lambda: (False, .1, .2, .3, .4),
        get_controller_axes=lambda: (0., 0., .6, -.7),
        get_axis_clicks=lambda: (False, True))
    return manager


def test_current_pose_packet_controls_and_no_body_payload(manager, monkeypatch):
    now = [100.]
    monkeypatch.setattr(cp, 'time', SimpleNamespace(monotonic=lambda: now[0], time=lambda: now[0]))
    sdk = sdk_for(poses())
    reader = cp.ControllerReader(sdk)
    reader.read_once()
    mapper = cp.ControllerPose()
    assert mapper.calibrate_now(reader.get_latest()['controller_poses'])
    output = Mock()
    streamer = cp.ControllerPoseStreamer(manager, output, reader, mapper)
    streamer.run_once()
    fields = _decode_packed_message(output.send.call_args.args[0], 'pose')
    assert SourceGate().observe(fields)
    assert fields['frame_index'].item() == 0
    assert 'arm_elbow' not in fields and 'smpl_pose' not in fields
    assert fields['vr_position'].size == 9 and fields['vr_orientation'].size == 12
    np.testing.assert_allclose(fields['right_stick'], [.6, -.7, 1.])
    assert fields['left_grip'].item() == pytest.approx(.3)
    assert fields['right_trigger'].item() == pytest.approx(.2)
    now[0] += 1.
    streamer.run_once()
    assert output.send.call_count == 1  # duplicate/stale sample not republished
    streamer.on_mode_exit()
    streamer.reset_yaw()
    streamer.run_once()
    assert output.send.call_count == 1  # recalibration cannot make old data fresh
    sdk.get_time_stamp_ns.return_value += 20_000_000
    reader.read_once()
    streamer.run_once()
    assert output.send.call_count == 2
    fields = _decode_packed_message(output.send.call_args.args[0], 'pose')
    assert fields['frame_index'].item() == 1


def test_abxy_manager_enters_pose_without_body_tracker(manager, monkeypatch):
    import auto_pose_manager as auto
    from gear_sonic.scripts import pico_manager_thread_server as runtime
    now = [100.]
    clock = SimpleNamespace(monotonic=lambda: now[0], time=lambda: now[0],
                            monotonic_ns=lambda: int(now[0]*1.e9), sleep=lambda _: None)
    monkeypatch.setattr(cp, 'time', clock)
    monkeypatch.setattr(auto, 'time', clock)
    sdk = sdk_for(poses())
    readers = []
    def start(reader):
        readers.append(reader)
        reader.read_once()
    monkeypatch.setattr(cp.ControllerReader, 'start', start)
    monkeypatch.setattr(cp.ControllerReader, 'stop', lambda _: None)
    tick = [0]
    def wait(dt):
        now[0] += dt
        tick[0] += 1
    stop = SimpleNamespace(is_set=lambda: tick[0] >= 10, wait=wait, set=lambda: None)
    def buttons():
        sdk.get_time_stamp_ns.return_value += 20_000_000
        readers[0].read_once()
        return (tick[0] == 1,)*4
    output = Mock()
    context = Mock()
    context.socket.return_value = output
    manager.xrt = sdk
    manager.zmq = SimpleNamespace(Context=lambda: context, PUB=1, LINGER=2)
    manager.FaceComboEdgeDetector = runtime.FaceComboEdgeDetector
    manager.SingleXPressDetector = runtime.SingleXPressDetector
    manager.build_command_message = runtime.build_command_message
    manager.np = np
    manager.MANAGER_POLL_PERIOD_SECONDS = .01
    manager.PICO_BODY_WAIT_LOG_SECONDS = 5.
    manager.get_abxy_buttons = buttons
    monkeypatch.setattr(auto, '_publisher_port_is_available', lambda _: True)
    session = Mock()
    monkeypatch.setattr(auto, '_start_xrt_session', lambda *_: session)
    args = auto._parser().parse_args([])
    args.stop_event = stop
    auto.run_auto_pose_manager(manager, args)
    packets = [call.args[0] for call in output.send.call_args_list]
    poses_sent = [_decode_packed_message(p, 'pose') for p in packets if p.startswith(b'pose')]
    assert poses_sent and SourceGate().observe(poses_sent[0])
    states = [_decode_packed_message(p, 'manager_state') for p in packets if p.startswith(b'manager_state')]
    assert states[0]['stream_mode'].item() == 0
    assert states[-1]['stream_mode'].item() == 1
    assert states[-1]['calibration_ready'].item()
    assert 'arm_reset_sequence' in states[-1] and 'recording_sequence' in states[-1]
    sdk.is_body_data_available.assert_not_called()
    sdk.get_body_joints_pose.assert_not_called()
    session.close.assert_called_once()


def test_controller_packet_drives_existing_ik_and_regrip_holds(bridge, manager, monkeypatch):
    now = [100.]
    monkeypatch.setattr(cp, 'time', SimpleNamespace(monotonic=lambda: now[0], time=lambda: now[0]))
    raw = poses()
    sdk = sdk_for(raw)
    reader = cp.ControllerReader(sdk)
    mapper = cp.ControllerPose()
    assert mapper.calibrate_now(raw)
    output = Mock()
    streamer = cp.ControllerPoseStreamer(manager, output, reader, mapper)
    grip = [0., 0.]
    manager.get_controller_inputs = lambda: (False, .1, .2, *grip)
    def frame():
        now[0] += .03
        sdk.get_time_stamp_ns.return_value += 30_000_000
        reader.read_once()
        streamer.run_once()
        fields = _decode_packed_message(output.send.call_args.args[0], 'pose')
        return bridge._publish_reference(fields)
    frame()
    grip[:] = [1., 1.]
    assert frame().reason == 'held'
    initial = bridge._solver.wrist_poses(bridge._last_published_arm_positions)
    for _ in range(15):
        raw[0, 2] -= .001  # left hand moves 15 mm forward; right hand stays put
        assert frame().success
    actual = bridge._solver.wrist_poses(bridge._last_published_arm_positions)
    np.testing.assert_allclose(actual['left'][:3, 3]-initial['left'][:3, 3], [.015, 0., 0.], atol=2.e-7)
    np.testing.assert_allclose(actual['right'], initial['right'], atol=1.e-6)
    grip[:] = [0., 0.]
    frame()
    held = bridge._last_published_arm_positions.copy()
    raw[:2, :3] += [.2, .1, -.3]
    frame()
    grip[:] = [1., 1.]
    assert frame().reason == 'held'
    np.testing.assert_array_equal(bridge._last_published_arm_positions, held)
