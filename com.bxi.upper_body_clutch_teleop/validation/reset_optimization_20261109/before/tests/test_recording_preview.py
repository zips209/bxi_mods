import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from recording_preview import render_preview


def test_overlay_does_not_modify_original():
    source = np.full((480, 640, 3), 100, dtype=np.uint8)
    before = source.copy()
    preview = render_preview(source, {"state": "RECORDING", "episode_id": "test", "elapsed_sec": 1}, 0, 0)
    assert preview.shape == (240, 424, 3)
    assert np.array_equal(source, before)
    assert np.any(preview != 100)


def test_camera_and_recorder_stale_render_on_black():
    output = render_preview(None, {}, 2, 2)
    assert output.shape == (240, 424, 3)
    assert np.any(output != 0)


def test_latched_status_requires_new_heartbeat_for_each_session(monkeypatch):
    import json
    from types import SimpleNamespace
    import recording_preview
    node = SimpleNamespace(_last_heartbeat=None, _status_at=0, _state={})
    monkeypatch.setattr(recording_preview.time, "monotonic", lambda: 100.0)
    def message(session, heartbeat):
        return SimpleNamespace(data=json.dumps({"recorder_session": session, "heartbeat_monotonic_ns": heartbeat}))
    recording_preview.Preview._on_status(node, message(1, 10))
    assert node._status_at == 0
    recording_preview.Preview._on_status(node, message(1, 11))
    assert node._status_at == 100
    recording_preview.Preview._on_status(node, message(2, 1))
    assert node._status_at == 0


def test_new_frame_publishes_immediately_and_timer_only_refreshes_stale(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import Mock
    import recording_preview
    now = [100.0]
    monkeypatch.setattr(recording_preview.time, "monotonic", lambda: now[0])
    node = SimpleNamespace(_frame=None, _camera_at=0.0, _publish_preview=Mock())
    msg = SimpleNamespace(encoding="bgr8", width=2, height=1, step=6,
                          data=bytes([1, 2, 3, 4, 5, 6]))
    recording_preview.Preview._image(node, msg)
    assert node._publish_preview.call_count == 1
    assert node._frame.shape == (240, 424, 3)
    recording_preview.Preview._tick(node)
    assert node._publish_preview.call_count == 1
    now[0] += 0.6
    recording_preview.Preview._tick(node)
    assert node._publish_preview.call_count == 2


def test_preview_labels_follow_recorder_state(monkeypatch):
    import recording_preview
    labels = []
    def capture(image, text, *args, **kwargs):
        labels.append(text)
        return image
    monkeypatch.setattr(recording_preview.cv2, "putText", capture)
    cases = [
        ({"state": "IDLE", "ready": True}, 0, "READY A TO RECORD"),
        ({"state": "STARTING"}, 0, "STARTING"),
        ({"state": "RECORDING", "episode_id": "episode", "elapsed_sec": 1}, 0, "REC episode 1.0s"),
        ({"state": "FINALIZING"}, 0, "SAVING"),
        ({"state": "IDLE", "saved": True}, 0, "SAVED"),
        ({"state": "ERROR", "reason": "disk"}, 0, "REC ERROR disk"),
        ({"state": "RECORDING"}, 2, "RECORDER OFFLINE"),
    ]
    for state, age, expected in cases:
        labels.clear()
        render_preview(None, state, age, 0)
        assert labels == [expected]


def test_published_preview_has_exact_rendered_bytes():
    from types import SimpleNamespace
    from unittest.mock import Mock
    import recording_preview
    from builtin_interfaces.msg import Time
    source = np.full((240, 424, 3), [45, 80, 120], dtype=np.uint8)
    state = {"state": "RECORDING", "episode_id": "test", "elapsed_sec": 1.0}
    publisher = Mock()
    node = SimpleNamespace(_frame=source, _state=state, _status_at=0.0,
                           _camera_at=0.0, _pub=publisher,
                           get_clock=lambda: SimpleNamespace(now=lambda: SimpleNamespace(
                               to_msg=lambda: Time(sec=1, nanosec=0))))
    expected = render_preview(source, state, 2.0, 2.0).tobytes()
    original = recording_preview.time.monotonic
    try:
        recording_preview.time.monotonic = lambda: 2.0
        recording_preview.Preview._publish_preview(node)
    finally:
        recording_preview.time.monotonic = original
    message = publisher.publish.call_args.args[0]
    assert bytes(message.data) == expected
    assert message.step == 424 * 3 and message.encoding == "bgr8"


def test_saved_invalid_pairs_and_encoding_fallback_are_visible(monkeypatch):
    import recording_preview
    labels = []
    monkeypatch.setattr(recording_preview.cv2, 'putText',
                        lambda image, text, *a, **kw: labels.append(text))
    state = dict(state='IDLE', saved=True,
                 frame_quality=dict(frames=10, valid_frames=9, invalid_frames=1),
                 encoders={'color': {'name': 'libx264', 'fallback_reason': 'QSV unavailable'}})
    render_preview(None, state, 0, 0)
    assert labels == ['SAVED', 'SOFTWARE ENCODING | PAIRED 9/10']
    labels.clear()
    render_preview(None, state, 2, 0)
    assert labels == ['RECORDER OFFLINE']
