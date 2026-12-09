"""Exercise actual FFmpeg encoding, decoding and the recorder storage path offline."""
import json
import os
from pathlib import Path
import subprocess

import pytest
import yaml


MOD = Path(__file__).resolve().parents[1]


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


@pytest.mark.parametrize("count", [1, 3, 24])
@pytest.mark.parametrize("encoder", ["libx264", "h264_qsv"])
def test_depth_all_uint16_values_roundtrip_and_rgb_pts(tmp_path, video_binaries, encoder, count):
    if encoder == "h264_qsv" and os.environ.get("BXI_TEST_QSV") != "1":
        pytest.skip("set BXI_TEST_QSV=1 with Intel runtime and GPU access")
    writer, verifier = video_binaries
    subprocess.run([str(writer), str(tmp_path), encoder, str(count)], check=True)
    for name, extension in (("depth", "mkv"), ("color", "mp4")):
        path = tmp_path / f"{name}.{extension}"
        expected = rows(Path(str(path) + ".jsonl"))
        result = subprocess.run([str(verifier), str(path)], check=True, capture_output=True, text=True)
        decoded = [json.loads(line) for line in result.stdout.splitlines()]
        assert len(expected) == len(decoded) == count
        for i, (ref, frame) in enumerate(zip(expected, decoded)):
            assert all(frame[key] == value for key, value in ref.items())
            assert "depth_sha256" not in ref and "depth_sha256" not in frame


def record_episodes(tmp_path, storage_binary, mode="media", encoder="libx264"):
    config = yaml.safe_load((MOD / "recording.yaml").read_text())
    config["root"] = str(tmp_path / "episodes")
    config["video"]["rgb_encoder"] = encoder
    config_path = tmp_path / "recording.yaml"
    config_path.write_text(yaml.safe_dump(config))
    subprocess.run([str(storage_binary), str(config_path), mode], check=True)
    return sorted((tmp_path / "episodes").iterdir())


def check_episode(path, verifier):
    return subprocess.run(["/usr/bin/python3", str(MOD / "tools/check_recording.py"),
                           str(path), "--video-verifier", str(verifier)], capture_output=True, text=True)


@pytest.mark.parametrize("encoder", ["libx264", "h264_qsv"])
def test_three_camera_pairs_and_consecutive_episodes(tmp_path, storage_binary, video_binaries, encoder):
    if encoder == "h264_qsv" and os.environ.get("BXI_TEST_QSV") != "1":
        pytest.skip("set BXI_TEST_QSV=1 with Intel runtime and GPU access")
    _, verifier = video_binaries
    episodes = record_episodes(tmp_path, storage_binary, encoder=encoder)
    assert len(episodes) == 2
    for episode in episodes:
        manifest = json.loads((episode / "manifest.json").read_text())
        assert manifest["status"] == "complete" and manifest["schema_version"] == 2
        assert len(manifest["media"]) == 6
        assert all(info["frames"] == 12 for info in manifest["media"].values())
        timing = rows(episode / "timing.jsonl")
        assert len(timing) == 84
        assert all("depth_sha256" not in row.get("media", {}) for row in timing)
        assert "SHA256" not in json.dumps(manifest)
        assert sum(row["storage"] == "video" for row in timing) == 72
        metadata = yaml.safe_load((episode / "bag/metadata.yaml").read_text())["rosbag2_bagfile_information"]
        assert metadata["message_count"] == 12
        assert all(topic["topic_metadata"]["type"] != "sensor_msgs/msg/Image" for topic in metadata["topics_with_message_count"])
        result = check_episode(episode, verifier)
        assert result.returncode == 0, result.stdout + result.stderr


def test_corrupt_video_index_and_missing_video_are_detected(tmp_path, storage_binary, video_binaries):
    _, verifier = video_binaries
    episode = record_episodes(tmp_path, storage_binary)[0]
    path = episode / "timing.jsonl"
    timing = rows(path)
    depth = next(row for row in timing if row["topic"] == "/test/depth")
    depth["media"]["frame_index"] += 1
    path.write_text("".join(json.dumps(row) + "\n" for row in timing))
    result = check_episode(episode, verifier)
    assert result.returncode != 0 and "video layout/index mismatch" in result.stdout
    (episode / "videos/right_color.mp4").unlink()
    result = check_episode(episode, verifier)
    assert result.returncode != 0 and "missing/invalid video path" in result.stdout


@pytest.mark.parametrize("mode", ["media-fail", "media-sql-fail"])
def test_failed_video_write_marks_episode_incomplete(tmp_path, storage_binary, video_binaries, mode):
    _, verifier = video_binaries
    episode = record_episodes(tmp_path, storage_binary, mode)[0]
    manifest = json.loads((episode / "manifest.json").read_text())
    assert manifest["status"] == "incomplete"
    assert "write_error" in manifest["reason"]
    assert check_episode(episode, verifier).returncode != 0


