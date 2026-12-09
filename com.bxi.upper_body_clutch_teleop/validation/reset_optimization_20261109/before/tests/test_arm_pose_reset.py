"""Offline integration with real ELF3 FK/IK and mocked ROS/hardware boundaries."""

import importlib
from pathlib import Path
import sys
from threading import Lock
from types import MethodType, ModuleType, SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest
from communication.msg import ActuatorCmds
from sensor_msgs.msg import JointState

import arm_bridge
from arm_bridge import ArmIkBridgeNode, SkeletonArmIk, _matrix_to_wxyz
from arm_pose import ARM_JOINTS, RESET_FRAME_ID, save_pose
from clutch import ArmClutch


ROOT = Path(__file__).resolve().parents[1]
INITIAL = np.array([.2, .5, .2, .8, .1, .1, .1,
                    .2, -.5, -.2, .8, -.1, .1, -.1], dtype=np.float32)


@pytest.fixture
def bridge(tmp_path, monkeypatch):
    config = tmp_path / "arm_poses.yaml"
    save_pose(config, 1, ARM_JOINTS, INITIAL + .15)
    monkeypatch.setattr(arm_bridge, "DEFAULT_CONFIG", config)
    solver = SkeletonArmIk(str(ROOT / "assets/elf3-dof31.urdf"),
        maximum_joint_step=.12, joint_limit_margin=0)
    solver.update_measured(ARM_JOINTS, INITIAL)
    logger = Mock()
    clock = SimpleNamespace(now=lambda: SimpleNamespace(
        nanoseconds=100_000_000_000,
        to_msg=lambda: SimpleNamespace(sec=100, nanosec=0)))
    node = SimpleNamespace(
        _solver=solver, _clutches={s: ArmClutch() for s in ("left", "right")},
        _engaged_sides=set(), _last_published_arm_positions=None,
        _maximum_reference_step=.12, _reset_trajectory=None,
        _reset_command_mode=False, _reset_requested=False, _reset_token=None,
        _reset_feedback_at=100., _reset_measured=INITIAL.copy(),
        _reset_command_at=100., _reset_command=INITIAL.copy(),
        _reset_velocity=np.zeros(14), _reset_arrival_pending=False,
        _reset_settled_at=None, _reset_velocity_limit=np.ones(14) * 6,
        _last_valid_time=None, _stale_warned=False, _malformed_warned=False,
        _read_recording_state=Mock(),
        _closed=False, _stale_timeout=.5, _ik_error_warned=False,
        _ik_rejecting=False, _gate=SimpleNamespace(observe=lambda fields: True),
        _command_publisher=Mock(), _publish_clutch_status=Mock(),
        _publish_clutch_event=Mock(), _publish_diagnostics=Mock(),
        _publish_buttons=Mock(), get_logger=lambda: logger, get_clock=lambda: clock,
    )
    for name in (
        "_read_reset_request", "_reset_feedback_fresh", "_head_feedback_fresh", "_start_reset",
        "_rebase_reset_hold", "_tick_reset", "_check_reset_arrival",
        "_publish_held_reference", "_publish_reference", "_final_command_callback",
        "_mark_reference_live", "_tick", "_state_callback", "_record_ik_success",
    ):
        setattr(node, name, MethodType(getattr(ArmIkBridgeNode, name), node))
    node._publish_joint_reference = Mock()
    node._drain_latest = Mock(return_value=None)
    return node


def fields_for(bridge, left, right):
    wrists = bridge._solver.wrist_poses()
    poses = [wrists["left"], wrists["right"], np.eye(4)]
    return {
        "vr_position": np.array([p[:3, 3] for p in poses]),
        "vr_orientation": np.array([_matrix_to_wxyz(p) for p in poses]),
        "left_grip": np.array([left]), "right_grip": np.array([right]),
    }


