"""Exercise packet startup and real diagnostics without SDK or ROS outputs."""
import json
from pathlib import Path
from types import MethodType, SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest
import zmq

import arm_bridge
from arm_bridge import ArmIkBridgeNode, SourceGate, _decode_packed_message
from test_posture_continuity import bridge, hands_at_robot, sample, arm_both

ROOT = Path(__file__).resolve().parents[1]


def test_source_gate_accepts_first_calibrated_frame_and_recovers_immediately():
    gate = SourceGate()
    fields = {'stream_mode': np.array([1]), 'calibration_ready': np.array([True]),
              'frame_index': np.array([0])}
    assert gate.observe(fields)
    assert not gate.observe(fields)
    fields['calibration_ready'][0] = False
    fields['frame_index'][0] = 1
    assert not gate.observe(fields)
    fields['calibration_ready'][0] = True
    assert gate.observe(fields)
    fields['frame_index'][0] = 0  # publisher restarted/recalibrated
    assert gate.observe(fields)


def test_real_diagnostics_serialize_and_follow_the_motor_command(bridge):
    hands = hands_at_robot(bridge)
    arm_both(bridge, hands)
    order = []
    bridge._last_diagnostic_time = 0.
    bridge._diagnostic_period = 0.
    bridge._rotation_mode = 'anchor'
    bridge.get_clock = lambda: SimpleNamespace(now=lambda: SimpleNamespace(nanoseconds=100))
    bridge._diagnostic_publisher = SimpleNamespace(
        publish=lambda message: order.append(('diagnostic', json.loads(message.data))))
    bridge._publish_joint_reference = lambda *args: order.append(('command', None))
    bridge._publish_diagnostics = MethodType(ArmIkBridgeNode._publish_diagnostics, bridge)
    hands[0][0, 3] += .003
    result = sample(bridge, hands, (1, 1))
    assert type(result.success) is bool
    assert [item[0] for item in order] == ['command', 'diagnostic']
    assert order[1][1]['ik']['success'] == result.success


def test_backlogged_pose_packets_are_decoded_only_once(bridge, monkeypatch):
    bridge._topic = 'pose'
    bridge._malformed_warned = False
    bridge._read_reset_request = Mock()
    bridge._subscriber = SimpleNamespace(recv=Mock(side_effect=[b'pose-old', b'pose-new', zmq.Again()]))
    decoded = {'frame_index': np.array([2])}
    decoder = Mock(return_value=decoded)
    monkeypatch.setattr(arm_bridge, '_decode_packed_message', decoder)
    assert ArmIkBridgeNode._drain_latest(bridge) is decoded
    decoder.assert_called_once_with(b'pose-new', 'pose')


@pytest.fixture
def streamer(monkeypatch):
    # Import the bundled manager, but replace every SDK boundary before use.
    monkeypatch.syspath_prepend(str(ROOT/'pico'))
    from gear_sonic.scripts import pico_manager_thread_server as manager
    now = [100.]
    monkeypatch.setattr(manager, 'time', SimpleNamespace(time=lambda: now[0], sleep=lambda value: None))
    monkeypatch.setattr(manager, 'get_controller_inputs', lambda: (False, .1, .2, 0., 0.))
    monkeypatch.setattr(manager, 'get_abxy_buttons', lambda: (False, False, False, False))
    monkeypatch.setattr(manager, 'get_controller_axes', lambda: (0., 0., 0., 0.))
    monkeypatch.setattr(manager, 'get_axis_clicks', lambda: (False, False))
    body = np.zeros((24, 7)); body[:, 6] = 1.
    body[[16, 18, 20], :3] = [[.2, 1., 0.], [.4, .8, .1], [.2, .7, .4]]
    body[[17, 19, 21], :3] = [[-.2, 1., 0.], [-.4, .8, .1], [-.2, .7, .4]]
    body[22:24] = body[20:22]
    data = dict(body_poses_np=body, timestamp_ns=100_000_000_000,
                timestamp_realtime=100., timestamp_monotonic=100., dt=.02, fps=50.)
    reader = SimpleNamespace(get_latest=lambda: data)
    provider = SimpleNamespace(name='offline', dof=31,
        get_key_frame_poses=lambda body_q: {
            side+'_wrist': {'position': np.array([.3, sign*.2, .1]),
                           'orientation_wxyz': np.array([1., 0., 0., 0.])}
            for side, sign in (('left', 1.), ('right', -1.))})
    three_point = manager.ThreePointPose(calibration_provider=provider)
    assert three_point.calibrate_now(body)
    output = Mock()
    instance = manager.PoseStreamer(output, reader, three_point, 10, 50, '', 'npz')
    return manager, instance, output, data, now


def test_first_frame_and_recalibration_do_not_wait_for_history(streamer):
    _, instance, output, data, now = streamer
    original = data['body_poses_np'].copy()
    instance.run_once()
    assert output.send.call_count == 1
    decoded = _decode_packed_message(output.send.call_args.args[0], 'pose')
    assert decoded['frame_index'].size == 1
    assert decoded['frame_index'].item() == 0
    assert decoded['arm_elbow'].shape == (2, 3)
    assert SourceGate().observe(decoded)
    np.testing.assert_array_equal(data['body_poses_np'], original)
    instance.on_mode_exit()
    instance.reset_yaw()
    instance.run_once()
    assert output.send.call_count == 2


def test_repeated_frame_skips_smpl_and_hand_processing(streamer, monkeypatch):
    manager, instance, output, _, _ = streamer
    instance.run_once()
    compute = Mock(side_effect=AssertionError('duplicate frame reached expensive conversion'))
    monkeypatch.setattr(manager, 'compute_from_body_poses', compute)
    instance.run_once()
    compute.assert_not_called()
    assert output.send.call_count == 1


def test_old_readiness_flag_is_ignored_during_cached_manifest_upgrade():
    args = arm_bridge._argument_parser().parse_args(['--required-consecutive-frames', '3'])
    assert 'required_consecutive_frames' not in arm_bridge._validated_params(vars(args))
