#!/usr/bin/env python3
"""Read a raw episode and check its bag against the timing sidecar."""
from __future__ import annotations

import argparse
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
import json
import os
import platform
import subprocess
import tempfile
from itertools import zip_longest
from pathlib import Path

import rosbag2_py
from rclpy.serialization import deserialize_message
from communication.msg import CANFDPacket


def verify_media(episode, manifest, per_topic, binary):
    """Decode files and check codecs, dimensions, frame counts and timestamps."""
    errors = []
    topic_specs = {t["name"]: t for t in manifest["topics"]}
    declared = {name for name, spec in topic_specs.items() if spec.get("storage") == "video"}
    indexed = {name for name, rows in per_topic.items() if any(r.get("storage") == "video" for r in rows)}
    if not declared and not indexed:
        return errors
    for topic in sorted(declared | indexed):
        info = manifest.get("media", {}).get(topic)
        if info is None or not info.get("finalized"):
            errors.append(f"missing/unfinalized video: {topic}")
            continue
        is_depth = topic_specs.get(topic, {}).get("key") in ("depth", "right_depth", "left_depth")
        expected_codec = "ffv1" if is_depth else "h264"
        if info.get("codec") != expected_codec or info.get("lossless") is not is_depth:
            errors.append(f"video encoding contract mismatch: {topic}")
        num, den = info.get("time_base_num"), info.get("time_base_den")
        if not isinstance(num, int) or not isinstance(den, int) or num <= 0 or den <= 0:
            errors.append(f"invalid video time base: {topic}")
            continue
        rows = per_topic.get(topic, [])
        if len(rows) != info.get("frames"):
            errors.append(f"manifest/video index count mismatch: {topic}")
        path = (episode / info["path"]).resolve()
        if not path.is_relative_to(episode.resolve()) or not path.is_file():
            errors.append(f"missing/invalid video path: {topic}")
            continue
        with tempfile.TemporaryFile(mode="w+") as stderr:
            try:
                process = subprocess.Popen([str(binary), str(path)], stdout=subprocess.PIPE, stderr=stderr, text=True)
            except OSError as exc:
                errors.append(f"video verifier unavailable: {exc}")
                continue
            try:
                previous_pts = -1
                for i, (row, decoded_line) in enumerate(zip_longest(rows, process.stdout)):
                    if row is None or decoded_line is None:
                        errors.append(f"decoded video/index frame count mismatch: {topic} at {i}")
                        continue
                    decoded = json.loads(decoded_line)
                    ref = row.get("media", {})
                    if (ref.get("path") != info["path"] or ref.get("frame_index") != i or
                            row.get("storage") != "video" or decoded.get("codec") != expected_codec or
                            decoded.get("width") != info["width"] or decoded.get("height") != info["height"]):
                        errors.append(f"video layout/index mismatch: {topic} at {i}")
                    for key in ("frame_index", "pts", "time_base_num", "time_base_den"):
                        if decoded.get(key) != ref.get(key):
                            errors.append(f"video {key} mismatch: {topic} at {i}")
                    if ref.get("pts", -1) <= previous_pts:
                        errors.append(f"non-increasing video PTS: {topic} at {i}")
                    previous_pts = ref.get("pts", -1)
                    if ref.get("time_base_num") != num or ref.get("time_base_den") != den:
                        errors.append(f"manifest/video time base mismatch: {topic} at {i}")
                    elapsed = row["receive_monotonic_ns"] - info["origin_receive_monotonic_ns"]
                    # Muxers may quantize (Matroska uses ms). Original ns are never replaced.
                    if abs(ref.get("pts", 0) * num * 1e9 / den - elapsed) > num * 1e9 / den + 1000:
                        errors.append(f"video PTS/receive time mismatch: {topic} at {i}")
            finally:
                process.stdout.close()
                result = process.wait()
            if result:
                stderr.seek(0)
                errors.append(f"video decode failed: {topic}: {stderr.read(2000)}")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode", type=Path)
    tag = "linux-aarch64" if platform.machine().lower() in ("aarch64", "arm64") else "linux-x86_64"
    parser.add_argument("--video-verifier", type=Path, default=Path(os.environ.get(
        "BXI_VIDEO_VERIFY_BINARY", str(Path(__file__).resolve().parents[1] / "bin" / tag / "recording_video_verify"))))
    parser.add_argument("--alignment", type=Path, help="write a new command-frame alignment JSONL file")
    parser.add_argument("--clock", choices=("receive", "source"), default="receive")
    parser.add_argument("--source-clock-confirmed", action="store_true")
    parser.add_argument("--image-tolerance-ms", type=float, default=20)
    parser.add_argument("--rgb-max-age-ms", type=float, default=100)
    parser.add_argument("--command-max-age-ms", type=float, default=500)
    args = parser.parse_args()
    if args.clock == "source" and not args.source_clock_confirmed:
        parser.error("source clock requires explicit confirmation of the shared clock domain")
    episode = args.episode
    manifest = json.loads((episode / "manifest.json").read_text())
    print(f"episode status: {manifest.get('status', 'unknown')} reason: {manifest.get('reason', '')}")
    records = [json.loads(line) for line in (episode / "timing.jsonl").read_text().splitlines() if line]
    per_topic = defaultdict(list)
    errors = []
    if manifest.get("status") != "complete":
        errors.append("episode is not complete")
    for i, row in enumerate(records):
        if row["write_index"] != i:
            errors.append(f"write_index mismatch at {i}")
        rows = per_topic[row["topic"]]
        if row["topic_sequence"] != len(rows):
            errors.append(f"topic_sequence mismatch at {i}")
        rows.append(row)
    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=str(episode / "bag"), storage_id="sqlite3"), rosbag2_py.ConverterOptions("cdr", "cdr"))
    bag_rows = Counter()
    indexed_times = defaultdict(Counter)
    for topic, rows in per_topic.items():
        indexed_times[topic].update(row["receive_wall_ns"] for row in rows if row.get("storage", "bag") == "bag")
    can_details = {}
    can_names = {item["name"] for item in manifest["topics"] if item.get("key") in ("can_rx", "can_tx")}
    while reader.has_next():
        topic, data, timestamp = reader.read_next()
        sequence = bag_rows[topic]
        if topic in can_names and sequence < len(per_topic[topic]):
            packet = deserialize_message(data, CANFDPacket)
            payload = list(packet.frame.data[:packet.frame.len])
            kind = "feedback" if topic == next((i["name"] for i in manifest["topics"] if i.get("key") == "can_rx"), None) else ("enable" if payload == [255] * 7 + [252] else "exit" if payload == [255] * 7 + [253] else "target")
            can_details[per_topic[topic][sequence]["write_index"]] = {"bus": packet.bus, "kind": kind}
        bag_rows[topic] += 1
        indexed_times[topic][timestamp] -= 1
    for topic in sorted(set(bag_rows) | set(per_topic)):
        if bag_rows[topic] != sum(r.get("storage", "bag") == "bag" for r in per_topic[topic]) or any(indexed_times[topic].values()):
            errors.append(f"bag/index mismatch: {topic}")
        samples = sorted((r for r in per_topic[topic] if r["role"] == "sample"), key=lambda r: r["receive_monotonic_ns"])
        gaps = [b["receive_monotonic_ns"] - a["receive_monotonic_ns"] for a, b in zip(samples, samples[1:])]
        duration = sum(gaps) / 1e9
        hz = (len(samples) - 1) / duration if duration > 0 else 0
        print(f"{topic}: bag={bag_rows[topic]} index={len(per_topic[topic])} receive_hz={hz:.2f} max_gap_ms={max(gaps, default=0)/1e6:.3f} invalid_source={sum(not r['timestamp_valid'] for r in samples)}")
    errors.extend(verify_media(episode, manifest, per_topic, args.video_verifier))
    frame_path = episode / "frames.jsonl"
    frames = [json.loads(line) for line in frame_path.read_text().splitlines() if line] if frame_path.exists() else []
    command_name = next((t["name"] for t in manifest["topics"] if t.get("key") == "commands"), None)
    command_rows = [r for r in per_topic.get(command_name, []) if r["role"] == "sample"]
    if len(frames) != len(command_rows) or any(f.get("command_write_index") != r["write_index"] for f, r in zip(frames, command_rows)):
        errors.append("command frames/index mismatch")
    indexed = {row["write_index"]: row for row in records}
    joint_name = next((t["name"] for t in manifest["topics"] if t.get("key") == "joints"), None)
    for i, frame in enumerate(frames):
        if frame.get("frame_index") != i:
            errors.append(f"frame_index mismatch at {i}")
        feedback = indexed.get(frame.get("feedback_write_index"))
        command = indexed.get(frame.get("command_write_index"))
        if frame.get("valid"):
            if (feedback is None or feedback["topic"] != joint_name or command is None or
                    feedback["receive_wall_ns"] > frame["feedback_receive_wall_cutoff_ns"] or
                    feedback["receive_monotonic_ns"] > command["receive_monotonic_ns"] or
                    frame.get("q") is None or len(frame["q"]) != len(frame["joint_names"]) or
                    len(frame["q_target"]) != len(frame["joint_names"])):
                errors.append(f"invalid valid-frame pairing at {i}")
        elif frame.get("q") is not None:
            errors.append(f"invalid frame contains q at {i}")
    if args.alignment:
        if manifest.get("status") != "complete":
            raise ValueError("refusing alignment: episode is not complete")
        if wall_clock_reversed(records):
            raise ValueError("refusing alignment: receive wall clock moved backwards")
        if errors:
            raise ValueError("refusing alignment: bag and index are inconsistent")
        align(args, manifest, per_topic, can_details, frames)
    for error in errors:
        print("ERROR:", error)
    return int(bool(errors))


