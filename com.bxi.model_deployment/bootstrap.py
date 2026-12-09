"""Authenticated, deployment-scoped HTTP bootstrap for a single server connection."""
from __future__ import annotations

import hmac
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from protocol import PROFILE, PROFILE_SPEC, PROTOCOL


class Bootstrap:
    def __init__(self, host, port, shared_key, info, connect):
        self.host, self.port = host, int(port)
        self.shared_key = shared_key
        self.info, self.connect = info, connect
        self.server = None
        self.thread = None

    def start(self):
        if self.server is not None:
            return
        if not self.shared_key:
            raise ValueError("bootstrap shared key is empty")
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format, *args):
                pass  # Request headers can contain the shared key.

            def reply(self, status, body):
                data = json.dumps(body, allow_nan=False).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def authorized(self):
                supplied = self.headers.get("X-Shared-Key", "")
                return hmac.compare_digest(supplied, owner.shared_key)

            def do_GET(self):
                if not self.authorized():
                    return self.reply(401, {"reason": "unauthorized"})
                if self.path != "/info":
                    return self.reply(404, {"reason": "not_found"})
                return self.reply(200, {"protocol": PROTOCOL, "profile": PROFILE,
                                        "profile_spec": PROFILE_SPEC, **owner.info()})

            def do_POST(self):
                if not self.authorized():
                    return self.reply(401, {"reason": "unauthorized"})
                if self.path != "/connect":
                    return self.reply(404, {"reason": "not_found"})
                try:
                    length = int(self.headers.get("Content-Length", "0"))
                    if length <= 0 or length > 4096:
                        raise ValueError("invalid body size")
                    data = json.loads(self.rfile.read(length))
                    if not isinstance(data, dict):
                        raise ValueError("body must be an object")
                    result = owner.connect(data)
                except (ValueError, TypeError, KeyError) as exc:
                    return self.reply(422, {"reason": str(exc)})
                if not result:
                    return self.reply(409, {"reason": "busy_or_inactive"})
                reply = {"ok": True}
                if size := owner.info().get("head_capture_size"):
                    reply["head_capture_size"] = size
                return self.reply(200, reply)

        self.server = ThreadingHTTPServer((self.host, self.port), Handler)
        self.server.daemon_threads = True
        self.port = self.server.server_address[1]
        self.thread = Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def stop(self):
        server, thread = self.server, self.thread
        self.server = self.thread = None
        if server is not None:
            server.shutdown()
            server.server_close()
        if thread is not None:
            thread.join(timeout=2)
