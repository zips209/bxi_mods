"""Fixed-endpoint half-body grippers; no hard-stop calibration."""

from __future__ import annotations

from dataclasses import dataclass
import math
import time
from threading import Lock
from typing import TYPE_CHECKING

import communication.msg as bxi_msg
from rclpy.qos import QoSProfile
from std_msgs.msg import Float32

from .gripper_endpoints import load_gripper_endpoints
from .gripper import (
    BxiMotor,
    JointControl,
    MotorFeedback,
)

if TYPE_CHECKING:
    from bxi_example_py_elf3.framework.mod_api import LoggerLike, RobotControlContext


@dataclass(frozen=True, slots=True)
class GripperConfig:
    enabled: bool = False
    enable_interval_s: float = 1.0
    left_bus: int = 5
    right_bus: int = 6
    can_id: int = 1
    master_id: int = 0x11
    kp: float = 20.0
    kd: float = 1.0
    endpoints_file: str = "/home/bxi/tools/robot/gripper/config.yaml"
    response_timeout_s: float = 1.0
    feedback_timeout_s: float = 0.3
    abort_torque: float = 1.0
    maximum_mos_temperature_c: int = 80
    maximum_motor_temperature_c: int = 80


class GripperSession:
    """Fixed endpoints with original startup checks and direct trigger mapping."""

    def __init__(self, config: GripperConfig) -> None:
        self.config = config
        self.enabled = bool(config.enabled)
        self._validate_config()
        self._buses = (int(config.left_bus), int(config.right_bus))
        self._endpoints: dict[int, tuple[float, float]] = {}
        self._triggers: dict[int, float] = {}
        self._startup_checked: set[int] = set()
        self._started_at = 0.0
        self._logger: LoggerLike | None = None
        self._active = False
        self._armed = False
        self._faulted = False
        self._available = not self.enabled
        self._last_enable_time: float | None = None
        self._subscriptions = []
        self._publisher = None
        self._feedback_lock = Lock()
        self._feedback: dict[int, MotorFeedback] = {}
        self._bad_feedback_warned = False

    @property
    def available(self) -> bool:
        return self._available

    @property
    def logger(self) -> LoggerLike:
        if self._logger is None:
            raise RuntimeError("gripper logger is not bound")
        return self._logger

    def _validate_config(self) -> None:
        config = self.config
        if config.enable_interval_s <= 0.0:
            raise ValueError("gripper enable_interval_s must be positive")
        ids = (config.left_bus, config.right_bus, config.can_id, config.master_id)
        if min(ids) < 0:
            raise ValueError("gripper bus and CAN IDs must be non-negative")
        if config.left_bus == config.right_bus:
            raise ValueError("left and right gripper buses must differ")
        if max(config.left_bus, config.right_bus) > 0xFF:
            raise ValueError("gripper bus must fit in uint8")
        if max(config.can_id, config.master_id) > 0x7FF:
            raise ValueError("gripper CAN IDs must be standard 11-bit IDs")
        gains = (config.kp, config.kd)
        if not all(math.isfinite(value) and value >= 0.0 for value in gains):
            raise ValueError("gripper gains must be finite and non-negative")

    def bind(self, ctx: RobotControlContext, logger: LoggerLike) -> None:
        self._logger = logger
        if not self.enabled:
            return
        packet_type = getattr(
            bxi_msg,
            "CANFDPacket",
            getattr(bxi_msg, "CanfdPacket", None),
        )
        if packet_type is None:
            self.enabled = False
            self._available = True
            self.logger.warning(
                "半身遥操夹爪已禁用：缺少communication.msg.CANFDPacket；双臂遥操仍可用"
            )
            return
        self._subscriptions = [
            ctx.ros_node.create_subscription(
                Float32,
                "pico/left_trigger",
                self._left_trigger_callback,
                QoSProfile(depth=1),
            ),
            ctx.ros_node.create_subscription(
                Float32,
                "pico/right_trigger",
                self._right_trigger_callback,
                QoSProfile(depth=1),
            ),
            ctx.ros_node.create_subscription(
                packet_type,
                "canfd_packet/rx",
                self._feedback_callback,
                QoSProfile(depth=100),
            ),
        ]
        self._publisher = ctx.ros_node.create_publisher(
            packet_type,
            "canfd_packet/tx",
            QoSProfile(depth=100),
        )
        self._available = True

    def unbind(self, ctx: RobotControlContext) -> None:
        if self._active and self._publisher is not None:
            self._disable()
        for subscription in self._subscriptions:
            ctx.ros_node.destroy_subscription(subscription)
        self._subscriptions.clear()
        with self._feedback_lock:
            self._feedback.clear()
        if self._publisher is not None:
            ctx.ros_node.destroy_publisher(self._publisher)
            self._publisher = None

    def enter(self) -> None:
        if not self.enabled or self._publisher is None:
            return
        self._endpoints = load_gripper_endpoints(self.config.endpoints_file, self._buses)
        now = time.monotonic()
        self._start(now)
        self._publish_enable(now)
        self._armed = True
        self.logger.info(
            "半身遥操夹爪已读取 tools 标定端点，启动反馈检查后按扳机开度控制"
        )

    def exit(self) -> None:
        if self.enabled and self._publisher is not None:
            self._disable()
        self._active = False
        self._armed = False
        self._faulted = False
        self._last_enable_time = None
        with self._feedback_lock:
            self._feedback.clear()

    @staticmethod
    def _valid_trigger(value: object) -> float | None:
        try:
            result = float(value)
        except (TypeError, ValueError):
            return None
        if not math.isfinite(result):
            return None
        return min(1.0, max(0.0, result))

    def _set_trigger(self, bus: int, message: Float32) -> None:
        value = self._valid_trigger(message.data)
        if value is not None:
            with self._feedback_lock:
                if self._active:
                    self._triggers[bus] = value

    def _left_trigger_callback(self, message: Float32) -> None:
        self._set_trigger(self._buses[0], message)

    def _right_trigger_callback(self, message: Float32) -> None:
        self._set_trigger(self._buses[1], message)

    def _feedback_callback(self, message) -> None:
        if not self._active:
            return
        bus = int(message.bus)
        if bus not in self._buses:
            return
        if int(message.frame.can_id) & 0x7FF != int(self.config.master_id):
            return
        try:
            if int(message.frame.len) != 8:
                raise ValueError(f"expected 8 feedback bytes, got {int(message.frame.len)}")
            feedback = BxiMotor.unpack_feedback(
                message.frame.data,
                received_at=time.monotonic(),
            )
            if feedback.motor_id != int(self.config.can_id):
                return
        except (TypeError, ValueError) as exc:
            if not self._bad_feedback_warned:
                self.logger.warning(f"忽略非法夹爪响应帧：{exc}")
                self._bad_feedback_warned = True
            return
        with self._feedback_lock:
            self._feedback[bus] = feedback

    def _start(self, now: float) -> None:
        self._armed = False
        self._faulted = False
        self._bad_feedback_warned = False
        self._last_enable_time = None
        self._started_at = now
        self._startup_checked.clear()
        with self._feedback_lock:
            self._feedback.clear()
            self._triggers.clear()
        self._active = True

    def _publish_enable(self, now: float) -> None:
        assert self._publisher is not None
        for bus in (self.config.left_bus, self.config.right_bus):
            self._publisher.publish(
                BxiMotor.build_motor_packet(
                    int(bus), int(self.config.can_id), BxiMotor.enter_motor_mode()
                )
            )
        self._last_enable_time = now

    def _refresh_enable(self, now: float) -> None:
        if (
            self._last_enable_time is None
            or now - self._last_enable_time >= self.config.enable_interval_s
        ):
            self._publish_enable(now)

    def _disable(self) -> None:
        if self._publisher is None:
            return
        for bus in (self.config.left_bus, self.config.right_bus):
            self._publisher.publish(
                BxiMotor.build_motor_packet(
                    int(bus), int(self.config.can_id), BxiMotor.exit_motor_mode()
                )
            )

    def _publish_target(self, bus: int, target: float, *, kp: float, kd: float) -> None:
        assert self._publisher is not None
        data = BxiMotor.pack_cmd(
            JointControl(p_des=float(target), kp=float(kp), kd=float(kd)),
            p_range=(-12.5, 12.5),
            v_range=(-45.0, 45.0),
            t_range=(-40.0, 40.0),
            kp_range=(0.0, 500.0),
            kd_range=(0.0, 5.0),
        )
        self._publisher.publish(
            BxiMotor.build_motor_packet(bus, int(self.config.can_id), data)
        )

    def _fail(self, reason: str) -> None:
        if self._faulted:
            return
        self._faulted = True
        self._disable()
        self.logger.error(f"半身遥操夹爪固定位置模式故障：{reason}；左右夹爪已退出电机模式")

    def _startup_fault(self, bus: int, feedback: MotorFeedback | None, now: float) -> str | None:
        """Original pre-control response/temperature/torque checks, once per entry.

        At the original calibrator's first sample its torque bias is zero and
        the filter is initialized to that sample. These startup semantics remain;
        no new continuous fault checks are applied after startup acceptance.
        """
        if feedback is None:
            return f"bus={bus} no response" if now - self._started_at >= self.config.response_timeout_s else None
        if now - feedback.received_at > self.config.feedback_timeout_s:
            return f"bus={bus} feedback timed out"
        if feedback.mos_temperature_c >= self.config.maximum_mos_temperature_c:
            return f"bus={bus} MOS temperature limit"
        if feedback.motor_temperature_c >= self.config.maximum_motor_temperature_c:
            return f"bus={bus} motor temperature limit"
        if abs(feedback.torque) >= self.config.abort_torque:
            return f"bus={bus} startup torque limit"
        return None

    def update(self, dt: float) -> None:
        del dt
        if not self.enabled or not self._active or self._faulted:
            return
        now = time.monotonic()
        with self._feedback_lock:
            feedback = dict(self._feedback)
            triggers = dict(self._triggers)
        for bus in self._buses:
            if bus in self._startup_checked:
                continue
            sample = feedback.get(bus)
            fault = self._startup_fault(bus, sample, now)
            if fault is not None:
                self._fail(fault)
                return
            if sample is not None:
                self._startup_checked.add(bus)
        self._refresh_enable(now)
        for bus in self._buses:
            if bus not in self._startup_checked:
                continue
            closed, opened = self._endpoints[bus]
            trigger = triggers.get(bus, 0.0)
            target = closed + (1.0 - trigger) * (opened - closed)
            self._publish_target(bus, target, kp=self.config.kp, kd=self.config.kd)


__all__ = ["GripperConfig", "GripperSession"]
