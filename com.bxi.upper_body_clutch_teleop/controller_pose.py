"""Direct XRoboToolkit controller poses for the clutch teleoperation Mod.

The bundled PICO client sends raw PXR head/controller coordinates: right-handed
X right, Y up, -Z forward, with xyzw quaternions. These differ from its converted
SMPL body coordinates. ABXY captures a fixed, gravity-aligned heading; subsequent
head movement never changes the coordinate system used for the arms.
"""
from __future__ import annotations

from pathlib import Path
import threading
import time

import numpy as np
from scipy.spatial.transform import Rotation


# Raw PXR axes -> robot X forward, Y left, Z up. Also maps controller-local axes.
PXR_TO_ROBOT = np.array([[0., 0., -1.], [-1., 0., 0.], [0., 1., 0.]])


def checked_poses(value):
    poses = np.asarray(value, dtype=np.float64)
    if (poses.shape != (3, 7) or not np.isfinite(poses).all()
            or np.any(np.linalg.norm(poses[:, 3:], axis=1) < 1.e-8)):
        raise ValueError('expected valid left controller, right controller and headset poses')
    return poses


class ControllerReader:
    """Keep the latest device frame without touching any body-tracking API."""

    def __init__(self, sdk):
        self.sdk = sdk
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._lock = threading.Lock()
        self._latest = None
        self._last_stamp_ns = None
        self._fps = 0.
        self._last_error_log = None

    def start(self):
        self._thread.start()

    def stop(self):
        self._stop.set()
        self._thread.join(timeout=1.)

    def get_latest(self):
        with self._lock:
            return self._latest

    def read_once(self):
        stamp = int(self.sdk.get_time_stamp_ns())
        if stamp <= 0 or stamp == self._last_stamp_ns:
            return
        poses = checked_poses([
            self.sdk.get_left_controller_pose(),
            self.sdk.get_right_controller_pose(),
            self.sdk.get_headset_pose(),
        ])
        dt = 0. if self._last_stamp_ns is None else (stamp-self._last_stamp_ns)*1.e-9
        # A restarted device clock starts a new timing interval.
        if dt > 0.:
            self._fps = 1./dt if self._fps == 0. else .9*self._fps + .1/dt
        else:
            dt, self._fps = 0., 0.
        sample = dict(controller_poses=poses.copy(), timestamp_ns=stamp,
                      timestamp_realtime=time.time(), timestamp_monotonic=time.monotonic(),
                      dt=dt, fps=self._fps)
        with self._lock:
            self._latest = sample
        self._last_stamp_ns = stamp

    def _run(self):
        while not self._stop.is_set():
            try:
                self.read_once()
            except Exception as exc:
                now = time.monotonic()
                if self._last_error_log is None or now-self._last_error_log >= 5.:
                    print(f'[ControllerReader] waiting for head/controller poses: {exc}', flush=True)
                    self._last_error_log = now
            self._stop.wait(.001)


class ControllerPose:
    """Calibrate the operation frame; clutch engagement supplies wrist anchors."""

    def __init__(self):
        self.is_calibrated = False
        self._basis = None
        self._origin = None

    def calibrate_now(self, poses):
        self.is_calibrated = False
        try:
            poses = checked_poses(poses)
            head = poses[2]
            forward = Rotation.from_quat(head[3:]).apply([0., 0., -1.])
            forward[1] = 0.
            if np.linalg.norm(forward) < 1.e-8:
                raise ValueError('look forward to define the operating heading')
            forward /= np.linalg.norm(forward)
            up = np.array([0., 1., 0.])
            self._basis = np.stack((forward, np.cross(up, forward), up))
            self._origin = head[:3].copy()
            self.is_calibrated = True
            return True
        except (ValueError, TypeError):
            return False

    def process(self, poses):
        if not self.is_calibrated:
            raise ValueError('controller frame is not calibrated')
        poses = checked_poses(poses)
        result = np.empty((3, 7), dtype=np.float64)
        result[:, :3] = (poses[:, :3]-self._origin) @ self._basis.T
        rotations = self._basis @ Rotation.from_quat(poses[:, 3:]).as_matrix() @ PXR_TO_ROBOT.T
        result[:, 3:] = Rotation.from_matrix(rotations).as_quat(scalar_first=True)
        return result

    def close(self):
        pass


class ControllerPoseStreamer:
    """Send current controller poses in the bridge's existing POSE protocol."""

    def __init__(self, manager, socket, reader, three_point, *, target_fps=50,
                 record_dir=''):
        self.manager = manager
        self.socket = socket
        self.reader = reader
        self.three_point = three_point
        self.frame_period = 1./target_fps
        self._next_publish_at = 0.
        self.prev_stamp_ns = None
        self.step = 0
        self.record_dir = Path(record_dir) if record_dir else None
        if self.record_dir is not None:
            self.record_dir.mkdir(parents=True, exist_ok=True)

    def reset_yaw(self):
        # Existing manager entry hook; heading is captured by ControllerPose.
        self.prev_stamp_ns = None
        self._next_publish_at = 0.

    def on_mode_exit(self):
        self.reset_yaw()

    def run_once(self):
        sample = self.reader.get_latest()
        now = time.monotonic()
        if (sample is None or not self.three_point.is_calibrated
                or sample['timestamp_ns'] == self.prev_stamp_ns
                or now < self._next_publish_at
                or now-sample['timestamp_monotonic'] > self.manager.PICO_BODY_SAMPLE_MAX_AGE_SECONDS):
            return
        pose = self.three_point.process(sample['controller_poses'])
        _, left_trigger, right_trigger, left_grip, right_grip = self.manager.get_controller_inputs()
        _, _, rx, ry = self.manager.get_controller_axes()
        _, right_click = self.manager.get_axis_clicks()
        fields = {
            'vr_position': pose[:, :3].flatten().astype(np.float32),
            'vr_orientation': pose[:, 3:].flatten().astype(np.float32),
            'frame_index': np.array([self.step], dtype=np.int64),
            'left_trigger': np.array([left_trigger], dtype=np.float32),
            'right_trigger': np.array([right_trigger], dtype=np.float32),
            'left_grip': np.array([left_grip], dtype=np.float32),
            'right_grip': np.array([right_grip], dtype=np.float32),
            'right_stick': np.array([rx, ry, float(right_click)], dtype=np.float32),
            'pico_dt': np.array([sample['dt']], dtype=np.float32),
            'pico_fps': np.array([sample['fps']], dtype=np.float32),
            'timestamp_realtime': np.array([sample['timestamp_realtime']], dtype=np.float64),
            'timestamp_monotonic': np.array([sample['timestamp_monotonic']], dtype=np.float64),
            'stream_mode': np.array([self.manager.StreamMode.POSE.value], dtype=np.int32),
            'calibration_ready': np.array([True], dtype=bool),
        }
        self.socket.send(self.manager.pack_pose_message(fields, topic='pose'))
        if self.record_dir is not None:
            np.savez_compressed(self.record_dir/f'pose_{self.step:06d}.npz', **fields)
        self.step += 1
        self.prev_stamp_ns = sample['timestamp_ns']
        self._next_publish_at = now + self.frame_period
