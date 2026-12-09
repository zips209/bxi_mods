import json
from importlib import import_module
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import Mock

import pytest


package = ModuleType("clutch_gripper_position_test")
package.__path__ = [str(Path(__file__).resolve().parents[1])]
sys.modules[package.__name__] = package
gripper = import_module("clutch_gripper_position_test.gripper_session")
motor = gripper.BxiMotor


def test_trigger_sends_direct_position_even_under_load(monkeypatch, tmp_path):
    now = 100.0
    monkeypatch.setattr(gripper.time, "monotonic", lambda: now)
    endpoints = tmp_path / "config.yaml"
    endpoints.write_text("gripper:\n  buses: [5, 6]\n  closed_rad: [0.1, -0.2]\n  open_rad: [5.1, 4.8]\n")
    session = gripper.GripperSession(gripper.GripperConfig(
        enabled=True, kp=10.0, kd=0.5, endpoints_file=str(endpoints),
    ))
    session._publisher = Mock()
    session._logger = Mock()
    session._calibration_publisher = Mock()
    session.enter()

    calibration = json.loads(session._calibration_publisher.publish.call_args.args[0].data)
    assert calibration == {
        "logical_closed": 0.0, "logical_open": 1.0, "can_id": 1, "master_id": 17,
        "left": {"bus": 5, "closed_rad": 0.1, "open_rad": 5.1},
        "right": {"bus": 6, "closed_rad": -0.2, "open_rad": 4.8},
    }
    endpoints.write_text("gripper:\n  buses: [5, 6]\n  closed_rad: [0.3, 0.4]\n  open_rad: [5.5, 5.6]\n")

    def receive(bus, position, torque):
        p = motor.float_to_uint(position, -12.5, 12.5, 16)
        v = motor.float_to_uint(0.0, -45.0, 45.0, 12)
        t = motor.float_to_uint(torque, -40.0, 40.0, 12)
        data = [0x11, p >> 8, p & 255, v >> 4, ((v & 15) << 4) | (t >> 8), t & 255, 45, 45]
        session._feedback_callback(motor.build_motor_packet(bus, 0x11, data))

    def update():
        session._publisher.reset_mock()
        session.update(0.02)
        positions = {}
        for call in session._publisher.publish.call_args_list:
            packet = call.args[0]
            raw = int.from_bytes(bytes(packet.frame.data[:2]), "big")
            positions[packet.bus] = motor.uint_to_float(raw, -12.5, 12.5, 16)
        return positions

    session._right_trigger_callback(SimpleNamespace(data=1.0))
    receive(5, 4.0, 0.0)
    receive(6, 2.5, 0.0)
    assert update() == pytest.approx({5: 5.1, 6: -0.2}, abs=0.0004)

    for torque in (-0.31, -0.45, -0.16):
        now += 0.02
        receive(6, 2.5, torque)
        assert update() == pytest.approx({5: 5.1, 6: -0.2}, abs=0.0004)

    session._left_trigger_callback(SimpleNamespace(data=0.5))
    session._right_trigger_callback(SimpleNamespace(data=0.0))
    assert update() == pytest.approx({5: 2.6, 6: 4.8}, abs=0.0004)

    session._right_trigger_callback(SimpleNamespace(data=1.0))
    now += 0.02
    receive(6, 2.5, -1.1)
    session.update(0.02)
    assert session._faulted
    session.exit()
    assert session._calibration_publisher.publish.call_args.args[0].data == "null"
