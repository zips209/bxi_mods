"""Measured reset tracking and timing, using explicit direct-call phase markers."""
import gzip,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
prefix=sys.argv[1] if len(sys.argv)>1 else 'direct'
trace=ROOT/('first_direct_trial.jsonl.gz' if prefix=='first' else 'direct_hardware_trial.jsonl.gz')
phasefile=ROOT/('first_direct_phases.json' if prefix=='first' else 'direct_trial_phases.json')
rows=[json.loads(l) for l in gzip.open(trace,'rt')]
phases=json.loads(phasefile.read_text())
series={k:[r for r in rows if r['kind']==k] for k in ['command','feedback','reference']}
cmd,fb,ref=[series[k] for k in ['command','feedback','reference']]
names=[n for n in fb[0]['name'] if any(s in n for s in ['shoulder','elbow','wrist'])]+['head_y_joint','head_z_joint']
def mat(group,nk,vk):return np.array([[r[vk][r[nk].index(n)] for n in names] for r in group])
ct=np.array([r['t'] for r in cmd]);ft=np.array([r['t'] for r in fb]);rt=np.array([r['t'] for r in ref]);cq=mat(cmd,'actuators_name','pos');fq=mat(fb,'name','position');fv=mat(fb,'name','velocity')
result={'trial_result':phases['result'],'phases':[],'definitions':{'onset':'First 3 measured samples moving >0.003 rad in intended direction relative to pre-start median; joints with commanded travel >0.04 rad only','command_repeat_fraction':'All upper joint positions repeated during interior 0.2..3.8 seconds','tracking':'Measured position compared against preceding final command (zero-order hold)','end':'Reported 2 seconds after the 4-second trajectory','intervals':'Publisher header stamps, not subscriber receipt intervals'}}
for p in phases['phases']:
    if 'max_arm_error_rad' not in p:continue
    t=p['start_t']; window_end=p.get("planned_duration_s",4.)-.2; cm=(ct>=t+.2)&(ct<t+window_end);fm=(ft>=t)&(ft<t+4);rm=(rt>=t)&(rt<t+4)
    cqwin=cq[cm];dt=np.diff([r['stamp'] for r in cmd if t+.2<=r['t']<t+window_end]);dq=np.diff(cqwin,axis=0)
    ci=np.clip(np.searchsorted(ct,ft[fm],side='right')-1,0,len(ct)-1);err=fq[fm]-cq[ci]
    baseline=np.median(fq[(ft>=t-.4)&(ft<t)],axis=0)
    onsets={}
    for j,n in enumerate(names[:14]):
        displacement=p['goal'][j]-p['start'][j]
        if abs(displacement)<.04:continue
        moved=np.sign(displacement)*(fq[fm,j]-baseline[j])>.003
        indices=np.flatnonzero(np.convolve(moved.astype(int),np.ones(3,dtype=int),'valid')==3)
        onsets[n]=float(ft[fm][indices[0]]-t) if len(indices) else None
    summary=dict(p,command_interval_ms_p50_p99_max=(np.percentile(dt,[50,99,100])*1000).tolist(),reference_interval_ms_p50_p99_max=(np.percentile(np.diff([r['stamp'] for r in ref if t<=r['t']<t+4]),[50,99,100])*1000).tolist(),command_repeat_fraction=float(np.mean(np.max(abs(dq),axis=1)<1e-7)),max_command_step_rad=float(abs(dq).max()),max_command_finite_difference_speed_rad_s=float(abs(dq/dt[:,None]).max()),max_measured_speed_rad_s=float(abs(fv[fm]).max()),tracking_max_error_rad=float(abs(err).max()),tracking_rmse_rad=float(np.sqrt(np.mean(err**2))),onset_delay_s=onsets,commanded_velocity_max_rad_s=float(max(max(map(abs,r['vel'])) for r in cmd if t<=r['t']<t+4)))
    result['phases'].append(summary)
(ROOT/(prefix+'_analysis.json')).write_text(json.dumps(result,indent=2))
for p in result['phases']:
    print('cycle',p['cycle'],'pose',p['pose_id'],'error',round(p['max_arm_error_rad'],4),'repeat',round(p['command_repeat_fraction'],3),'max step',round(p['max_command_step_rad'],5),'command speed',round(p['max_command_finite_difference_speed_rad_s'],3),'actual speed',round(p['max_measured_speed_rad_s'],3),'arrival',p['arrival_confirmed'])
    print('onsets', {k:round(v,3) if v is not None else None for k,v in p['onset_delay_s'].items()})
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
fig,axes=plt.subplots(4,1,figsize=(13,11),sharex=True)
t0=phases['phases'][0]['start_t']
for ax,name in zip(axes,('r_elbow_y_joint','r_shoulder_z_joint','l_shoulder_y_joint','r_wrist_z_joint')):
    j=names.index(name);ax.plot(ct-t0,cq[:,j],label='final command',lw=1.3);ax.plot(ft-t0,fq[:,j],label='measured',lw=1)
    for p in phases['phases']:
        ax.axvline(p['start_t']-t0,color='gray',alpha=.2);ax.axvline(p['start_t']+4-t0,color='gray',alpha=.2,ls='--')
    ax.set_ylabel(name+' [rad]');ax.grid(alpha=.2)
axes[0].legend(loc='upper right');axes[-1].set_xlabel('Seconds from first reset (solid: start, dashed: trajectory end)');axes[-1].set_xlim(-.5,ft[-1]-t0)
fig.tight_layout();fig.savefig(ROOT/(prefix+'_hardware_trace.png'),dpi=150)
