#!/usr/bin/env python3
"""Overlay recorder status on a separate, reduced-size camera preview."""
from __future__ import annotations

from array import array
import json
from pathlib import Path
import time

import yaml

import cv2
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy, qos_profile_sensor_data
from sensor_msgs.msg import Image
from std_msgs.msg import String


def render_preview(frame, state, status_age, camera_age, width=424, height=240):
    """Return a new BGR frame; never modify the input frame."""
    if frame is None:
        output = np.zeros((height, width, 3), dtype=np.uint8)
    elif frame.shape[:2] == (height, width):
        output = frame.copy()
    else:
        output = cv2.resize(frame, (width, height), interpolation=cv2.INTER_AREA)
    if status_age > 1.0:
        label = "RECORDER OFFLINE"
        color = (0, 0, 255)
    elif state.get("state") == "RECORDING":
        label = f"REC {state.get('episode_id', '')} {state.get('elapsed_sec', 0):.1f}s"
        color = (0, 0, 255)
    elif state.get("state") == "STARTING":
        label, color = "STARTING", (0, 255, 255)
    elif state.get("state") == "FINALIZING":
        label, color = "SAVING", (0, 255, 255)
    elif state.get("state") == "ERROR":
        label, color = f"REC ERROR {state.get('reason', '')}", (0, 0, 255)
    elif state.get("saved"):
        label, color = "SAVED", (0, 255, 0)
    elif state.get("ready"):
        label, color = "READY A TO RECORD", (0, 255, 0)
    else:
        label, color = f"BLOCKED {state.get('reason', '')}", (0, 255, 255)
    cv2.rectangle(output, (0, 0), (width, 27), (0, 0, 0), -1)
    cv2.putText(output, label[:46], (5, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.43, color, 1, cv2.LINE_AA)
    if status_age <= 1.0:
        quality = state.get("frame_quality")
        encoders = state.get("encoders") or {}
        fallback = any(v.get("fallback_reason") for v in encoders.values())
        detail = "SOFTWARE ENCODING | " if fallback else ""
        if quality is not None:
            detail += f"PAIRED {quality['valid_frames']}/{quality['frames']}"
        if detail:
            warning = fallback or (quality and quality.get("invalid_frames", 0))
            cv2.rectangle(output, (0, 27), (width, 48), (0, 0, 0), -1)
            cv2.putText(output, detail[:60], (5, 42), cv2.FONT_HERSHEY_SIMPLEX,
                        0.38, (0, 255, 255) if warning else (255, 255, 255), 1, cv2.LINE_AA)
    if camera_age > 0.5:
        cv2.putText(output, "CAMERA STALE", (5, height - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1, cv2.LINE_AA)
    return output


class Preview(Node):
    def __init__(self):
        super().__init__("recording_preview")
        config = yaml.safe_load((Path(__file__).parent / "recording.yaml").read_text())
        self.declare_parameter("image_topic", config["topics"]["color"]["name"])
        self._frame = None
        self._camera_at = 0.0
        self._state = {}
        self._status_at = 0.0
        self._last_heartbeat = None
        image_qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.BEST_EFFORT, durability=DurabilityPolicy.VOLATILE)
        self._sub = self.create_subscription(Image, self.get_parameter("image_topic").value, self._image, image_qos)
        status_qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self._status = self.create_subscription(String, "/pico_clutch/recording/status", self._on_status, status_qos)
        self._pub = self.create_publisher(Image, "/pico_clutch/recording/preview", qos_profile_sensor_data)
        self._timer = self.create_timer(1 / 30, self._tick)

    def _image(self, msg):
        if msg.encoding not in ("rgb8", "bgr8") or msg.step < msg.width * 3:
            return
        try:
            rows = np.frombuffer(msg.data, dtype=np.uint8).reshape(msg.height, msg.step)
            source = rows[:, :msg.width * 3].reshape(msg.height, msg.width, 3)
            frame = cv2.resize(source, (424, 240), interpolation=cv2.INTER_AREA)
            self._frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR) if msg.encoding == "rgb8" else frame
            self._camera_at = time.monotonic()
            self._publish_preview()
        except ValueError:
            return

    def _on_status(self, msg):
        try:
            state = json.loads(msg.data)
            token = (state["recorder_session"], state["heartbeat_monotonic_ns"])
        except (ValueError, KeyError, TypeError):
            return
        if self._last_heartbeat is not None and token[0] == self._last_heartbeat[0] and token[1] != self._last_heartbeat[1]:
            self._status_at = time.monotonic()
        elif self._last_heartbeat is None or token[0] != self._last_heartbeat[0]:
            self._status_at = 0.0
        self._last_heartbeat = token
        self._state = state

    def _tick(self):
        if time.monotonic() - self._camera_at > 0.5:
            self._publish_preview()

    def _publish_preview(self):
        now = time.monotonic()
        frame = render_preview(self._frame, self._state, now - self._status_at, now - self._camera_at)
        msg = Image()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.height, msg.width = frame.shape[:2]
        msg.encoding = "bgr8"
        msg.is_bigendian = 0
        msg.step = msg.width * 3
        msg.data = array("B", frame.tobytes())
        self._pub.publish(msg)


def main():
    rclpy.init()
    node = Preview()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
