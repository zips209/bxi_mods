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
RESET_VELOCITY_TIMEOUT_S = 0.06
# Conservative trajectory bound, not a claimed manufacturer acceleration rating.
RESET_ACCELERATION_LIMIT_RAD_S2 = 2.0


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


@dataclass(frozen=True)
class PoseTarget:
    pose_id: int
    duration: float
    positions: np.ndarray


def load_target(path: Path = DEFAULT_CONFIG) -> PoseTarget:
    config = read_config(path)
    selected = config["pose_id"]
    pose = config["poses"].get(selected)
    if not isinstance(pose, dict) or not isinstance(pose.get("joints"), dict):
        raise ValueError(f"pose ID {selected} does not exist or has no joints")
    joints = pose["joints"]
    if set(joints) != set(ARM_JOINTS):
        raise ValueError(f"pose ID {selected} must contain exactly the 14 arm joint names")
    return PoseTarget(selected, float(config["reset_duration_s"]),
                      joint_positions(list(joints), list(joints.values())))


def save_pose(path: Path, pose_id: int, names, positions) -> None:
    pose_id = _pose_id(pose_id)
    q = joint_positions(names, positions)
    config = read_config(path) if path.exists() else {
        "pose_id": pose_id, "reset_duration_s": 3.0, "poses": {},
    }
    config["poses"][pose_id] = {
        "joints": {name: float(value) for name, value in zip(ARM_JOINTS, q)}
    }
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


class ResetTrajectory:
    """Fixed-duration quintic with zero endpoint velocity and acceleration."""

    def __init__(self, start, target: PoseTarget, started_at: float,
                 velocity_limit: np.ndarray) -> None:
        self.start = joint_positions(ARM_JOINTS, start)
        self.target = target
        self.started_at = started_at
        if not math.isfinite(started_at) or not math.isfinite(target.duration) or target.duration <= 0:
            raise ValueError("reset timing must be finite with positive duration")
        limits = np.asarray(velocity_limit)
        if limits.shape != (14,) or not np.isfinite(limits).all() or np.any(limits <= 0):
            raise ValueError("reset speed limits must be 14 positive finite values")
        distance = np.abs(target.positions - self.start)
        peak_speed = 1.875 * distance / target.duration
        if np.any(peak_speed > velocity_limit):
            raise ValueError("reset_duration_s is too short for the configured joint speed limit")
        peak_acceleration = (10.0 / math.sqrt(3.0)) * distance / target.duration**2
        if np.any(peak_acceleration > RESET_ACCELERATION_LIMIT_RAD_S2):
            raise ValueError("reset_duration_s is too short for the reset acceleration limit")

    def sample(self, now: float) -> tuple[np.ndarray, bool]:
        position, _, complete = self.sample_with_velocity(now)
        return position, complete

    def sample_with_velocity(self, now: float) -> tuple[np.ndarray, np.ndarray, bool]:
        if not math.isfinite(now):
            raise ValueError("reset sample time must be finite")
        u = float(np.clip((now - self.started_at) / self.target.duration, 0.0, 1.0))
        blend = u**3 * (10.0 - 15.0*u + 6.0*u*u)
        delta = self.target.positions - self.start
        velocity = delta * (30.0*u*u*(1.0-u)**2 / self.target.duration)
        return self.start + blend * delta, velocity, u >= 1.0


def capture_pose(topic: str, timeout: float) -> tuple[list[str], list[float]]:
    # Import ROS only for live capture; YAML handling/tests do not require ROS.
    import rclpy
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import JointState

    rclpy.init(args=[])
    node = rclpy.create_node("arm_pose_capture")
    captured = []

    def receive(message):
        stamp = message.header.stamp
        age = (node.get_clock().now().nanoseconds
               - (stamp.sec * 1_000_000_000 + stamp.nanosec)) / 1e9
        if not 0.0 <= age <= FEEDBACK_TIMEOUT_S:
            return
        try:
            q = joint_positions(message.name, message.position)
        except (ValueError, TypeError):
            return
        captured.append((list(ARM_JOINTS), q.tolist()))

    try:
        node.create_subscription(JointState, topic, receive, qos_profile_sensor_data)
        deadline = time.monotonic() + timeout
        while not captured and rclpy.ok() and time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=min(0.1, max(0.0, deadline - time.monotonic())))
        if not captured:
            raise TimeoutError(f"no fresh complete arm feedback on {topic} within {timeout}s")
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
    args = parser.parse_args(argv)
    try:
        _pose_id(args.id)
        if not math.isfinite(args.timeout) or args.timeout <= 0:
            raise ValueError("timeout must be positive and finite")
        # Validate the destination before waiting for live feedback.
        if args.config.exists():
            read_config(args.config)
        names, positions = capture_pose(args.topic, args.timeout)
        save_pose(args.config, args.id, names, positions)
    except (ValueError, TypeError, OSError, yaml.YAMLError, ImportError) as exc:
        parser.exit(1, f"保存失败：{exc}\n")
    print(f"已保存双臂姿态 ID={args.id}：{args.config}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
