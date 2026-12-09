"""PICO pose receiver with zero-posture and continuity-guided analytic arm IK."""

from __future__ import annotations

import json
import math
from pathlib import Path
import time
from typing import Any

import numpy as np
import pinocchio as pin
import rclpy
import zmq
import yaml
from rclpy.node import Node
from rclpy.duration import Duration
from rclpy.qos import QoSProfile, qos_profile_sensor_data
from communication.msg import ActuatorCmds
from sensor_msgs.msg import JointState, Joy
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from std_msgs.msg import Float32, String

from bxi_example_py_elf3.framework.mod_api import NodeBuildContext

try:
    from .skeleton_ik import ArmIkResult, SkeletonArmIk
    from .clutch import ArmClutch, ClutchUpdate
    from .arm_pose import (
        DEFAULT_CONFIG, FEEDBACK_TIMEOUT_S, HEAD_JOINTS, RESET_FRAME_ID,
        ResetTrajectory, head_positions, joint_limits, joint_positions, load_target,
    )
except ImportError:
    from skeleton_ik import ArmIkResult, SkeletonArmIk
    from clutch import ArmClutch, ClutchUpdate
    from arm_pose import (
        DEFAULT_CONFIG, FEEDBACK_TIMEOUT_S, HEAD_JOINTS, RESET_FRAME_ID,
        ResetTrajectory, head_positions, joint_limits, joint_positions, load_target,
    )


_REQUIRED_PINOCCHIO_API = (
    "buildModelFromUrdf",
    "forwardKinematics",
    "updateFramePlacements",
)
_missing_pinocchio_api = tuple(
    name for name in _REQUIRED_PINOCCHIO_API if not callable(getattr(pin, name, None))
)
if _missing_pinocchio_api:
    raise ImportError(
        "robotics Pinocchio is required; imported incompatible module "
        f"{getattr(pin, '__file__', '<unknown>')} missing API: "
        + ", ".join(_missing_pinocchio_api)
    )


HEADER_SIZE = 1280
POSE_STREAM_MODE = 1
ARM_JOINTS = (
    "l_shoulder_y_joint",
    "l_shoulder_x_joint",
    "l_shoulder_z_joint",
    "l_elbow_y_joint",
    "l_wrist_x_joint",
    "l_wrist_y_joint",
    "l_wrist_z_joint",
    "r_shoulder_y_joint",
    "r_shoulder_x_joint",
    "r_shoulder_z_joint",
    "r_elbow_y_joint",
    "r_wrist_x_joint",
    "r_wrist_y_joint",
    "r_wrist_z_joint",
)
BUTTON_FIELDS = (
    "left_trigger",
    "right_trigger",
    "left_grip",
    "right_grip",
)
DTYPE_MAP = {
    "f32": np.dtype("<f4"),
    "f64": np.dtype("<f8"),
    "i32": np.dtype("<i4"),
    "i64": np.dtype("<i8"),
    "u8": np.dtype("u1"),
    "bool": np.dtype("?"),
}
DEFAULTS: dict[str, object] = {
    "pico_host": "127.0.0.1",
    "pico_port": 5556,
    "pico_topic": "pose",
    "robot_state_topic": "pico_clutch_control_joint_states",
    "reference_topic": "pico_clutch_control_joint_commands",
    "final_command_topic": "/hardware/actuators_cmds",
    "clutch_grip_threshold": 0.5,
    "clutch_rotation_mode": "anchor",
    "clutch_status_topic": "pico_clutch/status",
    "clutch_event_topic": "pico_clutch/events",
    "diagnostic_topic": "pico_clutch/diagnostics",
    "diagnostic_period_s": 0.1,
    "rate_hz": 50.0,
    "stale_timeout_s": 0.5,
    "maximum_position_error_m": 0.003,
    "maximum_orientation_error_rad": 0.03,
    "maximum_joint_step_rad": 0.12,
    "joint_limit_margin_rad": 0.0,
}

# A running host may cache the previous manifest until its next restart.
# Accept only these retired launch arguments; they never affect the new solver.
_RETIRED_IK_OPTIONS = (
    "required_consecutive_frames", "ik_iterations", "ik_damping", "ik_step_size", "ik_tolerance",
    "joint_centering_gain", "swivel_continuity_gain", "swivel_min_radius_m",
)


def _decode_packed_message(message: bytes, topic: str) -> dict[str, np.ndarray] | None:
    prefix = topic.encode("utf-8")
    if not message.startswith(prefix):
        return None
    payload = message[len(prefix) :]
    if len(payload) < HEADER_SIZE:
        raise ValueError("PICO packet is shorter than its fixed header")
    raw_header = payload[:HEADER_SIZE].split(b"\x00", 1)[0]
    if not raw_header:
        raise ValueError("PICO packet has an empty header")
    header: dict[str, Any] = json.loads(raw_header.decode("utf-8"))
    data = memoryview(payload[HEADER_SIZE:])
    fields: dict[str, np.ndarray] = {}
    offset = 0
    for description in header.get("fields", ()):
        name = str(description["name"])
        dtype = DTYPE_MAP.get(str(description["dtype"]))
        if dtype is None:
            raise ValueError(
                f"unsupported PICO dtype for {name}: {description['dtype']}"
            )
        shape = tuple(int(value) for value in description.get("shape", ()))
        count = int(np.prod(shape)) if shape else 1
        byte_count = dtype.itemsize * count
        if offset + byte_count > len(data):
            raise ValueError(f"PICO field {name} exceeds payload bounds")
        values = np.frombuffer(
            data[offset : offset + byte_count],
            dtype=dtype,
            count=count,
        )
        fields[name] = values.reshape(shape).copy()
        offset += byte_count
    return fields


