"""Deterministic deployment logic; no ROS, network, or motor side effects."""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
import uuid
import xml.etree.ElementTree as ET

import numpy as np
import yaml

try:
    from .arm_pose import PoseTarget, ResetTrajectory
    from .gripper_endpoints import load_gripper_endpoints
    from .protocol import JOINT_NAMES, STATE_NAMES, PROTOCOL, PROFILE, finite_vector, request_id, validate_action, validate_controlled_indices
except ImportError:
    from arm_pose import PoseTarget, ResetTrajectory
    from gripper_endpoints import load_gripper_endpoints
    from protocol import JOINT_NAMES, STATE_NAMES, PROTOCOL, PROFILE, finite_vector, request_id, validate_action, validate_controlled_indices

ARM_SUFFIXES = ("shoulder_y_joint", "shoulder_x_joint", "shoulder_z_joint",
                "elbow_y_joint", "wrist_x_joint", "wrist_y_joint", "wrist_z_joint")
ARMS = tuple(f"{side}_{joint}" for side in ("l", "r") for joint in ARM_SUFFIXES)
HEAD = ("head_y_joint", "head_z_joint")
UPPER = ARMS + HEAD
ARM_INDICES = tuple(JOINT_NAMES.index(name) for name in ARMS)
HEAD_INDICES = tuple(JOINT_NAMES.index(name) for name in HEAD)


def vector(values, size, label):
    return finite_vector(values, size, label)


def positive(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be positive and finite")
    return float(value)


class UniqueLoader(yaml.SafeLoader):
    pass


def unique_mapping(loader, node, deep=False):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in result:
            raise ValueError(f"duplicate YAML key: {key}")
        result[key] = loader.construct_object(value_node, deep=deep)
    return result


UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)


def refresh_gripper_endpoints(gripper):
    endpoints = load_gripper_endpoints(gripper["endpoints_file"], gripper["buses"])
    closed, opened = zip(*(endpoints[bus] for bus in gripper["buses"]))
    for low, high in zip(closed, opened):
        if abs(high - low) < 0.01 or max(abs(low), abs(high)) > 12.5:
            raise ValueError("invalid gripper calibration endpoints")
    gripper.update(closed_rad=list(closed), open_rad=list(opened))


