"""Reset completion releases ownership without waiting for PICO or another grip."""
from types import MethodType, SimpleNamespace

import numpy as np
import pytest
from builtin_interfaces.msg import Time
from sensor_msgs.msg import JointState

from arm_bridge import ArmIkBridgeNode
from arm_pose import ARM_JOINTS, RESET_FRAME_ID
from test_arm_pose_reset import bridge, finish_reset
from test_head_control import control
from test_reset_controller import plan, prepare, tick


def test_bridge_completion_exits_before_another_grip(bridge):
    bridge.get_clock = lambda: SimpleNamespace(now=lambda: SimpleNamespace(
        to_msg=lambda: Time(sec=103)))
    bridge._publish_joint_reference = MethodType(
        ArmIkBridgeNode._publish_joint_reference, bridge)
    target = finish_reset(bridge)
    assert not bridge._reset_command_mode
    assert bridge._reset_trajectory is None
    # The final sample still carries the reset tag. The next reference is teleop.
    assert bridge._command_publisher.publish.call_args.args[0].header.frame_id == RESET_FRAME_ID
    bridge._publish_held_reference({})
    message = bridge._command_publisher.publish.call_args.args[0]
    assert message.header.frame_id != RESET_FRAME_ID
    np.testing.assert_allclose(message.position, target, atol=1e-7)


@pytest.mark.parametrize("side", [0, 1])
def test_controller_completion_exits_without_pico_and_accepts_both_arms(control, side):
    _, state, ctx, now = prepare(control)
    goal = np.full(14, .2)
    state._reset_plan_callback(plan(np.zeros(14), goal))
    for t in np.arange(100., 104.001, .02):
        tick(state, ctx, now, float(t))
    frame = tick(state, ctx, now, 104.02)
    assert state._reset_plan is None
    assert not state._reset_controller_mode
    np.testing.assert_allclose(state._reference_arm, goal, atol=1e-7)
    for t in (104.04, 104.5, 105.):
        frame = tick(state, ctx, now, t)
        np.testing.assert_allclose(frame.qpos[state._output_arm_indices], goal, atol=1e-7)
        np.testing.assert_array_equal(frame.vel, 0.)
    command = goal.copy()
    command[side * 7:(side + 1) * 7] += .01
    message = JointState()
    message.name = list(ARM_JOINTS)
    message.position = command.tolist()
    state._reference_callback(message)
    frame = tick(state, ctx, now, 105.02)
    np.testing.assert_allclose(frame.qpos[state._output_arm_indices], command, atol=1e-7)
    np.testing.assert_allclose(state._head_target.position, [.3, -.1], atol=1e-7)
