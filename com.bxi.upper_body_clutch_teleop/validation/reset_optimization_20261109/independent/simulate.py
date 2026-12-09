"""Compare synchronized and independent trajectories; synthetic friction sensitivity only."""
import sys,json,importlib.util
from pathlib import Path
import numpy as np
import mujoco
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tools'))
import simulate_arm_reset as sim
from arm_pose import ResetTrajectory,PoseTarget
cfg=sim.read_config(ROOT/'arm_poses.yaml');normal=np.array([cfg['poses'][1]['joints'][n] for n in sim.ARM_JOINTS]);pose3=np.array([cfg['poses'][3]['joints'][n] for n in sim.ARM_JOINTS])
spec=importlib.util.spec_from_file_location('synchronized_arm_pose',OUT.parent/'synchronized_before/arm_pose.py');old=importlib.util.module_from_spec(spec);sys.modules[spec.name]=old;spec.loader.exec_module(old);old.ROOT=ROOT
class Synchronized(old.ResetTrajectory):
 def __init__(self,*a,head_start=None,**kw):super().__init__(*a,**kw)
kp,kd=sim.gains();rows=[];traces={}
for friction in (0.,.2,.6):
 model=sim.load_model(friction)
 for direction,start,goal in [('normal_to_3',normal,pose3),('3_to_normal',pose3,normal)]:
  for kind,cls in [('synchronized',Synchronized),('independent',ResetTrajectory)]:
   sim.ResetTrajectory=cls
   metrics,trace=sim.simulate(model,kp,kd,start,start,goal,4.,'deployed','jitter')
   assert metrics['joint_limit_excess_rad']==0 and metrics['saturated_fraction']==0,metrics
   rows.append(dict(direction=direction,friction=friction,kind=kind,**metrics))
   if friction==.2:traces[direction+'_'+kind]=trace
 print('completed friction',friction,flush=True)
# Kinematic collision comparison with original mesh contacts enabled. Does not
# prove clearance on hardware, whose installed grippers are absent from the model.
model=sim.load_model(0.);model.opt.disableflags &= ~int(mujoco.mjtDisableBit.mjDSBL_CONTACT)
qi=model.jnt_qposadr[[model.joint(n).id for n in sim.ARM_JOINTS]];contacts={}
for direction,start,goal in [('normal_to_3',normal,pose3),('3_to_normal',pose3,normal)]:
 for kind,cls in [('synchronized',Synchronized),('independent',ResetTrajectory)]:
  trajectory=cls(start,PoseTarget(0,4.,goal),0.,np.full(14,6.));data=mujoco.MjData(model);pairs={}
  for t in np.linspace(0.,4.,401):
   data.qpos[qi]=trajectory.sample(t)[0];mujoco.mj_forward(model,data)
   for c in data.contact:
    names=[model.body(int(model.geom_bodyid[g])).name for g in (c.geom1,c.geom2)]
    if not any(any(part in n for part in ('shoulder','elbow','wrist')) for n in names):continue
    key=' / '.join(sorted(names));pairs[key]=min(pairs.get(key,0.),float(c.dist))
  contacts[direction+'_'+kind]=pairs
report={'assumptions':__doc__,'cases':rows,'kinematic_arm_contacts':contacts,'duration_by_joint':dict(zip(sim.ARM_JOINTS,ResetTrajectory(normal,PoseTarget(3,4.,pose3),0.,np.full(14,6.)).durations.tolist()))}
(OUT/'simulation.json').write_text(json.dumps(report,indent=2));np.savez_compressed(OUT/'simulation_traces.npz',**traces)
print(json.dumps({'contacts':contacts,'durations':report['duration_by_joint']}),flush=True)
