"""Offline bridge/controller handoff regression; no ROS nodes or motor publishers."""
import ast
from pathlib import Path
from threading import Lock
from types import MethodType, SimpleNamespace

import numpy as np
import pytest
from builtin_interfaces.msg import Time

import arm_bridge
from arm_bridge import ArmIkBridgeNode, ARM_JOINTS, _matrix_to_wxyz
from arm_pose import RESET_FRAME_ID
from clutch import ArmClutch
from skeleton_ik import SkeletonArmIk


ROOT = Path(arm_bridge.__file__).resolve().parent


def reference_callback():
    # Load the production callback without importing the robot state/plugin.
    tree = ast.parse((ROOT / "state.py").read_text())
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef)
               and n.name == "UpperBodyClutchTeleopState")
    method = next(n for n in cls.body if isinstance(n, ast.FunctionDef)
                  and n.name == "_reference_callback")
    namespace = dict(vars(arm_bridge))
    exec(compile(ast.Module(body=[method], type_ignores=[]), "state.py", "exec"), namespace)
    return namespace["_reference_callback"]


@pytest.mark.parametrize("side,index", [("left", 0), ("right", 1)])
def test_reset_hold_returns_to_teleop_on_grip_without_jump(side, index):
    q = np.array([-.4, -.2, .2, .5, 0., 0., 0.,
                  -.4, .2, -.2, .5, 0., 0., 0.], dtype=np.float32)
    solver = SkeletonArmIk(str(ROOT / "assets/elf3-dof31.urdf"), posture_weights=(.02, .1))
    solver.update_measured(ARM_JOINTS, q)
    poses = solver.wrist_poses(q)
    controller = SimpleNamespace(
        _reference_lock=Lock(), _reset_controller_mode=True,
        _reset_plan=None, _reference_arm=q.copy(),
        _reference_received_at=None, _reset_reference_pending=False,
        _reset_arm_velocity=np.zeros(14), _reset_head_velocity=np.zeros(2),
        _invalid_reference_warned=False,
    )
    callback = reference_callback()
    messages = []

    def publish(message):
        messages.append(message)
        callback(controller, message)

    bridge = SimpleNamespace(
        _solver=solver, _clutches={s: ArmClutch() for s in poses},
        _engaged_sides=set(poses), _last_published_arm_positions=q.copy(),
        _reset_command_mode=True, _reset_head_active=False,
        _command_publisher=SimpleNamespace(publish=publish),
        get_clock=lambda: SimpleNamespace(now=lambda: SimpleNamespace(to_msg=Time)),
        get_logger=lambda: SimpleNamespace(info=lambda *_: None),
        _publish_clutch_event=lambda *_: None,
        _publish_clutch_status=lambda *_: None,
        _publish_diagnostics=lambda *_: None,
    )
    for name in ("_publish_joint_reference", "_publish_held_reference"):
        setattr(bridge, name, MethodType(getattr(ArmIkBridgeNode, name), bridge))
    for s, clutch in bridge._clutches.items():
        clutch.rebase(poses[s])
    fields = {
        "vr_position": np.array([poses[s][:3, 3] for s in ("left", "right", "left")]),
        "vr_orientation": np.array([_matrix_to_wxyz(poses[s])
                                    for s in ("left", "right", "left")]),
        "left_grip": np.array(0.), "right_grip": np.array(0.),
    }
    # Releasing grip preserves the controller-owned reset hold.
    ArmIkBridgeNode._publish_reference(bridge, fields)
    assert messages[-1].header.frame_id == RESET_FRAME_ID
    assert controller._reset_controller_mode

    # Grip re-engagement transfers ownership without changing the reset pose.
    fields[f"{side}_grip"] = np.array(1.)
    ArmIkBridgeNode._publish_reference(bridge, fields)
    assert messages[-1].header.frame_id != RESET_FRAME_ID
    assert not controller._reset_controller_mode
    np.testing.assert_allclose(controller._reference_arm, q, atol=1e-6)

    # Subsequent hand movement must reach the controller, including after release.
    fields["vr_position"][index, 0] += .01
    ArmIkBridgeNode._publish_reference(bridge, fields)
    assert np.max(np.abs(controller._reference_arm - q)) > .001
    np.testing.assert_allclose(controller._reference_arm,
                               bridge._last_published_arm_positions)
    held = controller._reference_arm.copy()
    fields[f"{side}_grip"] = np.array(0.)
    ArmIkBridgeNode._publish_reference(bridge, fields)
    np.testing.assert_allclose(controller._reference_arm, held)
    assert not controller._reset_controller_mode
