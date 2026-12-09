"""Empty grippers plus D405 and mount on both wrists, with the arms at zero."""
import numpy as np

from gravity import ArmGravityModel


def test_two_wrist_tools_add_opposing_moment_to_all_proximal_joints():
    # Bare-arm output in this pose, before the wrist tool installation (Nm).
    bare = np.array([
        [-5.80840850, -1.32438474, -0.47696309, -3.02233449,
         -0.01298240, -0.02613111, -0.00449656],
        [-5.81208093, -1.18866621, -0.53157081, -3.02804773,
          0.00356609, -0.02613081, -0.00449656],
    ])
    g = np.array([-3.6, 1.5, -8.9])
    tool_force = 0.678 * g
    axes = np.eye(3)[[1, 0, 2, 1, 0, 1, 2]]
    # Offsets from joint axes to wrist origin in the zero pose (m).
    offsets = np.array([[.256, 0, -.256]] * 3 + [[.256, 0, 0]] + [[0, 0, 0]] * 3)
    lever_arms = offsets + [0.112959, 0.000273, 0.008545]
    compensation = -np.sum(axes * np.cross(lever_arms, tool_force), axis=1)
    output = ArmGravityModel().compute(np.zeros(14), g, np.empty(14))
    np.testing.assert_allclose(output.reshape(2, 7), bare + compensation, atol=1e-7)
