"""Offline tests for the actual C++ storage path; never initialize DDS."""
import json
from pathlib import Path
import subprocess

import yaml

import rosbag2_py
from rclpy.serialization import deserialize_message
from sensor_msgs.msg import Image, CameraInfo, Imu
from communication.msg import ActuatorStates, ActuatorCmds, CANFDPacket
from std_msgs.msg import String

MOD = Path(__file__).resolve().parents[1]


def test_storage_creates_two_readable_distinct_episodes(tmp_path, storage_binary):
    binary = storage_binary
    config = yaml.safe_load((MOD / "recording.yaml").read_text())
    config["video"]["enabled"] = False
    config["root"] = str(tmp_path / "episodes")
    path = tmp_path / "recording.yaml"
    path.write_text(yaml.safe_dump(config))
    subprocess.run([str(binary), str(path)], check=True)
    dirs = sorted((tmp_path / "episodes").iterdir())
    assert len(dirs) == 2
    assert len(dirs[0].name) == 14 and dirs[0].name.isdigit()
    assert dirs[1].name == dirs[0].name + "_2"
    for episode in dirs:
        manifest = json.loads((episode / "manifest.json").read_text())
        timing = [json.loads(line) for line in (episode / "timing.jsonl").read_text().splitlines()]
        quality = json.loads((episode / "quality.json").read_text())
        assert manifest["status"] == "complete"
        assert timing[0]["topic_sequence"] == 0
        assert timing[0]["source_stamp_ns"] == 12_000_000_000
        assert quality["messages"] == len(timing) == 9
        frames = [json.loads(line) for line in (episode / "frames.jsonl").read_text().splitlines()]
        assert len(frames) == 1 and frames[0]["valid"]
        assert frames[0]["q"] == [0.1] and frames[0]["q_target"] == [0.5]
        reader = rosbag2_py.SequentialReader()
        reader.open(rosbag2_py.StorageOptions(uri=str(episode / "bag"), storage_id="sqlite3"), rosbag2_py.ConverterOptions("cdr", "cdr"))
        types = {"/test/image": Image, "/test/depth": Image, "/test/info": CameraInfo,
                 "/test/joints": ActuatorStates, "/test/commands": ActuatorCmds,
                 "/test/can_rx": CANFDPacket, "/test/can_tx": CANFDPacket,
                 "/test/imu": Imu, "/test/controller": String}
        messages = {}
        while reader.has_next():
            topic, data, timestamp = reader.read_next()
            messages[topic] = deserialize_message(data, types[topic])
            assert timestamp == next(row["receive_wall_ns"] for row in timing if row["topic"] == topic)
        assert len(messages) == 9
        assert messages["/test/image"].encoding == "rgb8"
        assert bytes(messages["/test/image"].data) == bytes([1, 2, 3, 4, 5, 6])
        assert bytes(messages["/test/depth"].data) == bytes([7, 8, 9, 10])
        assert messages["/test/info"].k[0] == 123
        assert list(messages["/test/joints"].name) == ["one", "two"]
        assert messages["/test/commands"].pos[0] == 0.5
        assert messages["/test/can_rx"].bus == 5 and messages["/test/can_tx"].bus == 6
        assert messages["/test/imu"].angular_velocity.x == 3.5
        assert json.loads(messages["/test/controller"].data)["state"] == "teleop"
        subprocess.run(["/usr/bin/python3", str(MOD / "tools/check_recording.py"), str(episode)], check=True)


def test_sidecar_failure_is_incomplete_and_detected(tmp_path, storage_binary):
    binary = storage_binary
    config = yaml.safe_load((MOD / "recording.yaml").read_text())
    config["video"]["enabled"] = False
    config["root"] = str(tmp_path / "episodes")
    path = tmp_path / "recording.yaml"
    path.write_text(yaml.safe_dump(config))
    subprocess.run([str(binary), str(path), "fail"], check=True)
    episode = next((tmp_path / "episodes").iterdir())
    manifest = json.loads((episode / "manifest.json").read_text())
    assert manifest["status"] == "incomplete"
    assert "write_error" in manifest["reason"]
    result = subprocess.run(["/usr/bin/python3", str(MOD / "tools/check_recording.py"), str(episode)])
    assert result.returncode != 0


def test_missing_required_stream_is_incomplete(tmp_path, storage_binary):
    config = yaml.safe_load((MOD / "recording.yaml").read_text())
    config["video"]["enabled"] = False
    config["root"] = str(tmp_path / "episodes")
    path = tmp_path / "recording.yaml"
    path.write_text(yaml.safe_dump(config))
    subprocess.run([str(storage_binary), str(path), "missing"], check=True)
    episode = next((tmp_path / "episodes").iterdir())
    manifest = json.loads((episode / "manifest.json").read_text())
    assert manifest["status"] == "incomplete"
    assert manifest["reason"] == "missing_episode_depth"


