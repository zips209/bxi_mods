#!/usr/bin/env python3
"""LAN-only, read-only recording status page; managed by the teleop Mod."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock, Thread
from urllib.parse import urlsplit

from recording_feedback import StatusCache, TIMEOUT

PORT = 8083
PAGE = Path(__file__).with_name('recording_status.html')


class WebStatus:
    def __init__(self, clock=None):
        self.cache = StatusCache() if clock is None else StatusCache(clock)
        self.lock = Lock()
        self.saved = False
        self.details = {}

    def ingest(self, text):
        with self.lock:
            if self.cache.ingest(text):
                value = json.loads(text)
                self.saved = value.get('saved') is True
                self.details = {}
                quality = value.get('frame_quality')
                if (isinstance(quality, dict)
                        and all(type(quality.get(k)) is int and quality[k] >= 0
                                for k in ('frames', 'valid_frames', 'invalid_frames'))
                        and quality['valid_frames'] + quality['invalid_frames'] == quality['frames']):
                    self.details['frame_quality'] = {
                        k: quality[k] for k in ('frames', 'valid_frames', 'invalid_frames')}
                    reasons = quality.get('invalid_reasons', {})
                    if isinstance(reasons, dict):
                        self.details['frame_quality']['invalid_reasons'] = {
                            k[:64]: n for k, n in list(reasons.items())[:16]
                            if isinstance(k, str) and type(n) is int and n > 0}
                encoders = value.get('encoders', {})
                if isinstance(encoders, dict):
                    self.details['encoders'] = {
                        k: {'name': str(v.get('name', ''))[:64],
                            'fallback_reason': str(v.get('fallback_reason', ''))[:256]}
                        for k, v in encoders.items()
                        if k in ('color', 'right_color', 'left_color') and isinstance(v, dict)}

    def snapshot(self):
        with self.lock:
            cache = self.cache
            if not cache.live or cache.updated is None or cache.clock() - cache.updated > TIMEOUT:
                return {'available': False, 'state': 'OFFLINE', 'ready': False,
                        'reason': 'recorder_offline'}
            return dict(cache.status, available=True, saved=self.saved, **self.details)


def make_server(status, host='0.0.0.0', port=PORT):
    page = PAGE.read_bytes()

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(5)

        def do_GET(self):
            path = urlsplit(self.path).path
            if path == '/':
                body, content_type = page, 'text/html; charset=utf-8'
            elif path == '/api/status':
                body = json.dumps(status.snapshot(), ensure_ascii=False).encode('utf-8')
                content_type = 'application/json; charset=utf-8'
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.end_headers()
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def log_message(self, *args):
            pass  # Polling must not flood the controller logs.

    return ThreadingHTTPServer((host, port), Handler)


def main():
    import rclpy
    from rclpy.executors import ExternalShutdownException
    from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
    from std_msgs.msg import String

    rclpy.init()
    node = rclpy.create_node('recording_status_web')
    server = thread = None
    try:
        node.declare_parameter('bind_host', '0.0.0.0')
        node.declare_parameter('port', PORT)
        status = WebStatus()
        qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE,
                         durability=DurabilityPolicy.TRANSIENT_LOCAL)
        node.create_subscription(String, '/pico_clutch/recording/status',
                                 lambda msg: status.ingest(msg.data), qos)
        server = make_server(status, node.get_parameter('bind_host').value,
                             node.get_parameter('port').value)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        node.get_logger().info(f'Recording status web: http://0.0.0.0:{server.server_port}')
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        if thread is not None:
            server.shutdown()
            thread.join(timeout=2)
        if server is not None:
            server.server_close()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
