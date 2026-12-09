"""Shared ELF3 execution wire profile and input validation."""
from __future__ import annotations

import math
import numpy as np

PROTOCOL = "elf3-execution-v1"
PROFILE = "elf3_full_body_v1"
JOINT_NAMES = (
    "waist_y_joint", "waist_x_joint", "waist_z_joint",
    "l_hip_y_joint", "l_hip_x_joint", "l_hip_z_joint", "l_knee_y_joint", "l_ankle_y_joint", "l_ankle_x_joint",
    "r_hip_y_joint", "r_hip_x_joint", "r_hip_z_joint", "r_knee_y_joint", "r_ankle_y_joint", "r_ankle_x_joint",
    "l_shoulder_y_joint", "l_shoulder_x_joint", "l_shoulder_z_joint", "l_elbow_y_joint", "l_wrist_x_joint", "l_wrist_y_joint", "l_wrist_z_joint",
    "r_shoulder_y_joint", "r_shoulder_x_joint", "r_shoulder_z_joint", "r_elbow_y_joint", "r_wrist_x_joint", "r_wrist_y_joint", "r_wrist_z_joint",
    "head_z_joint", "head_y_joint",
)
GRIPPER_NAMES = ("left_gripper_open_fraction", "right_gripper_open_fraction")
STATE_NAMES = JOINT_NAMES + GRIPPER_NAMES
CAMERA_NAMES = ("head", "right", "left")
PROFILE_SPEC = {
    "state_names": list(STATE_NAMES),
    "units": {"joints": "rad", "grippers": "open_fraction_0_to_1"},
    "cameras": list(CAMERA_NAMES),
    "image_format": "RGB_PNG",
}


def request_id(value):
    if type(value) is not int or value <= 0:
        raise ValueError("request_id must be a positive integer")
    return value


def finite_vector(values, size, label):
    if isinstance(values, (str, bytes)):
        raise ValueError(f"{label} must contain {size} finite numbers")
    try:
        raw = np.asarray(values)
        if raw.dtype.kind not in "iuf" or _contains_boolean(values):
            raise ValueError(f"{label} must contain {size} finite numbers")
        result = np.asarray(values, dtype=np.float64)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label} must contain {size} finite numbers") from exc
    if result.shape != (size,) or not np.isfinite(result).all():
        raise ValueError(f"{label} must contain {size} finite numbers")
    return result


def _contains_boolean(values):
    # NumPy otherwise promotes mixed JSON [false, 1.0] to floating point.
    return (isinstance(values, (list, tuple)) and
            any(isinstance(value, (bool, np.bool_))
                for value in np.asarray(values, dtype=object).flat))


def validate_controlled_indices(indices):
    if not isinstance(indices, (list, tuple)) or not indices:
        raise ValueError("controlled_indices must be a nonempty list")
    if len(indices) > len(STATE_NAMES) or any(type(i) is not int or not 0 <= i < len(STATE_NAMES) for i in indices):
        raise ValueError("controlled_indices contains an invalid index")
    if len(set(indices)) != len(indices):
        raise ValueError("controlled_indices contains duplicates")
    return tuple(indices)


def validate_observation(packet):
    if packet.get("type") != "observation" or not isinstance(packet.get("session_id"), str) or not packet["session_id"]:
        raise ValueError("invalid observation header")
    request_id(packet.get("request_id"))
    state = finite_vector(packet.get("state"), len(STATE_NAMES), "state")
    if np.any((state[31:] < 0) | (state[31:] > 1)):
        raise ValueError("gripper fractions must be in [0, 1]")
    return state


def validate_action(packet, controlled_indices):
    indices = validate_controlled_indices(controlled_indices)
    if packet.get("type") != "action" or not isinstance(packet.get("session_id"), str) or not packet["session_id"]:
        raise ValueError("invalid action header")
    request_id(packet.get("request_id"))
    dt = packet.get("dt_s")
    blend = packet.get("blend_s")
    if isinstance(dt, bool) or not isinstance(dt, (int, float)) or not math.isfinite(dt) or dt <= 0:
        raise ValueError("dt_s must be positive and finite")
    if isinstance(blend, bool) or not isinstance(blend, (int, float)) or not math.isfinite(blend) or blend < 0:
        raise ValueError("blend_s must be nonnegative and finite")
    try:
        raw = np.asarray(packet.get("actions"))
        if raw.dtype.kind not in "iuf" or _contains_boolean(packet.get("actions")):
            raise ValueError("actions must be a finite N x M array")
        actions = np.asarray(raw, dtype=np.float64)
    except (TypeError, ValueError) as exc:
        raise ValueError("actions must be a finite N x M array") from exc
    if actions.ndim != 2 or not 2 <= actions.shape[0] <= 1024 or actions.shape[1] != len(indices) or not np.isfinite(actions).all():
        raise ValueError("actions must be a finite N x M array with 2..1024 rows")
    if not math.isfinite((actions.shape[0]-1)*dt):
        raise ValueError("action horizon must be finite")
    return actions