def load_config(path):
    path = Path(path)
    cfg = yaml.load(path.read_text(), Loader=UniqueLoader)
    if cfg["schema"] != 1:
        raise ValueError("unsupported deployment schema")
    pose = cfg["poses"][cfg["pose_id"]]
    if set(pose["joints"]) != set(UPPER):
        raise ValueError("selected pose must name exactly 14 arm and 2 head joints")
    cfg["pose"] = vector([pose["joints"][n] for n in UPPER], 16, "pose")
    cfg["gripper_initial"] = vector(pose["grippers"], 2, "grippers")
    if np.any((cfg["gripper_initial"] < 0) | (cfg["gripper_initial"] > 1)):
        raise ValueError("gripper initial fractions must be in [0,1]")
    limits = {j.attrib["name"]: j.find("limit").attrib
              for j in ET.parse(path.parent / "assets/elf3-dof31.urdf").getroot().findall("joint")
              if j.find("limit") is not None}
    cfg["lower"] = vector([float(limits[n]["lower"]) for n in JOINT_NAMES], 31, "lower limits")
    cfg["upper"] = vector([float(limits[n]["upper"]) for n in JOINT_NAMES], 31, "upper limits")
    cfg["velocity_limit"] = np.minimum(
        vector([float(limits[n]["velocity"]) for n in JOINT_NAMES], 31, "velocity limits"), 6.)
    # Preserve the existing collection mode head bounds, mapped by name.
    cfg["lower"][list(HEAD_INDICES)] = np.maximum(cfg["lower"][list(HEAD_INDICES)], [-0.5, -1.0])
    cfg["upper"][list(HEAD_INDICES)] = np.minimum(cfg["upper"][list(HEAD_INDICES)], [0.5, 1.0])
    pose_lower = cfg["lower"][list(ARM_INDICES + HEAD_INDICES)]
    pose_upper = cfg["upper"][list(ARM_INDICES + HEAD_INDICES)]
    if np.any((cfg["pose"] < pose_lower) | (cfg["pose"] > pose_upper)):
        raise ValueError("selected pose exceeds joint limits")
    # Conservative commissioning limits; independent of the model's frame rate.
    cfg.setdefault("motion", {"joint_velocity_rad_s": 1.0,
                              "joint_acceleration_rad_s2": 2.0,
                              "response_s": 0.15})
    for section in ("reset", "control", "motion"):
        for name, value in cfg[section].items():
            positive(value, f"{section}.{name}")
    gripper = cfg["gripper"]
    if gripper["buses"] != [5, 6] or gripper["can_id"] != 1 or gripper["master_id"] != 17:
        raise ValueError("gripper CAN routing differs from ELF3 collection mode")
    refresh_gripper_endpoints(gripper)
    for key in ("kp", "kd", "enable_interval_s"):
        positive(gripper[key], "gripper." + key)
    if gripper["kp"] > 500 or gripper["kd"] > 5:
        raise ValueError("gripper parameters exceed MIT encoding range")
    if cfg["control"]["torque_limit_scale"] > 1:
        raise ValueError("torque_limit_scale must not exceed URDF limits")
    if set(cfg["cameras"]) != {"head", "right", "left"}:
        raise ValueError("head, right and left cameras are required")
    connection = cfg["connection"]
    if not isinstance(connection["bootstrap_host"], str) or not connection["bootstrap_host"]:
        raise ValueError("invalid bootstrap_host")
    if type(connection["bootstrap_port"]) is not int or not 1 <= connection["bootstrap_port"] <= 65535:
        raise ValueError("invalid bootstrap_port")
    if not isinstance(connection["image_size"], list) or len(connection["image_size"]) != 2 or any(type(n) is not int or n <= 0 for n in connection["image_size"]):
        raise ValueError("image_size must be two positive integers")
    positive(connection["heartbeat_interval_s"], "heartbeat_interval_s")
    positive(connection["heartbeat_timeout_s"], "heartbeat_timeout_s")
    key_file = Path(connection["shared_key_file"])
    if not key_file.is_absolute():
        key_file = path.parent / key_file
    connection["shared_key"] = os.environ.get("ELF3_SHARED_KEY", key_file.read_text().strip() if key_file.exists() else "")
    return cfg


def joint_target(desired, lower, upper):
    desired = vector(desired, len(lower), "desired target")
    return np.clip(desired, lower, upper)


def hermite(q0, v0, q1, v1, u, duration):
    q = ((2*u**3 - 3*u**2 + 1)*q0 + (u**3 - 2*u**2 + u)*duration*v0
         + (-2*u**3 + 3*u**2)*q1 + (u**3 - u**2)*duration*v1)
    v = ((6*u**2 - 6*u)*q0/duration + (3*u**2 - 4*u + 1)*v0
         + (-6*u**2 + 6*u)*q1/duration + (3*u**2 - 2*u)*v1)
    return q, v


class ActionTrajectory:
    """Interpolate joint references and hold each gripper setpoint until its next knot."""
    def __init__(self, actions, origin, dt_s, indices):
        self.actions = actions.copy()
        self.origin, self.dt_s = origin, dt_s
        indices = np.asarray(indices)
        self.joint_columns = np.flatnonzero(indices < 31)
        self.gripper_columns = np.flatnonzero(indices >= 31)
        self.joints = indices[self.joint_columns]
        self.grippers = indices[self.gripper_columns] - 31
        self.times = origin + np.arange(len(actions)) * dt_s
        self.joint_actions = actions[:, self.joint_columns]
        with np.errstate(over="raise", divide="raise", invalid="raise"):
            self.slopes = np.zeros_like(self.joint_actions)
            self.slopes[1:-1] = (self.joint_actions[2:] - self.joint_actions[:-2]) / (2*dt_s)
            self.slopes[0] = (self.joint_actions[1] - self.joint_actions[0]) / dt_s
            if not np.isfinite(self.slopes).all():
                raise ValueError("action slopes are nonfinite")

    def sample(self, now):
        i = max(0, self.times.searchsorted(now, side="right") - 1)
        q = self.actions[i].copy()
        v = np.zeros_like(q)
        if self.joints.size and self.origin <= now < self.times[-1]:
            u = (now - self.times[i]) / self.dt_s
            q[self.joint_columns], v[self.joint_columns] = hermite(
                self.joint_actions[i], self.slopes[i], self.joint_actions[i+1],
                self.slopes[i+1], u, self.dt_s)
        return q, v


