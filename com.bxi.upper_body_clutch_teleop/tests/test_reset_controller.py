"""The motor loop owns reset timing, regardless of bridge packet cadence."""
from types import SimpleNamespace
import numpy as np
import pytest
from sensor_msgs.msg import JointState
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from arm_pose import ResetTrajectory, PoseTarget, ARM_JOINTS, HEAD_JOINTS, reset_progress, RESET_FRAME_ID
from test_head_control import control
from test_arm_pose_reset import bridge


def plan(start, goal, head_start=(.11,.27), head_goal=(.3,-.1), duration=4.):
    msg=JointTrajectory()
    msg.header.stamp.sec=100
    msg.joint_names=list((*ARM_JOINTS,*HEAD_JOINTS))
    first=JointTrajectoryPoint(positions=[*start,*head_start])
    last=JointTrajectoryPoint(positions=[*goal,*head_goal])
    last.time_from_start.sec=int(duration)
    last.time_from_start.nanosec=round((duration-int(duration))*1e9)
    msg.points=[first,last]
    return msg


def prepare(control):
    module,state,ctx,now,_=control
    old=ctx.robot_joints
    ctx.robot_joints=SimpleNamespace(position=old.position,velocity=np.zeros(len(old.position)),timestamp_ns=int(now[0]*1e9))
    return module,state,ctx,now


def tick(state,ctx,now,t):
    now[0]=t
    ctx.robot_joints.timestamp_ns=int(t*1e9)
    return state._build_frame(ctx,.02,advance=True)


def test_controller_samples_one_plan_without_streaming_and_finishes_with_error(control):
    module,state,ctx,now=prepare(control)
    goal=np.full(14,.2)
    state._reset_plan_callback(plan(np.zeros(14),goal))
    trajectory=state._reset_plan
    arm=state._output_arm_indices
    head=[module.UPPER_BODY_OUTPUT.index(n) for n in HEAD_JOINTS]
    outputs=[]
    for t in np.arange(100.,104.001,.02):
        frame=tick(state,ctx,now,float(t))
        q,v,_=trajectory.sample_state(t)
        h,hv=trajectory.sample_head(t)
        np.testing.assert_allclose(frame.qpos[arm],q,atol=1e-7)
        np.testing.assert_allclose(frame.vel[arm],v,atol=1e-7)
        np.testing.assert_allclose(frame.qpos[head],h,atol=1e-7)
        outputs.append(frame.qpos[arm].copy())
    frame=tick(state,ctx,now,104.02)
    assert state._reset_plan is None  # feedback stayed at the initial pose
    assert not state._reset_controller_mode
    np.testing.assert_allclose(state._reference_arm, goal, atol=1e-7)
    np.testing.assert_allclose(frame.qpos[arm],goal,atol=1e-7)
    np.testing.assert_allclose(frame.qpos[head],[.3,-.1],atol=1e-7)
    np.testing.assert_array_equal(frame.vel,0.)
    # Repeated control ticks after completion must not jump the head backwards.
    for t in (104.04,104.2,105.):
        frame=tick(state,ctx,now,t)
        np.testing.assert_allclose(frame.qpos[head],[.3,-.1],atol=1e-7)
    middle=np.array(outputs)[5:20]
    assert np.all(np.diff(middle[:,0])>0)


def test_legacy_packet_repeats_cannot_change_active_plan(control):
    _,state,ctx,now=prepare(control)
    state._reset_plan_callback(plan(np.zeros(14),np.full(14,.2)))
    trajectory=state._reset_plan
    msg=JointState();msg.header.frame_id=RESET_FRAME_ID
    msg.name=list(ARM_JOINTS);msg.position=[0.]*14
    for t in (100.,100.02,100.05,100.08):
        state._reference_callback(msg)
        frame=tick(state,ctx,now,t)
        expected,_,_=trajectory.sample_state(t)
        np.testing.assert_allclose(frame.qpos[state._output_arm_indices],expected,atol=1e-7)


