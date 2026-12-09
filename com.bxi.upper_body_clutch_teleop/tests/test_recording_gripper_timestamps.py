from importlib import import_module
from pathlib import Path
import sys
import time
from types import ModuleType, SimpleNamespace

root = Path(__file__).resolve().parents[1]
package = ModuleType("clutch_recording_test")
package.__path__ = [str(root)]
sys.modules[package.__name__] = package
g = import_module("clutch_recording_test.gripper_session")


def test_actual_gripper_send_paths_use_system_clock():
    packets = []
    session = g.GripperSession(g.GripperConfig(enabled=True))
    session._publisher = SimpleNamespace(publish=packets.append)
    before = time.time_ns()
    session._publish_enable(time.monotonic())
    session._publish_target(5, 1.0, kp=10.0, kd=0.5)
    session._disable()
    after = time.time_ns()
    assert len(packets) == 5
    assert [packet.bus for packet in packets] == [5, 6, 5, 5, 6]
    for packet in packets:
        ns = packet.header.stamp.sec * 1_000_000_000 + packet.header.stamp.nanosec
        assert before <= ns <= after