@pytest.mark.parametrize("field,value,error", [
    ("lossless", False, "video encoding contract mismatch"),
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
    result = check_episode(episode, verifier)
    assert result.returncode != 0 and error in result.stdout, result.stdout + result.stderr


def test_old_sha256_fields_are_ignored(tmp_path, storage_binary, video_binaries):
    _, verifier = video_binaries
    episode = record_episodes(tmp_path, storage_binary)[0]
    path = episode / "timing.jsonl"
    timing = rows(path)
    for row in timing:
        if row["topic"] in ("/test/depth", "/test/right_depth"):
            row["media"]["depth_sha256"] = "0" * 64
    path.write_text("".join(json.dumps(row) + "\n" for row in timing))
    result = check_episode(episode, verifier)
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize("count", [1, 3, 24])
def test_gpu_conversion_keeps_irregular_pts(tmp_path, video_binaries, count):
    if os.environ.get("BXI_TEST_QSV") != "1":
        pytest.skip("Intel GPU required")
    writer, verifier = video_binaries
    subprocess.run([str(writer), str(tmp_path), "h264_qsv", str(count), "qsv"], check=True)
    result = subprocess.run([str(verifier), str(tmp_path / "color.mp4")], check=True, capture_output=True, text=True)
    decoded = [json.loads(line) for line in result.stdout.splitlines()]
    expected = rows(tmp_path / "color.mp4.jsonl")
    assert len(decoded) == len(expected) == count
    for ref, frame in zip(expected, decoded):
        assert all(frame[key] == value for key, value in ref.items())


@pytest.mark.parametrize("failure", [False, True])
def test_numeric_coalescing_idle_flush_and_stop_tail(tmp_path, storage_binary, failure):
    import sqlite3
    from rclpy.serialization import deserialize_message
    from std_msgs.msg import String
    episode = record_episodes(tmp_path, storage_binary, "numeric-fail" if failure else "numeric")[0]
    manifest = json.loads((episode / "manifest.json").read_text())
    assert manifest["status"] == ("incomplete" if failure else "complete")
    if failure:
        assert "write_error" in manifest["reason"]
    values = []
    for path in sorted((episode / "bag").glob("*.db3")):
        with sqlite3.connect(path) as db:
            assert db.execute("pragma integrity_check").fetchone()[0] == "ok"
            values += [deserialize_message(row[0], String).data for row in db.execute("select data from messages order by id")]
    expected = [f"owned_{i}" for i in range(10)] + ["deadline"]
    if not failure:
        expected += ["stop_tail"]
    assert values == expected


def test_gpu_color_range_matrix_and_padded_rgb_bgr(recording_build):
    if os.environ.get("BXI_TEST_QSV") != "1":
        pytest.skip("Intel GPU required")
    subprocess.run([str(recording_build / "recording_gpu_conversion_test")], check=True)


@pytest.mark.parametrize("mode", ["pipeline", "pipeline-stop", "pipeline-media-fail", "pipeline-sql-fail", "pipeline-sidecar-fail"])
def test_cross_batch_progress_stop_and_failure(tmp_path, storage_binary, video_binaries, mode):
    _, verifier = video_binaries
    episode = record_episodes(tmp_path, storage_binary, mode)[0]
    manifest = json.loads((episode / "manifest.json").read_text())
    failure = mode.endswith("fail")
    assert manifest["status"] == ("incomplete" if failure else "complete")
    if failure:
        assert "write_error" in manifest["reason"]
    else:
        timing = rows(episode / "timing.jsonl")
        assert len(timing) == 15
        assert [r["write_index"] for r in timing] == list(range(15))
        for topic in manifest["media"]:
            assert [r["media"]["frame_index"] for r in timing if r["topic"] == topic] == [0, 1, 2]
        result = check_episode(episode, verifier)
        assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize("mode", ["worker-stop", "worker-shutdown", "worker-fail", "worker-controller-gap"])
def test_real_worker_completion_budget_stop_and_failure(tmp_path, recording_build, video_binaries, mode):
    config = yaml.safe_load((MOD / "recording.yaml").read_text())
    config["root"] = str(tmp_path / "episodes")
    config["video"]["rgb_encoder"] = "libx264"
    path = tmp_path / "recording.yaml"
    path.write_text(yaml.safe_dump(config))
    env = dict(os.environ, ROS_DOMAIN_ID="197", ROS_LOCALHOST_ONLY="1")
    subprocess.run([str(recording_build / "recording_work_test"), str(path), mode], env=env, check=True, timeout=20)
    episode = next((tmp_path / "episodes").iterdir())
    manifest = json.loads((episode / "manifest.json").read_text())
    assert manifest["status"] == ("complete" if mode in ("worker-stop", "worker-controller-gap") else "incomplete")
    calibration = json.loads((episode / "config" / "gripper_calibration.json").read_text())
    assert calibration == {
        "logical_closed": 0, "logical_open": 1, "can_id": 1, "master_id": 17,
        "left": {"bus": 5, "closed_rad": 0.1, "open_rad": 5.1},
        "right": {"bus": 6, "closed_rad": -0.2, "open_rad": 4.8},
    }
    if mode == "worker-fail":
        assert "write_error" in manifest["reason"]
    else:
        assert all(info["frames"] == 5 for info in manifest["media"].values())
        assert len(rows(episode / "timing.jsonl")) == 11
        result = check_episode(episode, video_binaries[1])
        if mode == "worker-shutdown":
            assert manifest["reason"] == "mod_shutdown"
            assert result.returncode == 1, result.stdout + result.stderr
            assert [line for line in result.stdout.splitlines() if line.startswith("ERROR:")] == ["ERROR: episode is not complete"]
        else:
            assert result.returncode == 0, result.stdout + result.stderr
