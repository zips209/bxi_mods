"""Exercise actual FFmpeg encoding, decoding and the recorder storage path offline."""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess

import pytest
import yaml


MOD = Path(__file__).resolve().parents[1]


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


@pytest.mark.parametrize("encoder", ["libx264", "h264_qsv"])
def test_depth_all_uint16_values_roundtrip_and_rgb_pts(tmp_path, video_binaries, encoder):
    if encoder == "h264_qsv" and os.environ.get("BXI_TEST_QSV") != "1":
        pytest.skip("set BXI_TEST_QSV=1 with Intel runtime and GPU access")
    writer, verifier = video_binaries
    subprocess.run([str(writer), str(tmp_path), encoder], check=True)
    for name, extension in (("depth", "mkv"), ("color", "mp4")):
        path = tmp_path / f"{name}.{extension}"
        expected = rows(Path(str(path) + ".jsonl"))
        result = subprocess.run([str(verifier), str(path)], check=True, capture_output=True, text=True)
        decoded = [json.loads(line) for line in result.stdout.splitlines()]
        assert len(expected) == len(decoded) == 24
        for i, (ref, frame) in enumerate(zip(expected, decoded)):
            assert all(frame[key] == value for key, value in ref.items())
            if name == "depth":
                # Independent Python oracle: catches mistakes shared by writer/decoder hashing.
                raw = struct.pack("<3072H", *((i * 3072 + j) % 65536 for j in range(3072)))
                assert frame["depth_sha256"] == hashlib.sha256(raw).hexdigest()


def record_episodes(tmp_path, storage_binary, mode="media"):
    config = yaml.safe_load((MOD / "recording.yaml").read_text())
    config["root"] = str(tmp_path / "episodes")
    config["video"]["rgb_encoder"] = "libx264"
    config_path = tmp_path / "recording.yaml"
    config_path.write_text(yaml.safe_dump(config))
    subprocess.run([str(storage_binary), str(config_path), mode], check=True)
    return sorted((tmp_path / "episodes").iterdir())


def check_episode(path, verifier):
    return subprocess.run(["/usr/bin/python3", str(MOD / "tools/check_recording.py"),
                           str(path), "--video-verifier", str(verifier)], capture_output=True, text=True)


def test_two_camera_pairs_and_consecutive_episodes(tmp_path, storage_binary, video_binaries):
    _, verifier = video_binaries
    episodes = record_episodes(tmp_path, storage_binary)
    assert len(episodes) == 2
    for episode in episodes:
        manifest = json.loads((episode / "manifest.json").read_text())
        assert manifest["status"] == "complete" and manifest["schema_version"] == 2
        assert len(manifest["media"]) == 4
        assert all(info["frames"] == 12 for info in manifest["media"].values())
        timing = rows(episode / "timing.jsonl")
        assert len(timing) == 60
        assert sum(row["storage"] == "video" for row in timing) == 48
        metadata = yaml.safe_load((episode / "bag/metadata.yaml").read_text())["rosbag2_bagfile_information"]
        assert metadata["message_count"] == 12
        assert all(topic["topic_metadata"]["type"] != "sensor_msgs/msg/Image" for topic in metadata["topics_with_message_count"])
        result = check_episode(episode, verifier)
        assert result.returncode == 0, result.stdout + result.stderr


def test_corrupt_depth_index_and_missing_video_are_detected(tmp_path, storage_binary, video_binaries):
    _, verifier = video_binaries
    episode = record_episodes(tmp_path, storage_binary)[0]
    path = episode / "timing.jsonl"
    timing = rows(path)
    depth = next(row for row in timing if "depth_sha256" in row.get("media", {}))
    depth["media"]["depth_sha256"] = "0" * 64
    path.write_text("".join(json.dumps(row) + "\n" for row in timing))
    result = check_episode(episode, verifier)
    assert result.returncode != 0 and "lossless depth hash mismatch" in result.stdout
    (episode / "videos/right_color.mp4").unlink()
    result = check_episode(episode, verifier)
    assert result.returncode != 0 and "missing/invalid video path" in result.stdout


def test_failed_video_write_marks_episode_incomplete(tmp_path, storage_binary, video_binaries):
    _, verifier = video_binaries
    episode = record_episodes(tmp_path, storage_binary, "media-fail")[0]
    manifest = json.loads((episode / "manifest.json").read_text())
    assert manifest["status"] == "incomplete"
    assert "write_error" in manifest["reason"]
    assert check_episode(episode, verifier).returncode != 0


@pytest.mark.parametrize("field,value,error", [
    ("lossless", False, "lossless depth hash mismatch"),
    ("codec", "h264", "video encoding contract mismatch"),
    ("time_base_den", 0, "invalid video time base"),
    ("time_base_num", 2, "manifest/video time base mismatch"),
])
def test_corrupt_metadata_cannot_bypass_depth_verification(
        tmp_path, storage_binary, video_binaries, field, value, error):
    _, verifier = video_binaries
    episode = record_episodes(tmp_path, storage_binary)[0]
    path = episode / "manifest.json"
    manifest = json.loads(path.read_text())
    manifest["media"]["/test/depth"][field] = value
    path.write_text(json.dumps(manifest))
    timing_path = episode / "timing.jsonl"
    timing = rows(timing_path)
    depth = next(row for row in timing if row["topic"] == "/test/depth")
    depth["media"]["depth_sha256"] = "0" * 64
    timing_path.write_text("".join(json.dumps(row) + "\n" for row in timing))
    result = check_episode(episode, verifier)
    assert result.returncode != 0 and error in result.stdout, result.stdout + result.stderr
