#!/usr/bin/env python3
"""Launch the Mod-local native recorder for this machine."""
import os
from pathlib import Path
import platform
import sys


def encoder_environment(root, tag):
    env = os.environ.copy()
    if env.get("RMW_IMPLEMENTATION") == "rmw_cyclonedds_cpp":
        existing = env.get("CYCLONEDDS_URI", "")
        recorder_dds = (root / "recording_dds.xml").as_uri()
        env["CYCLONEDDS_URI"] = (existing + "," if existing else "") + recorder_dds
    if tag == "linux-x86_64":
        media = root.parents[1] / "third_party/intel-media-23.1.5/MediaStack/opt/intel/media/lib64"
        if not (media / "libmfx-gen.so.1.2.8").is_file():
            raise SystemExit(f"recorder Intel media runtime missing: {media}")
        previous = env.get("LD_LIBRARY_PATH", "")
        env["LD_LIBRARY_PATH"] = str(media) + (os.pathsep + previous if previous else "")
        env["LIBVA_DRIVERS_PATH"] = str(media)
        env["INTEL_MEDIA_RUNTIME"] = "ONEVPL"
    return env


def main():
    root = Path(__file__).resolve().parent
    machine = platform.machine().lower()
    tags = {"x86_64": "linux-x86_64", "amd64": "linux-x86_64",
            "aarch64": "linux-aarch64", "arm64": "linux-aarch64"}
    if machine not in tags:
        raise SystemExit(f"unsupported recorder architecture: {machine}")
    binary = root / "bin" / tags[machine] / "raw_recorder"
    if not binary.is_file():
        raise SystemExit(f"recorder is not built: {binary}; run tools/build_raw_recorder.py")
    os.execve(str(binary), [str(binary), str(root / "recording.yaml")],
              encoder_environment(root, tags[machine]))


if __name__ == "__main__":
    main()
