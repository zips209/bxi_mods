import gzip,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
r=Path(__file__).resolve().parent
sources=[('Original',r.parents[1]/'reset_diagnosis_20261109','#a64b3c'),('Accepted',r,'#176eaa')]
fig,axes=plt.subplots(2,2,figsize=(11,6),sharex=True)
for label,path,color in sources:
 rows=[json.loads(l) for l in gzip.open(path/'direct_hardware_trial.jsonl.gz','rt')];ps=json.loads((path/'direct_trial_phases.json').read_text())['phases']
 for col,pose in enumerate([3,1]):
  p=next(p for p in ps if p['cycle']==2 and p['pose_id']==pose);t=p['start_t']
  for row,joint in enumerate(['r_wrist_z_joint','r_shoulder_x_joint']):
   for kind,keys,style in [('command',('actuators_name','pos'),'--'),('feedback',('name','position'),'-')]:
    a=[x for x in rows if x['kind']==kind and t-.2<=x['t']<=t+4.2];j=a[0][keys[0]].index(joint)
    axes[row,col].plot([x['t']-t for x in a],[x[keys[1]][j] for x in a],style,color=color,lw=1.3,label=label+' '+kind)
   axes[row,col].set_ylabel(joint+' [rad]');axes[row,col].grid(alpha=.2)
for col,title in enumerate(['Normal to pose 3','Pose 3 to normal']):axes[0,col].set_title(title);axes[1,col].set_xlabel('Seconds from request')
axes[0,0].legend(fontsize=8);fig.tight_layout();fig.savefig(r/'before_after.png',dpi=160)