def _scalar(fields: dict[str, np.ndarray], name: str) -> float | None:
    values = fields.get(name)
    if values is None or values.size != 1:
        return None
    value = float(values.item())
    return value if math.isfinite(value) else None


def _rotation_from_wxyz(value: object) -> np.ndarray:
    quaternion = np.asarray(value, dtype=np.float64).reshape(4)
    if not np.isfinite(quaternion).all():
        raise ValueError("PICO wrist quaternion contains non-finite values")
    norm = float(np.linalg.norm(quaternion))
    if norm < 1.0e-8:
        raise ValueError("PICO wrist quaternion has zero norm")
    w, x, y, z = quaternion / norm
    return np.asarray(
        (
            (1.0 - 2.0 * (y * y + z * z), 2.0 * (x * y - w * z), 2.0 * (x * z + w * y)),
            (2.0 * (x * y + w * z), 1.0 - 2.0 * (x * x + z * z), 2.0 * (y * z - w * x)),
            (2.0 * (x * z - w * y), 2.0 * (y * z + w * x), 1.0 - 2.0 * (x * x + y * y)),
        ),
        dtype=np.float64,
    )


def _pose_to_matrix(position: object, orientation_wxyz: object) -> np.ndarray:
    result = np.eye(4, dtype=np.float64)
    result[:3, :3] = _rotation_from_wxyz(orientation_wxyz)
    result[:3, 3] = np.asarray(position, dtype=np.float64).reshape(3)
    if not np.isfinite(result).all():
        raise ValueError("PICO wrist pose contains non-finite values")
    return result


def _matrix_to_wxyz(matrix: np.ndarray) -> np.ndarray:
    quaternion = pin.Quaternion(np.asarray(matrix[:3, :3], dtype=np.float64))
    x, y, z, w = quaternion.coeffs()
    return np.asarray((w, x, y, z), dtype=np.float64)


class SourceGate:
    """Accept only calibrated, progressing SONIC POSE messages."""

    def __init__(self) -> None:
        self.last_frame: int | None = None

    def observe(self, fields: dict[str, np.ndarray]) -> bool:
        try:
            mode = int(np.asarray(fields["stream_mode"]).reshape(-1)[-1])
            calibrated = bool(np.asarray(fields["calibration_ready"]).reshape(-1)[-1])
            newest = int(np.asarray(fields["frame_index"]).reshape(-1)[-1])
        except (KeyError, TypeError, ValueError, IndexError):
            return False
        # Wrist payload validation belongs to _pose_to_matrix, once per hand.
        if mode != POSE_STREAM_MODE or not calibrated:
            return False
        if newest == self.last_frame:
            return False
        self.last_frame = newest
        return True


def _validated_params(raw: dict[str, object]) -> dict[str, object]:
    raw = {key: value for key, value in raw.items() if key not in _RETIRED_IK_OPTIONS}
    unknown = set(raw) - set(DEFAULTS)
    if unknown:
        raise ValueError(f"unknown arm IK bridge params: {sorted(unknown)}")
    params = {name: raw.get(name, default) for name, default in DEFAULTS.items()}
    for name in (
        "pico_host",
        "pico_topic",
        "robot_state_topic",
        "reference_topic",
        "final_command_topic",
        "clutch_status_topic",
        "clutch_event_topic",
        "diagnostic_topic",
    ):
        if not isinstance(params[name], str) or not params[name]:
            raise ValueError(f"{name} must be a non-empty string")
    for name in ("pico_port",):
        if isinstance(params[name], bool) or not isinstance(params[name], int):
            raise ValueError(f"{name} must be an integer")
    for name in (
        "rate_hz",
        "stale_timeout_s",
        "maximum_position_error_m",
        "maximum_orientation_error_rad",
        "maximum_joint_step_rad",
        "diagnostic_period_s",
    ):
        value = params[name]
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(float(value))
            or float(value) <= 0.0
        ):
            raise ValueError(f"{name} must be a positive number")
    limit_margin = params["joint_limit_margin_rad"]
    if (
        isinstance(limit_margin, bool)
        or not isinstance(limit_margin, (int, float))
        or not math.isfinite(float(limit_margin))
        or float(limit_margin) < 0.0
    ):
        raise ValueError("joint_limit_margin_rad must be a non-negative number")
    if not 1 <= int(params["pico_port"]) <= 65535:
        raise ValueError("pico_port must be within [1, 65535]")
    grip_threshold = params["clutch_grip_threshold"]
    if (
        isinstance(grip_threshold, bool)
        or not isinstance(grip_threshold, (int, float))
        or not math.isfinite(float(grip_threshold))
        or not 0.0 <= float(grip_threshold) <= 1.0
    ):
        raise ValueError("clutch_grip_threshold must be within [0, 1]")
    if params["clutch_rotation_mode"] not in ("anchor", "world"):
        raise ValueError("clutch_rotation_mode must be 'anchor' or 'world'")
    return params


