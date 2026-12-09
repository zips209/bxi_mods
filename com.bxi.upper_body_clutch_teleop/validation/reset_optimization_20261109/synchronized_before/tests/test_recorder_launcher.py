from pathlib import Path

import pytest

from raw_recorder_launcher import encoder_environment


def test_runtime_is_scoped_and_preserves_ros_libraries(tmp_path, monkeypatch):
    root = tmp_path / "mods" / "teleop"
    media = tmp_path / "third_party/intel-media-23.1.5/MediaStack/opt/intel/media/lib64"
    media.mkdir(parents=True)
    (media / "libmfx-gen.so.1.2.8").touch()
    monkeypatch.setenv("LD_LIBRARY_PATH", "/opt/ros/humble/lib")
    env = encoder_environment(root, "linux-x86_64")
    assert env["LD_LIBRARY_PATH"] == str(media) + ":/opt/ros/humble/lib"
    assert env["LIBVA_DRIVERS_PATH"] == str(media)
    assert env["INTEL_MEDIA_RUNTIME"] == "ONEVPL"
    import os
    assert os.environ["LD_LIBRARY_PATH"] == "/opt/ros/humble/lib"


def test_missing_x86_runtime_is_explicit(tmp_path):
    with pytest.raises(SystemExit, match="runtime missing"):
        encoder_environment(tmp_path / "mods" / "teleop", "linux-x86_64")


def test_arm_does_not_require_intel_runtime(tmp_path, monkeypatch):
    monkeypatch.setenv("LD_LIBRARY_PATH", "/arm/lib")
    assert encoder_environment(tmp_path / "mods" / "teleop", "linux-aarch64")["LD_LIBRARY_PATH"] == "/arm/lib"


def test_dds_overlay_preserves_network_selection(tmp_path, monkeypatch):
    root = tmp_path / "mods" / "teleop"
    monkeypatch.setenv("RMW_IMPLEMENTATION", "rmw_cyclonedds_cpp")
    monkeypatch.setenv("CYCLONEDDS_URI", "file:///network.xml")
    env = encoder_environment(root, "linux-aarch64")
    assert env["CYCLONEDDS_URI"] == "file:///network.xml," + (root / "recording_dds.xml").as_uri()