class MotionFollower:
    """Persistent bounded position/velocity command; never reset on a new chunk.

    Critically damped position tracking with bounded acceleration and velocity.
    Braking-distance bounds reserve enough joint travel to stop. Each substep
    integrates constant acceleration, so position and velocity describe the same
    command trajectory. A scheduler stall does not cause a catch-up jump.
    """
    def __init__(self, position, velocity, lower, upper, vmax, amax, response_s, now):
        self.q, self.v = position.copy(), velocity.copy()
        self.lower, self.upper = lower, upper
        self.vmax, self.amax = vmax, amax
        self.omega = 2. / response_s
        self.last_time = now

    def sample(self, now, desired):
        elapsed = max(now - self.last_time, 0.)
        if elapsed > .1:
            elapsed = .02  # Resume one control tick after a long scheduler stall.
        if now <= self.last_time:
            return self.q.copy(), self.v.copy()
        self.last_time = now
        desired = np.clip(desired, self.lower, self.upper)
        steps = max(1, math.ceil(elapsed / .005 - 1e-9))
        dt = elapsed / steps
        for _ in range(steps):
            error = desired - self.q
            tracking_v = np.sign(error) * np.minimum(
                .5*self.omega*np.abs(error), np.sqrt(2*self.amax*np.abs(error)))
            tracking_v = np.clip(tracking_v, -self.vmax, self.vmax)
            acceleration = 2*self.omega * (tracking_v-self.v)
            acceleration = np.clip(acceleration, -self.amax, self.amax)
            speed_bound = np.maximum(self.vmax, np.abs(self.v)-self.amax*dt)
            next_v = np.clip(self.v + dt*acceleration, -speed_bound, speed_bound)
            # q_next + v_next**2/(2*a) <= upper (and symmetric lower bound).
            half_ad = .5*self.amax*dt
            upper_v = -half_ad + np.sqrt(np.maximum(0., half_ad**2 +
                      2*self.amax*(self.upper-self.q-.5*dt*self.v)))
            lower_v = half_ad - np.sqrt(np.maximum(0., half_ad**2 +
                      2*self.amax*(self.q-self.lower+.5*dt*self.v)))
            next_v = np.clip(next_v, lower_v, upper_v)
            self.q += .5*dt*(self.v+next_v)
            self.v = next_v
        return self.q.copy(), self.v.copy()