def wall_clock_reversed(records):
    # A selected feedback can be written after later-received streams. Check
    # actual reception order, not bag/write order, for a real wall-clock jump.
    rows = sorted((r for r in records if r["role"] == "sample"),
                  key=lambda row: row["receive_monotonic_ns"])
    walls = [row["receive_wall_ns"] for row in rows]
    return any(b < a for a, b in zip(walls, walls[1:]))


def align(args, manifest, per_topic, can_details, frames):
    """Align earlier observations to command frames; never select a future RGB."""
    if args.alignment.exists():
        raise FileExistsError(f"refusing to overwrite {args.alignment}")
    def by_key(key):
        for item in manifest["topics"]:
            if item.get("key") == key:
                return per_topic.get(item["name"], [])
        return []
    clock = "receive_monotonic_ns" if args.clock == "receive" else "source_stamp_ns"
    def ordered(key):
        return sorted((r for r in by_key(key) if r.get(clock) is not None and
                       (args.clock != "source" or r["timestamp_valid"])), key=lambda r: r[clock])
    if args.clock == "source":
        for topic, rows in per_topic.items():
            ordered_rows = sorted(rows, key=lambda r: r["receive_monotonic_ns"])
            values = [r[clock] for r in ordered_rows if r["role"] == "sample" and r["timestamp_valid"]]
            if any(b < a for a, b in zip(values, values[1:])):
                raise ValueError(f"source clock moved backwards on {topic}; refusing alignment")
    keys = ("color", "depth", "color_info", "depth_info", "right_color", "right_depth",
            "right_color_info", "right_depth_info", "left_color", "left_depth", "left_color_info", "left_depth_info", "imu", "can_rx", "can_tx")
    streams = {key: ordered(key) for key in keys}
    stamps = {key: [r[clock] for r in rows] for key, rows in streams.items()}
    topic_keys = {item.get("key") for item in manifest["topics"]}
    color_indices = {key: {r["write_index"]: r for r in streams[key]} for key in ("color", "right_color", "left_color")}
    mapping = manifest["can_mapping"]
    for side in ("left", "right"):
        bus = mapping[f"{side}_bus"]
        for key, kind in (("can_rx", "feedback"), ("can_tx", "target"), ("can_tx", "enable"), ("can_tx", "exit")):
            name = f"{side}_{kind}"
            rows = [row for row in streams[key] if can_details.get(row["write_index"]) == {"bus": bus, "kind": kind}]
            streams[name] = rows
            stamps[name] = [row[clock] for row in rows]
    def available(row, cutoff_wall):
        return args.clock != "source" or row["receive_wall_ns"] <= cutoff_wall
    def recent(key, t, max_age, cutoff_wall):
        if t is None:
            return None
        pos = bisect_right(stamps[key], t) - 1
        while pos >= 0 and not available(streams[key][pos], cutoff_wall):
            pos -= 1
        if pos < 0:
            return None
        age = t - stamps[key][pos]
        result = {"write_index": streams[key][pos]["write_index"], "age_ns": age, "valid": age <= max_age}
        if "media" in streams[key][pos]: result["media"] = streams[key][pos]["media"]
        return result
    def depth_for(rgb, t, cutoff_wall, key="depth"):
        if rgb is None or t is None:
            return None
        right = bisect_left(stamps[key], rgb[clock])
        left = right - 1
        tolerance = args.image_tolerance_ms * 1e6
        while left >= 0 or right < len(stamps[key]):
            candidates = [i for i in (left, right) if 0 <= i < len(stamps[key])]
            chosen = min(candidates, key=lambda i: abs(stamps[key][i] - rgb[clock]))
            delta = stamps[key][chosen] - rgb[clock]
            if abs(delta) > tolerance:
                return None
            if stamps[key][chosen] <= t and available(streams[key][chosen], cutoff_wall):
                result = {"write_index": streams[key][chosen]["write_index"], "delta_ns": delta}
                if "media" in streams[key][chosen]: result["media"] = streams[key][chosen]["media"]
                return result
            if chosen == left:
                left -= 1
            else:
                right += 1
        return None
    with args.alignment.open("x") as out:
        for frame in frames:
            source = frame.get("command_source_stamp_ns")
            delay = frame.get("command_transport_delay_ns")
            # Convert the command's source cutoff into the local receive clock
            # using the saved wall/monotonic offset. A missing or inconsistent
            # system-clock stamp cannot justify an online observation cutoff.
            t = None
            if source is not None and delay is not None and delay >= 0 and frame.get("reason") != "command_clock_unconfirmed":
                t = source if args.clock == "source" else frame["command_receive_monotonic_ns"] - delay
            cutoff_wall = source
            cameras = {}
            for name, prefix in (("head", ""), ("right_wrist", "right_"), ("left_wrist", "left_")):
                color_key = prefix + "color"
                if color_key not in topic_keys:
                    continue
                match = recent(color_key, t, args.rgb_max_age_ms * 1e6, cutoff_wall)
                selected = color_indices[color_key].get(match["write_index"]) if match else None
                cameras[name] = {"rgb": match, "depth": depth_for(selected, t, cutoff_wall, prefix + "depth"),
                                 "color_info": recent(prefix + "color_info", selected[clock] if selected else None, float("inf"), cutoff_wall),
                                 "depth_info": recent(prefix + "depth_info", t, float("inf"), cutoff_wall)}
            head = cameras.get("head", dict.fromkeys(("rgb", "depth", "color_info", "depth_info")))
            row = dict(frame)
            row.update(head)  # Keep existing top-level head fields for readers of old alignments.
            row.update({"clock": args.clock, "observation_cutoff_ns": t, "cameras": cameras,
                        "imu": recent("imu", t, args.command_max_age_ms * 1e6, cutoff_wall),
                        "grippers": {side: {kind: recent(f"{side}_{kind}", t, args.command_max_age_ms * 1e6, cutoff_wall)
                                            for kind in ("feedback", "target", "enable", "exit")}
                                     for side in ("left", "right")}})
            out.write(json.dumps(row, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