def finish_reset(bridge):
    bridge._start_reset(100)
    assert bridge._reset_trajectory is not None
    target = bridge._reset_trajectory.target.positions.copy()
    # Track the command in a deterministic simulated feedback loop (no ROS node).
    for now in np.linspace(100, 103, 151):
        bridge._reset_feedback_at = now
        bridge._tick_reset(now, {})
        bridge._reset_measured = bridge._last_published_arm_positions.copy()
        bridge._solver.update_measured(ARM_JOINTS, bridge._last_published_arm_positions)
    assert bridge._reset_trajectory is None
    np.testing.assert_allclose(bridge._last_published_arm_positions, target, atol=1e-7)
    return target.astype(np.float32)


def test_reset_owns_arms_then_holds_and_regrips_without_jump(bridge):
    target = finish_reset(bridge)
    assert bridge._reset_command_mode
    # Grips held throughout the reset must not immediately resume teleoperation.
    bridge._publish_reference(fields_for(bridge, 1, 1))
    assert not any(c.engaged for c in bridge._clutches.values())
    np.testing.assert_array_equal(bridge._last_published_arm_positions, target)
    bridge._publish_reference(fields_for(bridge, 0, 0))
    bridge._publish_reference(fields_for(bridge, 1, 0))
    assert bridge._clutches["left"].engaged
    assert not bridge._clutches["right"].engaged
    np.testing.assert_array_equal(bridge._last_published_arm_positions, target)
    moved = fields_for(bridge, 1, 0)
    moved["vr_position"][0, 0] += .01
    bridge._publish_reference(moved)
    np.testing.assert_array_equal(bridge._last_published_arm_positions[7:], target[7:])
    assert np.max(np.abs(bridge._last_published_arm_positions[:7] - target[:7])) > 1e-5


def test_reset_keeps_final_command_despite_feedback_error_and_ignores_repeated_start(bridge):
    command = INITIAL + .04
    bridge._reset_command = command.copy()
    bridge._last_published_arm_positions = INITIAL + .02
    bridge._start_reset(100)
    trajectory = bridge._reset_trajectory
    bridge._tick_reset(100, {})
    np.testing.assert_allclose(bridge._publish_joint_reference.call_args.args[0], command)
    bridge._start_reset(100.01)
    assert bridge._reset_trajectory is trajectory


def test_reset_rejects_missing_or_stale_final_command(bridge):
    bridge._reset_command = None
    bridge._start_reset(100)
    assert bridge._reset_trajectory is None
    bridge._reset_command = INITIAL.copy()
    bridge._reset_command_at = 99.7
    bridge._start_reset(100)
    assert bridge._reset_trajectory is None
    bridge._publish_joint_reference.assert_not_called()


def test_final_command_callback_checks_stamp_and_named_joints(bridge, monkeypatch):
    monkeypatch.setattr(arm_bridge.time, "monotonic", lambda: 100.)
    message = ActuatorCmds()
    message.header.stamp.sec = 100
    message.actuators_name = list(reversed(ARM_JOINTS))
    message.pos = (INITIAL + .04)[::-1].tolist()
    bridge._final_command_callback(message)
    np.testing.assert_allclose(bridge._reset_command, INITIAL + .04)
    assert bridge._reset_command_at == 100
    bridge._reset_command_at = None
    message.header.stamp.sec = 99
    bridge._final_command_callback(message)
    assert bridge._reset_command_at is None
    message.header.stamp.sec = 99
    message.header.stamp.nanosec = 900_000_000
    message.actuators_name = list(reversed(ARM_JOINTS))
    bridge._final_command_callback(message)
    assert bridge._reset_command_at == pytest.approx(99.9)
    bridge._reset_feedback_at = 100.11
    bridge._start_reset(100.11)
    assert bridge._reset_trajectory is None
    bridge._reset_command_at = None
    message.header.stamp.sec = 100
    message.header.stamp.nanosec = 0
    message.actuators_name = message.actuators_name[:-1]
    bridge._final_command_callback(message)
    assert bridge._reset_command_at is None


