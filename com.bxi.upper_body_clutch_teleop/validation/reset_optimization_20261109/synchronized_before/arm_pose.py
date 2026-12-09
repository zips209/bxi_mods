#!/usr/bin/env python3
"""Read-only arm pose capture, YAML storage and fixed-duration reset trajectory."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from functools import lru_cache
import math
import os
from pathlib import Path
import tempfile
import time
import xml.etree.ElementTree as ET

import numpy as np
import yaml

try:
    from .gravity import ARM_JOINTS
except ImportError:
    from gravity import ARM_JOINTS


ROOT = Path(__file__).resolve().parent
DEFAULT_CONFIG = ROOT / "arm_poses.yaml"
RESET_FRAME_ID = "pico_clutch/arm_pose_reset"
FEEDBACK_TIMEOUT_S = 0.2
HEAD_JOINTS = ("head_y_joint", "head_z_joint")


class _UniqueLoader(yaml.SafeLoader):
    pass


def _unique_mapping(loader, node):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node)
        if key in result:
            raise ValueError(f"YAML contains duplicate key: {key}")
        result[key] = loader.construct_object(value_node)
    return result


_UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _unique_mapping)


def _pose_id(value: object) -> int:
    if type(value) is not int or value < 0:
        raise ValueError("pose ID must be a non-negative integer")
    return value


def read_config(path: Path) -> dict:
    with path.open(encoding="utf-8") as stream:
        config = yaml.load(stream, Loader=_UniqueLoader)
    if not isinstance(config, dict) or not isinstance(config.get("poses"), dict):
        raise ValueError("YAML must contain a poses mapping")
    _pose_id(config.get("pose_id"))
    for key in config["poses"]:
        _pose_id(key)
    duration = config.get("reset_duration_s")
    if isinstance(duration, bool) or not isinstance(duration, (int, float)):
        raise ValueError("reset_duration_s must be a positive finite number")
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("reset_duration_s must be a positive finite number")
    return config


@lru_cache(maxsize=1)
def joint_limits() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    joints = {joint.attrib["name"]: joint for joint in ET.parse(
        ROOT / "assets/elf3-dof31.urdf"
    ).getroot().findall("joint")}
    limits = [joints[name].find("limit").attrib for name in ARM_JOINTS]
    return tuple(np.array([float(item[key]) for item in limits])
                 for key in ("lower", "upper", "velocity"))


def joint_positions(names, positions) -> np.ndarray:
    if len(names) != len(positions) or len(set(names)) != len(names):
        raise ValueError("joint feedback has mismatched or duplicate names")
    by_name = dict(zip(names, positions))
    if not set(ARM_JOINTS).issubset(by_name):
        raise ValueError("joint feedback must contain all 14 arm joints")
    values = [by_name[name] for name in ARM_JOINTS]
    if any(isinstance(value, (bool, str)) for value in values):
        raise ValueError("joint angles must be numeric radians")
    q = np.asarray(values, dtype=np.float64)
    if q.shape != (14,) or not np.isfinite(q).all():
        raise ValueError("joint angles must be 14 finite numbers")
    lower, upper, _ = joint_limits()
    if np.any(q < lower) or np.any(q > upper):
        raise ValueError("arm pose exceeds ELF3 URDF joint limits")
    return q


def head_positions(names, positions) -> np.ndarray:
    if len(names) != len(positions) or len(set(names)) != len(names):
        raise ValueError("head feedback has mismatched or duplicate names")
    by_name = dict(zip(names, positions))
    if not set(HEAD_JOINTS).issubset(by_name):
        raise ValueError("head feedback must contain pitch and yaw joints")
    values = [by_name[name] for name in HEAD_JOINTS]
    if any(isinstance(value, (bool, str)) for value in values):
        raise ValueError("head angles must be numeric radians")
    q = np.asarray(values, dtype=np.float64)
    if q.shape != (2,) or not np.isfinite(q).all():
        raise ValueError("head angles must be two finite numbers")
    if np.any(np.abs(q) > np.array([0.785, 1.57])):
        raise ValueError("head pose exceeds ELF3 URDF joint limits")
    return q


@dataclass(frozen=True)
class PoseTarget:
    pose_id: int
    duration: float
    positions: np.ndarray
    head_positions: np.ndarray | None = None


def load_target(path: Path = DEFAULT_CONFIG) -> PoseTarget:
    config = read_config(path)
    selected = config["pose_id"]
    pose = config["poses"].get(selected)
    if not isinstance(pose, dict) or not isinstance(pose.get("joints"), dict):
        raise ValueError(f"pose ID {selected} does not exist or has no joints")
    joints = pose["joints"]
    if set(joints) != set(ARM_JOINTS):
        raise ValueError(f"pose ID {selected} must contain exactly the 14 arm joint names")
    head = None
    if "head_joints" in pose:
        head_joints = pose["head_joints"]
        if not isinstance(head_joints, dict) or set(head_joints) != set(HEAD_JOINTS):
            raise ValueError(f"pose ID {selected} must contain exactly two head joint names")
        head = head_positions(list(head_joints), list(head_joints.values()))
    return PoseTarget(selected, float(config["reset_duration_s"]),
                      joint_positions(list(joints), list(joints.values())), head)


def save_pose(path: Path, pose_id: int, names, positions) -> None:
    pose_id = _pose_id(pose_id)
    q = joint_positions(names, positions)
    config = read_config(path) if path.exists() else {
        "pose_id": pose_id, "reset_duration_s": 3.0, "poses": {},
    }
    config["poses"].setdefault(pose_id, {})["joints"] = {
        name: float(value) for name, value in zip(ARM_JOINTS, q)
    }
    _write_config(path, config)


def save_head_pose(path: Path, pose_id: int, names, positions) -> None:
    pose_id = _pose_id(pose_id)
    q = head_positions(names, positions)
    config = read_config(path)
    pose = config["poses"].get(pose_id)
    if not isinstance(pose, dict) or not isinstance(pose.get("joints"), dict):
        raise ValueError(f"pose ID {pose_id} has no saved arm pose")
    joint_positions(list(pose["joints"]), list(pose["joints"].values()))
    pose["head_joints"] = {name: float(value) for name, value in zip(HEAD_JOINTS, q)}
    _write_config(path, config)


def _write_config(path: Path, config: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # Replace only after a complete successful write, preserving other pose IDs.
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8",
                                         dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            yaml.safe_dump(config, stream, sort_keys=False, allow_unicode=True)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temporary, path.stat().st_mode & 0o777 if path.exists() else 0o644)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def reset_progress(elapsed: float, duration: float) -> tuple[float, float]:
    """Position/velocity scale with short, acceleration-continuous ramps.

    Integrating a smoothstep velocity ramp preserves a long constant-speed
    middle section. Unlike a full-duration quintic, small moves do not spend
    most of their duration creeping near zero reference velocity.
    """
    if elapsed <= 0.0:
        return 0.0, 0.0
    if elapsed >= duration:
        return 1.0, 0.0
    ramp = min(0.3, duration / 4.0)
    speed = 1.0 / (duration - ramp)
    if elapsed < ramp:
        u = elapsed / ramp
        return speed * ramp * (u**3 - 0.5 * u**4), speed * u*u*(3.0 - 2.0*u)
    if elapsed > duration - ramp:
        u = (duration - elapsed) / ramp
        return 1.0 - speed * ramp * (u**3 - 0.5 * u**4), speed * u*u*(3.0 - 2.0*u)
    return speed * (elapsed - 0.5 * ramp), speed


class ResetTrajectory:
    """Fixed-command-start reset, sampled by the executing control loop."""

    def __init__(self, start, target: PoseTarget, started_at: float,
                 velocity_limit: np.ndarray) -> None:
        self.start = joint_positions(ARM_JOINTS, start)
        self.target = target
        self.started_at = started_at
        ramp = min(0.3, target.duration / 4.0)
        peak_speed = np.abs(target.positions - self.start) / (target.duration - ramp)
        if np.any(peak_speed > velocity_limit):
            raise ValueError("reset_duration_s is too short for the configured joint speed limit")

    def sample(self, now: float) -> tuple[np.ndarray, bool]:
        command, _, complete = self.sample_state(now)
        return command, complete

    def sample_state(self, now: float) -> tuple[np.ndarray, np.ndarray, bool]:
        elapsed = now - self.started_at
        u, du = reset_progress(elapsed, self.target.duration)
        delta = self.target.positions - self.start
        return (self.start + u * delta, du * delta, elapsed >= self.target.duration)


def capture_pose(topic: str, timeout: float) -> tuple[list[str], list[float]]:
    return _capture_positions(topic, timeout, head_only=False)


def capture_head_pose(topic: str, timeout: float) -> tuple[list[str], list[float]]:
    return _capture_positions(topic, timeout, head_only=True)


def _capture_positions(topic: str, timeout: float, *, head_only: bool):
    # Import ROS only for live capture; YAML handling/tests do not require ROS.
    import rclpy
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import JointState
    from communication.msg import ActuatorStates

    names = HEAD_JOINTS if head_only else ARM_JOINTS
    validator = head_positions if head_only else joint_positions
    message_type = ActuatorStates if head_only else JointState

    rclpy.init(args=[])
    node = rclpy.create_node("head_pose_capture" if head_only else "arm_pose_capture")
    captured = []

    def receive(message):
        stamp = message.header.stamp
        age = (node.get_clock().now().nanoseconds
               - (stamp.sec * 1_000_000_000 + stamp.nanosec)) / 1e9
        if not 0.0 <= age <= FEEDBACK_TIMEOUT_S:
            return
        try:
            q = validator(message.name, message.position)
        except (ValueError, TypeError):
            return
        captured.append((list(names), q.tolist()))

    try:
        node.create_subscription(message_type, topic, receive, qos_profile_sensor_data)
        deadline = time.monotonic() + timeout
        while not captured and rclpy.ok() and time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=min(0.1, max(0.0, deadline - time.monotonic())))
        if not captured:
            raise TimeoutError(f"no fresh complete joint feedback on {topic} within {timeout}s")
        return captured[-1]
    finally:
        node.destroy_node()
        rclpy.shutdown()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    save = sub.add_parser("save", help="save measured arms without publishing motion commands")
    save.add_argument("--id", type=int, required=True)
    save.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    save.add_argument("--topic", default="pico_clutch_control_joint_states")
    save.add_argument("--timeout", type=float, default=5.0)
    save_head = sub.add_parser("save-head", help="save measured head into an existing arm pose")
    save_head.add_argument("--id", type=int, help="defaults to the currently selected pose")
    save_head.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    save_head.add_argument("--topic", default="/hardware/actuator_states")
    save_head.add_argument("--timeout", type=float, default=5.0)
    args = parser.parse_args(argv)
    try:
        if args.id is None:
            args.id = read_config(args.config)["pose_id"]
        _pose_id(args.id)
        if not math.isfinite(args.timeout) or args.timeout <= 0:
            raise ValueError("timeout must be positive and finite")
        # Validate the destination before waiting for live feedback.
        if args.config.exists():
            read_config(args.config)
        if args.command == "save-head":
            names, positions = capture_head_pose(args.topic, args.timeout)
            save_head_pose(args.config, args.id, names, positions)
        else:
            names, positions = capture_pose(args.topic, args.timeout)
            save_pose(args.config, args.id, names, positions)
    except (ValueError, TypeError, OSError, yaml.YAMLError, ImportError) as exc:
        parser.exit(1, f"保存失败：{exc}\n")
    label = "头部" if args.command == "save-head" else "双臂"
    print(f"已保存{label}姿态 ID={args.id}：{args.config}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
