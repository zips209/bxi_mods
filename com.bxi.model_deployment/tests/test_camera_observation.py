from pathlib import Path
from types import SimpleNamespace

import yaml


def test_three_camera_observation_order_and_alignment(monkeypatch):
    root = Path(__file__).resolve().parents[1]
    monkeypatch.syspath_prepend(str(root))
    from worker import PROFILE_SPEC, pair_prepared_images

    topics = yaml.safe_load((root / "deployment.yaml").read_text())["cameras"]
    assert list(topics) == PROFILE_SPEC["cameras"] == ["head", "right", "left"]
    assert topics["left"] == "/hardware/left_wrist_camera/color/image_raw"

    def frames(*stamps):
        return [SimpleNamespace(stamp=t, session_id="run") for t in stamps]

    history = {"head": frames(10, 14), "right": frames(11, 15), "left": frames(11)}
    selected = pair_prepared_images(history, "run", 0, (0, 0, 0))
    assert [frame.stamp for frame in selected] == [10, 11, 11]
    assert pair_prepared_images(history, "run", 0, (10, 11, 11)) is None
