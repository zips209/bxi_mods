"""Estimate quasi-static residual torque; bidirectional evidence, not calibration ground truth."""
import gzip,json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
out={}
for directory in ['reset_diagnosis_20261109','reset_optimization_20261109']:
 root=ROOT.parent/directory
 rows=[json.loads(s) for s in gzip.open(root/'direct_hardware_trial.jsonl.gz','rt')]
 phases=json.loads((root/'direct_trial_phases.json').read_text())['phases']
 cmd=[r for r in rows if r['kind']=='command'];fb=[r for r in rows if r['kind']=='feedback']
 ct=np.array([r['t'] for r in cmd]);ft=np.array([r['t'] for r in fb]);names=[n for n in fb[0]['name'] if any(s in n for s in ['shoulder','elbow','wrist'])]
 def mat(a,nk,k):return np.array([[r[k][r[nk].index(n)] for n in names] for r in a])
 tq=mat(cmd,'actuators_name','torque');eff=mat(fb,'name','effort');v=mat(fb,'name','velocity');ci=np.clip(np.searchsorted(ct,ft,side='right')-1,0,len(ct)-1)
 residual=eff-tq[ci];byjoint={}
 for j,n in enumerate(names):
  values={-1:[],1:[]}
  for p in phases:
   if p['cycle']==0:continue
   travel=p['goal'][j]-p['start'][j]
   if abs(travel)<.04:continue
   sign=int(np.sign(travel));t=p['start_t'];mask=(ft>t+.5)&(ft<t+3.6)&(sign*v[:,j]>.025)
   values[sign].extend(residual[mask,j])
  if all(len(x)>10 for x in values.values()):
   neg,pos=[float(np.median(values[s])) for s in [-1,1]]
   byjoint[n]={'negative_median':neg,'positive_median':pos,'coulomb_estimate':(pos-neg)/2,'bias':(pos+neg)/2,'samples':{s:len(v) for s,v in values.items()}}
 out[directory]=byjoint
 print(directory)
 for n,x in byjoint.items():print(n,round(x['coulomb_estimate'],3),'bias',round(x['bias'],3),'n',x['samples'])
(ROOT/'friction_estimate.json').write_text(json.dumps(out,indent=2))
