"""Walking lower body with clutch-repositioned PICO arm teleoperation."""

from __future__ import annotations

from dataclasses import dataclass
import math
import time
from threading import Lock
from typing import TYPE_CHECKING

import numpy as np
from rclpy.qos import QoSProfile, qos_profile_sensor_data
from sensor_msgs.msg import JointState, Joy
from trajectory_msgs.msg import JointTrajectory
from std_msgs.msg import Float32

from bxi_example_py_elf3.framework.mod_api import (
    EntryFrameProvider,
    JointCommandComposer,
    JointCommandLayer,
    JointLayout,
    JointTargetBuffer,
    MotorFrame,
    ResourceHandle,
    RobotControlState,
    RunningFrameProvider,
    StateBehavior,
)
from bxi_example_py_elf3.policies import HumanoidGaitPolicyLiteIsaaclab
from bxi_example_py_elf3.policies.joints import ELF3_POLICY_JOINTS

from .gravity import ARM_EFFORT_LIMITS, ARM_JOINTS, ArmGravityModel
from .gripper_session import GripperSession
from .arm_pose import (
    HEAD_JOINTS, RESET_FRAME_ID, FEEDBACK_TIMEOUT_S, PoseTarget, ResetTrajectory,
    head_positions, joint_positions, joint_limits,
)

if TYPE_CHECKING:
    from bxi_example_py_elf3.framework.mod_api import RobotControlContext


LEFT_ARM_JOINTS = ARM_JOINTS[:7]
RIGHT_ARM_JOINTS = ARM_JOINTS[7:]
ARM_LAYOUT = JointLayout(ARM_JOINTS, label="PICO dual-arm target")
HEAD_LAYOUT = JointLayout(HEAD_JOINTS, label="PICO head target")
UPPER_BODY_OUTPUT = JointLayout(
    (*ELF3_POLICY_JOINTS.names, *HEAD_JOINTS),
    label="upper-body teleop state output",
)


@dataclass(frozen=True, slots=True)
class UpperBodyClutchTeleopParams:
    reference_topic: str = "pico_clutch_control_joint_commands"
    robot_state_topic: str = "pico_clutch_control_joint_states"
    live_reference_timeout_s: float = 0.5
    grip_threshold: float = 0.5
    arm_gain_ramp_s: float = 0.4
    arm_kp_scale: float = 1.0
    gravity_scale: float = 1.0
    torque_limit_scale: float = 0.8
    friction_coulomb: tuple[float, ...] = (0.0,) * 7
    friction_viscous: tuple[float, ...] = (0.0,) * 7
    friction_smoothing_velocity: float = 0.1
    head_control_enabled: bool = False
    head_pitch_limit_rad: float = 0.5
    head_yaw_limit_rad: float = 1.0
    head_pitch_speed_rad_s: float = 0.3
    head_yaw_speed_rad_s: float = 0.5
    head_stick_deadzone: float = 0.15

    def __post_init__(self) -> None:
        if not self.reference_topic or not self.robot_state_topic:
            raise ValueError("PICO reference and robot-state topics must be non-empty")
        positive = (
            self.live_reference_timeout_s,
            self.arm_gain_ramp_s,
            self.friction_smoothing_velocity,
            self.head_pitch_limit_rad,
            self.head_yaw_limit_rad,
            self.head_pitch_speed_rad_s,
            self.head_yaw_speed_rad_s,
        )
        if not all(math.isfinite(value) and value > 0.0 for value in positive):
            raise ValueError("upper-body teleop positive parameters are invalid")
        # ELF3 URDF mechanical ranges; configured soft limits must stay inside.
        if self.head_pitch_limit_rad > 0.785 or self.head_yaw_limit_rad > 1.57:
            raise ValueError("head soft limits exceed ELF3 joint ranges")
        if not 0.0 <= self.grip_threshold <= 1.0:
            raise ValueError("grip_threshold must be within [0, 1]")
        if not 0.0 <= self.arm_kp_scale <= 2.0:
            raise ValueError("arm_kp_scale must be within [0, 2]")
        if not 0.0 <= self.gravity_scale <= 1.5:
            raise ValueError("gravity_scale must be within [0, 1.5]")
        if not 0.0 < self.torque_limit_scale <= 1.0:
            raise ValueError("torque_limit_scale must be within (0, 1]")
        if not 0.0 <= self.head_stick_deadzone < 1.0:
            raise ValueError("head_stick_deadzone must be within [0, 1)")
        for name, values in (
            ("friction_coulomb", self.friction_coulomb),
            ("friction_viscous", self.friction_viscous),
        ):
            if len(values) != 7 or any(
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(float(value))
                or float(value) < 0.0
                for value in values
            ):
                raise ValueError(
                    f"{name} must contain seven finite non-negative values"
                )