def test_stale_feedback_aborts_without_resuming_old_trajectory(bridge):
    bridge._start_reset(100)
    bridge._reset_feedback_at = 100.5
    bridge._tick_reset(100.5, {})
    last = bridge._last_published_arm_positions.copy()
    bridge._tick_reset(101, {})
    assert bridge._reset_trajectory is None
    assert not bridge._reset_arrival_pending
    np.testing.assert_array_equal(bridge._last_published_arm_positions, last)
    bridge._reset_feedback_at = 102
    assert not bridge._tick_reset(102, {})
    np.testing.assert_array_equal(bridge._last_published_arm_positions, last)


def test_scheduler_delay_aborts_instead_of_large_jump(bridge, monkeypatch):
    save_pose(arm_bridge.DEFAULT_CONFIG, 1, ARM_JOINTS, INITIAL + .3)
    bridge._start_reset(100)
    bridge._reset_feedback_at = 102.5
    bridge._tick_reset(102.5, {})
    assert bridge._reset_trajectory is None
    np.testing.assert_array_equal(bridge._last_published_arm_positions, INITIAL)


def test_invalid_id_and_stale_feedback_leave_teleop_untouched(bridge):
    arm_bridge.DEFAULT_CONFIG.write_text("pose_id: 99\nreset_duration_s: 3\nposes: {}\n")
    bridge._start_reset(100)
    assert bridge._reset_trajectory is None
    assert not bridge._reset_command_mode
    assert bridge._last_published_arm_positions is None
    bridge._start_reset(110)
    assert bridge._reset_trajectory is None
    bridge._publish_joint_reference.assert_not_called()


def test_each_request_rereads_selected_yaml_id(bridge):
    finish_reset(bridge)
    # Change the file without restarting the bridge.
    import yaml
    save_pose(arm_bridge.DEFAULT_CONFIG, 2, ARM_JOINTS, INITIAL)
    config = yaml.safe_load(arm_bridge.DEFAULT_CONFIG.read_text())
    config["pose_id"] = 2
    config["reset_duration_s"] = 4
    arm_bridge.DEFAULT_CONFIG.write_text(yaml.safe_dump(config))
    bridge._reset_feedback_at = 104
    bridge._reset_command_at = 104
    bridge._start_reset(104)
    assert bridge._reset_trajectory.target.pose_id == 2
    assert bridge._reset_trajectory.target.duration == 4


def test_request_counter_deduplicates_and_ignores_restart_delays_and_busy(bridge, monkeypatch):
    monkeypatch.setattr(arm_bridge.time, "monotonic_ns", lambda: 100_000_000_000)

    def request(session, sequence, when=100_000_000_000):
        bridge._read_reset_request({
            "arm_reset_session": np.array([session], dtype=np.int64),
            "arm_reset_sequence": np.array([sequence], dtype=np.int64),
            "arm_reset_requested_at_ns": np.array([when], dtype=np.int64),
        })

    request(1, 5)
    assert not bridge._reset_requested
    request(1, 6)
    assert bridge._reset_requested
    bridge._start_reset(100)
    request(1, 7)
    assert not bridge._reset_requested
    bridge._reset_trajectory = None
    request(1, 7)
    assert not bridge._reset_requested
    request(2, 8)
    assert not bridge._reset_requested
    request(2, 9, when=98_000_000_000)
    assert not bridge._reset_requested
    request(2, 10)
    assert bridge._reset_requested


def test_arrival_requires_position_velocity_and_settling_time(bridge):
    target = finish_reset(bridge)
    bridge._reset_measured = target.copy()
    bridge._reset_velocity.fill(1)
    bridge._check_reset_arrival(103)
    assert bridge._reset_settled_at is None
    bridge._reset_velocity.fill(0)
    bridge._check_reset_arrival(103)
    assert bridge._reset_arrival_pending
    bridge._reset_feedback_at = 103.21
    bridge._check_reset_arrival(103.21)
    assert not bridge._reset_arrival_pending


