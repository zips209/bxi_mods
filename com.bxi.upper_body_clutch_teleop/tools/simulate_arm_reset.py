#!/usr/bin/env python3
"""Offline MuJoCo reset comparison. No ROS nodes, sockets or motor publishing.

Use the deployed ELF3 inertias/actuators and teleop gravity code. Fix the torso
and non-arm joints in memory, disable contacts, and hold references at 50 Hz.
Injected friction is a sensitivity sweep, NOT identified hardware friction.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

import mujoco
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parents[1]
sys.path.insert(0, str(ROOT))
from arm_pose import ARM_JOINTS, HEAD_JOINTS, PoseTarget, ResetTrajectory, joint_limits, load_target, read_config, reset_progress
from gravity import ARM_EFFORT_LIMITS, ArmGravityModel

MODEL = WORKSPACE / "bxi_rl_controller_ros2_example/share/bxi_example_py_elf3/data/mujoco_simulation/elf3.xml"
PARAMS = WORKSPACE / "bxi_rl_controller_ros2_example/lib/python3.10/site-packages/bxi_example_py_elf3/policies/joints.py"


def load_model(friction, include_head=False):
    tree = ET.parse(MODEL)
    root = tree.getroot()
    root.find("compiler").set("meshdir", str(MODEL.parent / "meshes"))
    # Keep original arm masses, inertias, axes, gear ratios and torque limits.
    movable = (*ARM_JOINTS, *HEAD_JOINTS) if include_head else ARM_JOINTS
    for parent in root.iter():
        for child in list(parent):
            if child.tag == "include" or (
                child.tag in ("joint", "motor") and child.get("name") not in movable
            ):
                parent.remove(child)
    model = mujoco.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))
    model.opt.timestep = .002
    model.opt.disableflags |= int(mujoco.mjtDisableBit.mjDSBL_CONTACT)
    model.dof_frictionloss[:] = friction
    return model


def gains():
    for node in ast.walk(ast.parse(PARAMS.read_text())):
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "ELF3_ISAAC_PARAMETERS" for t in node.targets
        ):
            rows = ast.literal_eval(node.value.args[1])
            mapping = {row[0]: row for row in rows}
            return tuple(np.array([mapping[n][i] for n in ARM_JOINTS]) for i in (2, 3))
    raise ValueError("ELF3 joint gains not found")


def sample(kind, start, goal, t, duration):
    u = np.clip(t / duration, 0., 1.)
    if kind.startswith("linear"):
        s, ds = u, 1.
    elif kind.startswith("cubic"):
        s, ds = u*u*(3-2*u), 6*u*(1-u)
    else:
        s, ds = u**3*(10-15*u+6*u*u), 30*u*u*(1-u)**2
    q = start + (goal-start)*s
    dq = (goal-start)*ds/duration if kind.endswith("velocity") else np.zeros(14)
    return q, dq


def simulate(model, kp, kd, start, measured, goal, duration, kind, timing, head_goal=None):
    data = mujoco.MjData(model)
    jids = [model.joint(n).id for n in ARM_JOINTS]
    qi, vi = model.jnt_qposadr[jids], model.jnt_dofadr[jids]
    ai = [model.actuator(n).id for n in ARM_JOINTS]
    data.qpos[qi] = measured
    head_rows = []
    if head_goal is not None:
        hj = [model.joint(n).id for n in HEAD_JOINTS]
        hq, hv = model.jnt_qposadr[hj], model.jnt_dofadr[hj]
        ha = [model.actuator(n).id for n in HEAD_JOINTS]
        head_start = np.array([.25, -.4])
        head_ref = head_start.copy()
        data.qpos[hq] = head_start - .04
    mujoco.mj_forward(model, data)
    gravity = ArmGravityModel()
    tau = np.zeros(14)
    limit = np.tile(ARM_EFFORT_LIMITS, 2)*.8
    trajectory = (ResetTrajectory(start, PoseTarget(0, duration, goal, head_goal),
                                  0., np.ones(14)*6,
                                  head_start=head_start if head_goal is not None else None)
                  if kind == "deployed" else None)
    # Separate bridge/control phase and deterministic +/-6 ms bridge jitter.
    rng = np.random.default_rng(23)
    bridge_times = np.arange(0., duration+2.1, .02)
    if timing == "jitter":
        bridge_times[1:] += rng.uniform(-.006, .006, len(bridge_times)-1)
    next_control, bridge_index = 0., 0
    produced_index = -1
    bridge_samples = []
    qref, vref = start.copy(), np.zeros(14)
    rows = []
    for step in range(round((duration+2.)/model.opt.timestep)+1):
        t = step*model.opt.timestep
        if kind == "deployed":
            # Hold bridge-generated commands across repeated main-loop reads.
            while (produced_index+1 < len(bridge_times)
                   and bridge_times[produced_index+1] <= t+1e-10):
                produced_index += 1
                command, _ = trajectory.sample(bridge_times[produced_index])
                previous = bridge_samples[-1] if bridge_samples else start
                if np.max(np.abs(command-previous)) > .12+1e-6:
                    raise ValueError("deployed reset exceeds bridge step guard")
                bridge_samples.append(command)
        if t + 1e-10 >= next_control:
            # A 6 ms transport delay; newest available bridge sample wins.
            while (bridge_index+1 < len(bridge_times)
                   and bridge_times[bridge_index+1]+.006 <= t+1e-10):
                bridge_index += 1
            bt = bridge_times[bridge_index]
            if kind == "deployed":
                qref, vref, _ = trajectory.sample_state(t)
            else:
                qref, vref = sample(kind, start, goal, bt, duration)
            if head_goal is not None:
                u = float(np.clip(bt/duration, 0., 1.)) if t >= .006 else 0.
                du = 0.
                if kind == "deployed":
                    head_ref, head_vref = trajectory.sample_head(t)
                else:
                    head_ref = (1.-u)*head_start + u*head_goal
                    head_vref = du * (head_goal-head_start)
            gravity.compute(data.qpos[qi], np.array([0., 0., -9.80665]), tau)
            np.clip(tau, -limit, limit, out=tau)
            next_control += .02
        # Simulated motor PD runs at the physics rate, holding host references.
        data.ctrl[ai] = kp*(qref-data.qpos[qi]) + kd*(vref-data.qvel[vi]) + tau
        if head_goal is not None:
            data.ctrl[ha] = 16.747*(head_ref-data.qpos[hq]) + 1.066*(head_vref-data.qvel[hv])
            head_rows.append(np.r_[head_ref, data.qpos[hq], data.qvel[hv], data.ctrl[ha]])
        rows.append(np.r_[t, qref, vref, data.qpos[qi], data.qvel[vi], data.ctrl[ai]])
        mujoco.mj_step(model, data)
    trace = np.asarray(rows)
    if not np.isfinite(trace).all():
        raise ValueError("nonfinite simulation output")
    t, qr, vr, q, v, torque = (trace[:,0], trace[:,1:15], trace[:,15:29],
                               trace[:,29:43], trace[:,43:57], trace[:,57:71])
    motion = (t >= .1) & (t <= duration)
    acceleration = np.diff(v, axis=0)/model.opt.timestep
    terminal = t >= duration+1.5
    ctrl_limit = model.actuator_ctrlrange[ai, 1]
    metrics = {
        "initial_command_jump_rad": float(np.max(np.abs(qr[0]-start))),
        "tracking_rmse_rad": float(np.sqrt(np.mean((q[motion]-qr[motion])**2))),
        "peak_velocity_rad_s": float(np.max(np.abs(v))),
        "acceleration_rms_rad_s2": float(np.sqrt(np.mean(acceleration[motion[1:]]**2))),
        "peak_acceleration_rad_s2": float(np.max(np.abs(acceleration[motion[1:]]))),
        "terminal_max_error_rad": float(np.max(np.abs(q[terminal]-goal))),
        "terminal_max_speed_rad_s": float(np.max(np.abs(v[terminal]))),
        "peak_torque_Nm": float(np.max(np.abs(torque))),
        "saturated_fraction": float(np.mean(np.abs(torque)>ctrl_limit)),
        "joint_limit_excess_rad": float(max(0., np.max(model.jnt_range[jids,0]-q),
                                             np.max(q-model.jnt_range[jids,1]))),
    }
    if head_goal is not None:
        h = np.asarray(head_rows)
        if not np.isfinite(h).all():
            raise ValueError("nonfinite head simulation")
        metrics.update(
            head_initial_command_jump_rad=float(np.max(np.abs(h[0,:2]-head_start))),
            head_terminal_max_error_rad=float(np.max(np.abs(h[terminal,2:4]-head_goal))),
            head_terminal_max_speed_rad_s=float(np.max(np.abs(h[terminal,4:6]))),
            head_joint_limit_excess_rad=float(max(0.,np.max(model.jnt_range[hj,0]-h[:,2:4]),
                                                  np.max(h[:,2:4]-model.jnt_range[hj,1]))),
            head_saturated_fraction=float(np.mean(np.abs(h[:,6:8])>model.actuator_ctrlrange[ha,1])),
        )
        trace = np.column_stack((trace,h))
    return metrics, trace


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--recorded-start", type=Path)
    parser.add_argument("--include-deployed", action="store_true")
    parser.add_argument("--only-deployed", action="store_true")
    parser.add_argument("--include-head", action="store_true")
    parser.add_argument("--baseline-duration", type=float, default=4.)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    target = load_target(ROOT / "arm_poses.yaml")
    if args.include_head and (not args.only_deployed or target.head_positions is None):
        parser.error("--include-head requires --only-deployed and a saved head pose")
    config = read_config(ROOT / "arm_poses.yaml")
    starts = {f"saved_pose_{i}": np.array([p["joints"][n] for n in ARM_JOINTS])
              for i, p in config["poses"].items() if i != target.pose_id}
    low, high, _ = joint_limits()
    rng = np.random.default_rng(103)
    for i in range(3):
        starts[f"offset_{i}"] = np.clip(target.positions+rng.uniform(-.5,.5,14), low+.05, high-.05)
    recorded = json.loads(args.recorded_start.read_text()) if args.recorded_start else None
    if recorded:
        starts["recorded"] = np.array(recorded["command"])
    kp, kd = gains()
    kinds = ["cubic_zero", "quintic_zero", "cubic_velocity", "quintic_velocity",
             "cubic_slow_velocity", "quintic_slow_velocity", "quintic_gentle_velocity",
             "cubic_gentle_zero", "quintic_gentle_zero"]
    if args.include_deployed:
        kinds.append("deployed")
    if args.only_deployed:
        kinds = ["deployed"]
    results, selected_traces = [], {}
    for friction in (0., .2, .6):
        model = load_model(friction, args.include_head)
        for name, start in starts.items():
            measured = np.array(recorded["measured"]) if name == "recorded" else start
            for timing in ("regular", "jitter"):
                for kind in kinds:
                    scale = 1.5 if "gentle" in kind else 1.25 if "slow" in kind else 1.
                    duration = target.duration if kind == "deployed" else args.baseline_duration*scale
                    metrics, trace = simulate(model,kp,kd,start,measured,target.positions,
                                              duration,kind,timing,
                                              target.head_positions if args.include_head else None)
                    results.append(dict(start=name,friction_Nm=friction,timing=timing,kind=kind,duration_s=duration,**metrics))
                    if name == "recorded" and friction == .2 and timing == "jitter":
                        selected_traces[kind] = trace
        print(f"friction={friction}: completed {len(results)} cases", flush=True)
    summary = {}
    for kind in kinds:
        rows = [r for r in results if r["kind"]==kind]
        summary[kind] = {key: float(np.mean([r[key] for r in rows])) for key in (
            "tracking_rmse_rad", "acceleration_rms_rad_s2", "peak_acceleration_rad_s2", "terminal_max_error_rad")}
        summary[kind]["worst_limit_excess_rad"] = max(r["joint_limit_excess_rad"] for r in rows)
        summary[kind]["worst_saturated_fraction"] = max(r["saturated_fraction"] for r in rows)
    report = dict(mujoco=mujoco.__version__, model=str(MODEL),
                  model_sha256=hashlib.sha256(MODEL.read_bytes()).hexdigest(),
                  duration_s=target.duration, kp=kp.tolist(), kd=kd.tolist(),
                  include_head=args.include_head,
                  metric_windows={"tracking_and_acceleration": "0.1 s through trajectory end; excludes initialization transient",
                                  "terminal": "1.5 s through 2 s after trajectory end",
                                  "velocity_torque_and_limits": "entire simulation"},
                  assumptions=["fixed torso, waist, legs; head moves only with --include-head", "contacts disabled; not collision validation",
                               "zero initial joint velocities, including recorded-position scenario",
                               "deployed: analytic references in 50 Hz control loop; other modes: asynchronous 50 Hz bridge; 500 Hz simulated motor PD", "production gravity compensation",
                               "synthetic uncalibrated joint friction", "no walking/balance or hardware validation"],
                  recorded_start=recorded, summary=summary, cases=results)
    (args.output/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    np.savez_compressed(args.output/"traces.npz",**selected_traces)
    if selected_traces:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, axes = plt.subplots(2,2,figsize=(12,7))
        for col, j in enumerate((9,12)):
            for kind in (list(selected_traces) if args.only_deployed else
                         ["cubic_zero", "cubic_gentle_zero", "quintic_gentle_velocity"]):
                trace = selected_traces[kind]
                axes[0,col].plot(trace[:,0],trace[:,29+j],label=kind)
                axes[1,col].plot(trace[:,0],trace[:,43+j],label=kind)
            axes[0,col].set_title(ARM_JOINTS[j])
            axes[0,col].set_ylabel("Measured position (rad)")
            axes[1,col].set_ylabel("Measured velocity (rad/s)")
        for ax in axes.flat:
            ax.grid(alpha=.3)
            ax.set_xlabel("Time (s)")
            ax.legend(fontsize=8)
        fig.suptitle("ELF3 fixed-base simulation; synthetic 0.2 Nm friction + timing jitter")
        fig.tight_layout()
        fig.savefig(args.output/"comparison.png",dpi=150)
    print(json.dumps(summary,indent=2))


if __name__ == "__main__":
    main()
