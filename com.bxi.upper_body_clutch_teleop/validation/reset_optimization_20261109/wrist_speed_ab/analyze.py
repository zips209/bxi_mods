"""Duration intervention at one wrist, with unchanged gains/ingress/other joints."""
import gzip,json
from pathlib import Path
import numpy as np
r=Path(__file__).resolve().parent
rows=[json.loads(l) for l in gzip.open(r/'direct_hardware_trial.jsonl.gz','rt')]
phases=json.loads((r/'direct_trial_phases.json').read_text())
f=[x for x in rows if x['kind']=='feedback'];c=[x for x in rows if x['kind']=='command']
ft=np.array([x['t'] for x in f]);ct=np.array([x['t'] for x in c]);j=f[0]['name'].index('r_wrist_z_joint');k=c[0]['actuators_name'].index('r_wrist_z_joint')
fq=np.array([x['position'][j] for x in f]);fe=np.array([x['effort'][j] for x in f]);cq=np.array([x['pos'][k] for x in c]);out=[]
for p in phases['phases']:
 t=p['start_t'];duration=p['duration_s'];q0=float(np.median(fq[(ft>t-.4)&(ft<t)]));sign=np.sign(p['goal'][-1]-p['start'][-1]);mask=(ft>=t)&(ft<t+duration+1);ids=np.flatnonzero(mask);move=sign*(fq[mask]-q0)>.003;found=np.flatnonzero(np.convolve(move.astype(int),np.ones(3,dtype=int),'valid')==3);onset=float(ft[ids[found[0]]]-t) if len(found) else None
 last=ids[found[0]] if len(found) else ids[-1]
 pre=(ft>ft[last]-.15)&(ft<=ft[last]);stats={'cycle':p['cycle'],'pose_id':p['pose_id'],'duration_s':duration,'initial_measured_q':q0,'initial_command_q':p['start'][-1],'onset_s':onset,'effort_near_onset_Nm':float(np.median(fe[pre])),'initial_residual_rad':p['start'][-1]-q0,'end_residual_rad':p['arm_error_rad'][-1]}
 out.append(stats);print(stats)
(r/'analysis.json').write_text(json.dumps({'result':phases['result'],'phases':out},indent=2))
