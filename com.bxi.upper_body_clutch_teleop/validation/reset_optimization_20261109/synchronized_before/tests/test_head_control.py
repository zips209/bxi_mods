"""Exercise real control-state composition and PICO packets without motor output."""

import importlib
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest
from sensor_msgs.msg import Joy
from builtin_interfaces.msg import Time
from rclpy.time import Time as RosTime

from arm_bridge import ArmIkBridgeNode, _decode_packed_message
from test_latency_path import streamer


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def control(monkeypatch):
    package = ModuleType("head_test_mod")
    package.__path__ = [str(ROOT)]
    monkeypatch.setitem(sys.modules, package.__name__, package)
    module = importlib.import_module("head_test_mod.state")
    from bxi_example_py_elf3.framework.mod_api import JointLayout, JointTargetBuffer
    now = [100.]
    monkeypatch.setattr(module.time, "monotonic", lambda: now[0])
    policy_target = JointTargetBuffer(module.ELF3_POLICY_JOINTS)
    policy = SimpleNamespace(output=SimpleNamespace(joints=policy_target.view))
    model = SimpleNamespace(compute=lambda q, gravity, out: out.fill(0.))
    state = module.UpperBodyClutchTeleopState(
        "head-test", 1, SimpleNamespace(get=lambda: policy),
        SimpleNamespace(get=lambda: model),
        module.UpperBodyClutchTeleopParams(head_control_enabled=True), Mock(available=True))
    state._bind_logger(Mock())
    state.get_cmd_vel = lambda ctx: np.zeros(3)
    # Hardware order is yaw then pitch; the head layer uses pitch then yaw.
    layout = JointLayout((*module.ELF3_POLICY_JOINTS.names, "head_z_joint", "head_y_joint"))
    measured = JointTargetBuffer(layout)
    measured.position[-2:] = [.27, .11]
    ctx = SimpleNamespace(robot_layout=layout, robot_joints=measured.view,
        preheat_model=Mock(), current_quat_wxyz=np.array([1., 0., 0., 0.]))
    state._ros_clock = SimpleNamespace(now=lambda: SimpleNamespace(nanoseconds=int(now[0]*1e9)))
    state.on_prepare(ctx, None)

    def send(x=0., y=0., pressed=False, age=0., dt=.02):
        stamp_ns = int((now[0]-age)*1e9)
        message = Joy()
        message.header.stamp = Time(sec=stamp_ns//1_000_000_000, nanosec=stamp_ns%1_000_000_000)
        message.axes = [float(x), float(y)]
        message.buttons = [int(pressed)]
        state._head_stick_callback(message)
        state._update_head(dt)
        now[0] += max(dt, 0.)
        return state._head_target.position.copy()

    return module, state, ctx, now, send


def test_entry_uses_measured_named_head_and_keeps_arm_output(control):
    module, state, ctx, _, _ = control
    frame = state.get_entry_frame(ctx)
    layout = module.UPPER_BODY_OUTPUT
    assert frame.qpos[layout.index("head_y_joint")] == pytest.approx(.11)
    assert frame.qpos[layout.index("head_z_joint")] == pytest.approx(.27)
    np.testing.assert_array_equal(frame.qpos[:29], np.zeros(29))
    assert state.is_available(ctx)
    ctx.robot_layout = module.ELF3_POLICY_JOINTS
    assert not state.is_available(ctx)


@pytest.mark.parametrize("pressed", [False, True])
def test_stick_moves_without_click_and_center_holds(control, pressed):
    _, state, _, _, send = control
    initial = state._head_target.position.copy()
    np.testing.assert_array_equal(send(1, 1, pressed), initial)
    send()
    target = send(1, 1, pressed)
    np.testing.assert_allclose(target, initial - [.006, .01], atol=1e-7)
    # Changing the click state must neither start nor stop head movement.
    target = send(1, 1, not pressed)
    np.testing.assert_allclose(target, initial - [.012, .02], atol=1e-7)
    np.testing.assert_array_equal(send(0, 0, True), target)
    np.testing.assert_array_equal(send(.1, -.1, True), target)
    backwards = send(-1, -1, False)
    np.testing.assert_allclose(backwards, target + [.006, .01], atol=1e-7)


def test_full_stick_limits_and_reversal_have_no_integrator_windup(control):
    _, state, _, _, send = control
    send()
    for _ in range(300):
        send(1, 1, False)
    np.testing.assert_allclose(state._head_target.position, [-.5, -1.], atol=1e-7)
    np.testing.assert_allclose(send(-1, -1, False), [-.494, -.99], atol=1e-7)


def test_timeout_and_scheduler_pause_hold_and_require_center(control):
    _, state, _, now, send = control
    send(); held = send(1, 1, False)
    now[0] += .3
    state._update_head(.02)
    np.testing.assert_array_equal(state._head_target.position, held)
    np.testing.assert_array_equal(send(1, 1, False), held)
    send(); send(1, 1, False)
    held = state._head_target.position.copy()
    np.testing.assert_array_equal(send(1, 1, False, dt=.5), held)
    np.testing.assert_array_equal(send(1, 1, False), held)


def test_head_reset_has_priority_then_center_reenables_direct_stick(control):
    _, state, _, now, send = control
    send()
    send(1, 1, False)
    reset_target = np.array([.1, .2])
    state._head_reset_reference[:] = reset_target
    state._head_reset_received_at = now[0]
    np.testing.assert_allclose(send(1, 1, False), reset_target)
    now[0] += .3
    np.testing.assert_allclose(send(1, 1, False), reset_target)
    send()
    np.testing.assert_allclose(send(1, 1, False), reset_target - [.006, .01], atol=1e-7)


@pytest.mark.parametrize("age,x,y", [(.25, 1, 1), (-.1, 1, 1), (0, float('nan'), 1),
                                      (0, 2, 1), (0, 1, float('inf'))])
def test_bad_or_delayed_input_stops_and_rearms(control, age, x, y):
    _, state, _, _, send = control
    send(); held = send(1, 1, True)
    np.testing.assert_array_equal(send(x, y, True, age=age), held)
    np.testing.assert_array_equal(send(1, 1, True), held)


@pytest.mark.parametrize("axes,buttons", [([], []), ([float('nan'), 0.], [1]),
                                         ([2., 0.], [1]), ([0., 0.], [2])])
def test_invalid_input_cannot_be_overwritten_before_the_next_control_tick(control, axes, buttons):
    _, state, _, _, send = control
    send(); held = send(1, 1, True)
    invalid = Joy()
    invalid.header.stamp.sec = 100
    invalid.axes = axes
    invalid.buttons = buttons
    # Receive a bad frame and a valid pressed frame before running control again.
    state._head_stick_callback(invalid)
    np.testing.assert_array_equal(send(1, 1, True), held)
    send()
    assert np.all(send(1, 1, True) < held)


def test_entry_outside_soft_limit_stays_still_until_commanded_inward(control):
    _, state, ctx, _, send = control
    ctx.robot_joints.position[-2:] = [1.1, .6]
    state.on_prepare(ctx, None)
    send()
    np.testing.assert_allclose(send(-1, -1, True), [.6, 1.1], atol=1e-7)
    np.testing.assert_allclose(send(1, 1, True), [.594, 1.09], atol=1e-7)


def test_full_manager_packet_preserves_stick_click_through_ros_bridge(streamer, control, monkeypatch):
    import arm_bridge
    manager, instance, output, _, _ = streamer
    monkeypatch.setattr(manager, "get_controller_axes", lambda: (0., 0., .75, -.5))
    monkeypatch.setattr(manager, "get_axis_clicks", lambda: (False, True))
    instance.run_once()
    fields = _decode_packed_message(output.send.call_args.args[0], "pose")
    monkeypatch.setattr(arm_bridge.time, "monotonic", lambda: 100.)
    np.testing.assert_array_equal(fields["right_stick"], [.75, -.5, 1.])
    node = SimpleNamespace(_button_publishers={}, _head_stick_publisher=Mock(),
        get_clock=lambda: SimpleNamespace(now=lambda: RosTime(seconds=100)))
    ArmIkBridgeNode._publish_buttons(node, fields)
    msg = node._head_stick_publisher.publish.call_args.args[0]
    assert list(msg.axes) == [.75, -.5] and list(msg.buttons) == [1]
    module, state, ctx, _, send = control
    send()  # observe released before accepting a pressed stick
    state._head_stick_callback(msg)
    frame = state._build_frame(ctx, .02, advance=True)
    layout = module.UPPER_BODY_OUTPUT
    assert frame.qpos[layout.index("head_y_joint")] > .11  # pull back: look down
    assert frame.qpos[layout.index("head_z_joint")] < .27  # right: turn right
    np.testing.assert_array_equal(frame.qpos[:29], np.zeros(29))
    fields["timestamp_monotonic"] = np.array([99.])
    ArmIkBridgeNode._publish_buttons(node, fields)
    msg = node._head_stick_publisher.publish.call_args.args[0]
    assert not msg.axes and not msg.buttons
    del fields["right_stick"]
    ArmIkBridgeNode._publish_buttons(node, fields)
    msg = node._head_stick_publisher.publish.call_args.args[0]
    assert not msg.axes and not msg.buttons


def test_old_headset_target_is_not_added_to_arm_reference():
    node = SimpleNamespace(_reset_command_mode=False, _command_publisher=Mock(),
        get_clock=lambda: SimpleNamespace(now=lambda: SimpleNamespace(to_msg=lambda: Time(sec=100))))
    ArmIkBridgeNode._publish_joint_reference(node, np.zeros(14),
        {"head_joint_pos": np.array([[.4, .7]])})
    message = node._command_publisher.publish.call_args.args[0]
    assert len(message.name) == 14
    assert not any(name.startswith("head_") for name in message.name)


@pytest.mark.parametrize("params", [{"head_pitch_limit_rad": .8}, {"head_yaw_limit_rad": 1.6},
                                    {"head_stick_deadzone": 1.}, {"head_stick_deadzone": -.1}])
def test_invalid_limits_and_deadzone_are_rejected(control, params):
    module, *_ = control
    with pytest.raises(ValueError):
        module.UpperBodyClutchTeleopParams(**params)


@pytest.mark.parametrize("reader,failed_api", [("get_controller_axes", "get_right_axis"),
                                              ("get_axis_clicks", "get_right_axis_click")])
def test_sdk_failure_is_not_published_as_a_released_controller(monkeypatch, reader, failed_api):
    monkeypatch.syspath_prepend(str(ROOT / "pico"))
    from gear_sonic.scripts import pico_manager_thread_server as manager
    sdk = SimpleNamespace(get_left_axis=lambda: [0., 0.], get_right_axis=lambda: [0., 0.],
        get_left_axis_click=lambda: False, get_right_axis_click=lambda: False)
    setattr(sdk, failed_api, Mock(side_effect=RuntimeError("SDK read failed")))
    monkeypatch.setattr(manager, "xrt", sdk)
    with pytest.raises(RuntimeError, match="SDK read failed"):
        getattr(manager, reader)()
