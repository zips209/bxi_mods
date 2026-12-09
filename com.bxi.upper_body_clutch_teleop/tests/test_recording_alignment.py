"""Offline command-frame alignment checks; no DDS or hardware required."""
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

spec = importlib.util.spec_from_file_location(
    "check_recording", Path(__file__).resolve().parents[1] / "tools/check_recording.py"
)
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


def sample(index, stamp):
    return {"write_index": index, "receive_monotonic_ns": stamp,
            "receive_wall_ns": stamp, "source_stamp_ns": stamp,
            "timestamp_valid": True, "role": "sample"}


def frame(index, stamp):
    return {"frame_index": index, "command_write_index": index,
            "command_source_stamp_ns": stamp, "command_receive_monotonic_ns": stamp,
            "command_transport_delay_ns": 0, "reason": "", "valid": True,
            "q": [1.0], "q_target": [2.0]}


def fixture_data(tmp_path):
    keys = ("color", "depth", "joints", "commands", "color_info", "depth_info",
            "imu", "can_rx", "can_tx")
    manifest = {"topics": [{"key": key, "name": key} for key in keys],
                "can_mapping": {"left_bus": 5, "right_bus": 6}}
    streams = {key: [] for key in keys}
    args = SimpleNamespace(alignment=tmp_path / "alignment.jsonl", clock="receive",
                           image_tolerance_ms=20, rgb_max_age_ms=100,
                           command_max_age_ms=500)
    return args, manifest, streams


def test_command_frames_reuse_earlier_rgb_depth_but_never_future_rgb(tmp_path):
    args, manifest, streams = fixture_data(tmp_path)
    streams["color"] = [sample(10, 1_000_000_000), sample(11, 1_030_000_000)]
    streams["depth"] = [sample(12, 1_000_000_000)]
    frames = [frame(0, 1_000_000_000), frame(1, 1_020_000_000), frame(2, 1_200_000_000)]
    checker.align(args, manifest, streams, {}, frames)
    rows = [json.loads(line) for line in args.alignment.read_text().splitlines()]
    assert [r["rgb"]["write_index"] for r in rows[:2]] == [10, 10]
    assert [r["depth"]["write_index"] for r in rows[:2]] == [12, 12]
    assert rows[1]["rgb"]["age_ns"] == 20_000_000
    assert rows[2]["rgb"]["valid"] is False
    assert rows[0]["q"] == [1.0] and rows[0]["q_target"] == [2.0]


def test_gripper_sides_and_control_events_remain_separate(tmp_path):
    args, manifest, streams = fixture_data(tmp_path)
    streams["color"] = [sample(0, 1_000_000_000)]
    streams["can_rx"] = [sample(1, 900_000_000), sample(2, 950_000_000)]
    streams["can_tx"] = [sample(3, 900_000_000), sample(4, 950_000_000)]
    details = {1: {"bus": 5, "kind": "feedback"}, 2: {"bus": 6, "kind": "feedback"},
               3: {"bus": 5, "kind": "target"}, 4: {"bus": 5, "kind": "enable"}}
    checker.align(args, manifest, streams, details, [frame(5, 1_000_000_000)])
    row = json.loads(args.alignment.read_text())
    assert row["grippers"]["left"]["feedback"]["write_index"] == 1
    assert row["grippers"]["right"]["feedback"]["write_index"] == 2
    assert row["grippers"]["left"]["target"]["write_index"] == 3
    assert row["grippers"]["left"]["enable"]["write_index"] == 4


def test_source_clock_rollback_is_not_hidden_by_sorting(tmp_path):
    args, manifest, streams = fixture_data(tmp_path)
    args.clock = "source"
    streams["joints"] = [sample(0, 20), sample(1, 10)]
    streams["joints"][1]["receive_monotonic_ns"] = 30
    with pytest.raises(ValueError, match="moved backwards"):
        checker.align(args, manifest, streams, {}, [])
    assert not args.alignment.exists()


def test_wall_jump_uses_receive_order_not_later_write_order():
    rows = [{"role": "sample", "receive_monotonic_ns": 20, "receive_wall_ns": 120},
            {"role": "sample", "receive_monotonic_ns": 10, "receive_wall_ns": 110}]
    assert not checker.wall_clock_reversed(rows)
    rows[0]["receive_wall_ns"] = 100
    assert checker.wall_clock_reversed(rows)


def test_unconfirmed_command_clock_cannot_select_image(tmp_path):
    args, manifest, streams = fixture_data(tmp_path)
    streams["color"] = [sample(1, 1_000_000_000)]
    event = frame(2, 1_010_000_000)
    event["reason"] = "command_clock_unconfirmed"
    checker.align(args, manifest, streams, {}, [event])
    row = json.loads(args.alignment.read_text())
    assert row["rgb"] is None and row["observation_cutoff_ns"] is None


def test_depth_after_first_command_is_not_borrowed_but_can_appear_later(tmp_path):
    args, manifest, streams = fixture_data(tmp_path)
    streams["color"] = [sample(10, 1_000_000_000)]
    streams["depth"] = [sample(11, 1_005_000_000)]
    checker.align(args, manifest, streams, {},
                  [frame(0, 1_000_000_000), frame(1, 1_020_000_000)])
    rows = [json.loads(line) for line in args.alignment.read_text().splitlines()]
    assert rows[0]["rgb"]["write_index"] == rows[1]["rgb"]["write_index"] == 10
    assert rows[0]["depth"] is None
    assert rows[1]["depth"]["write_index"] == 11


def test_source_stamp_before_command_does_not_make_late_image_available(tmp_path):
    args, manifest, streams = fixture_data(tmp_path)
    args.clock = "source"
    early = sample(10, 990_000_000)
    early["receive_wall_ns"] = 1_020_000_000
    early["receive_monotonic_ns"] = 1_020_000_000
    streams["color"] = [early]
    checker.align(args, manifest, streams, {}, [frame(0, 1_000_000_000)])
    assert json.loads(args.alignment.read_text())["rgb"] is None


def test_right_wrist_video_refs_align_independently_without_future_images(tmp_path):
    args, manifest, streams = fixture_data(tmp_path)
    for key in ("right_color", "right_depth", "right_color_info", "right_depth_info"):
        manifest["topics"].append({"key": key, "name": key})
        streams[key] = []
    streams["color"] = [sample(10, 1_000_000_000)]
    streams["right_color"] = [sample(20, 1_005_000_000), sample(21, 1_030_000_000)]
    streams["right_depth"] = [sample(22, 1_006_000_000)]
    streams["right_color"][0]["media"] = {"path": "videos/right_color.mp4", "frame_index": 0}
    streams["right_depth"][0]["media"] = {"path": "videos/right_depth.mkv", "frame_index": 0}
    checker.align(args, manifest, streams, {}, [frame(0, 1_000_000_000), frame(1, 1_020_000_000)])
    rows = [json.loads(line) for line in args.alignment.read_text().splitlines()]
    assert rows[0]["cameras"]["right_wrist"]["rgb"] is None
    wrist = rows[1]["cameras"]["right_wrist"]
    assert wrist["rgb"]["write_index"] == 20
    assert wrist["rgb"]["media"]["path"] == "videos/right_color.mp4"
    assert wrist["depth"]["media"]["path"] == "videos/right_depth.mkv"
    assert rows[1]["cameras"]["head"]["rgb"]["write_index"] == 10
