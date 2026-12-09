import gzip,json,hashlib
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent;MOD=ROOT.parents[1]
rows=[json.loads(l) for l in gzip.open(ROOT/'direct_hardware_trial.jsonl.gz','rt')]
analysis=json.loads((ROOT/'direct_analysis.json').read_text());phases=[p for p in analysis['phases'] if p['cycle']>0]
p=next(p for p in phases if p['cycle']==1 and p['pose_id']==1);t0=p['start_t']
fb=[r for r in rows if r['kind']=='feedback'];cmd=[r for r in rows if r['kind']=='command'];joint='l_shoulder_y_joint';j=fb[0]['name'].index(joint)
plateau=[r for r in fb if t0+.15<r['t']<t0+.7]
summary={'method':'Direct calls to unmodified ArmIkBridgeNode._start_reset and timer-driven _tick_reset / ResetTrajectory. No PICO packets or X presses. Existing controller consumes references; no direct motor publisher.',
'completed_roundtrips':3,'trajectory_duration_s_each_direction':4,'hold_s_after_each_leg':2,'normal_pose':'Saved ID1 normal arm positions; head returns to recorded normal head command. Same controller state throughout six legs; not the 0.8s normal-state transition.',
'production_changes':[],'test_only_artifacts_directory':str(ROOT),'final_robot_state':'com.bxi.basic_actions/normal (verified after test)',
'findings':{'right_wrist_yaw_onset_delay_s':[min(p['onset_delay_s']['r_wrist_z_joint'] for p in phases),max(p['onset_delay_s']['r_wrist_z_joint'] for p in phases)],
'pose3_terminal_max_arm_error_rad':[min(p['max_arm_error_rad'] for p in phases if p['pose_id']==3),max(p['max_arm_error_rad'] for p in phases if p['pose_id']==3)],
'normal_terminal_max_arm_error_rad':[min(p['max_arm_error_rad'] for p in phases if p['pose_id']==1),max(p['max_arm_error_rad'] for p in phases if p['pose_id']==1)],
'arrival_confirmed_count':sum(p['arrival_confirmed'] for p in phases),'required_arrival_tolerance_rad':.03,
'command_repeated_fraction_range':[min(p['command_repeat_fraction'] for p in phases),max(p['command_repeat_fraction'] for p in phases)],
'largest_command_step_rad':max(p['max_command_step_rad'] for p in phases),'ideal_max_20ms_step_rad':.005108607292175294,
'left_shoulder_stationary_evidence':{'cycle':1,'target_id':1,'window_s_after_start':[.15,.7],'position_range_rad':float(np.ptp([r['position'][j] for r in plateau])),'effort_range_Nm':float(np.ptp([r['effort'][j] for r in plateau])),'distinct_effort_values':len(set(r['effort'][j] for r in plateau))}},
'interpretation':['Dominant observed behavior: low-speed stick-slip / directional deadband. Position remains constant while measured effort changes, then moves in bursts. Friction and gravity/load parameters have not been identified separately.','Two independent 50Hz stages repeat some commands and then skip ahead; sample-and-hold adds temporal unevenness.','Linear position trajectory has nonzero endpoint speed changes; motor desired velocity is always zero. These are secondary smoothness limitations, not a sufficient explanation for multi-second no-motion intervals.'],
'validation':{'pytest_passed':40,'offline_simulation_cases':48,'simulation_scope':'Fixed torso, synthetic uncalibrated friction, contacts disabled; no replacement for live tracking measurements'},
'preliminary_runs':['Initial recorder callback signature unsupported by installed rclpy; stopped near trajectory start; artifact harness_callback_aborted*.','First direct trial stopped on test-only 0.5s state-telemetry watchdog; recorded feedback and command gaps stayed below 44ms. Test watchdog changed to 2s; production 0.2s feedback protections untouched.'],
'source_sha256':{name:hashlib.sha256((MOD/name).read_bytes()).hexdigest() for name in ['arm_pose.py','arm_bridge.py','state.py','arm_poses.yaml']}}
(ROOT/'diagnosis.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
fig,axes=plt.subplots(2,1,figsize=(10,6),sharex=True)
f=[r for r in fb if t0-.2<r['t']<t0+4.4];c=[r for r in cmd if t0-.2<r['t']<t0+4.4];ci=c[0]['actuators_name'].index(joint)
axes[0].plot([r['t']-t0 for r in c],[r['pos'][ci] for r in c],label='Command')
axes[0].plot([r['t']-t0 for r in f],[r['position'][j] for r in f],label='Measured')
axes[0].set_ylabel('Position [rad]');axes[0].legend()
axes[1].plot([r['t']-t0 for r in f],[r['effort'][j] for r in f],color='tab:green',label='Measured effort')
axes[1].set_ylabel('Effort [Nm]');axes[1].set_xlabel('Seconds after reset start')
for ax in axes:ax.axvspan(.15,.7,color='red',alpha=.12);ax.grid(alpha=.2)
axes[0].set_title('Left shoulder pitch: position stays still while effort changes (highlighted)')
fig.tight_layout();fig.savefig(ROOT/'stick_slip_evidence.png',dpi=150)
print(json.dumps(summary['findings'],indent=2))