class DeploymentEngine:
    def __init__(self, cfg):
        self.cfg = cfg
        self.phase = "inactive"
        self.reason = ""
        self.session = uuid.uuid4().hex
        self.connection_id = None
        self.target = np.zeros(31)
        self.target_velocity = np.zeros(31)
        self.gripper_target = None
        self.controlled_indices = ()
        self.block = None
        self.follower = None
        self.reset_trajectory = None
        self.ready_at = math.inf
        self.last_tick = 0.
        self.last_command = None
        self.last_action_request_id = None
        self.first_action_request_id = None
        self.first_action_mono = None
        self.last_command_request_id = 0
        self.last_command_bytes = None
        self.observation = None
        self.last_observation_request_id = 0
        self.last_observation_sample_mono = -math.inf
        self.last_consumed_action_id = 0
        self.pending_ping = {}
        self.last_pong_at = 0.

    @property
    def active(self):
        return self.connection_id is not None

    def _revoke(self):
        self.session = uuid.uuid4().hex
        self.block = None
        self.follower = None
        self.observation = None
        self.last_observation_sample_mono = -math.inf
        self.last_action_request_id = None
        self.first_action_request_id = None
        self.first_action_mono = None
        self.ready_at = math.inf
        self.target_velocity.fill(0.)

    def begin(self, now, command):
        self.target = joint_target(command, self.cfg["lower"], self.cfg["upper"])
        self._revoke()
        self.connection_id = None
        self.pending_ping = {}
        self.last_command_request_id = 0
        self.last_command_bytes = None
        self.last_command = None
        self.last_observation_request_id = 0
        self.last_consumed_action_id = 0
        self.last_action_request_id = None
        self.first_action_request_id = None
        self.first_action_mono = None
        self.controlled_indices = ()
        self.reset_trajectory = None
        self.gripper_target = None
        self.phase = "waiting_feedback"
        self.reason = "waiting for gripper and joint feedback"
        self.entered_at = self.last_tick = now
        self.reset_gripper_start = None

    def connect(self, connection_id, now):
        if not isinstance(connection_id, str) or not connection_id or self.phase in ("inactive", "exiting"):
            return False
        if self.connection_id is not None:
            return False
        self._revoke()
        self.connection_id = connection_id
        self.last_command_request_id = 0
        self.last_command_bytes = None
        self.last_command = None
        self.last_observation_request_id = 0
        self.last_consumed_action_id = 0
        self.pending_ping = {}
        self.last_pong_at = now
        if self.phase == "running":
            self.phase = "holding"
            self.reason = "control reconnected; holding command"
        return True

    def disconnect(self, now):
        if self.connection_id is None:
            return
        self.connection_id = None
        self._revoke()
        self.pending_ping = {}
        if self.phase not in ("inactive", "exiting", "waiting_feedback", "resetting", "fault"):
            self.phase = "holding"
            self.reason = "control disconnected; holding command"

    def _hold(self, reason):
        self._revoke()
        if self.phase not in ("waiting_feedback", "resetting"):
            self.phase = "holding"
            self.reason = reason

    def fault(self, reason):
        if self.phase not in ("inactive", "exiting", "fault"):
            self._revoke()
            self.phase = "fault"
            self.reason = str(reason)

    def exit(self):
        self._revoke()
        self.connection_id = None
        self.pending_ping = {}
        self.last_command = None
        self.phase = "exiting"
        self.reason = ""
        self.controlled_indices = ()

    def _ack(self, request, ok, reason=""):
        ack = {"type": "ack", "request_id": request, "ok": bool(ok), "session_id": self.session}
        if reason:
            ack["reason"] = reason
        return ack

    def handle_command(self, packet, now):
        rid = packet.get("request_id")
        try:
            request_id(rid)
        except ValueError:
            return self._ack(rid, False, "invalid_request_id")
        if self.connection_id is None:
            return self._ack(rid, False, "not_connected")
        serialized = json.dumps(packet, sort_keys=True, separators=(",", ":"), default=str)
        if rid == self.last_command_request_id:
            return dict(self.last_command) if serialized == self.last_command_bytes else self._ack(rid, False, "request_id_conflict")
        if rid < self.last_command_request_id:
            return self._ack(rid, False, "stale_request_id")
        kind = packet.get("type")
        if kind == "stop":
            self._hold("stopped; holding command")
            ack = self._ack(rid, True)
        elif kind == "start":
            if packet.get("session_id") != self.session:
                ack = self._ack(rid, False, "stale_session")
            elif self.phase not in ("ready", "holding"):
                ack = self._ack(rid, False, "not_ready")
            elif self.gripper_target is None:
                ack = self._ack(rid, False, "missing_gripper_feedback")
            else:
                try:
                    indices = validate_controlled_indices(packet.get("controlled_indices"))
                except ValueError as exc:
                    ack = self._ack(rid, False, str(exc))
                else:
                    self.controlled_indices = indices
                    self.block = None
                    self.follower = None
                    self.observation = None
                    self.last_observation_sample_mono = -math.inf
                    self.ready_at = now
                    self.phase = "running"
                    self.reason = ""
                    ack = self._ack(rid, True)
        elif kind == "reset":
            if packet.get("session_id") != self.session:
                ack = self._ack(rid, False, "stale_session")
            elif packet.get("pose_id", self.cfg["pose_id"]) != self.cfg["pose_id"]:
                ack = self._ack(rid, False, "unsupported_pose_id")
            elif self.phase == "resetting":
                ack = self._ack(rid, False, "already_resetting")
            elif self.phase not in ("ready", "holding", "running"):
                ack = self._ack(rid, False, "not_ready")
            elif self.gripper_target is None:
                ack = self._ack(rid, False, "missing_gripper_feedback")
            else:
                self._revoke()
                self.controlled_indices = ()
                self._start_reset(now, self.gripper_target)
                ack = self._ack(rid, True)
        else:
            ack = self._ack(rid, False, "unknown_command")
        self.last_command_request_id = rid
        self.last_command_bytes = serialized
        self.last_command = dict(ack)
        return ack

    def _start_reset(self, now, grippers):
        self.reset_at = now
        self.duration = self.cfg["reset"]["duration_s"]
        upper_start = self.target[list(ARM_INDICES + HEAD_INDICES)]
        self.reset_trajectory = ResetTrajectory(
            upper_start[:14],
            PoseTarget(self.cfg["pose_id"], self.duration, self.cfg["pose"][:14], self.cfg["pose"][14:]),
            now, self.cfg["velocity_limit"][list(ARM_INDICES)], head_start=upper_start[14:])
        self.gripper_start = vector(grippers, 2, "gripper feedback")
        self.gripper_target = self.gripper_start.copy()
        self.phase = "resetting"
        self.reason = "resetting to local default pose"

    def register_observation(self, session_id, request, sample_mono):
        try:
            request_id(request)
            sample = float(sample_mono)
        except (ValueError, TypeError):
            return False
        if (self.phase != "running" or session_id != self.session or
                not math.isfinite(sample) or sample < self.ready_at or
                request <= self.last_observation_request_id or
                sample <= self.last_observation_sample_mono or self.observation is not None):
            return False
        self.observation = (request, sample)
        self.last_observation_request_id = request
        self.last_observation_sample_mono = sample
        return True

    def accept(self, packet, now):
        rid = packet.get("request_id")
        if self.phase != "running" or packet.get("session_id") != self.session:
            return self._ack(rid, False, "stale_session")
        if self.observation is None or rid != self.observation[0] or rid <= self.last_consumed_action_id:
            return self._ack(rid, False, "unknown_observation")
        try:
            actions = validate_action(packet, self.controlled_indices)
        except ValueError as exc:
            self.observation = None
            self.last_consumed_action_id = rid
            return self._ack(rid, False, str(exc))
        sequential = packet.get("playback_mode") == "sequential"
        if sequential and self.block is not None and now < self.block.origin + len(self.block.actions)*self.block.dt_s:
            return self._ack(rid, False, "action_block_busy")
        origin = now if sequential else self.observation[1]
        horizon = origin + (len(actions)-1)*packet["dt_s"]
        if not math.isfinite(horizon):
            self.observation = None
            self.last_consumed_action_id = rid
            return self._ack(rid, False, "action_horizon_nonfinite")
        if now >= horizon:
            self.observation = None
            self.last_consumed_action_id = rid
            return self._ack(rid, False, "action_expired")
        # The robot held still while waiting for the first chunk. No steps ran.
        if self.block is None:
            origin = now
        try:
            candidate = ActionTrajectory(actions, origin, packet["dt_s"], self.controlled_indices)
        except (ValueError, FloatingPointError, OverflowError):
            self.observation = None
            self.last_consumed_action_id = rid
            return self._ack(rid, False, "action_numeric_overflow")
        joints = candidate.joints
        if joints.size and self.follower is None:
            motion = self.cfg["motion"]
            lower, upper = self.cfg["lower"][joints], self.cfg["upper"][joints]
            position = np.clip(self.target[joints], lower, upper)
            velocity = np.where(position == self.target[joints], self.target_velocity[joints], 0.)
            vmax = np.minimum(self.cfg["velocity_limit"][joints], motion["joint_velocity_rad_s"])
            self.follower = MotionFollower(position, velocity, lower, upper, vmax,
                                           motion["joint_acceleration_rad_s2"], motion["response_s"], now)
        self.block = candidate
        self.observation = None
        self.last_consumed_action_id = rid
        self.last_action_request_id = rid
        self.first_action_request_id = rid
        self.first_action_mono = None
        self.reason = ""
        return self._ack(rid, True)

    def note_ping_sent(self, request, now):
        try:
            request_id(request)
        except ValueError:
            return False
        if not self.active:
            return False
        timeout = self.cfg["connection"]["heartbeat_timeout_s"]
        self.pending_ping = {rid: sent for rid, sent in self.pending_ping.items() if now - sent <= timeout}
        self.pending_ping[request] = now
        return True

    def note_pong(self, request, now):
        if not self.active or request not in self.pending_ping:
            return False
        sent = self.pending_ping.pop(request)
        if now < sent or now - sent > self.cfg["connection"]["heartbeat_timeout_s"] or sent <= self.last_pong_at:
            return False
        self.last_pong_at = sent
        return True

    def tick(self, now, position, velocity, grippers):
        if self.active and now - self.last_pong_at > self.cfg["connection"]["heartbeat_timeout_s"]:
            self.disconnect(now)
            self.reason = "heartbeat timeout; holding command"
        self.target_velocity.fill(0.)
        if self.phase in ("inactive", "exiting", "fault", "holding", "ready"):
            return self.target
        position = vector(position, 31, "joint feedback")
        vector(velocity, 31, "joint velocity")
        if now <= self.last_tick:
            return self.target
        self.last_tick = now
        if grippers is None:
            return self.target
        grippers = vector(grippers, 2, "gripper feedback")
        if self.phase == "waiting_feedback":
            self._start_reset(now, grippers)
        if self.phase == "resetting":
            progress = min(1., (now-self.reset_at)/self.duration)
            arm, arm_velocity, _ = self.reset_trajectory.sample_state(now)
            head, head_velocity = self.reset_trajectory.sample_head(now)
            desired = self.target.copy()
            desired[list(ARM_INDICES)] = arm
            desired[list(HEAD_INDICES)] = head
            self.target = joint_target(desired, self.cfg["lower"], self.cfg["upper"])
            self.target_velocity[list(ARM_INDICES)] = arm_velocity
            self.target_velocity[list(HEAD_INDICES)] = head_velocity
            self.gripper_target = self.gripper_start + progress*(self.cfg["gripper_initial"]-self.gripper_start)
            if progress >= 1:
                self.phase = "ready"
                self.reason = "reset complete; holding pose until explicit start"
        elif self.phase == "running" and self.block is not None:
            try:
                with np.errstate(over="raise", divide="raise", invalid="raise"):
                    q, v = self.block.sample(now)
                if not np.isfinite(q).all() or not np.isfinite(v).all():
                    raise ValueError("trajectory sample is nonfinite")
            except (ValueError, FloatingPointError, OverflowError):
                self.fault("trajectory sample is nonfinite")
                return self.target
            block = self.block
            if self.follower is not None:
                joint_q, joint_v = self.follower.sample(now, q[block.joint_columns])
                bounded = np.clip(joint_q, self.cfg["lower"][block.joints], self.cfg["upper"][block.joints])
                self.target[block.joints] = bounded
                self.target_velocity[block.joints] = np.where(bounded == joint_q, joint_v, 0.)
            self.gripper_target[block.grippers] = np.clip(q[block.gripper_columns], 0., 1.)
            if self.first_action_mono is None:
                self.first_action_mono = now
        return self.target

    def status(self):
        return {"phase": self.phase, "session_id": self.session, "reason": self.reason,
                "block_origin": self.block.origin if self.block is not None else None,
                "ready_at": self.ready_at if math.isfinite(self.ready_at) else None,
                "active": self.active, "last_command": self.last_command,
                "last_action_request_id": self.last_action_request_id,
                "first_action_request_id": self.first_action_request_id,
                "first_action_mono": self.first_action_mono}