class UpperBodyClutchTeleopState(
    RobotControlState,
    EntryFrameProvider,
    RunningFrameProvider,
):
    """Half-body teleop: gait policy below, named PICO arms above."""

    _STANDARD_GRAVITY = 9.80665
    _HEAD_KP = 16.747
    _HEAD_KD = 1.066
    _HEAD_INPUT_TIMEOUT_S = 0.2

    def __init__(
        self,
        name: str,
        state_id: int,
        policy: ResourceHandle[HumanoidGaitPolicyLiteIsaaclab],
        gravity_model: ResourceHandle[ArmGravityModel],
        params: UpperBodyClutchTeleopParams,
        gripper: GripperSession,
    ) -> None:
        super().__init__(name, state_id, resources=(policy, gravity_model))
        self._policy = policy
        self._gravity_model = gravity_model
        self._params = params
        self._gripper = gripper

        self._reference_lock = Lock()
        self._reference_arm = np.zeros(14, dtype=np.float32)
        self._reference_received_at: float | None = None
        self._reset_reference_pending = False
        self._reset_controller_mode = False
        self._reset_plan = None
        self._reset_hold_arm = np.zeros(14, dtype=np.float32)
        self._reset_hold_head = None
        self._reset_head_start = None
        self._reset_arm_velocity = np.zeros(14, dtype=np.float32)
        self._reset_head_velocity = np.zeros(2, dtype=np.float32)
        self._head_received_at: float | None = None
        self._head_stick = np.zeros(2, dtype=np.float32)
        self._head_armed = False
        self._head_reset_reference = np.zeros(2, dtype=np.float32)
        self._head_reset_received_at: float | None = None
        self._left_grip = 0.0
        self._right_grip = 0.0
        self._reference_snapshot = np.zeros(14, dtype=np.float32)
        self._grip_snapshot = np.zeros(2, dtype=np.float32)
        self._grip_armed = np.zeros(2, dtype=bool)
        self._arm_engaged = np.zeros(2, dtype=bool)

        self._arm_target = JointTargetBuffer(ARM_LAYOUT)
        self._head_target = JointTargetBuffer(HEAD_LAYOUT)
        self._head_target.kp.fill(self._HEAD_KP)
        self._head_target.kd.fill(self._HEAD_KD)
        self._composer: JointCommandComposer | None = None
        self._policy_arm_indices: np.ndarray | None = None
        self._output_arm_indices: np.ndarray | None = None
        self._robot_arm_indices: np.ndarray | None = None
        self._policy_layout = None
        self._robot_layout = None
        self._tracking_blend = np.zeros(2, dtype=np.float32)
        self._arm_positions = np.empty(14, dtype=np.float64)
        self._arm_torques = np.empty(14, dtype=np.float64)
        self._gravity = np.empty(3, dtype=np.float64)
        self._friction_coulomb = np.tile(
            np.asarray(params.friction_coulomb, dtype=np.float64), 2
        )
        self._friction_viscous = np.tile(
            np.asarray(params.friction_viscous, dtype=np.float64), 2
        )
        self._friction_enabled = bool(
            np.any(self._friction_coulomb) or np.any(self._friction_viscous)
        )
        self._torque_limits = np.tile(ARM_EFFORT_LIMITS, 2)
        self._torque_limits *= params.torque_limit_scale
        self._negative_torque_limits = -self._torque_limits
        self._subscriptions = []
        self._robot_state_publisher = None
        self._robot_state_message: JointState | None = None
        self._last_robot_state_publish = 0.0
        self._last_running_frame: MotorFrame | None = None
        self._reference_was_fresh = False
        self._invalid_reference_warned = False

    @property
    def policy(self) -> HumanoidGaitPolicyLiteIsaaclab:
        return self._policy.get()

    @property
    def gravity_model(self) -> ArmGravityModel:
        return self._gravity_model.get()

    def on_bind(self, ctx: RobotControlContext) -> None:
        self._ros_clock = ctx.ros_node.get_clock()
        qos = QoSProfile(
            depth=1,
            durability=qos_profile_sensor_data.durability,
            reliability=qos_profile_sensor_data.reliability,
        )
        self._subscriptions = [
            ctx.ros_node.create_subscription(
                JointTrajectory,
                self._params.reference_topic + "/reset",
                self._reset_plan_callback,
                1,
            ),
            ctx.ros_node.create_subscription(
                JointState,
                self._params.reference_topic,
                self._reference_callback,
                qos,
            ),
            ctx.ros_node.create_subscription(
                Float32,
                "pico_clutch/left_grip",
                self._left_grip_callback,
                qos,
            ),
            ctx.ros_node.create_subscription(
                Float32,
                "pico_clutch/right_grip",
                self._right_grip_callback,
                qos,
            ),
        ]
        if self._params.head_control_enabled:
            self._subscriptions.append(ctx.ros_node.create_subscription(
                Joy, "pico_clutch/head_stick", self._head_stick_callback, qos
            ))
        self._robot_state_publisher = ctx.ros_node.create_publisher(
            JointState, self._params.robot_state_topic, qos
        )
        self._gripper.bind(ctx, self.logger)

    def on_unbind(self, ctx: RobotControlContext) -> None:
        self._gripper.unbind(ctx)
        for subscription in self._subscriptions:
            ctx.ros_node.destroy_subscription(subscription)
        self._subscriptions.clear()
        if self._robot_state_publisher is not None:
            ctx.ros_node.destroy_publisher(self._robot_state_publisher)
            self._robot_state_publisher = None

    def _reference_callback(self, message: JointState) -> None:
        with self._reference_lock:
            if message.header.frame_id == RESET_FRAME_ID and self._reset_controller_mode:
                # The bridge's sampled stream is for legacy consumers/diagnostics.
                # The motor loop owns time while executing or holding a reset plan.
                self._reference_received_at = time.monotonic()
                return
        if len(message.name) != len(message.position) or len(set(message.name)) != len(
            message.name
        ):
            return
        by_name = dict(zip(message.name, message.position))
        if not all(name in by_name for name in ARM_JOINTS):
            if not self._invalid_reference_warned:
                self.logger.warning("忽略缺少具名双臂关节的PICO解算结果")
                self._invalid_reference_warned = True
            return
        arm = np.asarray([by_name[name] for name in ARM_JOINTS], dtype=np.float32)
        if not np.isfinite(arm).all():
            if not self._invalid_reference_warned:
                self.logger.warning("忽略包含非有限值的PICO解算结果")
                self._invalid_reference_warned = True
            return
        head = None
        if message.header.frame_id == RESET_FRAME_ID and any(name in by_name for name in HEAD_JOINTS):
            try:
                if not self._params.head_control_enabled:
                    raise ValueError("head control is disabled")
                head = head_positions(message.name, message.position)
                stamp_ns = message.header.stamp.sec * 1_000_000_000 + message.header.stamp.nanosec
                age = (self._ros_clock.now().nanoseconds - stamp_ns) / 1e9
                limits = np.array([self._params.head_pitch_limit_rad, self._params.head_yaw_limit_rad])
                current = self._head_target.position
                if (not 0.0 <= age <= self._HEAD_INPUT_TIMEOUT_S
                        or np.any(head < np.minimum(-limits, current) - 1e-6)
                        or np.any(head > np.maximum(limits, current) + 1e-6)
                        or np.max(np.abs(head - current)) > 0.12 + 1e-6):
                    raise ValueError("head reset reference is stale or exceeds configured limits")
            except (ValueError, TypeError) as exc:
                if not self._invalid_reference_warned:
                    self.logger.warning(f"忽略无效的头部复位参考：{exc}")
                    self._invalid_reference_warned = True
                return
        with self._reference_lock:
            if message.header.frame_id != RESET_FRAME_ID:
                self._reset_controller_mode = False
                self._reset_plan = None
                self._reset_arm_velocity.fill(0.0)
                self._reset_head_velocity.fill(0.0)
            np.copyto(self._reference_arm, arm)
            self._reference_received_at = time.monotonic()
            if message.header.frame_id == RESET_FRAME_ID:
                self._reset_reference_pending = True
            if head is not None:
                self._head_reset_reference[:] = head
                self._head_reset_received_at = time.monotonic() - age
                self._head_armed = False
        self._invalid_reference_warned = False

    def _reset_plan_callback(self, message: JointTrajectory) -> None:
        """Accept a timed reset independently of the PICO input/bridge clock."""
        try:
            stamp = message.header.stamp
            age = (self._ros_clock.now().nanoseconds
                   - stamp.sec * 1_000_000_000 - stamp.nanosec) / 1e9
            if not 0.0 <= age <= FEEDBACK_TIMEOUT_S:
                raise ValueError("reset request is stale")
            if not message.points:
                with self._reference_lock:
                    self._reset_plan = None
                    self._reset_arm_velocity.fill(0.0)
                    self._reset_head_velocity.fill(0.0)
                return
            if len(message.points) != 2:
                raise ValueError("reset requires start and goal points")
            first, last = message.points
            names = message.joint_names
            if set(names) not in (set(ARM_JOINTS), set((*ARM_JOINTS, *HEAD_JOINTS))):
                raise ValueError("reset must contain all arm joints and optional head joints")
            start = joint_positions(names, first.positions)
            goal = joint_positions(names, last.positions)
            duration = last.time_from_start.sec + last.time_from_start.nanosec / 1e9
            if not math.isfinite(duration) or duration <= 0.0:
                raise ValueError("reset duration must be positive")
            head_start = head_goal = None
            if set(HEAD_JOINTS).issubset(names):
                if not self._params.head_control_enabled:
                    raise ValueError("head control is disabled")
                head_start = head_positions(names, first.positions)
                head_goal = head_positions(names, last.positions)
                if np.any(np.abs(head_goal) > [self._params.head_pitch_limit_rad,
                                              self._params.head_yaw_limit_rad]):
                    raise ValueError("reset goal exceeds head soft limits")
            trajectory = ResetTrajectory(start, PoseTarget(0, duration, goal, head_goal),
                                         time.monotonic() - age, np.minimum(joint_limits()[2], 6.0),
                                         head_start=head_start)
        except (ValueError, TypeError, OverflowError) as exc:
            self.logger.warning(f"复位请求未执行：{exc}")
            return
        with self._reference_lock:
            self._reset_plan = trajectory
            self._reset_controller_mode = True
            self._reset_hold_arm[:] = self._arm_target.position
            self._reset_head_start = head_start
            self._reset_hold_head = (None if head_start is None
                                     else self._head_target.position.copy())
            self._reset_reference_pending = True
            self._reset_arm_velocity.fill(0.0)
            self._reset_head_velocity.fill(0.0)
            self._head_armed = False

    def _sample_reset(self, ctx: RobotControlContext) -> None:
        """One nonblocking analytic sample per motor cycle; no arrival gate."""
        with self._reference_lock:
            if not self._reset_controller_mode:
                return
            self._reset_arm_velocity.fill(0.0)
            self._reset_head_velocity.fill(0.0)
            trajectory = self._reset_plan
            if trajectory is not None:
                now = time.monotonic()
                feedback_age = (self._ros_clock.now().nanoseconds
                                - ctx.robot_joints.timestamp_ns) / 1e9
                arm, velocity, done = trajectory.sample_state(now)
                head = None
                step = float(np.max(np.abs(arm - self._reset_hold_arm)))
                if trajectory.target.head_positions is not None:
                    head, head_velocity = trajectory.sample_head(now)
                    step = max(step, float(np.max(np.abs(head - self._reset_hold_head))))
                if not 0.0 <= feedback_age <= FEEDBACK_TIMEOUT_S or step > 0.12 + 1e-6:
                    self._reset_plan = None
                    self.logger.warning("复位中止：反馈过期或控制周期单步超限，保持最后指令")
                else:
                    self._reset_hold_arm[:] = arm
                    self._reset_arm_velocity[:] = velocity
                    if head is not None:
                        self._reset_hold_head[:] = head
                        self._head_target.position[:] = head
                        self._head_reset_reference[:] = head
                        self._reset_head_velocity[:] = head_velocity
                        self._head_reset_received_at = now
                        self._head_armed = False
                    if done:
                        self._reset_plan = None
                        self._reset_controller_mode = False
                        self._reference_arm[:] = self._reset_hold_arm
                        self.logger.info("复位轨迹完成，退出复位模式并保持目标；不等待实测到位")
            self._reference_snapshot[:] = self._reset_hold_arm

    @staticmethod
    def _valid_button(value: float) -> float | None:
        if not math.isfinite(value):
            return None
        return min(1.0, max(0.0, value))

    def _left_grip_callback(self, message: Float32) -> None:
        value = self._valid_button(message.data)
        if value is not None:
            with self._reference_lock:
                self._left_grip = value

    def _right_grip_callback(self, message: Float32) -> None:
        value = self._valid_button(message.data)
        if value is not None:
            with self._reference_lock:
                self._right_grip = value

    def _head_stick_callback(self, message: Joy) -> None:
        stamp_ns = message.header.stamp.sec * 1_000_000_000 + message.header.stamp.nanosec
        age = (self._ros_clock.now().nanoseconds - stamp_ns) / 1e9
        valid = (len(message.axes) == 2 and len(message.buttons) == 1
                 and all(math.isfinite(x) and abs(x) <= 1.0 for x in message.axes)
                 and message.buttons[0] in (0, 1)
                 and 0.0 <= age <= self._HEAD_INPUT_TIMEOUT_S)
        with self._reference_lock:
            if valid:
                self._head_stick[:] = message.axes
                self._head_received_at = time.monotonic() - age
            else:
                self._head_received_at = None
                self._head_armed = False

    def is_available(self, ctx: RobotControlContext) -> bool:
        joints = (*ARM_JOINTS, *HEAD_JOINTS) if self._params.head_control_enabled else ARM_JOINTS
        return self._gripper.available and all(name in ctx.robot_layout.names for name in joints)

    def on_prepare(
        self,
        ctx: RobotControlContext,
        from_state: StateBehavior[RobotControlContext],
    ) -> None:
        del from_state
        ctx.preheat_model(self.policy, command=self.get_cmd_vel(ctx))
        self._compile_mappings(self.policy.output.joints.layout, ctx.robot_layout)
        self._prepare_composer()
        self._tracking_blend.fill(0.0)
        self._grip_armed.fill(False)
        self._arm_engaged.fill(False)
        with self._reference_lock:
            self._reset_reference_pending = False
            self._reset_controller_mode = False
            self._reset_plan = None
            self._reset_arm_velocity.fill(0.0)
            self._reset_head_velocity.fill(0.0)
            self._head_received_at = None
            self._head_reset_received_at = None
        self._head_armed = False
        if self._params.head_control_enabled:
            self._head_target.position[:] = [
                ctx.robot_joints.position[ctx.robot_layout.index(name)] for name in HEAD_JOINTS
            ]
            if not np.isfinite(self._head_target.position).all():
                raise ValueError("head feedback contains non-finite positions")
        self._last_running_frame = None
        self._reference_was_fresh = False
        self._prepare_robot_state_message(ctx)

    def _compile_mappings(self, policy_layout, robot_layout) -> None:
        if self._policy_layout is not policy_layout:
            self._policy_arm_indices = np.fromiter(
                (policy_layout.index(name) for name in ARM_JOINTS),
                dtype=np.intp,
                count=14,
            )
            self._policy_layout = policy_layout
        if self._robot_layout is not robot_layout:
            self._robot_arm_indices = np.fromiter(
                (robot_layout.index(name) for name in ARM_JOINTS),
                dtype=np.intp,
                count=14,
            )
            self._robot_layout = robot_layout

    def _prepare_composer(self) -> None:
        output_layout = (
            UPPER_BODY_OUTPUT
            if self._params.head_control_enabled
            else ELF3_POLICY_JOINTS
        )
        layers = [
            JointCommandLayer("without_arm_policy", self.policy.output.joints),
            JointCommandLayer("pico_arms", self._arm_target.view, override=True),
        ]
        if self._params.head_control_enabled:
            layers.append(JointCommandLayer("pico_head", self._head_target.view))
        self._composer = JointCommandComposer(output_layout, tuple(layers))
        self._output_arm_indices = np.fromiter(
            (output_layout.index(name) for name in ARM_JOINTS),
            dtype=np.intp,
            count=14,
        )

    def _prepare_robot_state_message(self, ctx: RobotControlContext) -> None:
        message = JointState()
        message.name = list(ctx.robot_layout.names)
        message.position = [0.0] * ctx.robot_layout.dof_num
        message.velocity = [0.0] * ctx.robot_layout.dof_num
        self._robot_state_message = message
        self._last_robot_state_publish = 0.0

    def on_enter(self, ctx: RobotControlContext) -> None:
        del ctx
        self._gripper.enter()
        self.logger.info(
            "PICO离合半身遥操已启动：下半身步态持续运行；"
            "PICO完成ABXY校准后，按下grip接合对应手臂，"
            "松开grip冻结当前目标并允许重新定位"
        )

    def on_exit(self, ctx: RobotControlContext) -> None:
        del ctx
        self._gripper.exit()
        self._tracking_blend.fill(0.0)

    def _read_reference(self) -> tuple[bool, bool, bool]:
        with self._reference_lock:
            np.copyto(self._reference_snapshot, self._reference_arm)
            self._grip_snapshot[0] = self._left_grip
            self._grip_snapshot[1] = self._right_grip
            received_at = self._reference_received_at
            reset_reference = self._reset_reference_pending
            self._reset_reference_pending = False
        if reset_reference:
            # Use the bridge's timed trajectory directly, without the gait-arm blend.
            self._arm_engaged.fill(True)
            self._tracking_blend.fill(1.0)
        fresh = (
            received_at is not None
            and time.monotonic() - received_at <= self._params.live_reference_timeout_s
        )
        for side, grip in enumerate(self._grip_snapshot):
            pressed = grip > self._params.grip_threshold
            if not pressed:
                self._grip_armed[side] = True
            elif fresh and self._grip_armed[side]:
                self._arm_engaged[side] = True
        return fresh, bool(self._arm_engaged[0]), bool(self._arm_engaged[1])

    def _project_gravity(self, quaternion_wxyz: np.ndarray) -> None:
        w, x, y, z = (float(value) for value in quaternion_wxyz)
        norm_squared = w * w + x * x + y * y + z * z
        if not math.isfinite(norm_squared) or norm_squared < 1.0e-12:
            raise ValueError("robot orientation quaternion is invalid")
        inverse_norm = 1.0 / math.sqrt(norm_squared)
        w, x, y, z = (
            w * inverse_norm,
            x * inverse_norm,
            y * inverse_norm,
            z * inverse_norm,
        )
        gravity = -self._STANDARD_GRAVITY * self._params.gravity_scale
        self._gravity[0] = gravity * (2.0 * (x * z - w * y))
        self._gravity[1] = gravity * (2.0 * (y * z + w * x))
        self._gravity[2] = gravity * (1.0 - 2.0 * (x * x + y * y))

    def _compute_gravity(self, ctx: RobotControlContext) -> None:
        assert self._robot_arm_indices is not None
        for arm_index, robot_index in enumerate(self._robot_arm_indices):
            self._arm_positions[arm_index] = ctx.robot_joints.position[robot_index]
        self._project_gravity(ctx.current_quat_wxyz)
        self.gravity_model.compute(
            self._arm_positions,
            self._gravity,
            self._arm_torques,
        )
        if self._friction_enabled:
            for arm_index, robot_index in enumerate(self._robot_arm_indices):
                velocity = float(ctx.robot_joints.velocity[robot_index])
                self._arm_torques[arm_index] += (
                    self._friction_coulomb[arm_index]
                    * math.tanh(velocity / self._params.friction_smoothing_velocity)
                    + self._friction_viscous[arm_index] * velocity
                )
        np.clip(
            self._arm_torques,
            self._negative_torque_limits,
            self._torque_limits,
            out=self._arm_torques,
        )

    def _advance_tracking_blend(
        self, left_active: bool, right_active: bool, dt: float
    ) -> None:
        maximum_step = max(0.0, float(dt)) / self._params.arm_gain_ramp_s
        for index, active in enumerate((left_active, right_active)):
            target = 1.0 if active else 0.0
            delta = float(
                np.clip(
                    target - self._tracking_blend[index], -maximum_step, maximum_step
                )
            )
            self._tracking_blend[index] += delta

    def _update_head(self, dt: float) -> None:
        if not self._params.head_control_enabled:
            return
        with self._reference_lock:
            reset_at = self._head_reset_received_at
            if reset_at is not None and time.monotonic() - reset_at <= self._HEAD_INPUT_TIMEOUT_S:
                self._head_armed = False
                if math.isfinite(dt) and 0.0 < dt <= 0.1:
                    self._head_target.position[:] = self._head_reset_reference
                return
            received = self._head_received_at
            if (received is None or time.monotonic() - received > self._HEAD_INPUT_TIMEOUT_S
                    or not math.isfinite(dt) or dt > 0.1):
                self._head_armed = False
                return
            # Centering replaces button release as the takeover/recovery gate.
            # The stick click has no effect on head motion.
            if np.all(np.abs(self._head_stick) <= self._params.head_stick_deadzone):
                self._head_armed = True
                return
            if not self._head_armed or dt <= 0.0:
                return
            axes = self._head_stick.copy()
        # Forward = look up (negative pitch); right = turn right (negative yaw).
        for index, (axis, speed, limit) in enumerate((
            (-axes[1], self._params.head_pitch_speed_rad_s, self._params.head_pitch_limit_rad),
            (-axes[0], self._params.head_yaw_speed_rad_s, self._params.head_yaw_limit_rad),
        )):
            magnitude = max(0.0, (abs(axis) - self._params.head_stick_deadzone)
                            / (1.0 - self._params.head_stick_deadzone))
            current = float(self._head_target.position[index])
            desired = current + math.copysign(magnitude, axis) * speed * dt
            # If entry feedback is outside the soft limit, allow only motion inward.
            self._head_target.position[index] = np.clip(
                desired, min(-limit, current), max(limit, current)
            )

    def _update_arm_target(self) -> None:
        assert self._policy_arm_indices is not None
        policy_target = self.policy.output.joints
        for side in range(2):
            blend = float(self._tracking_blend[side])
            start = side * 7
            end = start + 7
            for arm_index in range(start, end):
                local_index = arm_index
                policy_index = int(self._policy_arm_indices[arm_index])
                pd_position = float(policy_target.position[policy_index])
                pico_position = float(self._reference_snapshot[arm_index])
                self._arm_target.position[local_index] = pd_position + blend * (
                    pico_position - pd_position
                )
                self._arm_target.kp[local_index] = (
                    float(policy_target.kp[policy_index]) * self._params.arm_kp_scale
                )
                self._arm_target.kd[local_index] = float(policy_target.kd[policy_index])

    def _build_frame(
        self, ctx: RobotControlContext, dt: float, *, advance: bool
    ) -> MotorFrame:
        if self._composer is None or self._output_arm_indices is None:
            raise RuntimeError("upper-body command composer is not prepared")
        fresh, left_active, right_active = self._read_reference()
        self._compute_gravity(ctx)
        if advance:
            self._advance_tracking_blend(left_active, right_active, dt)
            self._update_head(dt)
            self._sample_reset(ctx)
            if fresh != self._reference_was_fresh:
                self.logger.info(
                    "PICO离合双臂参考已恢复"
                    if fresh
                    else "PICO离合双臂参考断流，已接合手臂保持最后目标"
                )
                self._reference_was_fresh = fresh
        self._update_arm_target()
        frame = self._composer.compose()
        frame.vel.fill(0.0)
        frame.vel[self._output_arm_indices] = self._reset_arm_velocity
        if self._params.head_control_enabled:
            for index, name in enumerate(HEAD_JOINTS):
                frame.vel[frame.layout.index(name)] = self._reset_head_velocity[index]
        frame.torque.fill(0.0)
        frame.torque[self._output_arm_indices] = self._arm_torques
        return frame

    def _publish_robot_state(self, ctx: RobotControlContext) -> None:
        if self._robot_state_publisher is None or self._robot_state_message is None:
            return
        now = time.monotonic()
        if now - self._last_robot_state_publish < 0.02:
            return
        self._last_robot_state_publish = now
        message = self._robot_state_message
        message.header.stamp = ctx.ros_node.get_clock().now().to_msg()
        for index in range(ctx.robot_layout.dof_num):
            message.position[index] = float(ctx.robot_joints.position[index])
            message.velocity[index] = float(ctx.robot_joints.velocity[index])
        self._robot_state_publisher.publish(message)

    def get_entry_frame(self, ctx: RobotControlContext) -> MotorFrame:
        return self._build_frame(ctx, 0.0, advance=False)

    def sample_running_frame(
        self,
        ctx: RobotControlContext,
        dt: float,
        *,
        advance: bool,
    ) -> MotorFrame:
        if not advance:
            return self._last_running_frame or self.get_entry_frame(ctx)
        self.get_cmd_vel(ctx)
        self.policy.step(ctx.inference_frame, dt, advance=True)
        frame = self._build_frame(ctx, dt, advance=True)
        self._publish_robot_state(ctx)
        self._last_running_frame = frame
        return frame

    def on_update(self, ctx: RobotControlContext, dt: float) -> None:
        if ctx.is_orientation_unsafe(ctx.current_quat_xyzw):
            ctx.request_state(
                "com.bxi.basic_actions/zero_torque",
                trigger="upper_body_clutch_teleop_safety",
            )
            return
        self._apply_frame(ctx, self.sample_running_frame(ctx, dt, advance=True))
        self._gripper.update(dt)


__all__ = [
    "ARM_LAYOUT",
    "HEAD_LAYOUT",
    "UpperBodyClutchTeleopParams",
    "UpperBodyClutchTeleopState",
]