def test_tick_publishes_reset_without_pico_and_ignores_ik_during_motion(bridge, monkeypatch):
    monkeypatch.setattr(arm_bridge.time, "monotonic", lambda: 100.)
    bridge._reset_requested = True
    bridge._publish_reference = Mock(side_effect=AssertionError("IK must be suspended"))
    bridge._tick()
    assert bridge._reset_trajectory is not None
    bridge._publish_joint_reference.assert_called_once()
    bridge._publish_reference.assert_not_called()


def test_feedback_rejects_old_stamp_and_partial_arm_frames(bridge, monkeypatch):
    monkeypatch.setattr(arm_bridge.time, "monotonic", lambda: 100.)
    bridge._reset_feedback_at = None
    message = JointState()
    message.name = list(ARM_JOINTS)
    message.position = INITIAL.tolist()
    message.velocity = [0.] * 14
    message.header.stamp.sec = 99
    bridge._state_callback(message)
    assert bridge._reset_feedback_at is None
    message.header.stamp.sec = 100
    bridge._state_callback(message)
    assert bridge._reset_feedback_at == 100
    bridge._reset_feedback_at = None
    message.name.pop()
    message.position.pop()
    message.velocity.pop()
    bridge._state_callback(message)
    assert bridge._reset_feedback_at is None


def test_reset_command_contains_only_arms_and_ownership_tag(bridge):
    from builtin_interfaces.msg import Time
    bridge.get_clock = lambda: SimpleNamespace(now=lambda: SimpleNamespace(
        to_msg=lambda: Time(sec=100)))
    bridge._reset_command_mode = True
    ArmIkBridgeNode._publish_joint_reference(bridge, INITIAL, {})
    message = bridge._command_publisher.publish.call_args.args[0]
    assert message.header.frame_id == RESET_FRAME_ID
    assert message.name == list(ARM_JOINTS)
    assert not message.velocity


def test_feedback_lag_does_not_pull_reset_reference_down(bridge):
    bridge._start_reset(100.)
    bridge._reset_measured = INITIAL + .04
    bridge._reset_feedback_at = 101.5
    target = bridge._reset_trajectory.target.positions
    bridge._tick_reset(101.5, {})
    np.testing.assert_allclose(bridge._last_published_arm_positions,
                               .5*INITIAL + .5*target, atol=1e-7)


def test_state_reset_bypasses_rest_pose_blend_and_leaves_head_input_untouched(monkeypatch):
    package = ModuleType("reset_test_mod")
    package.__path__ = [str(ROOT)]
    monkeypatch.setitem(sys.modules, package.__name__, package)
    module = importlib.import_module("reset_test_mod.state")
    monkeypatch.setattr(module.time, "monotonic", lambda: 100.)
    state = SimpleNamespace(
        _reference_lock=Lock(), _reference_arm=np.zeros(14),
        _reference_snapshot=np.zeros(14),
        _grip_snapshot=np.zeros(2), _left_grip=0., _right_grip=0.,
        _grip_armed=np.zeros(2, dtype=bool), _arm_engaged=np.zeros(2, dtype=bool),
        _tracking_blend=np.zeros(2), _reset_reference_pending=False,
        _reference_received_at=None, _head_received_at=99.9,
        _invalid_reference_warned=False,
        _params=SimpleNamespace(live_reference_timeout_s=.5, grip_threshold=.5),
        logger=Mock(),
    )
    message = JointState()
    message.name = list(ARM_JOINTS)
    message.position = INITIAL.tolist()
    message.header.frame_id = RESET_FRAME_ID
    cls = module.UpperBodyClutchTeleopState
    cls._reference_callback(state, message)
    fresh, left, right = cls._read_reference(state)
    assert fresh and left and right
    np.testing.assert_array_equal(state._tracking_blend, [1., 1.])
    np.testing.assert_array_equal(state._reference_snapshot, INITIAL)
    assert state._head_received_at == 99.9
    monkeypatch.setattr(module.time, "monotonic", lambda: 100.6)
    cls._reference_callback(state, message)
    cls._read_reference(state)
    assert state._head_received_at == 99.9  # arm-only heartbeat cannot refresh the stick


