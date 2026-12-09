"""Reload only the main controller, after confirming zero-torque state.
The hardware/IMU/launch processes stay running. Invoke with the exact controller PID.
"""
import json,os,signal,subprocess,sys,time
from pathlib import Path
pid=int(sys.argv[1]);proc=Path('/proc')/str(pid)
argv=[v.decode() for v in (proc/'cmdline').read_bytes().split(b'\0') if v]
if not any(v.endswith('/bxi_example_py_elf3_demo') for v in argv):raise SystemExit('not the expected controller process')
env=dict(item.decode().split('=',1) for item in (proc/'environ').read_bytes().split(b'\0') if b'=' in item)
check=r'''
import json,time,rclpy
from std_msgs.msg import String
from communication.msg import ActuatorCmds
from rclpy.qos import qos_profile_sensor_data
rclpy.init();n=rclpy.create_node('reset_reload_preflight');latest={}
def state(m):latest['state']=(time.monotonic(),json.loads(m.data)['current']['name'])
def command(m):latest['command']=(time.monotonic(),max(map(abs,m.kp))+max(map(abs,m.kd))+max(map(abs,m.torque)))
n.create_subscription(String,'/hardware/state_machine_info',state,qos_profile_sensor_data)
n.create_subscription(ActuatorCmds,'/hardware/actuators_cmds',command,qos_profile_sensor_data)
end=time.monotonic()+3
while time.monotonic()<end:rclpy.spin_once(n,timeout_sec=.05)
assert latest['state'][1]=='com.bxi.basic_actions/zero_torque',latest['state']
assert time.monotonic()-latest['state'][0]<1
assert latest['command'][1]<1e-6 and time.monotonic()-latest['command'][0]<.2,latest['command']
n.destroy_node();rclpy.shutdown()
'''
subprocess.run(['/usr/bin/python3','-c',check],env=env,check=True)
cwd=os.readlink(proc/'cwd')
os.kill(pid,signal.SIGINT)
end=time.monotonic()+12
while proc.exists() and time.monotonic()<end:time.sleep(.1)
if proc.exists():raise SystemExit('old controller still exists; not starting a second publisher')
out=Path(__file__).resolve().parent
with (out/'controller_reload.log').open('ab') as log:
    child=subprocess.Popen(argv,env=env,cwd=cwd,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
(out/'controller_reload_pid.json').write_text(json.dumps({'previous_pid':pid,'new_pid':child.pid,'started':time.time()}))
print(json.dumps({'previous_pid':pid,'new_pid':child.pid,'log':str(out/'controller_reload.log')}))
