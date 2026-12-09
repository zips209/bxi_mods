"""Reset velocity travels through the real bridge/state, with bounded lifetime."""
from types import SimpleNamespace

import numpy as np
import pytest
from builtin_interfaces.msg import Time
from sensor_msgs.msg import JointState

from arm_bridge import ArmIkBridgeNode
from arm_pose import ARM_JOINTS, RESET_FRAME_ID
from test_arm_pose_reset import bridge
from test_head_control import control


def message(now, velocity=None, tag=RESET_FRAME_ID):
    result = JointState()
    result.header.frame_id = tag
    ns = round(now*1e9)
    result.header.stamp = Time(sec=ns//10**9, nanosec=ns%10**9)
    result.name = list(reversed(ARM_JOINTS))
    result.position = np.linspace(-.2,.2,14)[::-1].tolist()
    result.velocity = np.linspace(-.1,.1,14)[::-1].tolist() if velocity is None else velocity
    return result


def test_named_velocity_reaches_only_arm_motor_slots_and_expires(control):
    module, state, ctx, now, _ = control
    state._reference_callback(message(now[0]))
    frame = state.get_entry_frame(ctx)
    indices = state._output_arm_indices
    np.testing.assert_allclose(frame.vel[indices], np.linspace(-.1,.1,14))
    np.testing.assert_array_equal(np.delete(frame.vel,indices), 0.)
    position = frame.qpos.copy()
    now[0] += .061
    frame = state.get_entry_frame(ctx)
    np.testing.assert_array_equal(frame.vel, 0.)
    np.testing.assert_array_equal(frame.qpos, position)


@pytest.mark.parametrize("age", [.061, .5, -.01])
def test_delayed_or_future_stamped_velocity_is_never_applied(control, age):
    _, state, ctx, now, _ = control
    state._reference_callback(message(now[0]-age))
    np.testing.assert_array_equal(state.get_entry_frame(ctx).vel, 0.)


def test_transit_delay_counts_toward_velocity_expiry(control):
    _, state, ctx, now, _ = control
    state._reference_callback(message(now[0]-.04))
    assert np.any(state.get_entry_frame(ctx).vel)
    now[0] += .021
    np.testing.assert_array_equal(state.get_entry_frame(ctx).vel, 0.)


@pytest.mark.parametrize("velocity", [[.1]*13, [float('nan')]*14, [100.]*14])
def test_malformed_reset_velocity_does_not_replace_reference(control, velocity):
    _, state, ctx, now, _ = control
    old = state._reference_arm.copy()
    state._reference_callback(message(now[0],velocity))
    np.testing.assert_array_equal(state._reference_arm,old)
    np.testing.assert_array_equal(state.get_entry_frame(ctx).vel,0.)


@pytest.mark.parametrize("tag,velocity", [("",[.1]*14), (RESET_FRAME_ID,[]), (RESET_FRAME_ID,[0.]*14)])
def test_normal_teleop_legacy_position_and_hold_clear_velocity(control, tag, velocity):
    _, state, ctx, now, _ = control
    state._reference_callback(message(now[0]))
    assert np.any(state.get_entry_frame(ctx).vel)
    state._reference_callback(message(now[0],velocity,tag))
    np.testing.assert_array_equal(state.get_entry_frame(ctx).vel,0.)


@pytest.mark.parametrize("stop", ["complete", "feedback_loss", "step_limit"])
def test_bridge_clears_velocity_on_every_reset_exit(bridge, stop):
    bridge.get_clock = lambda: SimpleNamespace(now=lambda: SimpleNamespace(to_msg=lambda: Time(sec=101)))
    bridge._start_reset(100.)
    bridge._reset_feedback_at = 101.
    bridge._tick_reset(101.,{})
    ArmIkBridgeNode._publish_joint_reference(bridge,bridge._last_published_arm_positions,{})
    assert np.any(bridge._command_publisher.publish.call_args.args[0].velocity)
    if stop == "complete":
        bridge._maximum_reference_step = 1.
        bridge._reset_feedback_at = 103.
        bridge._tick_reset(103.,{})
    elif stop == "feedback_loss":
        bridge._tick_reset(101.3,{})
    else:
        bridge._maximum_reference_step = 1e-8
        bridge._reset_feedback_at = 101.1
        bridge._tick_reset(101.1,{})
    assert bridge._reset_trajectory is None
    ArmIkBridgeNode._publish_joint_reference(bridge,bridge._last_published_arm_positions,{})
    np.testing.assert_array_equal(bridge._command_publisher.publish.call_args.args[0].velocity,0.)