def test_manager_wire_packets_are_consumed_without_losing_latest_pose(bridge, monkeypatch):
    import importlib.util
    import zmq
    spec = importlib.util.spec_from_file_location(
        "reset_test_wire", ROOT / "pico/gear_sonic/utils/teleop/zmq/zmq_planner_sender.py"
    )
    wire = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(wire)
    monkeypatch.setattr(arm_bridge.time, "monotonic_ns", lambda: 100_000_000_000)
    fields = {
        "stream_mode": np.array([1], dtype=np.int32),
        "calibration_ready": np.array([True]),
        "arm_reset_session": np.array([100], dtype=np.int64),
        "arm_reset_sequence": np.array([0], dtype=np.int64),
        "arm_reset_requested_at_ns": np.array([100_000_000_000], dtype=np.int64),
        "toggle_data_collection": np.array([False]),
        "toggle_data_abort": np.array([False]),
    }
    baseline = wire.pack_pose_message(fields, topic="manager_state")
    fields["arm_reset_sequence"] = np.array([1], dtype=np.int64)
    request = wire.pack_pose_message(fields, topic="manager_state")
    pose = wire.pack_pose_message({"frame_index": np.array([7], dtype=np.int64)})
    bridge._topic = "pose"
    bridge._subscriber = Mock()
    bridge._subscriber.recv.side_effect = [baseline, pose, request, request, zmq.Again()]
    latest = ArmIkBridgeNode._drain_latest(bridge)
    assert latest["frame_index"].item() == 7
    assert bridge._reset_requested


def test_capture_cli_only_subscribes_and_waits_for_fresh_complete_frame(tmp_path, monkeypatch):
    import arm_pose
    import rclpy
    node = Mock()
    node.get_clock.return_value.now.return_value.nanoseconds = 100_000_000_000
    monkeypatch.setattr(rclpy, "init", Mock())
    monkeypatch.setattr(rclpy, "shutdown", Mock())
    monkeypatch.setattr(rclpy, "ok", lambda: True)
    monkeypatch.setattr(rclpy, "create_node", Mock(return_value=node))
    frames = []
    for stamp, size in [(99, 14), (100, 13), (100, 14)]:
        msg = JointState()
        msg.header.stamp.sec = stamp
        msg.name = list(ARM_JOINTS[:size])
        msg.position = INITIAL[:size].tolist()
        frames.append(msg)

    def spin(*args, **kwargs):
        callback = node.create_subscription.call_args.args[2]
        callback(frames.pop(0))

    monkeypatch.setattr(rclpy, "spin_once", spin)
    path = tmp_path / "captured.yaml"
    assert arm_pose.main(["save", "--id", "7", "--config", str(path)]) == 0
    assert not frames
    target = arm_pose.load_target(path)
    assert target.pose_id == 7
    np.testing.assert_array_equal(target.positions, INITIAL)
    node.create_publisher.assert_not_called()
    node.destroy_node.assert_called_once()
    rclpy.shutdown.assert_called_once()


def test_capture_timeout_preserves_existing_yaml(tmp_path, monkeypatch):
    import arm_pose
    path = tmp_path / "captured.yaml"
    save_pose(path, 1, ARM_JOINTS, INITIAL)
    original = path.read_bytes()
    monkeypatch.setattr(arm_pose, "capture_pose", Mock(side_effect=TimeoutError("no feedback")))
    with pytest.raises(SystemExit) as error:
        arm_pose.main(["save", "--id", "1", "--config", str(path)])
    assert error.value.code == 1
    assert path.read_bytes() == original
