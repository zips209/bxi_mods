"""SE(3) clutch mapping for independent arm teleoperation."""

from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np


@dataclass(frozen=True, slots=True)
class ClutchUpdate:
    """Result of applying one clutch sample."""

    target: np.ndarray
    engaged: bool
    event: str | None
    initialized: bool


class ArmClutch:
    """Freeze an arm while disengaged and rebase without a target jump."""

    def __init__(
        self,
        grip_threshold: float = 0.5,
        rotation_mode: str = "anchor",
    ) -> None:
        threshold = float(grip_threshold)
        if not math.isfinite(threshold) or not 0.0 <= threshold <= 1.0:
            raise ValueError("grip_threshold must be within [0, 1]")
        if rotation_mode not in ("anchor", "world"):
            raise ValueError("rotation_mode must be 'anchor' or 'world'")
        self.grip_threshold = threshold
        self.rotation_mode = rotation_mode
        self._engaged = False
        self._ever_engaged = False
        self._rearm_required = True
        self._previous_grip: float | None = None
        self._hand_anchor: np.ndarray | None = None
        self._robot_anchor: np.ndarray | None = None
        self._target: np.ndarray | None = None

    @staticmethod
    def _valid_pose(value: object, name: str) -> np.ndarray:
        pose = np.asarray(value, dtype=np.float64)
        if pose.shape != (4, 4) or not np.isfinite(pose).all():
            raise ValueError(f"{name} must be a finite 4x4 matrix")
        # These transforms come from normalized quaternions or robot FK.
        # Rechecking R.T @ R, determinant and the last row on every tick adds
        # no information; shape/finite checks cover the API boundary here.
        return pose.copy()

    @staticmethod
    def _grip_value(value: object) -> float:
        grip = float(value)
        if not math.isfinite(grip):
            raise ValueError("grip value must be finite")
        return float(np.clip(grip, 0.0, 1.0))

    @property
    def engaged(self) -> bool:
        return self._engaged

    @property
    def initialized(self) -> bool:
        return self._target is not None

    @property
    def target(self) -> np.ndarray | None:
        return None if self._target is None else self._target.copy()

    @property
    def hand_anchor(self) -> np.ndarray | None:
        return None if self._hand_anchor is None else self._hand_anchor.copy()

    @property
    def robot_anchor(self) -> np.ndarray | None:
        return None if self._robot_anchor is None else self._robot_anchor.copy()

    def force_disengage(self) -> bool:
        """Disengage and require a full release before the next engagement."""

        changed = self._engaged
        self._engaged = False
        self._rearm_required = True
        return changed

    def rebase(self, robot_pose: object) -> None:
        """Replace an external-motion target and require release before re-engaging."""
        self._target = self._valid_pose(robot_pose, "robot_pose")
        self._robot_anchor = self._target.copy()
        self._hand_anchor = None
        self._engaged = False
        self._ever_engaged = True
        self._rearm_required = True
        self._previous_grip = None

    def update(
        self,
        hand_pose: object,
        grip: object,
        robot_pose: object,
        *,
        held_pose: object | None = None,
    ) -> ClutchUpdate:
        """Apply a hand sample.

        The robot target is initialized from the measured robot pose and then
        held while disengaged. A rising grip edge captures the current hand
        pose as a new anchor without moving the robot target.
        """

        hand = self._valid_pose(hand_pose, "hand_pose")
        robot = self._valid_pose(robot_pose, "robot_pose")
        current_grip = self._grip_value(grip)
        if self._target is None or not self._ever_engaged:
            self._target = robot

        previous = self._previous_grip
        self._previous_grip = current_grip
        event: str | None = None
        pressed = current_grip > self.grip_threshold
        was_pressed = previous is not None and previous > self.grip_threshold

        # The bridge supplies FK of the last published joint command. Rebase
        # from that reachable pose, not an IK target the arm never reached.
        if held_pose is not None and (not pressed or not self._engaged):
            self._target = self._valid_pose(held_pose, "held_pose")

        if not pressed:
            self._rearm_required = False
            if self._engaged:
                self._engaged = False
                event = "disengaged"
        elif pressed and not was_pressed and not self._rearm_required:
            self._hand_anchor = hand
            self._robot_anchor = self._target.copy()
            self._engaged = True
            self._ever_engaged = True
            event = "engaged"

        if self._engaged:
            assert self._hand_anchor is not None
            assert self._robot_anchor is not None
            translation_delta = hand[:3, 3] - self._hand_anchor[:3, 3]
            target = np.eye(4, dtype=np.float64)
            if self.rotation_mode == "anchor":
                rotation_delta = self._hand_anchor[:3, :3].T @ hand[:3, :3]
                target[:3, :3] = self._robot_anchor[:3, :3] @ rotation_delta
            else:
                rotation_delta = hand[:3, :3] @ self._hand_anchor[:3, :3].T
                target[:3, :3] = rotation_delta @ self._robot_anchor[:3, :3]
            target[:3, 3] = self._robot_anchor[:3, 3] + translation_delta
            self._target = target

        return ClutchUpdate(
            target=self._target.copy(),
            engaged=self._engaged,
            event=event,
            initialized=True,
        )


__all__ = ["ArmClutch", "ClutchUpdate"]
