"""Per-motor torque feedback control for live gripper position targets."""

import math

DEFAULT_MAX_HOLD_TORQUE = 0.3
TORQUE_STEP = 80.0 / 4095  # The motor reports torque over ±40 N·m in 12 bits.


class HoldTorqueControl:
    def __init__(self, limit: float, kp: float) -> None:
        if type(limit) not in (int, float) or not 0.01 <= limit <= 40.0:
            raise ValueError("gripper max_hold_torque must be between 0.01 and 40 N·m")
        self.limit = limit
        self.kp = kp
        self.reset()

    def reset(self) -> None:
        self.position = None
        self.direction = 0.0
        self.holding = False
        self.last_sample = None

    def update(self, target: float, feedback) -> float:
        error = target - feedback.position
        if self.kp == 0.0 or error == 0.0:
            self.reset()
            return target

        direction = math.copysign(1.0, error)
        if direction != self.direction:
            self.direction = direction
            self.position = feedback.position
            self.holding = False

        load = direction * feedback.torque
        if not self.holding:
            if load < self.limit:
                # A live target can jump in one tick. Limit its proportional
                # effort while waiting for the motor's next torque sample.
                self.position = feedback.position + direction * min(abs(error), self.limit / self.kp)
            else:
                self.holding = True
                self.last_sample = feedback.received_at
        # Honor a target that retreats within the current direction immediately.
        if direction * (target - self.position) < 0.0:
            self.position = target

        if self.holding and feedback.received_at != self.last_sample:
            self.last_sample = feedback.received_at
            margin = self.limit - load
            if margin < 0.0:
                preload = max(0.0, direction * (self.position - feedback.position))
                relief = max(-margin, TORQUE_STEP) / self.kp
                self.position -= direction * min(preload, relief)
            elif margin >= TORQUE_STEP:
                remaining = max(0.0, direction * (target - self.position))
                self.position += direction * min(remaining, margin / self.kp)
        return self.position
