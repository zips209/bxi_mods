"""Record existing ROS paths; optional state-machine button events, no motor publisher."""
import argparse,gzip,json,time
from pathlib import Path
import rclpy
from rclpy.qos import qos_profile_sensor_data
from std_msgs.msg import String
from sensor_msgs.msg import JointState, Imu
from rcl_interfaces.msg import Log
from communication.msg import ActuatorCmds,ActuatorStates,MotionCommands
p=argparse.ArgumentParser();p.add_argument('--event',choices=['pd_brake','normal','teleop','zero_torque']);p.add_argument('--record',type=Path);p.add_argument('--seconds',type=float,default=180)
a=p.parse_args();rclpy.init();node=rclpy.create_node('reset_diagnosis_trial')
state={}; latest={}; counts={}; last_feedback=0
stream=gzip.open(a.record,'wt') if a.record else None
start=time.monotonic()
def record(kind,msg):
    global state,last_feedback
    now=time.monotonic(); row={'t':now,'wall':time.time(),'kind':kind}
    if kind=='state':
        data=json.loads(msg.data);state=data
        row['data']={k:data.get(k) for k in ['current','control_timing','pending','transition']}
    elif kind=='log':
        if not any(s in msg.name for s in ['clutch','runtime','state_machine']):return
        row.update(name=msg.name,message=msg.msg,level=msg.level)
        if '复位' in msg.msg:print(msg.msg,flush=True)
    else:
        row['stamp']=msg.header.stamp.sec+msg.header.stamp.nanosec/1e9
        if kind=='imu':row['orientation']=[getattr(msg.orientation,k) for k in ['x','y','z','w']]
        else:
            fields={'command':['actuators_name','pos','vel','kp','kd','torque'],'feedback':['name','position','velocity','effort'],'reference':['name','position','velocity']}[kind]
            row.update({k:list(getattr(msg,k)) for k in fields})
            if kind=='reference':row['frame_id']=msg.header.frame_id
        latest[kind]=row
        if kind=='feedback':
            if now-last_feedback<.009:return
            last_feedback=now
    counts[kind]=counts.get(kind,0)+1
    if stream:stream.write(json.dumps(row,ensure_ascii=False)+'\n')
for kind,typ,topic in [('state',String,'/hardware/state_machine_info'),('command',ActuatorCmds,'/hardware/actuators_cmds'),('feedback',ActuatorStates,'/hardware/actuator_states'),('reference',JointState,'/pico_clutch_control_joint_commands'),('imu',Imu,'/hardware/imu_data'),('log',Log,'/rosout')]:
    node.create_subscription(typ,topic,lambda msg,k=kind:record(k,msg),qos_profile_sensor_data)
def spin(seconds):
    end=time.monotonic()+seconds
    while time.monotonic()<end:rclpy.spin_once(node,timeout_sec=.02)
try:
    if a.event:
        pub=node.create_publisher(MotionCommands,'/motion_commands',10)
        spin(1.5)
        current=state.get('current',{}).get('name','')
        allowed={'pd_brake':['com.bxi.basic_actions/zero_torque','com.bxi.basic_actions/normal'],'normal':['com.bxi.basic_actions/pd_brake','com.bxi.upper_body_clutch_teleop/upper_body_clutch_teleop'],'teleop':['com.bxi.basic_actions/normal'],'zero_torque':['com.bxi.basic_actions/pd_brake','com.bxi.basic_actions/normal']}
        if current not in allowed[a.event]:raise RuntimeError('unexpected source state: '+current)
        if any(k not in latest or time.monotonic()-latest[k]['t']>.2 for k in ['command','feedback','imu']):raise RuntimeError('feedback, IMU or final command stale')
        # An isolated rising edge via the controller's existing event input.
        neutral=MotionCommands();neutral.header.stamp=node.get_clock().now().to_msg();pub.publish(neutral);spin(.08)
        msg=MotionCommands();msg.header.stamp=node.get_clock().now().to_msg()
        field,value={'pd_brake':('btn_3',1),'normal':('btn_1',1),'teleop':('btn_10',17),'zero_torque':('btn_2',1)}[a.event]
        setattr(msg,field,value);pub.publish(msg);spin(.08)
        neutral.header.stamp=node.get_clock().now().to_msg();pub.publish(neutral)
        spin(4)
        print(json.dumps({'event':a.event,'current':state.get('current'),'transition':state.get('transition'),'counts':counts},ensure_ascii=False),flush=True)
    else:
        while time.monotonic()-start<a.seconds:spin(.2)
        print(json.dumps({'current':state.get('current'),'counts':counts},ensure_ascii=False),flush=True)
finally:
    if stream:stream.close()
    node.destroy_node();rclpy.shutdown()
