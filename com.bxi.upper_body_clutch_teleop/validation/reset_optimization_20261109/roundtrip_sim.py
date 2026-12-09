"""Offline normal/pose3 directional comparison comparing previous linear bridge against control-loop smooth reset with velocity reference.
Independent legs start at rest; no ROS or hardware. Synthetic friction, fixed torso,
contacts disabled. This is not a reproduction of the normal state exit handoff.
"""
import sys,json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from simulate_arm_reset import load_model,gains,simulate,ARM_JOINTS,read_config
cfg=read_config(ROOT/'arm_poses.yaml')
normal=np.array([cfg['poses'][1]['joints'][n] for n in ARM_JOINTS])
pose3=np.array([cfg['poses'][3]['joints'][n] for n in ARM_JOINTS])
kp,kd=gains()
results=[]
traces={}
for friction in (0.,.2,.6):
    model=load_model(friction)
    for direction,start,goal in [('normal_to_3',normal,pose3),('3_to_normal',pose3,normal)]:
        for timing in ('regular','jitter'):
            for kind in ('linear_zero','deployed'):
                metrics,trace=simulate(model,kp,kd,start,start,goal,4.,kind,timing)
                results.append(dict(direction=direction,friction=friction,timing=timing,kind=kind,**metrics))
                if friction==.2 and timing=='regular':traces[direction+'_'+kind]=trace
    print('completed friction',friction,flush=True)
report={'assumptions':__doc__,'cases':results,'linear_speed_rad_s':dict(zip(ARM_JOINTS,((pose3-normal)/4).tolist()))}
Path(__file__).with_name('roundtrip_sim.json').write_text(json.dumps(report,indent=2))
np.savez_compressed(Path(__file__).with_name('roundtrip_traces.npz'),**traces)
for r in results:
    if r['friction']==.2 and r['timing']=='regular':print(json.dumps(r))
