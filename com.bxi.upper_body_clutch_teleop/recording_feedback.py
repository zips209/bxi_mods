#!/usr/bin/env python3
"""Read-only ROS recorder status -> solicited UDP replies for the PICO HUD."""
import json
import math
import re
import socket
import time

PORT = 10011
MAX_PACKET = 4096
TIMEOUT = 2.0
STATES = {'IDLE', 'STARTING', 'RECORDING', 'FINALIZING', 'ERROR'}


class StatusCache:
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.status = None
        self.token = None
        self.updated = None
        self.live = False

    def ingest(self, text):
        try:
            value = json.loads(text)
            if not isinstance(value, dict) or value.get('schema_version') != 1:
                return False
            session, heartbeat = value['recorder_session'], value['heartbeat_monotonic_ns']
            if (type(session) is not int or type(heartbeat) is not int
                    or session <= 0 or heartbeat <= 0 or value['state'] not in STATES
                    or type(value['ready']) is not bool):
                return False
            elapsed = value.get('elapsed_sec', 0)
            if type(elapsed) not in (int, float) or not math.isfinite(elapsed) or elapsed < 0:
                return False
            if not isinstance(value.get('reason', ''), str) or not isinstance(value.get('episode_id', ''), str):
                return False
            token = (session, heartbeat)
            if self.token and session == self.token[0]:
                if heartbeat <= self.token[1]:
                    return False
                self.live = True
            else:
                # A transient-local sample may be old. Require a second heartbeat.
                self.live = False
            self.token = token
            self.updated = self.clock()
            self.status = {
                'state': value['state'], 'ready': value['ready'],
                'elapsed_sec': elapsed, 'episode_id': value.get('episode_id', '')[:128],
                'reason': value.get('reason', '')[:384],
                'recorder_session': str(session), 'heartbeat': str(heartbeat),
            }
            return True
        except (ValueError, KeyError, TypeError, OverflowError):
            return False

    def reply(self, packet):
        if len(packet) > 512:
            return None
        try:
            request = json.loads(packet)
            if (not isinstance(request, dict) or request.get('protocol_version') != 1
                    or request.get('kind') != 'recording_status_request'
                    or not isinstance(request.get('client_id'), str)
                    or not re.fullmatch(r'[0-9a-f]{32}', request['client_id'])
                    or type(request.get('request_id')) is not int
                    or not 0 < request['request_id'] <= 2147483647):
                return None
        except (ValueError, TypeError, UnicodeError):
            return None
        available = self.live and self.updated is not None and self.clock() - self.updated <= TIMEOUT
        result = {
            'protocol_version': 1, 'kind': 'recording_status',
            'client_id': request['client_id'], 'request_id': request['request_id'],
            'available': bool(available),
        }
        if available:
            result.update(self.status)
        else:
            result.update(state='OFFLINE', ready=False, reason='recorder_offline')
        encoded = json.dumps(result, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        return encoded if len(encoded) <= MAX_PACKET else None


def main():
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
    from std_msgs.msg import String

    class FeedbackBridge(Node):
        def __init__(self):
            super().__init__('recording_feedback')
            self.declare_parameter('bind_host', '0.0.0.0')
            self.declare_parameter('port', PORT)
            self.cache = StatusCache()
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                self.sock.bind((self.get_parameter('bind_host').value,
                                self.get_parameter('port').value))
                self.sock.setblocking(False)
            except Exception:
                self.sock.close()
                raise
            qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE,
                             durability=DurabilityPolicy.TRANSIENT_LOCAL)
            self.sub = self.create_subscription(String, '/pico_clutch/recording/status',
                                                lambda msg: self.cache.ingest(msg.data), qos)
            self.timer = self.create_timer(0.02, self.poll)
            self.get_logger().info(f'Recording feedback listening on UDP {self.sock.getsockname()}')

        def poll(self):
            # Bounded work per executor tick; status callback must never be starved.
            for _ in range(8):
                try:
                    packet, peer = self.sock.recvfrom(513)
                except BlockingIOError:
                    break
                reply = self.cache.reply(packet)
                if reply is not None:
                    try:
                        self.sock.sendto(reply, peer)
                    except OSError:
                        pass  # A headset can disappear between request and reply.

        def destroy_node(self):
            self.sock.close()
            return super().destroy_node()

    rclpy.init()
    node = None
    try:
        node = FeedbackBridge()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
