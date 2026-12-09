"""Isolate right wrist Z at the normal arm posture. Change only duration (4,2,2,4s).
Other arm/head commands, gains, gravity and zero velocity reference stay fixed.
Uses legacy reset ingress established equivalent to ordinary teleop ingress.
"""
import gzip,json,sys,time
from pathlib import Path
import numpy as np
import yaml
import rclpy
from rclpy.qos import qos_profile_sensor_data
from std_msgs.msg import String
from sensor_msgs.msg import JointState
from communication.msg import ActuatorStates,ActuatorCmds
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent / "wrist_speed_ab"
OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT))
import arm_bridge
from arm_bridge import ArmIkBridgeNode,DEFAULTS
from arm_pose import ARM_JOINTS,HEAD_JOINTS
from bxi_example_py_elf3.framework.mod_api import NodeBuildContext
cfg=yaml.safe_load((ROOT/'arm_poses.yaml').read_text())
private=OUT/'trial_poses.yaml'
arm_bridge.DEFAULT_CONFIG=private
rclpy.init()
params=dict(DEFAULTS,pico_port=15556)
node=ArmIkBridgeNode(NodeBuildContext(mod_id='com.bxi.upper_body_clutch_teleop',node_id='reset_diagnosis',node_name='reset_diagnosis_direct_bridge',mod_root=ROOT,params=params))
active_mode="reset_tag"
node._publish_reset_plan=lambda trajectory: None  # Isolate legacy ingress tags, same streamed q and zero velocity.
rows=[]; phases=[];current='';foreign=False;own_stamps=set();last_fb=0.;last_state=0.
def add(kind,**kw):rows.append(dict(t=time.monotonic(),wall=time.time(),kind=kind,**kw))
def state(msg):
    global current,last_state
    d=json.loads(msg.data);current=d['current']['name'];last_state=time.monotonic()
    add('state',data={k:d.get(k) for k in ['current','transition','control_timing']})
def feedback(msg):
    global last_fb
    now=time.monotonic()
    if now-last_fb<.009:return
    last_fb=now
    add('feedback',stamp=msg.header.stamp.sec+msg.header.stamp.nanosec/1e9,name=list(msg.name),position=list(msg.position),velocity=list(msg.velocity),effort=list(msg.effort))
def command(msg):add('command',stamp=msg.header.stamp.sec+msg.header.stamp.nanosec/1e9,actuators_name=list(msg.actuators_name),pos=list(msg.pos),vel=list(msg.vel),kp=list(msg.kp),kd=list(msg.kd),torque=list(msg.torque))
def reference(msg):
    global foreign
    key=(msg.header.stamp.sec,msg.header.stamp.nanosec)
    if key not in own_stamps:foreign=True
    else:own_stamps.discard(key)
    add('reference',stamp=msg.header.stamp.sec+msg.header.stamp.nanosec/1e9,name=list(msg.name),position=list(msg.position),velocity=list(msg.velocity),frame_id=msg.header.frame_id)
node.create_subscription(String,'/hardware/state_machine_info',state,qos_profile_sensor_data)
node.create_subscription(ActuatorStates,'/hardware/actuator_states',feedback,qos_profile_sensor_data)
node.create_subscription(ActuatorCmds,'/hardware/actuators_cmds',command,qos_profile_sensor_data)
node.create_subscription(JointState,'/pico_clutch_control_joint_commands',reference,qos_profile_sensor_data)
def spin(seconds,check=True):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        rclpy.spin_once(node,timeout_sec=.01)
        if check:
            if foreign:raise RuntimeError('another reference producer became active')
            if current!='com.bxi.upper_body_clutch_teleop/upper_body_clutch_teleop':raise RuntimeError('controller state changed: '+current)
            if time.monotonic()-last_state>2.0:raise RuntimeError('state telemetry stale')
