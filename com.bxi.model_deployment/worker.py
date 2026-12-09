#!/usr/bin/env python3
"""Deployment-scoped bootstrap and two-channel robot communication agent."""
from __future__ import annotations

import argparse
from bisect import bisect_left, bisect_right
import copy
from collections import deque
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
import io
import json
import math
from pathlib import Path
import socket
from threading import Event, Lock, Thread
import time
from typing import NamedTuple
import uuid

from PIL import Image as PILImage
import zmq
from zmq.utils.monitor import recv_monitor_message

from stable_grasp_signal import StableGraspSignal
from bootstrap import Bootstrap
from camera_profile import CameraProfile
from protocol import CAMERA_NAMES as CAMERAS, PROFILE, PROFILE_SPEC, PROTOCOL, validate_action, validate_controlled_indices

try:
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import Image
    from std_msgs.msg import String
except ImportError:  # Network integration tests run without the robot ROS installation.
    rclpy = None
    class Node:
        def __init__(self, *args):
            pass


HEAD_CAPTURE_SIZES = ((848, 480), (960, 540), (1280, 720), (1920, 1080))
PREPARED_FRAME_HISTORY = 4
STATE_HISTORY_LENGTH = 16
QWEN_STABLE_WINDOW_S = 0.30
QWEN_OPENING_TOLERANCE = 0.02
MAX_WIRE_BYTES = 16 * 1024 * 1024
STATUS_INTERVAL_S = .5


def new_observation(stamps, ready_at, consumed):
    """Every joint, gripper, and camera source must advance after start."""
    return (ready_at is not None and len(stamps) == len(consumed)
            and all(isinstance(stamp, (int, float)) and math.isfinite(stamp)
                    and stamp >= ready_at and stamp > old
                    for stamp, old in zip(stamps, consumed)))