def test_stale_feedback_and_cancel_hold_last_motor_command(control):
    _,state,ctx,now=prepare(control)
    state._reset_plan_callback(plan(np.zeros(14),np.full(14,.2)))
    held=tick(state,ctx,now,100.3).qpos.copy()
    now[0]=100.6
    frame=state._build_frame(ctx,.02,advance=True)
    assert state._reset_plan is None
    np.testing.assert_array_equal(frame.qpos,held)
    np.testing.assert_array_equal(frame.vel,0.)
    frame=tick(state,ctx,now,100.8)
    np.testing.assert_array_equal(frame.qpos,held)


def test_cancel_and_regrip_release_controller_reset_ownership(control):
    _,state,ctx,now=prepare(control)
    state._reset_plan_callback(plan(np.zeros(14),np.full(14,.2)))
    held=tick(state,ctx,now,100.2).qpos.copy()
    cancel=JointTrajectory();cancel.header.stamp.sec=100;cancel.header.stamp.nanosec=200_000_000
    state._reset_plan_callback(cancel)
    frame=tick(state,ctx,now,100.22)
    np.testing.assert_array_equal(frame.qpos,held)
    np.testing.assert_array_equal(frame.vel,0.)
    msg=JointState();msg.name=list(ARM_JOINTS);msg.position=[.01]*14
    state._reference_callback(msg)
    assert not state._reset_controller_mode


def test_smooth_ramps_are_monotonic_and_have_consistent_velocity():
    trajectory=ResetTrajectory(np.zeros(14),PoseTarget(3,4.,np.full(14,.5)),0.,np.ones(14))
    for t in (0.,.3,3.7,4.):
        h=1e-5
        left=trajectory.sample_state(t-h);right=trajectory.sample_state(t+h)
        assert np.max(abs(left[1]-right[1]))<1e-4
        q,v,_=trajectory.sample_state(t)
        np.testing.assert_allclose((right[0]-left[0])/(2*h),v,atol=1e-6)
    for t in (0.,4.,5.):
        np.testing.assert_array_equal(trajectory.sample_state(t)[1],0.)


def test_real_bridge_plan_preserves_joint_names_and_duration(control, bridge):
    from builtin_interfaces.msg import Time
    from unittest.mock import Mock
    from types import MethodType
    from arm_bridge import ArmIkBridgeNode
    _,state,ctx,now=prepare(control)
    state._arm_target.position[:]=bridge._reset_command
    bridge._reset_plan_publisher=Mock()
    bridge._publish_reset_plan=MethodType(ArmIkBridgeNode._publish_reset_plan,bridge)
    bridge.get_clock=lambda: SimpleNamespace(now=lambda: SimpleNamespace(to_msg=lambda: Time(sec=100)))
    bridge._start_reset(100.)
    message=bridge._reset_plan_publisher.publish.call_args.args[0]
    assert list(message.joint_names)==list(ARM_JOINTS)
    assert message.points[-1].time_from_start.sec==3
    state._reset_plan_callback(message)
    assert state._reset_plan is not None
    frame=tick(state,ctx,now,100.)
    np.testing.assert_allclose(frame.qpos[state._output_arm_indices],bridge._reset_command)


@pytest.mark.parametrize('bad', ['stale','nan','head_limit','missing_joint'])
def test_invalid_plan_never_takes_control(control,bad):
    _,state,ctx,now=prepare(control)
    msg=plan(np.zeros(14),np.full(14,.2))
    if bad=='stale':msg.header.stamp.sec=99
    elif bad=='nan':msg.points[-1].positions[0]=float('nan')
    elif bad=='head_limit':msg.points[-1].positions[-2]=.7
    else:msg.joint_names.pop()
    state._reset_plan_callback(msg)
    assert state._reset_plan is None
    assert not state._reset_controller_mode


def test_start_must_remain_continuous_with_last_controller_command(control):
    _,state,ctx,now=prepare(control)
    # A request cannot disguise a jump by claiming a different starting pose.
    state._reset_plan_callback(plan(np.full(14,.5),np.full(14,.6)))
    frame=tick(state,ctx,now,100.)
    assert state._reset_plan is None
    np.testing.assert_array_equal(frame.qpos[state._output_arm_indices],0.)
