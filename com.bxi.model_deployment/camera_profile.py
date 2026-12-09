"""Apply a head-camera color profile through the local ROS camera manager."""

import re
from threading import Condition, Event


class CameraProfile:
    def __init__(self, node, manager, parameter):
        from rcl_interfaces.srv import GetParameters, SetParametersAtomically

        self.get_request = GetParameters.Request
        self.set_request = SetParametersAtomically.Request
        self.reader = node.create_client(GetParameters, f"{manager}/get_parameters")
        self.writer = node.create_client(SetParametersAtomically, f"{manager}/set_parameters_atomically")
        self.parameter = parameter
        self.frames = Condition()
        self.frame_number = 0
        self.size = None
        self.previous = None

    def observe(self, width, height):
        with self.frames:
            self.size = (width, height)
            self.frame_number += 1
            self.frames.notify_all()

    @staticmethod
    def _call(client, request):
        done = Event()
        if not client.wait_for_service(timeout_sec=1):
            raise ValueError("head_camera_profile_unavailable")
        future = client.call_async(request)
        future.add_done_callback(lambda _: done.set())
        if not done.wait(2):
            future.cancel()
            raise ValueError("head_camera_profile_unavailable")
        return future.result()

    @staticmethod
    def _parse(profile):
        match = re.fullmatch(r"(\d+)([x,])(\d+)\2(\d+)", profile)
        if not match or int(match[4]) <= 0:
            raise ValueError("head_camera_profile_unavailable")
        return (int(match[1]), int(match[3])), match[2], match[4]

    def _apply(self, profile):
        from rclpy.parameter import Parameter

        size, _, _ = self._parse(profile)
        with self.frames:
            before = self.frame_number
        request = self.set_request()
        request.parameters = [Parameter(self.parameter, value=profile).to_parameter_msg()]
        if not self._call(self.writer, request).result.successful:
            raise ValueError("head_camera_profile_rejected")
        with self.frames:
            if not self.frames.wait_for(lambda: self.frame_number > before and self.size == size, timeout=7):
                raise ValueError("head_camera_profile_unconfirmed")

    def select(self, size):
        request = self.get_request()
        request.names = [self.parameter]
        values = self._call(self.reader, request).values
        profile = values[0].string_value if values else ""
        current, sep, fps = self._parse(profile)
        if current != size or self.size != size:
            self.previous = profile
            self._apply(sep.join((str(size[0]), str(size[1]), fps)))

    def restore(self):
        if self.previous is None:
            return False
        self._apply(self.previous)
        self.previous = None
        return True