class ArmIkBridgeNode(Node):
    """Receive SONIC POSE packets and publish named analytic arm targets."""

    def __init__(self, context: NodeBuildContext) -> None:
        params = _validated_params(dict(context.params))
        super().__init__(context.node_name, namespace=context.namespace or None)
        self._topic = str(params["pico_topic"])
        self._stale_timeout = float(params["stale_timeout_s"])
        self._gate = SourceGate()
        self._solver = SkeletonArmIk(
            str(context.asset("assets/elf3-dof31.urdf")),
            maximum_joint_step=float(params["maximum_joint_step_rad"]),
            maximum_position_error=float(params["maximum_position_error_m"]),
            maximum_orientation_error=float(params["maximum_orientation_error_rad"]),
            joint_limit_margin=float(params["joint_limit_margin_rad"]),
            posture_weights=(0.02, 0.1),
        )
        self._grip_threshold = float(params["clutch_grip_threshold"])
        self._rotation_mode = str(params["clutch_rotation_mode"])
        self._clutches = {
            "left": ArmClutch(self._grip_threshold, self._rotation_mode),
            "right": ArmClutch(self._grip_threshold, self._rotation_mode),
        }
        self._maximum_reference_step = self._solver.maximum_joint_step
        self._last_published_arm_positions: np.ndarray | None = None
        self._reset_trajectory: ResetTrajectory | None = None
        self._reset_command_mode = False
        self._reset_requested = False
        self._reset_token: tuple[int, int] | None = None
        self._recording_token: tuple[int, int] | None = None
        self._recording_request_publisher = self.create_publisher(String, "/pico_clutch/recording/request", 10)
        self._recording_input_publisher = self.create_publisher(String, "/pico_clutch/recording/input", 10)
        self._reset_feedback_at: float | None = None
        self._reset_measured: np.ndarray | None = None
        self._reset_velocity: np.ndarray | None = None
        self._reset_command_at: float | None = None
        self._reset_command: np.ndarray | None = None
        self._reset_head_measured: np.ndarray | None = None
        self._reset_head_velocity: np.ndarray | None = None
        self._reset_head_feedback_at: float | None = None
        self._reset_head_command: np.ndarray | None = None
        self._reset_head_command_at: float | None = None
        self._last_published_head_positions: np.ndarray | None = None
        self._reset_head_start: np.ndarray | None = None
        self._reset_head_active = False
        self._reset_with_head = False
        self._reset_velocity_limit = np.minimum(
            joint_limits()[2], self._maximum_reference_step * float(params["rate_hz"])
        )
        # Tracks takeover only; posture preference comes from each skeleton frame.
        self._engaged_sides: set[str] = set()
        qos = QoSProfile(
            depth=1,
            durability=qos_profile_sensor_data.durability,
            reliability=qos_profile_sensor_data.reliability,
        )
        self._state_subscription = self.create_subscription(
            JointState,
            str(params["robot_state_topic"]),
            self._state_callback,
            qos,
        )
        self._final_command_subscription = self.create_subscription(
            ActuatorCmds,
            str(params["final_command_topic"]),
            self._final_command_callback,
            qos,
        )
        self._command_publisher = self.create_publisher(
            JointState, str(params["reference_topic"]), qos
        )
        self._reset_plan_publisher = self.create_publisher(
            JointTrajectory, str(params["reference_topic"]) + "/reset", 1
        )
        self._button_publishers = {
            name: self.create_publisher(Float32, f"pico_clutch/{name}", 10)
            for name in BUTTON_FIELDS
        }
        self._head_stick_publisher = self.create_publisher(
            Joy, "pico_clutch/head_stick", qos
        )
        self._clutch_status_publisher = self.create_publisher(
            String, str(params["clutch_status_topic"]), 10
        )
        self._clutch_event_publisher = self.create_publisher(
            String, str(params["clutch_event_topic"]), 10
        )
        self._diagnostic_publisher = self.create_publisher(
            String, str(params["diagnostic_topic"]), 10
        )
        self._diagnostic_period = float(params["diagnostic_period_s"])
        self._last_diagnostic_time = 0.0
        # rclpy.Node owns ``_context`` internally. Keep the ZMQ context under a
        # distinct name or timer creation will treat a zmq.Context as ROS state.
        self._zmq_context = zmq.Context()
        self._subscriber = self._zmq_context.socket(zmq.SUB)
        self._subscriber.setsockopt(zmq.LINGER, 0)
        self._subscriber.setsockopt(zmq.RCVHWM, 16)
        self._subscriber.setsockopt_string(zmq.SUBSCRIBE, self._topic)
        self._subscriber.setsockopt_string(zmq.SUBSCRIBE, "manager_state")
        endpoint = f"tcp://{params['pico_host']}:{params['pico_port']}"
        self._subscriber.connect(endpoint)
        self._timer = self.create_timer(1.0 / float(params["rate_hz"]), self._tick)
        self._last_valid_time: float | None = None
        self._stale_warned = False
        self._malformed_warned = False
        self._ik_error_warned = False
        self._ik_rejecting = False
        self._ik_rejection_counts: dict[str, int] = {}
        self._last_ik_summary_time = time.monotonic()
        self._closed = False
        self.get_logger().info(
            f"Skeleton analytic IK v1 SUB {endpoint} topic='{self._topic}' "
            f"rotation_mode='{self._rotation_mode}'"
        )

    def _state_callback(self, message: JointState) -> None:
        if len(message.name) != len(message.position) or len(set(message.name)) != len(
            message.name
        ):
            return
        try:
            positions = np.asarray(message.position, dtype=np.float64)
        except (TypeError, ValueError):
            return
        if not np.isfinite(positions).all():
            return
        self._solver.update_measured(tuple(message.name), positions)
        # Reset requires a complete, fresh, unclipped measurement from one frame.
        stamp_ns = message.header.stamp.sec * 1_000_000_000 + message.header.stamp.nanosec
        age = (self.get_clock().now().nanoseconds - stamp_ns) / 1e9
        if not 0.0 <= age <= FEEDBACK_TIMEOUT_S:
            return
        try:
            q = joint_positions(message.name, message.position)
            velocity_by_name = dict(zip(message.name, message.velocity))
            dq = np.array([velocity_by_name[name] for name in ARM_JOINTS])
            if len(message.velocity) != len(message.name) or not np.isfinite(dq).all():
                return
        except (KeyError, TypeError, ValueError):
            return
        self._reset_measured = q
        self._reset_velocity = dq
        self._reset_feedback_at = time.monotonic() - age
        try:
            head = head_positions(message.name, message.position)
            head_velocity = np.array([velocity_by_name[name] for name in HEAD_JOINTS])
            if not np.isfinite(head_velocity).all():
                return
        except (KeyError, TypeError, ValueError):
            return
        self._reset_head_measured = head
        self._reset_head_velocity = head_velocity
        self._reset_head_feedback_at = time.monotonic() - age

    def _final_command_callback(self, message: ActuatorCmds) -> None:
        stamp_ns = message.header.stamp.sec * 1_000_000_000 + message.header.stamp.nanosec
        age = (self.get_clock().now().nanoseconds - stamp_ns) / 1e9
        if not 0.0 <= age <= FEEDBACK_TIMEOUT_S:
            return
        try:
            command = joint_positions(message.actuators_name, message.pos)
        except (TypeError, ValueError):
            return
        self._reset_command = command
        # Account for time already spent in transport before this callback.
        self._reset_command_at = time.monotonic() - age
        try:
            head = head_positions(message.actuators_name, message.pos)
        except (TypeError, ValueError):
            return
        self._reset_head_command = head
        self._reset_head_command_at = time.monotonic() - age

    def _publish_buttons(self, fields: dict[str, np.ndarray]) -> None:
        for name, publisher in self._button_publishers.items():
            value = _scalar(fields, name)
            if value is None:
                continue
            message = Float32()
            message.data = float(np.clip(value, 0.0, 1.0))
            publisher.publish(message)

        # Head input is independent of arm IK and remains available during resets.
        message = Joy()
        stick = fields.get("right_stick")
        source_time = _scalar(fields, "timestamp_monotonic")
        if (stick is not None and stick.shape == (3,) and stick[2] in (0.0, 1.0)
                and source_time is not None
                and 0.0 <= (source_age := time.monotonic() - source_time) <= 0.2
                and _scalar(fields, "stream_mode") == POSE_STREAM_MODE
                and _scalar(fields, "calibration_ready") == 1.0):
            message.header.stamp = (self.get_clock().now() - Duration(seconds=source_age)).to_msg()
            message.axes = stick[:2].tolist()
            message.buttons = [int(stick[2])]
        # Empty input invalidates the previous pressed sample immediately.
        self._head_stick_publisher.publish(message)

    def _publish_clutch_event(
        self,
        side: str,
        event: str,
        fields: dict[str, np.ndarray],
    ) -> None:
        message = String()
        message.data = json.dumps(
            {
                "event": event,
                "side": side,
                "stamp_ns": int(self.get_clock().now().nanoseconds),
                "grip": _scalar(fields, f"{side}_grip"),
                "target": (
                    None
                    if self._clutches[side].target is None
                    else self._clutches[side].target.tolist()
                ),
            },
            separators=(",", ":"),
        )
        self._clutch_event_publisher.publish(message)

    def _publish_clutch_status(
        self,
        fields: dict[str, np.ndarray],
        updates: dict[str, ClutchUpdate],
    ) -> None:
        sides: dict[str, object] = {}
        for side in ("left", "right"):
            update = updates.get(side)
            target = self._clutches[side].target if update is None else update.target
            sides[side] = {
                "engaged": self._clutches[side].engaged,
                "grip": _scalar(fields, f"{side}_grip"),
                "initialized": self._clutches[side].initialized,
                "target": None if target is None else target.tolist(),
            }
        message = String()
        message.data = json.dumps(
            {
                "stamp_ns": int(self.get_clock().now().nanoseconds),
                "rotation_mode": self._rotation_mode,
                "sides": sides,
            },
            separators=(",", ":"),
        )
        self._clutch_status_publisher.publish(message)

    def _publish_diagnostics(
        self,
        fields: dict[str, np.ndarray],
        updates: dict[str, ClutchUpdate],
        hands: dict[str, np.ndarray],
        measured: dict[str, np.ndarray],
        result: ArmIkResult,
        arm_commands: np.ndarray | None,
    ) -> None:
        now = time.monotonic()
        if now - self._last_diagnostic_time < self._diagnostic_period:
            return
        self._last_diagnostic_time = now
        sides: dict[str, object] = {}
        for side in ("left", "right"):
            clutch = self._clutches[side]
            update = updates.get(side)
            sides[side] = {
                "engaged": clutch.engaged,
                "grip": _scalar(fields, f"{side}_grip"),
                "hand": hands[side].tolist(),
                "measured": measured[side].tolist(),
                "hand_anchor": (
                    None if clutch.hand_anchor is None else clutch.hand_anchor.tolist()
                ),
                "robot_anchor": (
                    None
                    if clutch.robot_anchor is None
                    else clutch.robot_anchor.tolist()
                ),
                "target": None if update is None else update.target.tolist(),
            }
        message = String()
        message.data = json.dumps(
            {
                "stamp_ns": int(self.get_clock().now().nanoseconds),
                "rotation_mode": self._rotation_mode,
                "sides": sides,
                "ik": {
                    "solver": "zero_posture_analytic_v1",
                    "skeleton_reference_present": "arm_elbow" in fields,
                    "skeleton_reference_used": False,
                    "success": result.success,
                    "reason": result.reason,
                    "position_error_m": result.position_error_m,
                    "orientation_error_rad": result.orientation_error_rad,
                    "maximum_joint_delta_rad": result.maximum_joint_delta_rad,
                    "minimum_limit_margin_rad": result.minimum_limit_margin_rad,
                    "maximum_swivel_delta_rad": result.maximum_swivel_delta_rad,
                    "iterations": result.iterations,
                },
                "arm_commands": (
                    None if arm_commands is None else arm_commands.tolist()
                ),
            },
            separators=(",", ":"),
        )
        self._diagnostic_publisher.publish(message)

    def _drain_latest(self) -> dict[str, np.ndarray] | None:
        latest = None
        while True:
            try:
                message = self._subscriber.recv(flags=zmq.NOBLOCK)
            except zmq.Again:
                break
            try:
                if message.startswith(b"manager_state"):
                    state = _decode_packed_message(message, "manager_state")
                    self._read_reset_request(state or {})
                    self._read_recording_state(state or {})
                    continue
                if message.startswith(self._topic.encode("utf-8")):
                    latest = message
            except (KeyError, TypeError, ValueError) as exc:
                if not self._malformed_warned:
                    self.get_logger().warning(
                        f"ignored malformed PICO POSE packet: {exc}"
                    )
                    self._malformed_warned = True
                continue
        # Discard queued pose packets before decoding/copying their histories.
        # Manager-state packets above still preserve reset-button edges.
        if latest is None:
            return None
        try:
            return _decode_packed_message(latest, self._topic)
        except (KeyError, TypeError, ValueError) as exc:
            if not self._malformed_warned:
                self.get_logger().warning(f"ignored malformed PICO POSE packet: {exc}")
                self._malformed_warned = True
            return None

    def _read_recording_state(self, fields: dict[str, np.ndarray]) -> None:
        names = ("recording_session", "recording_sequence", "recording_requested_at_ns",
                 "stream_mode", "calibration_ready")
        try:
            values = [int(np.asarray(fields[name]).reshape(-1)[-1]) for name in names]
        except (KeyError, ValueError, TypeError, IndexError):
            return
        session, sequence, requested_ns, mode, calibrated = values
        heartbeat = String()
        heartbeat.data = json.dumps({"manager_session": session, "valid": bool(
            calibrated and mode == POSE_STREAM_MODE and self._last_valid_time is not None
            and time.monotonic() - self._last_valid_time <= self._stale_timeout
        )}, separators=(",", ":"))
        self._recording_input_publisher.publish(heartbeat)
        previous = self._recording_token
        self._recording_token = (session, sequence)
        if previous is not None and previous[0] == session and sequence > previous[1]:
            message = String()
            message.data = json.dumps({"schema_version": 1, "manager_session": session,
                                       "sequence": sequence, "requested_monotonic_ns": requested_ns}, separators=(",", ":"))
            self._recording_request_publisher.publish(message)

    def _read_reset_request(self, fields: dict[str, np.ndarray]) -> None:
        values = []
        for name in ("arm_reset_session", "arm_reset_sequence", "arm_reset_requested_at_ns"):
            value = fields.get(name)
            if value is None or value.size != 1 or value.dtype.kind not in "iu":
                return
            values.append(int(value.reshape(-1)[0]))
        token = tuple(values[:2])
        previous = self._reset_token
        self._reset_token = token
        # A newly connected/restarted manager establishes a baseline, not a press.
        if (previous is not None and token[0] == previous[0]
                and token[1] > previous[1] and self._reset_trajectory is None
                and 0 <= time.monotonic_ns() - values[2] <= 500_000_000):
            self._reset_requested = True

    def _reset_feedback_fresh(self, now: float) -> bool:
        return (self._reset_feedback_at is not None
                and 0.0 <= now - self._reset_feedback_at <= FEEDBACK_TIMEOUT_S)

    def _head_feedback_fresh(self, now: float) -> bool:
        return (self._reset_head_feedback_at is not None
                and self._reset_head_measured is not None
                and 0.0 <= now - self._reset_head_feedback_at <= FEEDBACK_TIMEOUT_S)

    def _start_reset(self, now: float) -> None:
        self._reset_requested = False
        if self._reset_trajectory is not None:
            return
        try:
            if not self._reset_feedback_fresh(now) or self._reset_measured is None:
                raise ValueError("robot arm feedback is missing or stale")
            if (self._reset_command_at is None or self._reset_command is None
                    or not 0.0 <= now - self._reset_command_at <= FEEDBACK_TIMEOUT_S):
                raise ValueError("final arm command is missing or stale")
            target = load_target(DEFAULT_CONFIG)
            if target.head_positions is not None:
                if not self._head_feedback_fresh(now):
                    raise ValueError("head feedback is missing or stale")
                if (self._reset_head_command_at is None or self._reset_head_command is None
                        or not 0.0 <= now - self._reset_head_command_at <= FEEDBACK_TIMEOUT_S):
                    raise ValueError("final head command is missing or stale")
            if (np.any(target.positions < self._solver._soft_lower)
                    or np.any(target.positions > self._solver._soft_upper)):
                raise ValueError("selected pose exceeds configured arm soft limits")
            trajectory = ResetTrajectory(
                self._reset_command, target, now, self._reset_velocity_limit,
                head_start=self._reset_head_command if target.head_positions is not None else None,
            )
        except (OSError, ValueError, TypeError, yaml.YAMLError) as exc:
            self.get_logger().warning(f"双臂复位未执行：{exc}")
            return
        self._reset_trajectory = trajectory
        self._reset_with_head = target.head_positions is not None
        self._reset_head_active = self._reset_with_head
        self._last_published_head_positions = (
            self._reset_head_command.copy() if self._reset_with_head else None
        )
        self._reset_head_start = (
            self._reset_head_command.copy() if self._reset_with_head else None
        )
        self._reset_command_mode = True
        self._last_published_arm_positions = trajectory.start.astype(np.float32)
        for clutch in self._clutches.values():
            clutch.force_disengage()
        self._publish_reset_plan(trajectory)
        self.get_logger().info(
            f"复位开始：ID={target.pose_id}，时长={target.duration:.3f}s，"
            f"包含头部={self._reset_with_head}，模式=独立关节时长/平滑起停"
        )

    def _publish_reset_plan(self, trajectory) -> None:
        message = JointTrajectory()
        message.header.stamp = self.get_clock().now().to_msg()
        message.joint_names = list(ARM_JOINTS)
        if trajectory is not None:
            start = trajectory.start.tolist()
            goal = trajectory.target.positions.tolist()
            if self._reset_with_head:
                message.joint_names.extend(HEAD_JOINTS)
                start.extend(self._reset_head_start.tolist())
                goal.extend(trajectory.target.head_positions.tolist())
            first = JointTrajectoryPoint(positions=start)
            last = JointTrajectoryPoint(positions=goal)
            duration_ns = round(trajectory.target.duration * 1e9)
            last.time_from_start.sec = duration_ns // 1_000_000_000
            last.time_from_start.nanosec = duration_ns % 1_000_000_000
            message.points = [first, last]
        # Empty points cancel at the executing controller's last command.
        self._reset_plan_publisher.publish(message)

    def _rebase_reset_hold(self) -> None:
        poses = self._solver.wrist_poses(self._last_published_arm_positions)
        for side, index in (("left", 0), ("right", 1)):
            self._clutches[side].rebase(poses[side])
            self._engaged_sides.add(side)

    def _tick_reset(self, now: float, fields: dict[str, np.ndarray]) -> bool:
        trajectory = self._reset_trajectory
        if trajectory is None:
            return False
        complete = False
        if (not self._reset_feedback_fresh(now)
                or (self._reset_with_head and not self._head_feedback_fresh(now))):
            # Never catch up along an expired trajectory after feedback returns.
            self._reset_trajectory = None
            self._publish_reset_plan(None)
            self._rebase_reset_hold()
            self.get_logger().warning("双臂复位中止：机器人反馈过期，保持最后目标")
        else:
            command, complete = trajectory.sample(now)
            head_command = None
            head_step = 0.0
            if self._reset_with_head:
                head_command, _ = trajectory.sample_head(now)
                head_step = np.max(np.abs(head_command - self._last_published_head_positions))
            if max(np.max(np.abs(command - self._last_published_arm_positions)), head_step) > (
                    self._maximum_reference_step + 1e-6):
                self._reset_trajectory = None
                self._publish_reset_plan(None)
                self._rebase_reset_hold()
                self.get_logger().warning("双臂复位中止：控制周期延迟导致单步超限，保持最后目标")
                self._publish_held_reference(fields)
                self._reset_head_active = False
                self._mark_reference_live()
                return True
            self._last_published_arm_positions = command.astype(np.float32)
            if head_command is not None:
                self._last_published_head_positions = head_command.astype(np.float32)
            if complete:
                self._reset_trajectory = None
                self._rebase_reset_hold()
                self.get_logger().info("双臂复位完成，保持目标；不等待实测到位")
        self._publish_held_reference(fields)
        if self._reset_trajectory is None:
            self._reset_head_active = False
            if complete:
                self._reset_command_mode = False
        self._mark_reference_live()
        return True

    def _publish_joint_reference(
        self,
        arm_commands: np.ndarray,
        fields: dict[str, np.ndarray],
    ) -> None:
        names = list(ARM_JOINTS)
        commands = np.asarray(arm_commands, dtype=np.float32).reshape(14).tolist()
        message = JointState()
        message.header.stamp = self.get_clock().now().to_msg()
        if self._reset_command_mode:
            message.header.frame_id = RESET_FRAME_ID
            if getattr(self, "_reset_head_active", False):
                names.extend(HEAD_JOINTS)
                commands.extend(self._last_published_head_positions.tolist())
        message.name = names
        message.position = commands
        self._command_publisher.publish(message)

    def _publish_held_reference(self, fields: dict[str, np.ndarray]) -> bool:
        if self._last_published_arm_positions is None:
            return False
        self._publish_joint_reference(self._last_published_arm_positions, fields)
        return True

    def _publish_reference(self, fields: dict[str, np.ndarray]) -> ArmIkResult:
        positions = np.asarray(fields["vr_position"], dtype=np.float64).reshape(3, 3)
        orientations = np.asarray(fields["vr_orientation"], dtype=np.float64).reshape(
            3, 4
        )
        target_positions = np.empty((2, 3), dtype=np.float64)
        target_orientations = np.empty((2, 4), dtype=np.float64)
        updates: dict[str, ClutchUpdate] = {}
        hands: dict[str, np.ndarray] = {}
        measured_poses = self._solver.wrist_poses()
        if not measured_poses:
            self._publish_clutch_status(fields, updates)
            self._publish_held_reference(fields)
            return ArmIkResult(
                success=False, positions=None, reason="missing_measurement",
                position_error_m=math.inf, orientation_error_rad=math.inf,
                maximum_joint_delta_rad=math.inf,
                minimum_limit_margin_rad=-math.inf, iterations=0,
            )
        measured_joints = self._solver.measured_arm_positions
        baseline = (
            measured_joints.copy() if self._last_published_arm_positions is None
            else self._last_published_arm_positions.copy()
        )
        # Before a side's first engagement it is still under the standing
        # policy. Anchor from its current measured pose, not an old command.
        for side, index in (("left", 0), ("right", 1)):
            if side not in self._engaged_sides:
                arm_slice = slice(index * 7, (index + 1) * 7)
                baseline[arm_slice] = measured_joints[arm_slice]
        command_poses = self._solver.wrist_poses(baseline)
        active_sides = []
        for side, index in (("left", 0), ("right", 1)):
            measured = measured_poses[side]
            hand = _pose_to_matrix(positions[index], orientations[index])
            hands[side] = hand
            grip = _scalar(fields, f"{side}_grip")
            update = self._clutches[side].update(
                hand,
                0.0 if grip is None else grip,
                measured,
                held_pose=command_poses[side],
            )
            updates[side] = update
            if update.event == "engaged":
                self._engaged_sides.add(side)
                # A new grip hands the completed reset hold back to teleop.
                # Otherwise the controller ignores IK targets as reset samples.
                self._reset_command_mode = False
            active_sides.append(update.engaged and update.event != "engaged")
            if update.event is not None:
                self._publish_clutch_event(side, update.event, fields)
                self.get_logger().info(
                    f"PICO clutch {side} {update.event}; target held at "
                    f"{np.round(update.target[:3, 3], 4).tolist()}"
                )
            target_positions[index] = update.target[:3, 3]
            target_orientations[index] = _matrix_to_wxyz(update.target)

        result = self._solver.solve(
            target_positions, target_orientations,
            reference_positions=baseline,
            active_sides=tuple(active_sides),
        )
        if result.positions is None:
            self._publish_held_reference(fields)
            self._publish_clutch_status(fields, updates)
            self._publish_diagnostics(
                fields,
                updates,
                hands,
                measured_poses,
                result,
                None,
            )
            return result
        arm_commands = result.positions
        self._last_published_arm_positions = arm_commands.copy()
        self._publish_joint_reference(arm_commands, fields)
        self._publish_clutch_status(fields, updates)
        self._publish_diagnostics(
            fields,
            updates,
            hands,
            measured_poses,
            result,
            arm_commands,
        )
        return result

    def _mark_reference_live(self) -> None:
        self._last_valid_time = time.monotonic()
        self._stale_warned = False
        self._malformed_warned = False

    def _record_ik_rejection(self, result: ArmIkResult) -> None:
        self._ik_rejecting = True
        self._ik_rejection_counts[result.reason] = (
            self._ik_rejection_counts.get(result.reason, 0) + 1
        )
        if not self._ik_error_warned:
            action = (
                "publishing the finite soft-limited best-effort candidate"
                if result.positions is not None
                else "holding the last safe reference"
            )
            self.get_logger().warning(
                "Skeleton analytic IK target quality degraded: "
                f"reason={result.reason}, position_error="
                f"{result.position_error_m:.4f}m, orientation_error="
                f"{result.orientation_error_rad:.4f}rad, max_joint_delta="
                f"{result.maximum_joint_delta_rad:.4f}rad, max_swivel_delta="
                f"{result.maximum_swivel_delta_rad:.4f}rad; {action}"
            )
            self._ik_error_warned = True
        now = time.monotonic()
        if now - self._last_ik_summary_time >= 5.0:
            summary = ", ".join(
                f"{name}={count}"
                for name, count in sorted(self._ik_rejection_counts.items())
            )
            self.get_logger().warning(
                f"Skeleton analytic IK degraded-quality summary: {summary}"
            )
            self._ik_rejection_counts.clear()
            self._last_ik_summary_time = now

    def _record_ik_success(self) -> None:
        if self._ik_rejecting:
            self.get_logger().info(
                "Skeleton analytic IK target quality recovered within residual thresholds"
            )
        self._ik_rejecting = False
        self._ik_error_warned = False

    def _tick(self) -> None:
        if self._closed:
            return
        fields = self._drain_latest()
        now = time.monotonic()
        if self._reset_requested:
            self._start_reset(now)
        if fields is not None:
            self._publish_buttons(fields)
        if self._tick_reset(now, fields or {}):
            return
        if fields is not None:
            if self._gate.observe(fields):
                try:
                    result = self._publish_reference(fields)
                    if result.success:
                        self._record_ik_success()
                        self._mark_reference_live()
                    else:
                        self._record_ik_rejection(result)
                        if self._last_published_arm_positions is not None:
                            self._mark_reference_live()
                except (KeyError, TypeError, ValueError, np.linalg.LinAlgError) as exc:
                    held = self._publish_held_reference({})
                    if held:
                        self._mark_reference_live()
                    if not self._ik_error_warned:
                        self.get_logger().warning(
                            "Skeleton analytic IK rejected malformed PICO target; "
                            f"holding the last safe reference: {exc}"
                        )
                        self._ik_error_warned = True
        if self._reset_command_mode and fields is None:
            self._publish_held_reference({})
        if (
            self._last_valid_time is not None
            and time.monotonic() - self._last_valid_time > self._stale_timeout
            and not self._stale_warned
        ):
            for side, clutch in self._clutches.items():
                if clutch.force_disengage():
                    self._publish_clutch_event(side, "stale_disengage", {})
            self.get_logger().warning(
                "PICO clutch reference is stale; both arms remain frozen and "
                "grip must be released before re-engagement"
            )
            self._stale_warned = True

    def destroy_node(self):
        if not self._closed:
            self._closed = True
            self.destroy_timer(self._timer)
            self._subscriber.close(linger=0)
            self._zmq_context.term()
        return super().destroy_node()


