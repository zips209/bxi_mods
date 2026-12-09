"""Exercise the actual bridge handler without starting a ROS node or IK runtime."""
import ast
import json
from pathlib import Path
import time
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
from std_msgs.msg import String


def test_manager_event_baseline_repeat_and_session_change():
    source = (Path(__file__).resolve().parents[1] / "arm_bridge.py").read_text()
    tree = ast.parse(source)
    cls = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "ArmIkBridgeNode")
    method = next(node for node in cls.body if isinstance(node, ast.FunctionDef) and node.name == "_read_recording_state")
    module = ast.Module(body=[method], type_ignores=[])
    ast.fix_missing_locations(module)
    namespace = {"np": np, "json": json, "String": String, "time": time, "POSE_STREAM_MODE": 1}
    exec(compile(module, "arm_bridge.py", "exec"), namespace)
    node = SimpleNamespace(_recording_token=None, _last_valid_time=time.monotonic(),
                           _stale_timeout=0.5, _recording_request_publisher=Mock(),
                           _recording_input_publisher=Mock())
    handler = namespace["_read_recording_state"]
    def packet(session, sequence):
        return {"recording_session": np.array([session]), "recording_sequence": np.array([sequence]),
                "recording_requested_at_ns": np.array([time.monotonic_ns()]),
                "stream_mode": np.array([1]), "calibration_ready": np.array([True])}
    handler(node, packet(10, 4))
    handler(node, packet(10, 4))
    assert node._recording_request_publisher.publish.call_count == 0
    handler(node, packet(10, 5))
    handler(node, packet(10, 5))
    handler(node, packet(11, 20))
    assert node._recording_request_publisher.publish.call_count == 1
    handler(node, packet(11, 22))
    assert node._recording_request_publisher.publish.call_count == 2
    request = json.loads(node._recording_request_publisher.publish.call_args.args[0].data)
    assert request["manager_session"] == 11 and request["sequence"] == 22
    heartbeat = json.loads(node._recording_input_publisher.publish.call_args.args[0].data)
    assert heartbeat["valid"]
    node._last_valid_time -= 1
    handler(node, packet(11, 22))
    assert not json.loads(node._recording_input_publisher.publish.call_args.args[0].data)["valid"]
