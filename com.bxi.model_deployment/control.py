#!/usr/bin/env python3
"""Call the 4090 HTTP API; request numbering stays with the server."""
import argparse
import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


def call_api(server, command, *, model_id=None, robot_ip=None, timeout=10):
    parts = urlsplit(server)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise ValueError("--server 必须是 4090 API 的 http(s) 地址")
    body = {}
    if command == "start":
        if not model_id:
            raise ValueError("start 需要 --model-id；模型由服务端登记")
        body["model_id"] = model_id
    elif command == "connect":
        if not robot_ip:
            raise ValueError("connect 需要 --robot-ip")
        body["robot_ip"] = robot_ip
    method = "GET" if command in ("status", "models") else "POST"
    base = server.rstrip("/")
    if not base.endswith("/api/v1"):
        base += "/api/v1"
    request = Request(base + "/" + command,
                      data=None if method == "GET" else json.dumps(body).encode(),
                      headers={"Content-Type": "application/json"}, method=method)
    try:
        with urlopen(request, timeout=timeout) as response:
            return response.status, json.load(response)
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code}: {detail}") from exc
    except (URLError, TimeoutError) as exc:
        raise RuntimeError("服务端响应未确认；请查询 status，勿盲目重发 start/reset：" + str(exc)) from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("status", "models", "connect", "start", "stop", "reset", "disconnect"))
    parser.add_argument("--server", default=os.environ.get("ELF3_SERVER_URL"),
                        help="4090 HTTP API 地址，或设置 ELF3_SERVER_URL")
    parser.add_argument("--model-id")
    parser.add_argument("--robot-ip")
    args = parser.parse_args()
    if not args.server:
        parser.error("请指定 --server 或 ELF3_SERVER_URL")
    try:
        status, result = call_api(args.server, args.command, model_id=args.model_id, robot_ip=args.robot_ip)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if status == 202:
            print("请求已提交；用 status 核对 request_id 和机器人实际结果。", file=sys.stderr)
    except (ValueError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