def image_rgb(msg, size):
    """Build the RGB canvas shared by both wire formats."""
    if msg.encoding not in ("rgb8", "bgr8") or msg.width <= 0 or msg.height <= 0:
        raise ValueError("unsupported camera image")
    if msg.step < msg.width * 3 or len(msg.data) != msg.height * msg.step:
        raise ValueError("invalid image row stride")
    image = PILImage.frombytes("RGB", (msg.width, msg.height), bytes(msg.data),
                              "raw", "BGR" if msg.encoding == "bgr8" else "RGB", msg.step, 1)
    if image.size == tuple(size):
        return image
    image.thumbnail(tuple(size), getattr(PILImage, "Resampling", PILImage).LANCZOS)
    canvas = PILImage.new("RGB", tuple(size), (0, 0, 0))
    canvas.paste(image, ((size[0] - image.width) // 2, (size[1] - image.height) // 2))
    return canvas


def image_png(msg, size, output_size=None, *, compress_level=1):
    canvas = image_rgb(msg, size)
    if output_size is not None:
        canvas = canvas.resize(output_size, getattr(PILImage, "Resampling", PILImage).BILINEAR)
    return png_bytes(canvas, compress_level)


def png_bytes(canvas, compress_level):
    output = io.BytesIO()
    canvas.save(output, format="PNG", compress_level=compress_level)
    return output.getvalue()


def preprocess_image(msg, size):
    started = time.monotonic()
    canvas = image_rgb(msg, size)
    return canvas, (time.monotonic() - started) * 1000


def encode_image(canvas, image_format, compress_level):
    started = time.monotonic()
    data = canvas.tobytes() if image_format == "rgb8" else png_bytes(canvas, compress_level)
    finished = time.monotonic()
    return data, (finished - started) * 1000, finished


class CameraFrame(NamedTuple):
    stamp: float
    msg: Image
    session_id: str | None
    delivery_mono: float | None = None


@dataclass
class ImagePreprocessing:
    stamp: float
    session_id: str | None
    future: Future
    delivery_mono: float
    ready_mono: float | None = None


def pair_prepared_images(histories, session_id, ready_at, consumed):
    if ready_at is None:
        return None
    candidates = [tuple(frame for frame in histories.get(name, ())
                        if frame.session_id == session_id and frame.stamp >= ready_at and frame.stamp > previous)
                  for name, previous in zip(CAMERAS, consumed, strict=True)]
    if not all(candidates):
        return None
    anchor = min(frames[-1].stamp for frames in candidates)
    return tuple(min(frames, key=lambda frame: (abs(frame.stamp - anchor), -frame.stamp))
                 for frames in candidates)


class StateSample(NamedTuple):
    stamp: float
    values: tuple


def qwen_motion_status(joints, gripper, image_stamps):
    """Measure peak-to-peak travel around both frames on the robot clock."""
    start = min(image_stamps) - QWEN_STABLE_WINDOW_S
    end = max(image_stamps)
    moving = False
    for history, tolerance in ((joints, math.radians(2)), (gripper, QWEN_OPENING_TOLERANCE)):
        first = bisect_right(history, start, key=lambda s: s.stamp) - 1
        last = bisect_right(history, end, key=lambda s: s.stamp)
        if first < 0 or history[-1].stamp - min(image_stamps) > 0.15:
            return "waiting_state"
        samples = list(history)[first:last]
        if (len(samples) < 2 or end - samples[-1].stamp > 0.10
                or any(b.stamp - a.stamp > 0.10 for a, b in zip(samples, samples[1:]))):
            return "waiting_state"
        moving |= any(max(axis) - min(axis) > tolerance for axis in zip(*(s.values for s in samples)))
    return "moving" if moving else "stable"


def align_state_sample(history, target, consumed):
    """Interpolate between measured samples or use the nearest fresh endpoint."""
    if not history or history[-1].stamp <= consumed:
        return None
    index = bisect_left(history, target, key=lambda sample: sample.stamp)
    if 0 < index < len(history) and target > consumed:
        before, after = history[index - 1], history[index]
        if after.stamp != target:
            weight = (target - before.stamp) / (after.stamp - before.stamp)
            values = tuple(a + (b - a) * weight for a, b in zip(before.values, after.values, strict=True))
            return StateSample(target, values), (before.stamp, after.stamp)
    first_fresh = bisect_right(history, consumed, key=lambda sample: sample.stamp)
    sample = history[max(first_fresh, min(index, len(history) - 1))]
    return sample, (sample.stamp,)


@dataclass
class ObservationPreparation:
    packet: dict
    control: dict
    stamps: tuple
    futures: tuple[Future, ...]
    started: float
    preprocess_ms: tuple[float, ...]
    image_format: str
    compress_level: int
    registered: bool


class Transport:
    """One active connection; ROS owns control decisions and acknowledgement."""

    def __init__(self, cfg, publish_event, publish_action, log_path=None, shadow=False, camera_profile=None):
        self.cfg = cfg
        self.shadow = shadow
        self.connection_cfg = cfg["connection"]
        self.camera_profile = camera_profile
        self.configuring_camera = False
        self.head_capture_size = None
        self.head_camera_restore = None
        self.publish_event = publish_event
        self.publish_action = publish_action
        self.lock = Lock()
        self.control = None
        self.control_received_at = -math.inf
        self.source_control = None
        self.seen_session = None
        self.qwen_state_history = (deque(maxlen=512), deque(maxlen=512))
        self.qwen_peak_opening = None
        self.qwen_closing_stamp = None
        self.state_scope = None
        self.state_history = tuple(deque(maxlen=STATE_HISTORY_LENGTH) for _ in range(3))
        self.shadow_session = uuid.uuid4().hex
        self.shadow_phase = "waiting_feedback"
        self.shadow_ready_at = None
        self.shadow_indices = None
        self.shadow_last_command_id = 0
        self.stable_grasp = StableGraspSignal()
        self.grasp_run = self.grasp_session = self.grasp_pending = None
        self.grasp_encoding = None
        self.grasp_sequence = 0
        self.images = {}
        self.preprocessing = {}
        self.prepared_images = {}
        self.image_preprocessors = ThreadPoolExecutor(max_workers=len(CAMERAS))
        self.image_encoders = ThreadPoolExecutor(max_workers=len(CAMERAS))
        self.grasp_encoder = ThreadPoolExecutor(max_workers=1)
        self.qwen_encoder = ThreadPoolExecutor(max_workers=1)
        self.qwen_encoding = None
        self.qwen_consumed = (-math.inf,) * len(CAMERAS)
        self.acks = []
        self.reservation = None
        self.connection = None
        self.hello_confirmed = set()
        self.hello_started_at = None
        self.control_monitor = None
        self.pending_start = None
        self.controller_confirmed = False
        self.inflight_id = None
        self.inflight_session = None
        self.action_received = False
        self.observation_sent_at = None
        self.first_action_logged = None
        self.log_queue = []
        self.pending_observe = None
        self.registering = None
        self.consumed = (-math.inf,) * (3 + len(CAMERAS))
        self.last_observe_id = 0
        self.last_status = None
        self.last_status_at = -math.inf
        self.last_ping_at = -math.inf
        self.next_ping_id = 1
        self.sent_at = {}
        self.stop_event = Event()
        self.wake_sender = None
        self.log_path = Path(log_path) if log_path else None
        self.bootstrap = Bootstrap(self.connection_cfg["bootstrap_host"],
                                   self.connection_cfg["bootstrap_port"],
                                   self.connection_cfg["shared_key"],
                                   self.info, self.reserve)
        self.context = zmq.Context()
        self.control_socket = None
        self.image_socket = None

    def info(self):
        with self.lock:
            control = self.control or {}
            active = bool(control.get("active") and
                          time.monotonic()-self.control_received_at <= self.connection_cfg["heartbeat_timeout_s"])
            return {"image_size": self.connection_cfg["image_size"],
                    "phase": control.get("phase", "inactive") if active else "inactive",
                    "session_id": control.get("session_id"),
                    "active": active,
                    "occupied": self.reservation is not None or self.configuring_camera,
                    "head_capture_size": self.camera_profile.size if self.camera_profile else None,
                    "head_capture_sizes": HEAD_CAPTURE_SIZES if self.camera_profile else (),
                    "head_camera_restore": self.head_camera_restore}

    def reserve(self, packet):
        host = packet.get("host", packet.get("server_host"))
        ports = (packet.get("control_port"), packet.get("image_port"))
        connection_id = packet.get("connection_id")
        if not isinstance(host, str) or not host or host in ("0.0.0.0", "::") or any(c in host for c in "/:\\ "):
            raise ValueError("invalid server host")
        if any(type(p) is not int or p < 1 or p > 65535 for p in ports):
            raise ValueError("invalid server port")
        if not isinstance(connection_id, str) or not connection_id or len(connection_id) > 128:
            raise ValueError("invalid connection_id")
        size = packet.get("head_capture_size")
        if size is not None:
            if (not isinstance(size, list) or any(type(value) is not int for value in size)
                    or tuple(size) not in HEAD_CAPTURE_SIZES):
                raise ValueError("invalid_head_capture_size")
            if self.camera_profile is None:
                raise ValueError("head_camera_profile_unavailable")
        with self.lock:
            if (not self.control or not self.control.get("active")
                    or time.monotonic()-self.control_received_at > self.connection_cfg["heartbeat_timeout_s"]
                    or self.reservation is not None or self.configuring_camera):
                return False
            if size is None:
                self.reservation = (connection_id, host, *ports)
                self._wake()
                return True
            self.configuring_camera = True
        try:
            self.camera_profile.select(tuple(size))
            with self.lock:
                if (self.stop_event.is_set() or not (self.control or {}).get("active")
                        or time.monotonic()-self.control_received_at > self.connection_cfg["heartbeat_timeout_s"]):
                    raise ValueError("head_camera_connection_changed")
                self.head_capture_size = tuple(size)
                self.reservation = (connection_id, host, *ports)
        except Exception:
            self._restore_head_camera()
            raise
        finally:
            with self.lock:
                self.configuring_camera = False
        self._wake()
        return True

    def _restore_head_camera(self, connection_id=None):
        if self.camera_profile is None:
            return
        result = {"connection_id": connection_id}
        try:
            changed = self.camera_profile.restore()
            result.update(status="restored" if changed else "unchanged", size=self.camera_profile.size)
        except (RuntimeError, ValueError) as exc:
            result.update(status="failed", reason=str(exc))
            self._log(event="head_camera_restore_error", **result)
        if connection_id is not None:
            with self.lock:
                self.head_camera_restore = result

    def update_control(self, packet):
        if not isinstance(packet, dict):
            return
        with self.lock:
            self.source_control = packet.copy()
            if self.shadow:
                if not packet.get("active"):
                    self.shadow_phase = "waiting_feedback"
                elif self.shadow_phase == "waiting_feedback" and packet.get("phase") in ("ready", "holding"):
                    self.shadow_phase = "ready"
                packet = {**packet, "phase": self.shadow_phase,
                          "session_id": self.shadow_session,
                          "ready_at": self.shadow_ready_at,
                          "last_command": getattr(self, "shadow_last_command", None),
                          "last_action_request_id": None,
                          "reason": "shadow_mode" if self.shadow_phase == "running" else ""}
            self.control = packet.copy()
            self.control_received_at = time.monotonic()
            self._record_state(packet)
            if (packet.get("connected") and self.connection is not None
                    and packet.get("connection_id") == self.connection[0]):
                self.controller_confirmed = True
            first_id = packet.get("first_action_request_id")
            first_mono = packet.get("first_action_mono")
            key = (packet.get("session_id"), first_id)
            if (not self.shadow and type(first_id) is int and isinstance(first_mono, (int, float))
                    and key != self.first_action_logged):
                self.first_action_logged = key
                self.log_queue.append({"event": "first_action_sample", "session_id": key[0],
                                       "request_id": first_id, "sample_mono": first_mono})
        self._wake()

    def _record_state(self, control):
        ready_at = control.get("ready_at")
        active = control.get("active") and control.get("phase") in ("running", "waiting_model")
        scope = (control.get("session_id"), ready_at) if active and ready_at is not None else None
        state = control.get("state")
        if (scope is None or not isinstance(state, list) or len(state) != 33
                or any(not isinstance(x, (int, float)) or not math.isfinite(x) for x in state)):
            scope = None
        if self.state_scope != scope:
            for history in (*self.state_history, *self.qwen_state_history):
                history.clear()
            self.qwen_peak_opening = None
            self.qwen_closing_stamp = None
            self.state_scope = scope
        if scope is None:
            return
        gripper_stamps = control.get("gripper_mono")
        if not isinstance(gripper_stamps, (list, tuple)) or len(gripper_stamps) != 2:
            gripper_stamps = (None, None)
        # The controller publishes the joints and the two grippers with independent timestamps.
        stamps = (control.get("joint_mono"), *gripper_stamps)
        parts = (tuple(state[:31]), (state[31],), (state[32],))
        for history, motion_history, stamp, values in zip(self.state_history,
                (self.qwen_state_history[0], None, self.qwen_state_history[1]), stamps, parts, strict=True):
            if not isinstance(stamp, (int, float)) or not math.isfinite(stamp) or stamp < ready_at:
                history.clear()
                if motion_history is not None:
                    motion_history.clear()
            elif not history or stamp > history[-1].stamp:
                sample = StateSample(stamp, values)
                history.append(sample)
                if motion_history is not None:
                    motion_history.append(sample)
                    if motion_history is self.qwen_state_history[1] and self.qwen_closing_stamp is None:
                        opening = values[0]
                        if self.qwen_peak_opening is None or opening > self.qwen_peak_opening:
                            self.qwen_peak_opening = opening
                        elif self.qwen_peak_opening - opening > QWEN_OPENING_TOLERANCE:
                            self.qwen_closing_stamp = stamp

    def _qwen_capture_status(self, stamps):
        if self.qwen_closing_stamp is None:
            return "waiting_close"
        if min(stamps) - self.qwen_closing_stamp < QWEN_STABLE_WINDOW_S:
            return "moving"
        motion = qwen_motion_status(*self.qwen_state_history, stamps)
        return "stable_after_close" if motion == "stable" else motion

    def update_image(self, name, stamp, msg, delivery_mono=None):
        if name not in CAMERAS or not math.isfinite(stamp):
            return
        with self.lock:
            control = self.control or {}
            if not control.get("active") or control.get("phase") not in ("running", "waiting_model"):
                return
            if control.get("ready_at") is None or stamp < control["ready_at"]:
                return
            previous = self.images.get(name)
            session_id = control.get("session_id")
            if previous is None or previous.session_id != session_id or stamp > previous.stamp:
                self.images[name] = CameraFrame(stamp, msg, session_id, delivery_mono or time.monotonic())
                self._wake()

    def update_ack(self, packet):
        if isinstance(packet, dict):
            with self.lock:
                self.acks.append(packet)
            self._wake()

    def _shadow_refresh(self):
        with self.lock:
            if self.control is not None:
                self.control.update({"phase": self.shadow_phase, "session_id": self.shadow_session,
                                     "ready_at": self.shadow_ready_at,
                                     "last_command": getattr(self, "shadow_last_command", None),
                                     "reason": "shadow_mode" if self.shadow_phase == "running" else ""})

    def _shadow_command(self, packet):
        request_id = packet.get("request_id")
        kind = packet["type"]
        reason = None
        ok = False
        if type(request_id) is not int or request_id <= self.shadow_last_command_id:
            reason = "stale_request_id"
        elif kind == "reset":
            reason = "shadow_mode"
        elif kind == "stop":
            ok = True
            self.shadow_phase = "holding"
            self.shadow_session = uuid.uuid4().hex
            self.shadow_ready_at = None
            self.shadow_indices = None
            self.pending_observe = None
            self.registering = None
            self.inflight_id = None
            self.inflight_session = None
            self.action_received = False
        elif packet.get("session_id") != self.shadow_session:
            reason = "stale_session"
        elif self.shadow_phase not in ("ready", "holding"):
            reason = "not_ready"
        elif not self.source_control or self.source_control.get("phase") not in ("ready", "holding"):
            reason = "hardware_not_ready"
        else:
            try:
                self.shadow_indices = validate_controlled_indices(packet.get("controlled_indices"))
                self.shadow_phase = "running"
                self.shadow_ready_at = time.monotonic()
                self.consumed = (-math.inf,) * (3 + len(CAMERAS))
                ok = True
            except (ValueError, TypeError) as exc:
                reason = str(exc)
        if type(request_id) is int and request_id > self.shadow_last_command_id:
            self.shadow_last_command_id = request_id
        ack = {"type": "ack", "request_id": request_id, "ok": ok,
               "session_id": self.shadow_session}
        if reason:
            ack["reason"] = reason
        self.shadow_last_command = ack
        self._shadow_refresh()
        self._send(self.control_socket, ack)

    def _log(self, **fields):
        if self.log_path is None:
            return
        try:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            with self.log_path.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps({"mono": time.monotonic(), **fields}, allow_nan=False) + "\n")
        except (OSError, ValueError):
            pass

    @staticmethod
    def _send(socket, packet, images=()):
        frames = [json.dumps(packet, allow_nan=False, separators=(",", ":")).encode()]
        frames.extend(images)
        socket.send_multipart(frames, flags=zmq.DONTWAIT)

    def _event(self, packet):
        if self.shadow:
            return
        if self.connection is not None:
            packet = {**packet, "connection_id": self.connection[0]}
        self.publish_event(packet)

    def _open(self, reservation):
        connection_id, host, control_port, image_port = reservation
        sockets = []
        try:
            for port in (control_port, image_port):
                socket = self.context.socket(zmq.DEALER)
                socket.setsockopt(zmq.LINGER, 0)
                socket.setsockopt(zmq.MAXMSGSIZE, MAX_WIRE_BYTES)
                socket.connect(f"tcp://{host}:{port}")
                sockets.append(socket)
            hello = {"type": "hello", "connection_id": connection_id,
                     "protocol": PROTOCOL, "profile": PROFILE,
                     "profile_spec": PROFILE_SPEC,
                     "shared_key": self.connection_cfg["shared_key"],
                     "image_size": list(self.connection_cfg["image_size"]), "qwen_camera": True}
            for socket in sockets:
                self._send(socket, hello)
            self.control_socket, self.image_socket = sockets
            self.control_monitor = self.control_socket.get_monitor_socket(
                events=zmq.EVENT_DISCONNECTED)
            self.connection = reservation
            self.hello_confirmed.clear()
            self.hello_started_at = time.monotonic()
        except Exception:
            for socket in sockets:
                socket.close(0)
            raise

    def _close(self):
        had_connection = self.connection is not None and len(self.hello_confirmed) == 2
        reservation = self.connection or self.reservation
        old_connection_id = reservation[0] if reservation else None
        if self.control_monitor is not None:
            self.control_monitor.close(0)
            self.control_monitor = None
        for socket in (self.control_socket, self.image_socket):
            if socket is not None:
                socket.close(0)
        self.control_socket = self.image_socket = None
        self.connection = None
        self._clear_grasp()
        self._clear_qwen_observation()
        self.hello_confirmed.clear()
        self.hello_started_at = None
        self.pending_observe = None
        self._discard_preparation()
        self.prepared_images.clear()
        self.sent_at.clear()
        self.last_status = None
        self.last_observe_id = 0
        self.inflight_id = None
        self.inflight_session = None
        self.action_received = False
        self.observation_sent_at = None
        self.pending_start = None
        self.controller_confirmed = False
        with self.lock:
            restore_camera = self.head_capture_size is not None
            self.configuring_camera = self.configuring_camera or restore_camera
            if restore_camera:
                self.head_camera_restore = {"connection_id": old_connection_id, "status": "pending"}
            self.head_capture_size = None
            self.reservation = None
            self.acks.clear()
        if had_connection:
            if not self.shadow:
                self.publish_event({"event": "disconnect", "connection_id": old_connection_id})
            self._log(event="disconnected")
        if self.shadow:
            self.shadow_phase = "ready" if self.source_control and self.source_control.get("phase") in ("ready", "holding") else "waiting_feedback"
            self.shadow_session = uuid.uuid4().hex
            self.shadow_ready_at = None
            self.shadow_indices = None
            self.shadow_last_command_id = 0
            self.shadow_last_command = None
            self._shadow_refresh()
        if restore_camera:
            self._restore_head_camera(old_connection_id)
            with self.lock:
                self.configuring_camera = False

    def _confirm_hello(self, channel, packet):
        if (packet.get("type") != "hello_ack" or packet.get("ok") is not True
                or self.connection is None
                or packet.get("connection_id") != self.connection[0]):
            return False
        previously_connected = len(self.hello_confirmed) == 2
        self.hello_confirmed.add(channel)
        if len(self.hello_confirmed) == 2 and not previously_connected:
            self._event({"event": "connect"})
            self._log(event="connected", connection_id=self.connection[0])
        return True

    def _lifecycle(self):
        with self.lock:
            active = bool(self.control and self.control.get("active") and
                          time.monotonic()-self.control_received_at <= self.connection_cfg["heartbeat_timeout_s"])
            reservation = self.reservation
        if active:
            if self.bootstrap.server is None:
                self.bootstrap.start()
            if reservation and self.connection is None:
                self._open(reservation)
        else:
            if self.connection is not None:
                self._close()
            if self.bootstrap.server is not None:
                self.bootstrap.stop()

    def _handle_control(self, packet):
        if self._confirm_hello("control", packet):
            return
        if len(self.hello_confirmed) != 2:
            return
        kind = packet.get("type")
        if kind in ("start", "stop", "reset"):
            self._clear_grasp()
            self._clear_qwen_observation()
            if kind != "start" and packet.get("session_id") in (None, (self.control or {}).get("session_id")):
                self.pending_observe = None
                self._discard_preparation()
            if self.shadow:
                self._shadow_command(packet)
            elif not self.controller_confirmed:
                self._send(self.control_socket, {"type": "ack", "request_id": packet.get("request_id"),
                                                 "ok": False, "session_id": (self.control or {}).get("session_id"),
                                                 "reason": "connection_not_ready"})
            else:
                self.pending_start = (packet["session_id"], packet["request_id"]) if kind == "start" else None
                self._event({"event": "command", "packet": packet})
        elif kind == "stable_grasp_start":
            self._clear_grasp()
            self.grasp_run = packet["run_id"]
            self.grasp_session = packet["session_id"]
            self.stable_grasp = StableGraspSignal()
        elif kind == "stable_grasp_prediction":
            self._grasp_prediction(packet)
        elif kind == "pong" and type(packet.get("request_id")) is int:
            ping_id = packet["request_id"]
            if ping_id in self.sent_at:
                sent = self.sent_at.pop(ping_id)
                self._event({"event": "pong", "request_id": ping_id, "now": time.monotonic()})
                self._log(event="pong", request_id=ping_id, roundtrip_ms=(time.monotonic()-sent)*1000)
        elif kind == "action":
            self._handle_action(packet)

    def _handle_image(self, packet):
        if self._confirm_hello("image", packet):
            return
        if len(self.hello_confirmed) != 2:
            return
        kind = packet.get("type")
        if kind == "observe":
            request_id = packet.get("request_id")
            with self.lock:
                control = self.control or {}
                valid = (control.get("active") and control.get("phase") == "running"
                         and packet.get("session_id") == control.get("session_id"))
            if (valid and type(request_id) is int and request_id > self.last_observe_id
                    and self.pending_observe is None and self.registering is None
                    and self.inflight_id is None):
                self.pending_observe = packet
                self.last_observe_id = request_id
                self._log(event="observe_request_received", session_id=packet["session_id"], request_id=request_id)
        elif kind == "qwen_observe":
            self._queue_qwen_observation(packet)
        elif kind == "action":
            self._handle_action(packet)

    def _handle_action(self, packet):
        with self.lock:
            control = self.control or {}
            valid = (control.get("active") and control.get("phase") == "running"
                     and packet.get("session_id") == control.get("session_id"))
        if (valid and type(packet.get("request_id")) is int
                and packet["request_id"] == self.inflight_id and not self.action_received):
            received_at = time.monotonic()
            self.action_received = True
            if self.shadow:
                try:
                    validate_action(packet, self.shadow_indices)
                    reason = "shadow_mode"
                except (ValueError, TypeError) as exc:
                    reason = str(exc)
                self._send(self.control_socket, {"type": "ack", "request_id": packet["request_id"],
                                                 "session_id": packet["session_id"], "ok": False,
                                                 "reason": reason})
                self.inflight_id = None
                self.inflight_session = None
                self.action_received = False
                self.observation_sent_at = None
            else:
                self.publish_action({**packet, "connection_id": self.connection[0]})
            self._log(event="action_received", session_id=packet["session_id"],
                      request_id=packet["request_id"],
                      roundtrip_ms=(received_at-self.observation_sent_at)*1000
                      if self.observation_sent_at is not None else None)

    def _receive(self, socket, handler):
        while True:
            try:
                frames = socket.recv_multipart(flags=zmq.DONTWAIT)
            except zmq.Again:
                return
            if len(frames) != 1 or len(frames[0]) > MAX_WIRE_BYTES:
                continue
            try:
                packet = json.loads(frames[0])
                if isinstance(packet, dict):
                    handler(packet)
            except (ValueError, TypeError):
                continue

    def _drain_acks(self):
        with self.lock:
            packets, self.acks = self.acks, []
        for packet in packets:
            if self.connection is None or packet.get("connection_id") != self.connection[0]:
                continue
            if packet.get("type") == "observe_ack":
                preparation = self.registering
                if (preparation and packet.get("request_id") == preparation.packet["request_id"]
                        and packet.get("session_id") == preparation.packet["session_id"]):
                    if packet.get("ok"):
                        preparation.registered = True
                    else:
                        self._discard_preparation()
            elif packet.get("type") == "ack" and self.control_socket is not None:
                if (packet.get("session_id"), packet.get("request_id")) == self.pending_start:
                    # START success is forwarded from the matching running status below.
                    if packet.get("ok") is True:
                        continue
                    self.pending_start = None
                self._send(self.control_socket, {key: value for key, value in packet.items()
                                                 if key != "connection_id"})
                if self.action_received and packet.get("request_id") == self.inflight_id:
                    self.inflight_id = None
                    self.inflight_session = None
                    self.action_received = False
                    self.observation_sent_at = None

    def _clear_grasp(self):
        self.grasp_run = self.grasp_pending = None
        if self.grasp_encoding is not None:
            self.grasp_encoding[2].cancel()
            self.grasp_encoding = None

    def _prepare_grasp_images(self, images, output_size=(224, 128)):
        return [image_png(images[name].msg, self.connection_cfg["image_size"], output_size)
                for name in CAMERAS]

    def _clear_qwen_observation(self):
        if self.qwen_encoding is not None:
            self.qwen_encoding[2].cancel()
            self.qwen_encoding = None
        self.qwen_consumed = (-math.inf,) * len(CAMERAS)

    def _queue_qwen_observation(self, packet):
        session = packet.get("session_id")
        request_id = packet.get("request_id")
        if type(request_id) is not int or self.qwen_encoding is not None:
            return
        with self.lock:
            control = self.control or {}
            if (not control.get("active") or control.get("phase") not in ("running", "waiting_model")
                    or control.get("session_id") != session):
                return
            ready_at = control.get("ready_at")
            images = {name: frame for name, frame in self.images.items() if frame.session_id == session}
            stamps = tuple(images[name].stamp for name in CAMERAS if name in images)
            motion = self._qwen_capture_status(stamps) if len(stamps) == len(CAMERAS) else None
        reply = {"type": "qwen_observation", "session_id": session, "request_id": request_id}
        if new_observation(stamps, ready_at, self.qwen_consumed):
            reply["qwen_motion"] = motion
        if reply.get("qwen_motion") != "stable_after_close":
            try:
                self._send(self.image_socket, reply)
            except zmq.ZMQError:
                pass
            return
        future = self.qwen_encoder.submit(self._prepare_grasp_images, images, None)
        self.qwen_encoding = (reply, stamps, future)
        future.add_done_callback(self._wake)

    def _send_qwen_observation(self):
        if self.qwen_encoding is None or not self.qwen_encoding[2].done():
            return
        reply, stamps, future = self.qwen_encoding
        self.qwen_encoding = None
        with self.lock:
            control = self.control or {}
            if (not control.get("active") or control.get("phase") not in ("running", "waiting_model")
                    or control.get("session_id") != reply["session_id"]):
                return
        try:
            images = future.result()
            self._send(self.image_socket, {**reply, "sample_mono": max(stamps), "image_mono": list(stamps)}, images)
        except (ValueError, OSError, zmq.ZMQError):
            return
        self.qwen_consumed = stamps

    def _grasp_observation(self):
        if self.grasp_run is None:
            return
        with self.lock:
            control = self.control or {}
            images = self.images.copy()
        if (not control.get("active") or control.get("phase") != "running"
                or control.get("session_id") != self.grasp_session):
            return
        now = time.monotonic()
        if self.grasp_encoding is not None:
            packet, stamps, future = self.grasp_encoding
            if not future.done():
                return
            self.grasp_encoding = None
            try:
                pngs = future.result()
                if self.stable_grasp.fresh(stamps, now):
                    self._send(self.image_socket, packet, pngs)
                    self.grasp_pending = (packet["request_id"], stamps)
            except (ValueError, OSError, zmq.Again):
                self.stable_grasp.count = 0
            return
        stamps = tuple(images[n].stamp for n in CAMERAS if n in images)
        if not self.stable_grasp.fresh(stamps, now):
            if self.stable_grasp.count:
                self._report_grasp(self.grasp_sequence, self.stable_grasp.update(None, (), now))
            return
        if (self.grasp_pending is not None or not new_observation(stamps, control.get("ready_at"),
                                                                  self.stable_grasp.last_images)):
            return
        self.grasp_sequence += 1
        packet = {"type": "stable_grasp_observation", "session_id": self.grasp_session,
                  "run_id": self.grasp_run, "request_id": self.grasp_sequence, "state": control.get("state")}
        future = self.grasp_encoder.submit(self._prepare_grasp_images, images)
        self.grasp_encoding = (packet, stamps, future)
        future.add_done_callback(self._wake)

    def _grasp_prediction(self, packet):
        if (self.grasp_pending is None or self.grasp_run is None or packet.get("run_id") != self.grasp_run
                or packet.get("request_id") != self.grasp_pending[0]
                or packet.get("session_id") != self.grasp_session):
            return
        _, stamps = self.grasp_pending
        self.grasp_pending = None
        with self.lock:
            control = self.control or {}
            if (not control.get("active") or control.get("phase") != "running"
                    or control.get("session_id") != self.grasp_session):
                return
        probability = packet.get("probability")
        result = self.stable_grasp.update(probability, stamps, time.monotonic())
        if probability is not None:
            print(f"已抓稳概率 {probability:.8f}  有效={result['valid']}  连续 {result['count']}/6", flush=True)
        if result["completed"]:
            print("任务已完成", flush=True)
        self._report_grasp(packet["request_id"], result)

    def _report_grasp(self, request_id, result):
        event = dict(type="stable_grasp", session_id=self.grasp_session, run_id=self.grasp_run,
                     request_id=request_id, task_completed=self.stable_grasp.fired, **result)
        self._send(self.control_socket, event)
        self._log(event="stable_grasp_result", **event)

    def _prepare_latest_images(self):
        """Keep one preprocessing task and the latest completed frame per camera."""
        with self.lock:
            control = self.control or {}
            images = self.images.copy()
        session_id = control.get("session_id")
        ready_at = control.get("ready_at")
        active = (control.get("active") and ready_at is not None
                  and control.get("phase") in ("running", "waiting_model"))
        if not active:
            self.prepared_images.clear()
        for name in CAMERAS:
            pending = self.preprocessing.get(name)
            if pending is not None:
                if not pending.future.done():
                    continue
                del self.preprocessing[name]
                if active and pending.session_id == session_id and pending.stamp >= ready_at:
                    pending.ready_mono = time.monotonic()
                    if name not in self.prepared_images:
                        self.prepared_images[name] = deque(maxlen=PREPARED_FRAME_HISTORY)
                    self.prepared_images[name].append(pending)
            frame = images.get(name)
            history = self.prepared_images.get(name)
            prepared = history[-1] if history else None
            if (active and frame is not None and frame.session_id == session_id and frame.stamp >= ready_at
                    and (prepared is None or prepared.session_id != session_id or frame.stamp > prepared.stamp)):
                future = self.image_preprocessors.submit(preprocess_image, frame.msg, self.connection_cfg["image_size"])
                self.preprocessing[name] = ImagePreprocessing(frame.stamp, session_id, future, frame.delivery_mono)
                future.add_done_callback(self._wake)

    def _select_observation(self):
        if self.pending_observe is None or self.registering is not None:
            return
        with self.lock:
            control = (self.control or {}).copy()
            histories = tuple(tuple(history) for history in self.state_history)
        packet = self.pending_observe
        if (not control.get("active") or control.get("phase") != "running"
                or control.get("session_id") != packet.get("session_id")):
            self.pending_observe = None
            return
        ready_at = control.get("ready_at")
        images = pair_prepared_images(self.prepared_images, packet["session_id"], ready_at,
                                      self.consumed[-len(CAMERAS):])
        if images is None:
            return
        first_action = None
        if "after_block" in packet:
            first_action = control.get("first_action_mono")
            if control.get("last_action_request_id") != packet["after_block"] or first_action is None:
                return
        image_stamps = tuple(image.stamp for image in images)
        target = sum(image_stamps) / len(image_stamps)
        if first_action is not None:
            # Keep the observation cursor at or after the preceding RTC block's first action.
            target = max(first_action, target)
        aligned = [align_state_sample(history, target, previous)
                   for history, previous in zip(histories, self.consumed[:3], strict=True)]
        if any(item is None for item in aligned):
            return
        samples, measured_stamps = zip(*aligned)
        stamps = (*(sample.stamp for sample in samples), *image_stamps)
        if not new_observation(stamps, control.get("ready_at"), self.consumed):
            return
        if first_action is not None and stamps[0] < first_action:
            return
        control["state"] = [value for sample in samples for value in sample.values]
        sample_mono = stamps[0]
        host = self.connection[1]
        wired = host in self.connection_cfg.get("png_uncompressed_hosts", ())
        image_format = "rgb8" if wired and packet.get("image_format") == "rgb8" else "png"
        compress_level = 0 if wired else 1
        canvases, preprocess_ms = zip(*(image.future.result() for image in images))
        started = time.monotonic()
        futures = tuple(self.image_encoders.submit(encode_image, canvas, image_format, compress_level)
                        for canvas in canvases)
        self.registering = ObservationPreparation(packet, control, stamps, futures, started,
                                                  preprocess_ms, image_format, compress_level, self.shadow)
        for future in futures:
            future.add_done_callback(self._wake)
        self.pending_observe = None
        if not self.shadow:
            self._event({"event": "observe_record", "session_id": packet["session_id"],
                         "request_id": packet["request_id"], "sample_mono": sample_mono})
        self._log(event="sample_selected", session_id=packet["session_id"],
                  request_id=packet["request_id"], sample_mono=sample_mono,
                  image_mono=image_stamps, state_target_mono=target, state_mono=stamps[:3],
                  latest_joint_mono=histories[0][-1].stamp, state_measured_mono=measured_stamps,
                  image_delivery_mono=[image.delivery_mono for image in images],
                  image_ready_mono=[image.ready_mono for image in images])

    def _discard_preparation(self):
        if self.registering is not None:
            for future in self.registering.futures:
                future.cancel()
            self.registering = None

    def _send_prepared_observation(self):
        preparation = self.registering
        if preparation is None or not preparation.registered or not all(f.done() for f in preparation.futures):
            return
        self.registering = None
        packet, selected, stamps = preparation.packet, preparation.control, preparation.stamps
        encoded, encode_ms, finished = zip(*(future.result() for future in preparation.futures))
        image_bytes = [len(frame) for frame in encoded]
        if sum(image_bytes) > MAX_WIRE_BYTES:
            raise ValueError("observation image payload exceeds wire limit")
        # Recheck after expensive encoding; STOP/exit may have arrived meanwhile.
        with self.lock:
            current = self.control or {}
            if (not current.get("active") or current.get("phase") != "running"
                    or current.get("session_id") != packet["session_id"]):
                return
            observation = {"type": "observation", "session_id": packet["session_id"],
                           "request_id": packet["request_id"], "sample_mono": stamps[0], "state": selected["state"]}
            if packet.get("include_qwen_motion"):
                observation["qwen_motion"] = self._qwen_capture_status(stamps[-len(CAMERAS):])
            if preparation.image_format == "rgb8":
                observation["image_format"] = "rgb8"
            if "block_origin" in selected:
                observation.update(block_origin=selected["block_origin"],
                                   block_id=selected.get("last_action_request_id"),
                                   first_action_mono=selected.get("first_action_mono"))
            self._send(self.image_socket, observation, encoded)
        self.consumed = tuple(stamps)
        self.inflight_id = packet["request_id"]
        self.inflight_session = packet["session_id"]
        self.observation_sent_at = time.monotonic()
        self._log(event="observation_sent", session_id=packet["session_id"],
                  request_id=packet["request_id"], sample_mono=stamps[0],
                  preprocess_ms=preparation.preprocess_ms,
                  encode_ms=encode_ms, encode_wall_ms=(max(finished) - preparation.started) * 1000,
                  image_format=preparation.image_format, image_bytes=image_bytes,
                  **({"png_compress_level": preparation.compress_level, "png_bytes": image_bytes}
                     if preparation.image_format == "png" else {}))

    def _status_ping(self, now):
        if self.control_socket is None:
            return
        with self.lock:
            control = (self.control or {}).copy()
        status = {k: control.get(k) for k in
                  ("phase", "session_id", "last_command", "last_action_request_id", "reason")}
        ack = status["last_command"]
        if isinstance(ack, dict) and (ack.get("session_id"), ack.get("request_id")) == self.pending_start:
            if (control.get("active") and control.get("connected") and self.connection is not None
                    and control.get("connection_id") == self.connection[0]
                    and status["session_id"] == ack.get("session_id") and status["phase"] == "running"
                    and ack.get("ok") is True):
                self._send(self.control_socket, ack)
                self.pending_start = None
            elif ack.get("ok") is True:
                # The server can also resolve START from an embedded status acknowledgement.
                status["last_command"] = None
        if self.pending_observe is not None and not status["reason"]:
            status["reason"] = "waiting_for_fresh_observation"
        status["type"] = "status"
        if status != self.last_status or now-self.last_status_at >= STATUS_INTERVAL_S:
            self._send(self.control_socket, status)
            self.last_status, self.last_status_at = status, now
        if now-self.last_ping_at >= self.connection_cfg["heartbeat_interval_s"]:
            ping_id = self.next_ping_id
            self.next_ping_id += 1
            self._send(self.control_socket, {"type": "ping", "request_id": ping_id})
            self.sent_at[ping_id] = time.monotonic()
            self.last_ping_at = self.sent_at[ping_id]
            self._event({"event": "ping_sent", "request_id": ping_id, "now": self.last_ping_at})
            if len(self.sent_at) > 16:
                for old_id in sorted(self.sent_at)[:-16]:
                    del self.sent_at[old_id]

    def step(self):
        with self.lock:
            logs, self.log_queue = self.log_queue, []
        for entry in logs:
            self._log(**entry)
        self._lifecycle()
        if self.connection is None:
            return
        with self.lock:
            control = (self.control or {}).copy()
        if not control.get("active") or control.get("session_id") != self.seen_session:
            self.pending_observe = None
            self._discard_preparation()
            self.inflight_id = None
            self.inflight_session = None
            self.action_received = False
            self.observation_sent_at = None
            self.consumed = (-math.inf,) * (3 + len(CAMERAS))
            self._clear_grasp()
            self._clear_qwen_observation()
            self.seen_session = control.get("session_id")
        if (not self.shadow and self.action_received and self.inflight_id is not None
                and control.get("connected") and self.connection is not None
                and control.get("connection_id") == self.connection[0]
                and control.get("session_id") == self.inflight_session
                and control.get("last_action_request_id") == self.inflight_id):
            self.inflight_id = None
            self.inflight_session = None
            self.action_received = False
            self.observation_sent_at = None
        if self.control_monitor is not None:
            try:
                while True:
                    event = recv_monitor_message(self.control_monitor, flags=zmq.DONTWAIT)
                    if event["event"] == zmq.EVENT_DISCONNECTED:
                        self._close()
                        return
            except zmq.Again:
                pass
        if self.controller_confirmed:
            with self.lock:
                control = self.control or {}
                controller_lost = (not control.get("connected")
                                   or control.get("connection_id") != self.connection[0])
            if controller_lost:
                self._close()
                return
        if self.control_socket is not None:
            self._receive(self.control_socket, self._handle_control)
        if self.image_socket is not None:
            self._receive(self.image_socket, self._handle_image)
        if len(self.hello_confirmed) != 2:
            if time.monotonic()-self.hello_started_at >= self.connection_cfg["heartbeat_timeout_s"]:
                self._close()
            return
        if not self.shadow and not self.controller_confirmed:
            return
        self._drain_acks()
        self._send_prepared_observation()
        self._prepare_latest_images()
        self._select_observation()
        self._grasp_observation()
        self._send_qwen_observation()
        self._status_ping(time.monotonic())

    def _wake(self, _future=None):
        sender = self.wake_sender
        if sender is not None:
            try:
                sender.send(b"\0")
            except OSError:
                # A full socket already has a wakeup queued. Shutdown may close it.
                pass

    def _wait_for_events(self, wake_reader):
        poller = zmq.Poller()
        wake_fd = wake_reader.fileno()
        poller.register(wake_fd, zmq.POLLIN)
        for sock in (self.control_socket, self.image_socket, self.control_monitor):
            if sock is not None:
                poller.register(sock, zmq.POLLIN)
        deadlines = []
        timeout = self.connection_cfg["heartbeat_timeout_s"]
        with self.lock:
            if self.bootstrap.server is not None or self.connection is not None:
                deadlines.append(self.control_received_at + timeout)
            control = self.control or {}
            if (self.grasp_run is not None and self.grasp_encoding is None and self.stable_grasp.count
                    and control.get("active") and control.get("phase") == "running"
                    and control.get("session_id") == self.grasp_session and len(self.images) == len(CAMERAS)):
                deadlines.append(min(frame.stamp for frame in self.images.values()) + self.stable_grasp.max_age_s)
        if self.connection is not None:
            if len(self.hello_confirmed) != 2:
                deadlines.append(self.hello_started_at + timeout)
            elif self.shadow or self.controller_confirmed:
                deadlines.extend((self.last_status_at + STATUS_INTERVAL_S,
                                  self.last_ping_at + self.connection_cfg["heartbeat_interval_s"]))
        wait_ms = max(1, math.ceil((min(deadlines) - time.monotonic()) * 1000)) if deadlines else None
        if wake_fd in dict(poller.poll(wait_ms)):
            try:
                while wake_reader.recv(4096):
                    pass
            except BlockingIOError:
                pass

    def run(self):
        wake_reader, wake_sender = socket.socketpair()
        wake_reader.setblocking(False)
        wake_sender.setblocking(False)
        self.wake_sender = wake_sender
        try:
            while not self.stop_event.is_set():
                try:
                    self.step()
                    if not self.stop_event.is_set():
                        self._wait_for_events(wake_reader)
                except (zmq.ZMQError, OSError, ValueError) as exc:
                    self._log(event="transport_error", reason=str(exc))
                    self._close()
        finally:
            self.wake_sender = None
            wake_reader.close()
            wake_sender.close()
            self.bootstrap.stop()
            self._close()
            self.context.term()
            self.image_preprocessors.shutdown(wait=True)
            self.image_encoders.shutdown(wait=True)
            self.grasp_encoder.shutdown(wait=True)
            self.qwen_encoder.shutdown(wait=True)

    def stop(self):
        self.stop_event.set()
        self._wake()


class Worker(Node):
    def __init__(self, cfg, observe_only=False):
        if rclpy is None:
            raise RuntimeError("rclpy is required on the robot")
        super().__init__("model_deployment_worker")
        self.observe_only = observe_only
        self.command_pub = self.create_publisher(String, "/model_deployment/command", 10)
        self.action_pub = None if observe_only else self.create_publisher(String, "/model_deployment/actions", 10)
        log_path = cfg["connection"].get("log_path", "/tmp/model_deployment_transport.jsonl")
        profile = cfg["connection"].get("head_color_profile")
        self.camera_profile = CameraProfile(self, **profile) if profile else None
        self.transport = Transport(cfg, self._event, self._action, log_path,
                                   shadow=observe_only, camera_profile=self.camera_profile)
        self.last_image_header_ns = {}
        self.create_subscription(String, "/model_deployment/control", self._control, 10)
        self.create_subscription(String, "/model_deployment/acks", self._ack, 10)
        image_qos = copy.copy(qos_profile_sensor_data)
        image_qos.depth = 1
        for name, topic in cfg["cameras"].items():
            self.create_subscription(Image, topic, lambda msg, n=name: self._image(n, msg), image_qos)
        self.thread = Thread(target=self.transport.run, daemon=True)
        self.thread.start()

    def _event(self, packet):
        if self.observe_only:
            return
        self.command_pub.publish(String(data=json.dumps(packet, allow_nan=False)))

    def _action(self, packet):
        if self.action_pub is not None:
            self.action_pub.publish(String(data=json.dumps(packet, allow_nan=False)))

    def _control(self, msg):
        try:
            self.transport.update_control(json.loads(msg.data))
        except (ValueError, TypeError):
            pass

    def _ack(self, msg):
        try:
            self.transport.update_ack(json.loads(msg.data))
        except (ValueError, TypeError):
            pass

    def _image(self, name, msg):
        now = time.monotonic()
        ros_now = self.get_clock().now().nanoseconds
        image_ns = msg.header.stamp.sec * 10**9 + msg.header.stamp.nanosec
        if image_ns <= self.last_image_header_ns.get(name, -1):
            return
        self.last_image_header_ns[name] = image_ns
        if name == "head" and self.camera_profile is not None:
            self.camera_profile.observe(msg.width, msg.height)
        stamp = now - max(0., (ros_now-image_ns)/1e9)
        self.transport.update_image(name, stamp, msg, now)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--observe-only", action="store_true", help="Shadow mode: do not publish real actions")
    args = parser.parse_args()
    from core import load_config
    cfg = load_config(Path(__file__).with_name("deployment.yaml"))
    rclpy.init()
    worker = Worker(cfg, observe_only=args.observe_only)
    try:
        rclpy.spin(worker)
    except KeyboardInterrupt:
        pass
    finally:
        worker.transport.stop()
        worker.thread.join(timeout=3)
        worker.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
