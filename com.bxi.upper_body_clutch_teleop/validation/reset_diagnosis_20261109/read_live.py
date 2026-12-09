"""Read-only ROS snapshot: no publishers or service clients."""
import json, time
from pathlib import Path
import numpy as np
import rclpy
from rclpy.qos import qos_profile_sensor_data
from std_msgs.msg import String
from communication.msg import ActuatorCmds, ActuatorStates
rclpy.init()
node = rclpy.create_node('reset_diagnosis_read_only')
rows = {'state': [], 'command': [], 'feedback': []}
def receive(kind, msg):
    row = {'received': time.time()}
    if kind == 'state':
        row['data'] = json.loads(msg.data)
    else:
        row.update({key: list(getattr(msg, key)) for key in (('actuators_name','pos','vel','kp','kd','torque') if kind == 'command' else ('name','position','velocity','effort'))})
        row['stamp'] = msg.header.stamp.sec + msg.header.stamp.nanosec / 1e9
    rows[kind].append(row)
for kind, typ, topic in [('state',String,'/hardware/state_machine_info'),('command',ActuatorCmds,'/hardware/actuators_cmds'),('feedback',ActuatorStates,'/hardware/actuator_states')]:
    node.create_subscription(typ,topic,lambda msg,k=kind: receive(k,msg),qos_profile_sensor_data)
end=time.monotonic()+10
while time.monotonic()<end:
    rclpy.spin_once(node,timeout_sec=.05)
Path(__file__).with_name('live_snapshot.json').write_text(json.dumps(rows))
for key, values in rows.items():
    print(key, 'samples', len(values))
    if len(values)>1:
        dt=np.diff([r['received'] for r in values])
        print('interval ms p50/p99/max',np.percentile(dt,[50,99,100])*1000)
if rows['state']:
    print('STATE',json.dumps(rows['state'][-1]['data'],ensure_ascii=False))
if rows['feedback']:
    q=np.array([r['position'] for r in rows['feedback']]); v=np.array([r['velocity'] for r in rows['feedback']])
    print('FEEDBACK max position range',np.max(np.ptp(q,axis=0)), 'max speed',np.max(np.abs(v)))
    print('LAST FEEDBACK',json.dumps(rows['feedback'][-1]))
if rows['command']: print('LAST COMMAND',json.dumps(rows['command'][-1]))
node.destroy_node(); rclpy.shutdown()
