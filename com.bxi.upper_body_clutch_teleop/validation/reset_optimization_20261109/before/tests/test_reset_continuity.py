"""X-reset takeover must preserve arm/head commands even when feedback lags."""
from types import MethodType, SimpleNamespace

import numpy as np
from builtin_interfaces.msg import Time

import arm_bridge
from arm_bridge import ArmIkBridgeNode
from arm_pose import ARM_JOINTS, HEAD_JOINTS, save_head_pose
from test_arm_pose_reset import bridge, INITIAL
from test_head_control import control


def prepare_head(bridge):
    start = np.array([.11, .27])
    goal = np.array([.01430511474609375, .06771183013916016])
    save_head_pose(arm_bridge.DEFAULT_CONFIG, 1, HEAD_JOINTS, goal)
    bridge._reset_head_command = start.copy()
    bridge._reset_head_command_at = 100.
    bridge._reset_head_measured = start - .04
    bridge._reset_head_feedback_at = 100.
    bridge._reset_head_velocity = np.zeros(2)
    return start, goal


def test_arm_head_reset_continuity_through_real_motor_frame(bridge, control):
    module, state, ctx, now, _ = control
    head_start, head_goal = prepare_head(bridge)
    arm_start = INITIAL + .04  # Existing PD position error must not be discarded.
    bridge._reset_command = arm_start.copy()
    bridge.get_clock = lambda: SimpleNamespace(now=lambda: SimpleNamespace(
        nanoseconds=round(now[0]*1e9), to_msg=lambda: Time(
            sec=int(now[0]), nanosec=round((now[0]%1)*1e9))))
    bridge._publish_joint_reference = MethodType(ArmIkBridgeNode._publish_joint_reference, bridge)
    bridge._start_reset(100.)
    arm_goal = bridge._reset_trajectory.target.positions.copy()
    for t in np.linspace(100., 103., 151):
        now[0] = float(t)
        bridge._reset_feedback_at = bridge._reset_head_feedback_at = t
        # Feedback and later final-command callbacks must not move the fixed start.
        bridge._reset_measured = INITIAL - .05
        bridge._reset_head_measured = head_start - .04
        bridge._reset_head_command = head_start + .02
        bridge._tick_reset(t, {})
        message = bridge._command_publisher.publish.call_args.args[0]
        assert message.name == list((*ARM_JOINTS, *HEAD_JOINTS))
        state._reference_callback(message)
        frame = state._build_frame(ctx, .02, advance=True)
        u = (t-100.)/3.
        np.testing.assert_allclose(frame.qpos[state._output_arm_indices],
                                   (1-u)*arm_start+u*arm_goal, atol=1e-7)
        hi = [frame.layout.index(name) for name in HEAD_JOINTS]
        np.testing.assert_allclose(frame.qpos[hi],(1-u)*head_start+u*head_goal,atol=1e-7)
        np.testing.assert_array_equal(frame.vel,0.)
    assert bridge._reset_trajectory is None
    # A subsequent arms-only heartbeat must not return the head to its old pose.
    bridge._publish_held_reference({})
    state._reference_callback(bridge._command_publisher.publish.call_args.args[0])
    now[0] += .3
    np.testing.assert_allclose(state._build_frame(ctx,.02,advance=True).qpos[hi],head_goal,atol=1e-7)


def test_stale_head_feedback_aborts_both_at_last_command(bridge):
    prepare_head(bridge)
    bridge._start_reset(100.)
    bridge._reset_feedback_at = bridge._reset_head_feedback_at = 100.1
    bridge._tick_reset(100.1,{})
    arm = bridge._last_published_arm_positions.copy()
    head = bridge._last_published_head_positions.copy()
    bridge._reset_feedback_at = 100.4
    bridge._tick_reset(100.4,{})
    assert bridge._reset_trajectory is None
    np.testing.assert_array_equal(bridge._last_published_arm_positions,arm)
    np.testing.assert_array_equal(bridge._last_published_head_positions,head)


def test_head_must_settle_before_reset_arrival_is_reported(bridge):
    _, goal = prepare_head(bridge)
    bridge._start_reset(100.)
    bridge._maximum_reference_step = 1.
    bridge._reset_feedback_at = bridge._reset_head_feedback_at = 103.
    bridge._tick_reset(103.,{})
    bridge._reset_measured = bridge._last_published_arm_positions.copy()
    bridge._check_reset_arrival(103.)
    assert bridge._reset_settled_at is None
    bridge._reset_head_measured = goal.copy()
    bridge._check_reset_arrival(103.)
    assert bridge._reset_arrival_pending
    bridge._reset_feedback_at = bridge._reset_head_feedback_at = 103.21
    bridge._check_reset_arrival(103.21)
    assert not bridge._reset_arrival_pending
