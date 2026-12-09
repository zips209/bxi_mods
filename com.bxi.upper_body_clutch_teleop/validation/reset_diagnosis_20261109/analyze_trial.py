"""Analyze recorded motor/reference traces, including incomplete gzip during recording."""
import json,zlib
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
rows=[]
for line in zlib.decompressobj(31).decompress((ROOT/'hardware_trial.jsonl.gz').read_bytes()).decode().splitlines():
    try:rows.append(json.loads(line))
    except ValueError:pass
report={'counts':{},'states':[]}
series={}
for kind in ('state','command','feedback','reference','log'):
    group=[r for r in rows if r['kind']==kind];report['counts'][kind]=len(group);series[kind]=group
    if kind=='state':
        for r in group:
            name=r['data']['current']['name']
            if not report['states'] or report['states'][-1]['state']!=name:report['states'].append({'t':r['t'],'state':name})
    if kind=='log':report['reset_logs']=[r for r in group if '复位' in r['message']]
ref=series['reference'];cmd=series['command'];fb=series['feedback']
names=fb[-1]['name'] if fb else []
arm_names=[n for n in names if any(s in n for s in ('shoulder','elbow','wrist'))]
head_names=['head_y_joint','head_z_joint']
upper=arm_names+head_names
def matrix(group,name_key,pos_key):return np.array([[r[pos_key][r[name_key].index(n)] for n in upper] for r in group])
ct=np.array([r['t'] for r in cmd]);ft=np.array([r['t'] for r in fb]);cq=matrix(cmd,'actuators_name','pos');fq=matrix(fb,'name','position');fv=matrix(fb,'name','velocity')
if ref:
    # Each reset starts after a bridge restart (reference gap > 1 s).
    rt=np.array([r['t'] for r in ref]);starts=np.r_[0,np.flatnonzero(np.diff(rt)>1)+1]
    report['resets']=[]
    for start in starts:
        t0=rt[start]; stop=t0+4
        cr=(ct>=t0)&(ct<=stop+.2); fr=(ft>=t0)&(ft<=stop+2)
        rr=[r for r in ref if t0<=r['t']<=stop+.1]
        span=np.array([r['t'] for r in rr]);rq=np.array([r['position'][r['name'].index('r_elbow_y_joint')] for r in rr])
        dt=np.diff(ct[cr]);dq=np.diff(cq[cr],axis=0)
        tail=(ft>=stop+.5)&(ft<=stop+2)
        goal=np.array([ref[start]['position'][ref[start]['name'].index(n)] for n in upper]) if len(ref[start]['name'])==16 else None
        import yaml
        config=yaml.safe_load((ROOT.parents[1]/'arm_poses.yaml').read_text());p=config['poses'][3];target=np.array([(p['joints'] if n in p['joints'] else p['head_joints'])[n] for n in upper])
        target_at=np.column_stack([np.interp(ft[fr],ct,cq[:,i]) for i in range(len(upper))])
        result={'start_t':float(t0),'reference_interval_ms_p50_p99_max':(np.percentile(np.diff(span),[50,99,100])*1000).tolist() if len(span)>1 else [],'command_interval_ms_p50_p99_max':(np.percentile(dt,[50,99,100])*1000).tolist(),'command_max_step_rad':float(abs(dq).max()),'command_peak_finite_difference_speed_rad_s':float(abs(dq/dt[:,None]).max()),'measured_peak_speed_rad_s':float(abs(fv[fr]).max()),'tracking_max_error_rad':float(abs(fq[fr]-target_at).max()),'tracking_rmse_rad':float(np.sqrt(np.mean((fq[fr]-target_at)**2))),'max_commanded_velocity_rad_s':float(max(max(map(abs,r['vel'])) for r in cmd if t0<=r['t']<=stop))}
        if tail.any():
            error=np.median(fq[tail]-target,axis=0);result['terminal_error_rad']=dict(zip(upper,error.tolist()));result['terminal_max_error_rad']=float(abs(error).max())
        result['r_elbow_reference_duplicate_fraction']=float(np.mean(abs(np.diff(rq))<1e-7)) if len(rq)>1 else None
        report['resets'].append(result)
else:report['resets']=[]
(ROOT/'hardware_summary.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
print(json.dumps(report,ensure_ascii=False,indent=2))
if ref:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    t0=rt[0]-1
    fig,axes=plt.subplots(3,1,figsize=(12,9),sharex=True)
    for ax,name in zip(axes,('r_elbow_y_joint','r_shoulder_z_joint','head_y_joint')):
        i=upper.index(name)
        ax.plot(ct-t0,cq[:,i],label='final command',lw=1.2);ax.plot(ft-t0,fq[:,i],label='measured',lw=.9)
        selected=[r for r in ref if name in r['name']]
        ax.plot([r['t']-t0 for r in selected],[r['position'][r['name'].index(name)] for r in selected],label='bridge reference',lw=.8,alpha=.7)
        ax.set_ylabel(name+' [rad]');ax.grid(alpha=.25)
    axes[0].legend();axes[-1].set_xlabel('Time from first reset minus 1 s [s]')
    axes[-1].set_xlim(-1,ct[-1]-t0);fig.tight_layout();fig.savefig(ROOT/'hardware_trace.png',dpi=150)
