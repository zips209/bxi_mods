"""Directly exercise production reset methods, without PICO/X input.
Only publishes JointState references to the existing upper-body controller.
Uses a private YAML copy; leaves all installed code/configuration unchanged.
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
OUT=Path(__file__).resolve().parent / "independent"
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
        own_stamps.add((msg.header.stamp.sec,msg.header.stamp.nanosec))
        original_publish(msg)
    node._command_publisher.publish=tagged_publish
    if node._reset_plan_publisher.get_subscription_count() != 1:
        raise RuntimeError('updated reset controller is not available')
    if node._reset_head_command is None:raise RuntimeError('head command unavailable')
    # Pose 1 is the checked-in normal arm pose; retain normal head command for return.
    previous=yaml.safe_load(private.read_text()) if private.exists() else {}
    cfg['poses'][1]['head_joints']=previous.get('poses',{}).get(1,{}).get('head_joints',dict(zip(HEAD_JOINTS,node._reset_head_command.tolist())))
    spin(.5)
    for cycle in range(3):
        for pose_id in (3,1):
            cfg['pose_id']=pose_id;private.write_text(yaml.safe_dump(cfg,sort_keys=False))
            now=time.monotonic();node._start_reset(now)
            if node._reset_trajectory is None:raise RuntimeError('production reset rejected request')
            event={'planned_duration_s':node._reset_trajectory.motion_duration,'joint_durations_s':node._reset_trajectory.durations.tolist(),'cycle':cycle+1,'pose_id':pose_id,'start_t':now,'start':node._reset_trajectory.start.tolist(),'goal':node._reset_trajectory.target.positions.tolist()}
            phases.append(event);print('START',json.dumps(event),flush=True)
            while node._reset_trajectory is not None:
                spin(.02)
                if time.monotonic()-now>5:raise RuntimeError('reset failed to finish')
            event['end_t']=time.monotonic()
            if time.monotonic()-now<event["planned_duration_s"]-.1:raise RuntimeError('production trajectory aborted')
            spin(2)
            error=node._reset_measured-node._last_published_arm_positions
            head_error=node._reset_head_measured-node._last_published_head_positions
            event.update(max_arm_error_rad=float(abs(error).max()),arm_error_rad=error.tolist(),max_head_error_rad=float(abs(head_error).max()),max_arm_speed_rad_s=float(abs(node._reset_velocity).max()),arrival_confirmed=None)
            print('END',json.dumps(event),flush=True)
            if abs(error).max()>.2 or abs(node._reset_velocity).max()>.2:raise RuntimeError('large residual error or motion; stop next leg')
    result='completed_3_roundtrips'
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
