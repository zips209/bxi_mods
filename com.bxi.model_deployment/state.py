"""Collection-equivalent joint controller, with deployment-owned targets."""
from __future__ import annotations

import json
import time
from collections import deque
from threading import Lock

import numpy as np
from std_msgs.msg import String
from rclpy.qos import QoSProfile
from bxi_example_py_elf3.framework.mod_api import (
    RobotControlState, EntryFrameProvider, RunningFrameProvider, MotorFrame,
)

from .core import DeploymentEngine, UPPER, ARMS, vector
from .protocol import JOINT_NAMES, PROTOCOL, PROFILE
from .gravity import ARM_EFFORT_LIMITS
from .gripper_control import GripperControl


class DeploymentState(RobotControlState,EntryFrameProvider,RunningFrameProvider):
    def __init__(self,name,state_id,policy,gravity,cfg):
        super().__init__(name,state_id,resources=(policy,gravity))
        self.policy_handle=policy
        self.gravity_handle=gravity
        self.cfg=cfg
        self.engine=DeploymentEngine(cfg)
        self.gripper=GripperControl(cfg["gripper"])
        self.mailbox_lock=Lock()
        self.mailbox=None
        self.pending_events=deque()
        self.last_status=-float("inf")
        self.last_phase=None
        self.last_status_identity=None
        self.joint_stamp_ns=None
        self.joint_mono=None
        self.active=False
        self.frame=None

    def on_bind(self,ctx):
        self.node=ctx.ros_node
        self.status_pub=self.node.create_publisher(String,"/model_deployment/control",QoSProfile(depth=1))
        self.ack_pub=self.node.create_publisher(String,"/model_deployment/acks",QoSProfile(depth=20))
        self.action_sub=self.node.create_subscription(String,"/model_deployment/actions",self._action,QoSProfile(depth=1))
        self.command_sub=self.node.create_subscription(String,"/model_deployment/command",self._command,QoSProfile(depth=10))
        self.gripper.bind(self.node)

    def on_unbind(self,ctx):
        self.gripper.unbind()
        self.node.destroy_subscription(self.action_sub)
        self.node.destroy_subscription(self.command_sub)
        self.node.destroy_publisher(self.status_pub)
        self.node.destroy_publisher(self.ack_pub)

    def _action(self,message):
        try:
            packet=json.loads(message.data)
            if not isinstance(packet,dict):
                return
            with self.mailbox_lock:
                self.mailbox=packet
        except (ValueError,TypeError):
            return

    def is_available(self,ctx):
        if not all(n in ctx.robot_layout.names for n in JOINT_NAMES):
            return False
        # The platform integration exports this only while legacy override is absent.
        return bool(getattr(ctx.ros_node,"model_deployment_entry_allowed",False))

    def _command(self,message):
        try:
            packet=json.loads(message.data)
            if not isinstance(packet,dict) or packet.get('event') not in (
                'connect','disconnect','command','observe_record','ping_sent','pong'):
                return
            with self.mailbox_lock:
                self.pending_events.append(packet)
        except (ValueError,TypeError):
            return

    def get_cmd_vel(self,ctx):
        self._cmd_vel_buffer.fill(0.)
        return self._publish_cmd_vel(ctx,self._cmd_vel_buffer)

    def on_prepare(self,ctx,from_state):
        self.joint_indices=np.asarray([ctx.robot_layout.index(n) for n in JOINT_NAMES])
        self.indices=np.asarray([ctx.robot_layout.index(n) for n in UPPER])
        self.arm_indices=self.indices[:14]
        self.protocol_upper_indices=np.asarray([JOINT_NAMES.index(n) for n in UPPER])
        self.policy=self.policy_handle.get()
        self.gravity=self.gravity_handle.get()
        ctx.preheat_model(self.policy,command=self.get_cmd_vel(ctx))
        self.frame=MotorFrame.empty(ctx.robot_layout)
        self.frame.update(ctx.last_motor_frame.qpos,ctx.last_motor_frame.kp,ctx.last_motor_frame.kd,
                          vel=ctx.last_motor_frame.vel,torque=ctx.last_motor_frame.torque)
        self.entry_frame=MotorFrame.empty(ctx.robot_layout)
        self.entry_frame.update(self.frame.qpos,self.frame.kp,self.frame.kd,vel=self.frame.vel,torque=self.frame.torque)
        self.policy_frame=MotorFrame.empty(self.policy.output.joints.layout)
        self.policy_indices=np.asarray([self.policy.output.joints.layout.index(n) for n in ARMS])
        self.torques=np.zeros(14,dtype=np.float64)
        self.engine.begin(time.monotonic(),self.frame.qpos[self.joint_indices])
        with self.mailbox_lock:
            self.mailbox=None
            self.pending_events.clear()
        self.last_phase=None
        self.last_status=-float("inf")
        self.last_status_identity=None
        self.joint_stamp_ns=None
        self.joint_mono=None
        self.active=False

    def get_entry_frame(self,ctx):
        return self.frame

    def on_enter(self,ctx):
        self.entered=time.monotonic()
        self.engine.last_tick=self.entered
        self.gripper.enter(self.entered)
        self.active=True
        self._publish_status(ctx,self.entered,force=True)
        self.logger.info(f"部署模式：pose={self.cfg['pose_id']}；复位后待机，远端start开始、stop保持，RB+X退出")

    def on_prepare_cancel(self,ctx,from_state):
        self.engine.exit()
        self.active=False

    def on_action(self,ctx,action_name):
        if action_name not in ("exit_deployment","zero_torque","pd_brake"):
            return False
        self.engine.exit()
        self.active=False
        with self.mailbox_lock:
            self.mailbox=None
            self.pending_events.clear()
        self._publish_status(ctx,time.monotonic(),force=True)
        if action_name != "exit_deployment":
            self.gripper.exit()
            ctx.request_state("com.bxi.basic_actions/"+action_name,trigger="model_deployment_"+action_name,
                              transition="instant" if action_name=="zero_torque" else "first_frame_switch")
            return True
        # Match the collection mode's exit handoff; inference is already revoked.
        ctx.request_state("com.bxi.basic_actions/normal",trigger="model_deployment_exit",
            transition={"type":"running_blend","duration":0.8,"curve":"smoothstep",
                        "sample_from":True,"sample_to":True,"advance_from":True,"advance_to":True})
        return True

    def on_exit(self,ctx):
        self.engine.exit()
        self.active=False
        with self.mailbox_lock:
            self.mailbox=None
            self.pending_events.clear()
        self.gripper.exit()
        self._publish_status(ctx,time.monotonic(),force=True)

    def _valid_joints(self,ctx):
        return (np.isfinite(ctx.robot_joints.position[self.joint_indices]).all()
                and np.isfinite(ctx.robot_joints.velocity[self.joint_indices]).all())

    def _publish_ack(self,ack,connection_id):
        wire=dict(ack)
        wire['connection_id']=connection_id
        self.ack_pub.publish(String(data=json.dumps(wire,allow_nan=False)))

    def _process_events(self,now):
        with self.mailbox_lock:
            events=list(self.pending_events)
            self.pending_events.clear()
        # Preserve connection turnover order, then give STOP command priority.
        lifecycle=[e for e in events if e['event'] in ('connect','disconnect')]
        stops=[e for e in events if e['event']=='command' and
               isinstance(e.get('packet'),dict) and e['packet'].get('type')=='stop']
        others=[e for e in events if e['event'] not in ('connect','disconnect') and not (
            e['event']=='command' and isinstance(e.get('packet'),dict) and e['packet'].get('type')=='stop')]
        for event in lifecycle+stops+others:
            kind=event['event']
            if kind=='connect':
                self.engine.connect(event.get('connection_id'),now)
                continue
            if event.get('connection_id') != self.engine.connection_id or self.engine.connection_id is None:
                continue
            if kind=='disconnect':
                self.engine.disconnect(now)
                with self.mailbox_lock:
                    self.mailbox=None
            elif kind=='command':
                packet=event.get('packet')
                if not isinstance(packet,dict):
                    continue
                ack=self.engine.handle_command(packet,now)
                self._publish_ack(ack,event['connection_id'])
                if packet.get('type') in ('stop','reset') and ack.get('ok'):
                    with self.mailbox_lock:
                        self.mailbox=None
            elif kind=='observe_record':
                sample_mono=event.get('sample_mono')
                valid_sample=(type(sample_mono) in (int,float) and np.isfinite(sample_mono)
                              and sample_mono<=now)
                accepted=valid_sample and self.engine.register_observation(
                    event.get('session_id'),event.get('request_id'),sample_mono)
                self._publish_ack({'type':'observe_ack','request_id':event.get('request_id'),
                                   'ok':bool(accepted),'session_id':self.engine.session},event['connection_id'])
            elif kind=='ping_sent':
                sent_at=event.get('now')
                if type(sent_at) in (int,float) and np.isfinite(sent_at) and sent_at<=now:
                    self.engine.note_ping_sent(event.get('request_id'),sent_at)
            elif kind=='pong':
                received_at=event.get('now')
                if type(received_at) in (int,float) and np.isfinite(received_at) and received_at<=now:
                    self.engine.note_pong(event.get('request_id'),received_at)

    def _gravity(self,ctx):
        w,x,y,z=vector(ctx.current_quat_wxyz,4,"IMU quaternion")
        norm=w*w+x*x+y*y+z*z
        if norm<1e-12:
            raise ValueError("zero IMU quaternion")
        s=1/np.sqrt(norm);w,x,y,z=w*s,x*s,y*s,z*s
        g=-9.80665*self.cfg["control"]["gravity_scale"]
        projected=np.asarray([g*2*(x*z-w*y),g*2*(y*z+w*x),g*(1-2*(x*x+y*y))])
        self.gravity.compute(ctx.robot_joints.position[self.arm_indices],projected,self.torques)
        limit=np.tile(ARM_EFFORT_LIMITS,2)*self.cfg["control"]["torque_limit_scale"]
        np.clip(self.torques,-limit,limit,out=self.torques)

    def sample_running_frame(self,ctx,dt,*,advance):
        if not advance:
            return self.frame
        now=time.monotonic()
        self._process_events(now)
        if ctx.is_orientation_unsafe(ctx.current_quat_xyzw):
            self.engine.fault("orientation protection")
            self.gripper.exit()
            ctx.request_state("com.bxi.basic_actions/zero_torque",trigger="model_deployment_safety")
            return self.frame
        if not self._valid_joints(ctx):
            self.engine.fault("joint feedback nonfinite")
            self.gripper.exit()
            self._publish_status(ctx,now)
            return self.frame
        try:
            q=ctx.robot_joints.position[self.joint_indices]
            dq=ctx.robot_joints.velocity[self.joint_indices]
            measured,_=self.gripper.snapshot() if self.gripper.active else (None,(None,None))
            if self.gripper.failure:
                self.engine.fault(self.gripper.failure)
            with self.mailbox_lock:
                packet=self.mailbox
                self.mailbox=None
            if packet is not None:
                try:
                    if packet.get('connection_id')==self.engine.connection_id and self.engine.connection_id is not None:
                        ack=self.engine.accept(packet,now)
                        if isinstance(ack,dict):
                            self._publish_ack(ack,packet['connection_id'])
                except (ValueError,KeyError,TypeError,OverflowError):
                    pass
            if self.engine.phase != "exiting":
                self.engine.tick(now,q,dq,measured)
            self.get_cmd_vel(ctx)
            self.policy.step(ctx.inference_frame,dt,advance=True)
            policy_target=self.policy.output.joints
            self.policy_frame.update(policy_target.position,policy_target.kp,policy_target.kd)
            ctx.resolve_motor_frame(self.policy_frame,self.frame)
            # Arm/head reset and hold are state-owned. Lower joints remain on
            # the local policy unless START explicitly selected their indices.
            owned=set(int(i) for i in self.engine.controlled_indices if i<31)
            owned.update(int(i) for i in self.protocol_upper_indices)
            owned_indices=np.asarray(sorted(owned),dtype=int)
            frame_indices=self.joint_indices[owned_indices]
            self.frame.qpos[frame_indices]=self.engine.target[owned_indices]
            self.frame.kp[self.arm_indices]=policy_target.kp[self.policy_indices]*self.cfg["control"]["arm_kp_scale"]
            self.frame.kd[self.arm_indices]=policy_target.kd[self.policy_indices]
            self.frame.kp[self.indices[-2:]]=[16.747,16.747]
            self.frame.kd[self.indices[-2:]]=[1.066,1.066]
            self.frame.vel[frame_indices]=self.engine.target_velocity[owned_indices]
            self.frame.torque[self.indices]=0.
            self._gravity(ctx)
            self.frame.torque[self.arm_indices]=self.torques
            # First-cycle output starts at the previous complete command, including gains.
            alpha=min(1.,max(0.,(now-self.entered)/self.cfg["control"]["gain_ramp_s"]))
            if alpha<1:
                for field in ("qpos","kp","kd","vel","torque"):
                    out=getattr(self.frame,field);start=getattr(self.entry_frame,field)
                    out[:]=start+alpha*(out-start)
                # Upper-body positions already follow the timed reset trajectory.
                self.frame.qpos[frame_indices]=self.engine.target[owned_indices]
                self.frame.vel[frame_indices]=self.engine.target_velocity[owned_indices]
            # Give a newly selected lower joint the last command issued by the
            # local policy as its trajectory/STOP splice point.
            for i in range(15):
                if i not in owned:
                    j=self.joint_indices[i]
                    self.engine.target[i]=self.frame.qpos[j]
                    self.engine.target_velocity[i]=self.frame.vel[j]
            self.gripper.tick(now,self.engine.gripper_target)
        except (ValueError,TypeError,KeyError) as exc:
            self.engine.fault(str(exc))
            self.gripper.exit()
            self.frame.update(ctx.last_motor_frame.qpos,ctx.last_motor_frame.kp,ctx.last_motor_frame.kd,
                              vel=ctx.last_motor_frame.vel,torque=ctx.last_motor_frame.torque)
        self._publish_status(ctx,now)
        return self.frame

    def _publish_status(self,ctx,now,force=False):
        status=self.engine.status()
        identity=(status.get('phase'),status.get('reason'),status.get('session_id'),
                  status.get('active'),repr(status.get('last_command')),
                  status.get('last_action_request_id'),status.get('first_action_request_id'),
                  status.get('first_action_mono'),self.active)
        if self.last_phase!=self.engine.phase:
            self.logger.info(f"部署阶段={self.engine.phase} 原因={self.engine.reason}")
            self.last_phase=self.engine.phase
            force=True
        if identity!=self.last_status_identity:
            self.last_status_identity=identity
            force=True
        if not force and now-self.last_status<0.03:
            return
        self.last_status=now
        measured,gripper_mono=self.gripper.snapshot() if self.gripper.active else (None,(None,None))
        q=ctx.robot_joints.position[self.joint_indices]
        state=np.r_[q,measured].tolist() if measured is not None and np.isfinite(q).all() else None
        stamp_ns=getattr(ctx.robot_joints,'timestamp_ns',None)
        if stamp_ns is not None and (self.joint_stamp_ns is None or stamp_ns>self.joint_stamp_ns):
            joint_age=(self.node.get_clock().now().nanoseconds-stamp_ns)/1e9
            if np.isfinite(joint_age):
                self.joint_stamp_ns=stamp_ns
                self.joint_mono=now-max(0.,joint_age)
        data=status
        data['connected']=bool(data.pop('active',False))
        data['connection_id']=getattr(self.engine,'connection_id',None) if data['connected'] else None
        data['active']=self.active
        data.update({'protocol':PROTOCOL,'profile':PROFILE,
                     'pose_id':self.cfg['pose_id'],'state':state,'joint_mono':self.joint_mono,
                     'gripper_mono':list(gripper_mono)})
        self.status_pub.publish(String(data=json.dumps(data,allow_nan=False)))

    def on_update(self,ctx,dt):
        if ctx.is_orientation_unsafe(ctx.current_quat_xyzw):
            self.engine.fault("orientation protection")
            self.gripper.exit()
            ctx.request_state("com.bxi.basic_actions/zero_torque",trigger="model_deployment_safety")
            return
        self._apply_frame(ctx,self.sample_running_frame(ctx,dt,advance=True))
