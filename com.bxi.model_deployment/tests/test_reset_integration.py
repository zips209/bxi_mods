"""Offline reset lifecycle regression; commands remain on the local controller."""
import hashlib
import importlib
from pathlib import Path
import sys
from types import ModuleType

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = 'deployment_reset_test_mod'
package = ModuleType(PACKAGE)
package.__path__ = [str(ROOT)]
sys.modules[PACKAGE] = package
core = importlib.import_module(PACKAGE + '.core')
protocol = importlib.import_module(PACKAGE + '.protocol')


@pytest.fixture
def cfg():
    return core.load_config(ROOT / 'deployment.yaml')


def initial():
    return np.zeros(31)


def tick(engine, now):
    return engine.tick(now, initial(), np.zeros(31), np.array([.2, .3]))


def test_reset_script_is_the_accepted_version():
    assert hashlib.sha256((ROOT / 'arm_pose.py').read_bytes()).hexdigest() == (
        '0ea960225e5f8e3880f9d1633fa63863c1b8d31ca355b52fd37a1ba66941af5f')


def test_auto_reset_finishes_by_command_time_without_measured_arrival(cfg):
    engine = core.DeploymentEngine(cfg)
    engine.begin(100., initial())
    np.testing.assert_array_equal(tick(engine, 100.02), initial())
    assert engine.phase == 'resetting'
    np.testing.assert_array_equal(engine.target_velocity, 0.)
    for now in np.arange(100.04, 104.05, .02):
        tick(engine, float(now))
    assert engine.phase == 'ready'
    np.testing.assert_allclose(engine.target[list(core.ARM_INDICES + core.HEAD_INDICES)], cfg['pose'])
    np.testing.assert_allclose(engine.target[:15], 0.)
    np.testing.assert_array_equal(engine.target_velocity, 0.)
    np.testing.assert_allclose(engine.gripper_target, cfg['gripper_initial'])
    assert engine.ready_at == float('inf')


def test_head_reset_uses_named_protocol_order(cfg):
    engine = core.DeploymentEngine(cfg)
    command = initial()
    command[protocol.JOINT_NAMES.index('head_z_joint')] = -.2
    command[protocol.JOINT_NAMES.index('head_y_joint')] = .2
    engine.begin(100., command)
    tick(engine, 100.02)
    tick(engine, 104.04)
    assert engine.target[29] == pytest.approx(cfg['pose'][15])  # z is protocol index 29
    assert engine.target[30] == pytest.approx(cfg['pose'][14])  # y is protocol index 30


def test_missing_gripper_feedback_waits_and_reentry_clears_velocity(cfg):
    engine = core.DeploymentEngine(cfg)
    engine.begin(100., initial())
    engine.tick(100.02, initial(), np.zeros(31), None)
    assert engine.phase == 'waiting_feedback'
    tick(engine, 100.04)
    tick(engine, 100.24)
    assert np.any(engine.target_velocity[15:31])
    held = engine.target.copy()
    engine.begin(200., held)
    assert engine.reset_trajectory is None
    np.testing.assert_array_equal(engine.target_velocity, 0.)


@pytest.mark.parametrize('stop', ['fault', 'exit'])
def test_fault_and_exit_clear_velocity_and_preserve_target(cfg, stop):
    engine = core.DeploymentEngine(cfg)
    engine.begin(100., initial())
    tick(engine, 100.02)
    tick(engine, 100.22)
    held = engine.target.copy()
    if stop == 'fault':
        engine.fault('test abort')
    else:
        engine.exit()
    np.testing.assert_array_equal(engine.target_velocity, 0.)
    np.testing.assert_array_equal(tick(engine, 100.24), held)


def test_cancelled_preparation_can_exit_before_begin(cfg):
    engine = core.DeploymentEngine(cfg)
    engine.exit()
    assert engine.phase == 'exiting'
    np.testing.assert_array_equal(engine.target_velocity, 0.)
