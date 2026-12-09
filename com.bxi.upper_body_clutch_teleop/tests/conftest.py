"""Build recorder test binaries once per session from the current source."""
import os
from pathlib import Path
import subprocess

import pytest

MOD = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def recording_build(tmp_path_factory):
    configured = os.environ.get("BXI_VIDEO_BUILD")
    build = Path(configured) if configured else tmp_path_factory.mktemp("recording_build")
    # Even a persistent build directory must be refreshed; mere file existence
    # does not show that a binary includes the changes under test.
    subprocess.run(["cmake", "-S", str(MOD / "native/raw_recorder"), "-B", str(build),
                    "-DCMAKE_PREFIX_PATH=/opt/bxi/bxi_ros2_pkg;/opt/ros/humble",
                    "-DPython3_EXECUTABLE=/usr/bin/python3", "-DCMAKE_BUILD_TYPE=Release"], check=True)
    subprocess.run(["cmake", "--build", str(build), "--target", "raw_recorder",
                    "raw_recorder_storage_test", "recording_video_test", "recording_video_verify", "recording_gpu_conversion_test", "recording_work_test", "-j2"], check=True)
    return build


@pytest.fixture(scope="session")
def storage_binary(request):
    explicit = os.environ.get("BXI_STORAGE_TEST_BINARY")
    binary = Path(explicit) if explicit else request.getfixturevalue("recording_build") / "raw_recorder_storage_test"
    if not binary.is_file():
        pytest.fail(f"storage test binary is missing: {binary}")
    return binary


@pytest.fixture(scope="session")
def video_binaries(recording_build):
    return recording_build / "recording_video_test", recording_build / "recording_video_verify"
