"""Same-frame PICO elbow offsets in the calibrated wrist-position frame."""
import numpy as np
from scipy.spatial.transform import Rotation


UNITY_TO_ROBOT = np.array([[-1., 0., 0.], [0., 0., 1.], [0., 1., 0.]])
ROOT_OFFSET = np.array([[0., 1., 0.], [-1., 0., 0.], [0., 0., 1.]])


def elbow_references(body_poses, calibration_neck_inverse):
    """Return two radial vectors (metres); zero means unavailable/straight.

    PICO indices are shoulders 16/17, elbows 18/19, wrists 20/21. Absolute
    positions and human segment lengths are deliberately not robot targets.
    No hand orientation offsets apply to these position-space vectors.
    """
    result = np.zeros((2, 3), dtype=np.float32)
    if calibration_neck_inverse is None:
        return result
    # The body reader/SMPL conversion and calibration own their array contract.
    # Bad shapes or quaternions should surface instead of silently hiding the
    # skeleton reference for an entire frame.
    body = np.asarray(body_poses, dtype=float)
    calibration = np.asarray(calibration_neck_inverse, dtype=float)
    root = Rotation.from_quat(body[0, 3:]).as_matrix()
    neck_inv = Rotation.from_quat(calibration[[1, 2, 3, 0]]).as_matrix()
    root_robot = UNITY_TO_ROBOT @ root @ UNITY_TO_ROBOT.T @ ROOT_OFFSET
    transform = neck_inv @ root_robot.T @ UNITY_TO_ROBOT
    for side, indices in enumerate(((16, 18, 20), (17, 19, 21))):
        shoulder, elbow, wrist = body[list(indices), :3]
        if not np.isfinite((shoulder, elbow, wrist)).all():
            continue
        axis = wrist - shoulder
        length = np.linalg.norm(axis)
        if length < 1.e-6:
            continue
        axis /= length
        upper = elbow - shoulder
        result[side] = transform @ (upper - axis*np.dot(axis, upper))
    return result