def create_node(context: NodeBuildContext) -> ArmIkBridgeNode:
    return ArmIkBridgeNode(context)


def _argument_parser():
    import argparse

    parser = argparse.ArgumentParser()
    for name, default in DEFAULTS.items():
        parser.add_argument(
            f"--{name.replace('_', '-')}",
            dest=name,
            type=type(default),
            default=default,
        )
    for name in _RETIRED_IK_OPTIONS:
        parser.add_argument(f"--{name.replace('_', '-')}", type=float,
                            default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _argument_parser().parse_args(argv)
    mod_root = Path(__file__).resolve().parent
    context = NodeBuildContext(
        mod_id="com.bxi.upper_body_clutch_teleop",
        node_id="com.bxi.upper_body_clutch_teleop/arm_ik_bridge",
        node_name="upper_body_clutch_arm_ik_bridge",
        mod_root=mod_root,
        params=vars(args),
    )
    rclpy.init(args=[])
    node = None
    try:
        node = ArmIkBridgeNode(context)
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
    return 0


__all__ = [
    "ARM_JOINTS",
    "ArmIkResult",
    "ArmIkBridgeNode",
    "SkeletonArmIk",
    "SourceGate",
    "_decode_packed_message",
    "create_node",
    "main",
]


if __name__ == "__main__":
    raise SystemExit(main())
