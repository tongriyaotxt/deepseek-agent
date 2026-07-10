"""Tests for trajectory logging."""

import tempfile

import pytest

from deepdesk.trajectory.logger import TrajectoryLogger


@pytest.fixture
def temp_dir():
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


def test_start_and_finish(temp_dir):
    logger = TrajectoryLogger(temp_dir)
    traj = logger.start(task="test task", model="deepseek-chat")
    assert traj.task == "test task"
    assert traj.model == "deepseek-chat"

    logger.log_step(
        observation={},
        thought="think",
        action={"name": "read_file"},
        result={"content": "hello"},
    )

    finished = logger.finish(success=True, final_result="done")
    assert finished.success is True
    assert finished.final_result == "done"
    assert len(finished.steps) == 1

    # Verify file was saved.
    files = logger.list_trajectories()
    assert len(files) == 1

    loaded = logger.load(traj.id)
    assert loaded is not None
    assert loaded.success is True