result='incomplete'
try:
    spin(2,False)
    if foreign:raise RuntimeError('existing reference producer is active; no reset sent')
    original_publish=node._command_publisher.publish
    def tagged_publish(msg):
        if active_mode=="teleop_tag":msg.header.frame_id=""
        own_stamps.add((msg.header.stamp.sec,msg.header.stamp.nanosec))
        original_publish(msg)
    node._command_publisher.publish=tagged_publish
    if node._reset_plan_publisher.get_subscription_count() != 1:
        raise RuntimeError('updated reset controller is not available')
    if node._reset_head_command is None:raise RuntimeError('head command unavailable')
    # Prime arm ownership via one legacy reset-tagged hold at the current command.
    # Both A/B then have identical gains, control state, head hold and references.
    for pose in cfg['poses'].values():pose.pop('head_joints',None)
    wrist_goal=cfg['poses'][3]['joints']['r_wrist_z_joint']
    cfg['poses'][3]['joints']=dict(cfg['poses'][1]['joints'])
    cfg['poses'][3]['joints']['r_wrist_z_joint']=wrist_goal
    node._last_published_arm_positions=node._reset_command.copy()
    node._reset_command_mode=True
    node._publish_held_reference({})
    spin(.5)
    # Start the comparison at the same normal command even after an interrupted run.
    cfg['pose_id']=1;private.write_text(yaml.safe_dump(cfg,sort_keys=False))
    node._start_reset(time.monotonic())
    if node._reset_trajectory is None:raise RuntimeError('normal preparation rejected')
    while node._reset_trajectory is not None:spin(.02)
    spin(2)
    for cycle,duration in enumerate((4.,2.,2.,4.)):
        active_mode="reset_tag"
        cfg["reset_duration_s"]=duration
        for pose_id in (3,1):
            cfg['pose_id']=pose_id;private.write_text(yaml.safe_dump(cfg,sort_keys=False))
            now=time.monotonic();node._start_reset(now)
            if node._reset_trajectory is None:raise RuntimeError('production reset rejected request')
            event={'variant':'duration_'+str(duration),'duration_s':duration,'cycle':cycle+1,'pose_id':pose_id,'start_t':now,'start':node._reset_trajectory.start.tolist(),'goal':node._reset_trajectory.target.positions.tolist()}
            phases.append(event);print('START',json.dumps(event),flush=True)
            while node._reset_trajectory is not None:
                spin(.02)
                if time.monotonic()-now>duration+1:raise RuntimeError('reset failed to finish')
            event['end_t']=time.monotonic()
            if time.monotonic()-now<duration-.1:raise RuntimeError('production trajectory aborted')
            spin(2)
            error=node._reset_measured-node._last_published_arm_positions
            head_error=np.zeros(2)  # Head is deliberately held outside both replay paths.
            event.update(max_arm_error_rad=float(abs(error).max()),arm_error_rad=error.tolist(),max_head_error_rad=float(abs(head_error).max()),max_arm_speed_rad_s=float(abs(node._reset_velocity).max()),arrival_confirmed=None)
            print('END',json.dumps(event),flush=True)
            if abs(error).max()>.2 or abs(node._reset_velocity).max()>.2:raise RuntimeError('large residual error or motion; stop next leg')
    result='completed_wrist_duration_ABBA_4_roundtrips'
except BaseException as exc:
    result=str(exc);print('STOP',result,flush=True)
    node._reset_trajectory=None
    # Preserve the final published target through the existing consumer's hold behavior.
    if node._last_published_arm_positions is not None and not foreign:
        node._publish_reset_plan(None)
        node._publish_held_reference({})
finally:
    with gzip.open(OUT/'direct_hardware_trial.jsonl.gz','wt') as f:
        for row in rows:f.write(json.dumps(row,ensure_ascii=False)+'\n')
    (OUT/'direct_trial_phases.json').write_text(json.dumps({'result':result,'phases':phases},indent=2))
    node.destroy_node();rclpy.shutdown()
    print('RESULT',result,flush=True)
