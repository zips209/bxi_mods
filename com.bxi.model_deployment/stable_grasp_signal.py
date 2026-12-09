"""Consecutive fresh head/wrist decisions within one robot run, on one clock."""
import math

from protocol import CAMERA_NAMES


class StableGraspSignal:
    max_age_s = .150

    def __init__(self):
        self.count = 0
        self.last_images = (-math.inf,) * len(CAMERA_NAMES)
        self.fired = False

    def fresh(self, stamps, now):
        return (len(stamps) == len(CAMERA_NAMES) and all(isinstance(t, (float, int)) and math.isfinite(t)
                and 0 <= now - t <= self.max_age_s for t in stamps))

    def update(self, probability, stamps, now):
        valid = (self.fresh(stamps, now) and all(t > old for t, old in zip(stamps, self.last_images))
                 and type(probability) in (float, int) and 0 <= probability <= 1)
        if len(stamps) == len(CAMERA_NAMES) and all(isinstance(t, (float, int)) and math.isfinite(t) for t in stamps):
            self.last_images = tuple(max(t, old) for t, old in zip(stamps, self.last_images))
        self.count = min(6, self.count + 1) if valid and probability > .95 else 0
        completed = self.count == 6 and not self.fired
        self.fired |= completed
        return dict(probability=probability, valid=valid, count=self.count, completed=completed)