def test_batches_cross_split_and_preserve_duplicate_timestamps(tmp_path, storage_binary):
    config = yaml.safe_load((MOD / "recording.yaml").read_text())
    config["video"]["enabled"] = False
    config["root"] = str(tmp_path / "episodes")
    config["split_bytes"] = 90000
    path = tmp_path / "recording.yaml"
    path.write_text(yaml.safe_dump(config))
    subprocess.run([str(storage_binary), str(path), "batch"], check=True)
    episode = next((tmp_path / "episodes").iterdir())
    metadata = yaml.safe_load((episode / "bag" / "metadata.yaml").read_text())["rosbag2_bagfile_information"]
    assert metadata["message_count"] == 4
    assert len(metadata["relative_file_paths"]) == 2
    assert [item["message_count"] for item in metadata["files"]] == [2, 2]
    rows = [json.loads(line) for line in (episode / "timing.jsonl").read_text().splitlines()]
    assert [row["receive_wall_ns"] for row in rows] == [1793359800000000300] * 2 + [1793359800000000301] * 2
    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=str(episode / "bag"), storage_id="sqlite3"), rosbag2_py.ConverterOptions("cdr", "cdr"))
    payloads = []
    while reader.has_next():
        _, data, _ = reader.read_next()
        payloads.append(bytes(deserialize_message(data, Image).data))
    assert payloads == [bytes([i]) * 120000 for i in range(4)]
    subprocess.run(["/usr/bin/python3", str(MOD / "tools/check_recording.py"), str(episode)], check=True)


def test_command_frames_only_use_prior_fresh_named_feedback(tmp_path, storage_binary):
    config = yaml.safe_load((MOD / "recording.yaml").read_text())
    config["video"]["enabled"] = False
    config["root"] = str(tmp_path / "episodes")
    path = tmp_path / "recording.yaml"
    path.write_text(yaml.safe_dump(config))
    subprocess.run([str(storage_binary), str(path), "frames"], check=True)
    episode = next((tmp_path / "episodes").iterdir())
    frames = [json.loads(line) for line in (episode / "frames.jsonl").read_text().splitlines()]
    assert len(frames) == 7
    assert [f["reason"] for f in frames] == ["missing_feedback", "", "", "stale_feedback", "stale_feedback", "missing_joint", "command_clock_unconfirmed"]
    assert frames[1]["valid"] and frames[1]["joint_names"] == ["b", "a"]
    assert frames[1]["q"] == [2.0, 1.0] and frames[1]["q_target"] == [3.0, 4.0]
    assert frames[1]["feedback_write_index"] == 1 and frames[1]["command_write_index"] == 2
    assert frames[1]["feedback_age_ns"] == 1
    assert frames[2]["feedback_write_index"] == frames[1]["feedback_write_index"]
    assert frames[1]["command_source_clock_assumed"] == "system"
    assert frames[1]["feedback_receive_wall_ns"] <= frames[1]["feedback_receive_wall_cutoff_ns"]
    assert all(frames[i]["q"] is None for i in (0, 3, 4, 5, 6))
    quality = json.loads((episode / "quality.json").read_text())
    assert quality["frames"] == 7 and quality["valid_frames"] == 2
    assert quality["frame_quality"] == {
        "scope": "joint_command_pairing", "frames": 7, "valid_frames": 2,
        "invalid_frames": 5, "invalid_reasons": {
            "missing_feedback": 1, "stale_feedback": 2,
            "missing_joint": 1, "command_clock_unconfirmed": 1,
        },
    }


def test_recording_request_decisions_and_episode_feedback_isolation(tmp_path, storage_binary):
    config = yaml.safe_load((MOD / "recording.yaml").read_text())
    config["video"]["enabled"] = False
    config["root"] = str(tmp_path / "episodes")
    path = tmp_path / "recording.yaml"
    path.write_text(yaml.safe_dump(config))
    subprocess.run([str(storage_binary), str(path), "requests"], check=True)


def test_initial_feedback_context_has_episode_local_index(tmp_path, storage_binary):
    config = yaml.safe_load((MOD / 'recording.yaml').read_text())
    config['video']['enabled'] = False
    config['root'] = str(tmp_path / 'episodes')
    path = tmp_path / 'recording.yaml'
    path.write_text(yaml.safe_dump(config))
    subprocess.run([str(storage_binary), str(path), 'startup'], check=True)
    episodes = list((tmp_path / 'episodes').iterdir())
    assert len(episodes) == 2
    for episode in episodes:
        timing = [json.loads(line) for line in (episode / 'timing.jsonl').read_text().splitlines()]
        frame = json.loads((episode / 'frames.jsonl').read_text())
        manifest = json.loads((episode / 'manifest.json').read_text())
        assert timing[0]['role'] == 'context'
        assert timing[0]['receive_monotonic_ns'] < manifest['start_receive_monotonic_ns']
        assert frame['valid'] and frame['q'] == [1.0]
        assert frame['feedback_write_index'] == 0 and frame['command_write_index'] == 1
        subprocess.run(['/usr/bin/python3', str(MOD / 'tools/check_recording.py'), str(episode)], check=True)
