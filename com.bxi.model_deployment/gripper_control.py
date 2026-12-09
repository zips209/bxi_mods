"""Direct, state-owned gripper control; never subscribes to PICO triggers."""
from __future__ import annotations

import math
from threading import Lock
import time

import numpy as np
import communication.msg as messages
from rclpy.qos import QoSProfile

from .core import refresh_gripper_endpoints
from .gripper_codec import BxiMotor, JointControl


class GripperControl:
    def __init__(self, cfg):
        self.cfg = cfg
        self.buses = tuple(cfg["buses"])
        self.lock = Lock()
        self.feedback = {}
        self.active = False
        self.failure = ""

    def bind(self, node):
        self.node = node
        packet = getattr(messages,"CANFDPacket",getattr(messages,"CanfdPacket",None))
        if packet is None:
            raise RuntimeError("CANFD message type unavailable")
        self.publisher = node.create_publisher(packet,"/canfd_packet/tx",QoSProfile(depth=10))
        self.subscription = node.create_subscription(packet,"/canfd_packet/rx",self._feedback,QoSProfile(depth=100))

    def _feedback(self, message):
        if not self.active or int(message.bus) not in self.buses:
            return
        if int(message.frame.can_id)&0x7ff != self.cfg["master_id"]:
            return
        try:
            if int(message.frame.len) != 8:
                return
            sample = BxiMotor.unpack_feedback(message.frame.data,received_at=time.monotonic())
            if (sample.motor_id & 0x0F) != self.cfg["can_id"]:
                return
            if not all(math.isfinite(v) for v in (sample.position,sample.velocity,sample.torque)):
                return
            with self.lock:
                self.feedback[int(message.bus)] = sample
        except (ValueError,TypeError,IndexError):
            return

    def _send(self,bus,data):
        packet = BxiMotor.build_motor_packet(bus,self.cfg["can_id"],data)
        packet.header.stamp = self.node.get_clock().now().to_msg()
        self.publisher.publish(packet)

    def enter(self,now):
        refresh_gripper_endpoints(self.cfg)
        with self.lock:
            self.feedback.clear()
        self.failure = ""
        self.active = True
        self.started = now
        self.last_enable = -math.inf
        self.target = None

    def measured(self,now):
        values, _ = self.snapshot()
        return values

    def snapshot(self):
        """Return both openings and their independent receive times atomically."""
        samples = self._samples()
        stamps = tuple(sample.received_at if sample is not None else None for sample in samples)
        return self._openings(samples), stamps

    def _samples(self):
        with self.lock:
            return tuple(self.feedback.get(bus) for bus in self.buses)

    def _openings(self, samples):
        values=[]
        for i,sample in enumerate(samples):
            if sample is None:
                return None
            fraction=(sample.position-self.cfg["closed_rad"][i])/(self.cfg["open_rad"][i]-self.cfg["closed_rad"][i])
            values.append(float(np.clip(fraction,0.,1.)))
        return np.asarray(values)

    def sample_time(self):
        _, stamps = self.snapshot()
        return min(stamps) if all(stamp is not None for stamp in stamps) else None

    def tick(self,now,target=None):
        if not self.active:
            return
        if self.failure:
            self.exit()
            return
        if now-self.last_enable >= self.cfg["enable_interval_s"]:
            for bus in self.buses:
                self._send(bus,BxiMotor.enter_motor_mode())
            self.last_enable=now
        samples = self._samples()
        if any(sample is None for sample in samples):
            return
        if any(now - sample.received_at > 0.3 for sample in samples):
            self.failure = "gripper feedback timeout"
            self.exit()
            return
        if target is not None:
            values=np.asarray(target,dtype=float)
            if values.shape != (2,) or not np.isfinite(values).all():
                self.failure="invalid gripper target"
                self.exit()
                return
            self.target=np.clip(values,0.,1.)
        if self.target is None:
            self.target=self._openings(samples)
        span = np.subtract(self.cfg["open_rad"], self.cfg["closed_rad"])
        positions = self.cfg["closed_rad"] + self.target * span
        for bus, position in zip(self.buses, positions):
            data=BxiMotor.pack_cmd(JointControl(p_des=float(position),v_des=0.0,
                kp=self.cfg["kp"],kd=self.cfg["kd"]),
                p_range=(-12.5,12.5),v_range=(-45.,45.),t_range=(-40.,40.),kp_range=(0.,500.),kd_range=(0.,5.))
            self._send(bus,data)

    def exit(self):
        if self.active:
            self.active=False
            for bus in self.buses:
                self._send(bus,BxiMotor.exit_motor_mode())

    def unbind(self):
        self.exit()
        self.node.destroy_subscription(self.subscription)
        self.node.destroy_publisher(self.publisher)
