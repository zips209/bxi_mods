"""Read calibrated (closed, open) motor angles from the tools YAML, keyed by CAN bus."""
from math import isfinite
from pathlib import Path

import yaml


def load_gripper_endpoints(path, buses):
    with Path(path).open(encoding="utf-8") as stream:
        calibration = yaml.safe_load(stream)["gripper"]
    configured = calibration["buses"]
    if len(configured) != len(buses) or set(configured) != set(buses):
        raise ValueError(f"{path}: expected gripper buses {list(buses)}, got {configured}")
    endpoints = {}
    for bus, closed, opened in zip(configured, calibration["closed_rad"], calibration["open_rad"], strict=True):
        if not all(type(value) in (int, float) and isfinite(value) for value in (closed, opened)) or closed == opened:
            raise ValueError(f"{path}: invalid closed/open angles for bus {bus}: {closed}, {opened}")
        endpoints[bus] = (closed, opened)
    return endpoints
