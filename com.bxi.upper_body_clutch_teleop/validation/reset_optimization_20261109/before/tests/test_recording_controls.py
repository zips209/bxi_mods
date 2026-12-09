import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pico"))
from gear_sonic.utils.teleop.face_combo import SingleAPressDetector, SingleXPressDetector


def test_a_short_press_and_repeat():
    detector = SingleAPressDetector()
    assert not detector.update(False, False, False, False, 0.0)
    for at in (0.1, 0.4):
        assert not detector.update(True, False, False, False, at)
        assert detector.update(False, False, False, False, at + 0.1)
        assert not detector.update(False, False, False, False, at + 0.11)


def test_start_held_long_press_and_face_combinations_cancel():
    detector = SingleAPressDetector()
    assert not detector.update(True, False, False, False, 0)
    assert not detector.update(False, False, False, False, 0.1)
    assert not detector.update(True, False, False, False, 1)
    assert not detector.update(False, False, False, False, 2)
    for others in [(True, True, True), (False, True, False), (True, False, False), (False, False, True)]:
        assert not detector.update(True, False, False, False, 3)
        assert not detector.update(True, *others, 3.1)
        assert not detector.update(False, *others, 3.2)
        assert not detector.update(False, False, False, False, 3.3)


def test_x_short_press_still_works_and_a_x_is_cancelled():
    detector = SingleXPressDetector()
    assert not detector.update(False, False, False, False, 0)
    assert not detector.update(False, False, True, False, 0.1)
    assert detector.update(False, False, False, False, 0.2)
    assert not detector.update(False, False, True, False, 0.3)
    assert not detector.update(True, False, True, False, 0.4)
    assert not detector.update(False, False, False, False, 0.5)
