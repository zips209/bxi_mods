"""ELF3 spherical-shoulder / elbow / spherical-wrist analytic IK.

The six wrist coordinates determine an elbow circle. Optional zero-posture
and command-continuity costs select its redundant coordinate without human
elbow input. The original skeleton mode remains available when posture_weights
is None. Pinocchio supplies frame transforms and independent FK validation.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import xml.etree.ElementTree as ET

import numpy as np
import pinocchio as pin

try:
    from .gravity import ARM_JOINTS
except ImportError:
    from gravity import ARM_JOINTS


@dataclass(frozen=True, slots=True)
class ArmIkResult:
    success: bool
    positions: np.ndarray | None
    reason: str
    position_error_m: float
    orientation_error_rad: float
    maximum_joint_delta_rad: float
    minimum_limit_margin_rad: float
    iterations: int
    maximum_swivel_delta_rad: float = 0.0


def rotation_y(angle):
    c, s = np.cos(angle), np.sin(angle)
    return np.array([[c, 0., s], [0., 1., 0.], [-s, 0., c]])


def rotation_x(angle):
    c, s = np.cos(angle), np.sin(angle)
    return np.array([[1., 0., 0.], [0., c, -s], [0., s, c]])


def rotation_z(angle):
    c, s = np.cos(angle), np.sin(angle)
    return np.array([[c, -s, 0.], [s, c, 0.], [0., 0., 1.]])


def wrap(angles):
    return (angles + np.pi) % (2. * np.pi) - np.pi


def shoulder_branches(rotations, seed):
    """Both Y-X-Z branches, retaining the seed split at shoulder gimbal lock."""
    cosine = np.hypot(rotations[:, 1, 0], rotations[:, 1, 1])
    b = np.arctan2(-rotations[:, 1, 2], cosine)
    a = np.arctan2(rotations[:, 0, 2], rotations[:, 2, 2])
    c = np.arctan2(rotations[:, 1, 0], rotations[:, 1, 1])
    singular = cosine < 1.e-9
    if np.any(singular):
        a[singular] = seed[0]
        remainder = rotation_y(-seed[0]) @ rotations[singular]
        c[singular] = np.arctan2(
            np.cos(b[singular])*remainder[:, 1, 0]
            + np.sin(b[singular])*remainder[:, 2, 0], remainder[:, 0, 0])
    first = np.column_stack((a, b, c))
    second = wrap(np.column_stack((a + np.pi, np.pi - b, c + np.pi)))
    return first, second


class SkeletonArmIk:
    """One bounded, vectorized geometric solve per active arm and frame."""

    def __init__(self, urdf_path: str, *, maximum_joint_step: float = .12,
                 maximum_position_error: float = .003,
                 maximum_orientation_error: float = .03,
                 joint_limit_margin: float = 0.,
                 posture_weights: tuple[float, float] | None = None):
        values = (maximum_joint_step, maximum_position_error, maximum_orientation_error)
        if not all(math.isfinite(v) and v > 0 for v in values):
            raise ValueError("IK step and error tolerances must be finite and positive")
        if not math.isfinite(joint_limit_margin) or joint_limit_margin < 0:
            raise ValueError("joint limit margin must be finite and non-negative")
        self.maximum_joint_step = maximum_joint_step
        self.maximum_position_error = maximum_position_error
        self.maximum_orientation_error = maximum_orientation_error
        self.posture_weights = posture_weights
        self.model = pin.buildModelFromUrdf(urdf_path)
        self.data = self.model.createData()
        self._name_to_q = {str(self.model.names[i]): int(j.idx_q)
                           for i, j in enumerate(self.model.joints) if j.nq == 1}
        self._arm_q_indices = np.array([self._name_to_q[n] for n in ARM_JOINTS])
        self._measured = pin.neutral(self.model)
        self._has_measurement = False
        self._soft_lower = self.model.lowerPositionLimit[self._arm_q_indices] + joint_limit_margin
        self._soft_upper = self.model.upperPositionLimit[self._arm_q_indices] - joint_limit_margin
        if not (np.isfinite(self._soft_lower).all() and np.isfinite(self._soft_upper).all()
                and np.all(self._soft_upper > self._soft_lower)):
            raise ValueError("Invalid arm joint limits")
        self._anchor_frame = self._frame("waist_z_link")
        self._torso_frame = self._frame("torso_link")
        self._wrist_frames = {s: self._frame(f"{p}_wrist_z_link")
                              for s, p in (("left", "l"), ("right", "r"))}
        # ELF3 wrist pitch is within +-75 degrees, so its second XYZ branch
        # cannot be legal. Do not construct it unless the model allows it.
        self._alternate_wrist = tuple(
            self._soft_lower[i] < -np.pi/2 or self._soft_upper[i] > np.pi/2
            for i in (5, 12))
        self._geometry = self._read_geometry(urdf_path)
        self._global_angles = np.linspace(-np.pi, np.pi, 128, endpoint=False)
        self._local_angles = np.linspace(-.25, .25, 51)

    def _frame(self, name):
        if not self.model.existFrame(name):
            raise ValueError(f"Required ELF3 frame missing: {name}")
        return self.model.getFrameId(name)

    @staticmethod
    def _read_geometry(path):
        """Fail explicitly if a replacement URDF is not this analytic topology."""
        joints = {j.attrib["name"]: j for j in ET.parse(path).getroot().findall("joint")}
        geometry = {}
        axes = np.eye(3)[[1, 0, 2, 1, 0, 1, 2]]
        for side, offset in (("left", 0), ("right", 7)):
            chain = [joints[n] for n in ARM_JOINTS[offset:offset + 7]]
            origins = []
            parent = "torso_link"
            for joint, axis in zip(chain, axes):
                origin = joint.find("origin")
                xyz = np.fromstring(origin.get("xyz", "0 0 0"), sep=" ")
                rpy = np.fromstring(origin.get("rpy", "0 0 0"), sep=" ")
                actual_axis = np.fromstring(joint.find("axis").get("xyz"), sep=" ")
                if (joint.get("type") != "revolute" or
                        joint.find("parent").get("link") != parent or
                        not np.allclose(rpy, 0., atol=1.e-10) or
                        not np.allclose(actual_axis, axis, atol=1.e-10)):
                    raise ValueError(f"Unsupported analytic arm topology: {joint.get('name')}")
                parent = joint.find("child").get("link")
                origins.append(xyz)
            upper, forearm = -origins[3][2], origins[4][0]
            expected = np.zeros((7, 3))
            expected[0] = origins[0]
            expected[3, 2], expected[4, 0] = -upper, forearm
            if upper <= 0 or forearm <= 0 or not np.allclose(origins, expected, atol=1.e-10):
                raise ValueError("Analytic IK requires intersecting shoulder and wrist axes")
            geometry[side] = (origins[0], upper, forearm)
        return geometry

    @property
    def has_measurement(self):
        return self._has_measurement

    @property
    def measured_arm_positions(self):
        return self._measured[self._arm_q_indices].astype(np.float32)

    def update_measured(self, names, positions):
        seen = set()
        for name, value in zip(names, positions):
            if name in self._name_to_q and math.isfinite(float(value)):
                self._measured[self._name_to_q[name]] = value
                if name in ARM_JOINTS:
                    seen.add(name)
        np.clip(self._measured, self.model.lowerPositionLimit,
                self.model.upperPositionLimit, out=self._measured)
        complete = len(seen) == 14
        self._has_measurement |= complete
        return complete

    def _fk(self, arm_positions=None):
        configuration = self._measured.copy()
        if arm_positions is not None:
            configuration[self._arm_q_indices] = arm_positions
        pin.forwardKinematics(self.model, self.data, configuration)
        pin.updateFramePlacements(self.model, self.data)

    def wrist_poses(self, arm_positions=None):
        if not self.has_measurement:
            return {}
        self._fk(arm_positions)
        anchor = self.data.oMf[self._anchor_frame]
        return {s: (anchor.inverse() * self.data.oMf[f]).homogeneous.copy()
                for s, f in self._wrist_frames.items()}

    def _solve_side(self, side, wrist, orientation, seed, elbow_reference):
        shoulder, upper, forearm = self._geometry[side]
        offset = 0 if side == "left" else 7
        lower, higher = self._soft_lower[offset:offset+7], self._soft_upper[offset:offset+7]
        displacement = wrist - shoulder
        distance = np.linalg.norm(displacement)
        if distance < 1.e-9:
            return seed.copy(), 0., False
        axis = displacement / distance
        # Reach projection uses only the URDF elbow range and link lengths.
        smin = min(np.sin(lower[3]), np.sin(higher[3]))
        smax = 1. if lower[3] <= np.pi/2 <= higher[3] else max(np.sin(lower[3]), np.sin(higher[3]))
        sine = np.clip((distance**2 - upper**2 - forearm**2)/(2*upper*forearm), smin, smax)
        reach = np.sqrt(upper**2 + forearm**2 + 2*upper*forearm*sine)
        center_distance = (upper**2 - forearm**2 + reach**2)/(2*reach)
        radius = np.sqrt(max(0., upper**2 - center_distance**2))
        seed_shoulder = rotation_y(seed[0]) @ rotation_x(seed[1]) @ rotation_z(seed[2])
        # Transport the last elbow direction onto the new wrist-axis plane.
        radial = -seed_shoulder[:, 2]
        radial = radial - axis * np.dot(axis, radial)
        if np.linalg.norm(radial) < 1.e-7:
            radial = np.cross(seed_shoulder[:, 1], axis)
            if np.cos(seed[3]) < 0:
                radial *= -1
        if np.linalg.norm(radial) < 1.e-7:
            basis = np.eye(3)[np.argmin(np.abs(axis))]
            radial = basis - axis * np.dot(axis, basis)
        radial /= np.linalg.norm(radial)
        tangent = np.cross(axis, radial)
        if self.posture_weights is not None:
            # Only a search seed: the objective below selects the final elbow.
            # Human skeleton data must not affect this mode, even its sampling.
            elbow_reference = np.array([0., 0., -upper])
        reference_angle = 0.
        confidence = 0.
        if elbow_reference is not None and np.isfinite(elbow_reference).all():
            projected = elbow_reference - axis * np.dot(axis, elbow_reference)
            norm = np.linalg.norm(projected)
            if norm > 1.e-9:
                reference_angle = np.arctan2(np.dot(projected, tangent), np.dot(projected, radial))
                # Degenerate human/robot elbow circles cannot define a stable direction.
                confidence = min(1., norm/.02, radius/.02)
        blended_cos = 1. - confidence + confidence*np.cos(reference_angle)
        blended_sin = confidence*np.sin(reference_angle)
        preferred = (np.arctan2(blended_sin, blended_cos)
                     if np.hypot(blended_sin, blended_cos) > 1.e-9 else 0.)
        # At singularities tiny Cartesian roundoff can produce large Euler
        # changes. The exact current solution remains a candidate when its
        # wrist already matches; a different skeleton reference can still win.
        seed_elbow = shoulder - upper*seed_shoulder[:, 2]
        seed_forearm_rotation = seed_shoulder @ rotation_y(seed[3])
        seed_wrist = seed_elbow + forearm*seed_forearm_rotation[:, 0]
        seed_orientation = (seed_forearm_rotation @ rotation_x(seed[4])
                            @ rotation_y(seed[5]) @ rotation_z(seed[6]))
        seed_matches = (np.linalg.norm(seed_wrist-wrist) < 1.e-9 and
                        np.linalg.norm(seed_orientation-orientation) < 1.e-8)
        if self.posture_weights is None and seed_matches and abs(preferred) < 1.e-12:
            return seed.copy(), 0., True
        angles = np.concatenate((self._global_angles, self._local_angles,
                                 [preferred], preferred + self._local_angles))
        elbow_base = np.arcsin(sine)
        elbow_branches = ((elbow_base,) if abs(elbow_base-np.pi/2) < 1.e-10
                          else (elbow_base, np.pi-elbow_base))

        def candidates_for(search_angles):
            directions = (np.cos(search_angles)[:, None]*radial
                          + np.sin(search_angles)[:, None]*tangent)
            z = -(center_distance*axis + radius*directions)/upper
            candidates, candidate_angles = [], []
            for elbow in elbow_branches:
                if not lower[3] - 1.e-9 <= elbow <= higher[3] + 1.e-9:
                    continue
                y = np.cross(axis, directions) * (1. if np.cos(elbow) >= 0 else -1.)
                x = np.cross(y, z)
                shoulder_rotations = np.stack((x, y, z), axis=2)
                tail = rotation_y(-elbow) @ np.swapaxes(shoulder_rotations, 1, 2) @ orientation
                b = np.arcsin(np.clip(tail[:, 0, 2], -1., 1.))
                a = np.arctan2(-tail[:, 1, 2], tail[:, 2, 2])
                c = np.arctan2(-tail[:, 0, 1], tail[:, 0, 0])
                wrist_first = np.column_stack((a, b, c))
                wrist_branches = [wrist_first]
                if self._alternate_wrist[offset // 7]:
                    wrist_branches.append(wrap(np.column_stack((a + np.pi, np.pi - b, c + np.pi))))
                for shoulder_q in shoulder_branches(shoulder_rotations, seed):
                    for wrist_q in wrist_branches:
                        q = np.column_stack((shoulder_q, np.full(len(search_angles), elbow), wrist_q))
                        valid = np.all((q >= lower-1.e-9) & (q <= higher+1.e-9), axis=1)
                        candidates.append(q[valid])
                        candidate_angles.append(search_angles[valid])
            if seed_matches:
                candidates.append(seed[None, :])
                candidate_angles.append(np.zeros(1))
            if not candidates:
                return np.empty((0, 7)), np.empty(0)
            return np.concatenate(candidates), np.concatenate(candidate_angles)

        def choose(q, a):
            delta = q - seed
            movement = np.max(np.abs(delta), axis=1)
            within_step = movement <= self.maximum_joint_step + 1.e-9
            if self.posture_weights is not None:
                posture_weight, smooth_weight = self.posture_weights
                cost = (posture_weight*np.sum(q**2, axis=1)
                        + smooth_weight*np.sum(delta**2, axis=1))
            elif np.any(within_step):
                cost = 1. - np.cos(a-preferred) + 1.e-4*np.sum(delta**2, axis=1)
            else:
                cost = movement + .01*(1. - np.cos(a-preferred))
            if np.any(within_step):
                cost[~within_step] = np.inf
            return int(np.argmin(cost))

        q, a = candidates_for(angles)
        if not len(q):
            return seed.copy(), 0., False
        chosen = choose(q, a)
        if self.posture_weights is not None:
            # Refine the minimum on the elbow circle, not by averaging joint
            # outputs (which would change the wrist pose). Keep the best known
            # candidate in every pass, including at singularities/limit edges.
            for width, count in ((.05, 101), (.001, 41)):
                fine_q, fine_a = candidates_for(a[chosen] + np.linspace(-width, width, count))
                q = np.concatenate((q[chosen:chosen+1], fine_q))
                a = np.concatenate((a[chosen:chosen+1], fine_a))
                chosen = choose(q, a)
        delta = q - seed
        movement = np.max(np.abs(delta), axis=1)
        scale = min(1., self.maximum_joint_step/max(movement[chosen], 1.e-12))
        result = np.clip(seed + scale*delta[chosen], lower, higher)
        actual_shoulder = rotation_y(result[0]) @ rotation_x(result[1]) @ rotation_z(result[2])
        actual_radial = -actual_shoulder[:, 2]
        change = np.arctan2(np.dot(actual_radial, tangent), np.dot(actual_radial, radial))
        return result, float(abs(change)) if radius > 1.e-8 else 0., True

    def solve(self, positions, orientations, *, reference_positions=None,
              active_sides=(True, True), elbow_references=None):
        def invalid(reason):
            return ArmIkResult(False, None, reason, math.inf, math.inf, math.inf, -math.inf, 0)
        if not self.has_measurement:
            return invalid("missing_measurement")
        positions, orientations = np.asarray(positions, dtype=float), np.asarray(orientations, dtype=float)
        seed = np.asarray(self.measured_arm_positions if reference_positions is None
                          else reference_positions, dtype=float)
        if (positions.shape != (2, 3) or orientations.shape != (2, 4) or seed.shape != (14,)
                or not all(np.isfinite(v).all() for v in (positions, orientations, seed))
                or np.any(np.linalg.norm(orientations, axis=1) < 1.e-9)
                or len(active_sides) != 2):
            return invalid("invalid_target")
        if np.any(seed < self._soft_lower-1.e-6) or np.any(seed > self._soft_upper+1.e-6):
            return invalid("seed_outside_limits")
        output = seed.copy()
        if not any(active_sides):
            margin = np.min(np.minimum(output-self._soft_lower, self._soft_upper-output))
            return ArmIkResult(True, output.astype(np.float32), "held", 0., 0., 0., float(margin), 0)
        references = (np.zeros((2, 3)) if self.posture_weights is not None or elbow_references is None
                      else np.asarray(elbow_references, dtype=float).reshape(2, 3))
        self._fk(seed)
        torso_from_anchor = self.data.oMf[self._torso_frame].inverse() * self.data.oMf[self._anchor_frame]
        target_rotations = [pin.Quaternion(*(q/np.linalg.norm(q))).matrix() for q in orientations]
        swivel, found = 0., True
        for i, side in enumerate(("left", "right")):
            if not active_sides[i]:
                continue
            part = slice(i*7, (i+1)*7)
            target = torso_from_anchor * pin.SE3(target_rotations[i], positions[i])
            output[part], change, feasible = self._solve_side(
                side, target.translation, target.rotation, seed[part],
                torso_from_anchor.rotation @ references[i])
            swivel, found = max(swivel, change), found and feasible
        # Validate the actual bounded command, not the unconstrained candidate.
        output = output.astype(np.float32)
        actual = self.wrist_poses(output)
        pe = max(np.linalg.norm(actual[s][:3, 3]-positions[i])
                 for i, s in enumerate(("left", "right")) if active_sides[i])
        re = max(np.linalg.norm(pin.log3(actual[s][:3, :3].T @ target_rotations[i]))
                 for i, s in enumerate(("left", "right")) if active_sides[i])
        success = bool(found and pe <= self.maximum_position_error and re <= self.maximum_orientation_error)
        reason = "ok" if success else ("bounded_step_or_reach" if found else "no_feasible_branch")
        return ArmIkResult(success, output, reason, float(pe), float(re),
                           float(np.max(np.abs(output-seed))),
                           float(np.min(np.minimum(output-self._soft_lower, self._soft_upper-output))),
                           int(sum(active_sides)), swivel)
