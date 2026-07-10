"""Trajectory logger for agent execution."""

import json
import os
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class Trajectory:
    id: str
    task: str
    model: str
    start_time: str
    steps: list[dict[str, Any]] = field(default_factory=list)
    success: bool | None = None
    final_result: str = ""
    end_time: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "task": self.task,
            "model": self.model,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "steps": self.steps,
            "success": self.success,
            "final_result": self.final_result,
        }


class TrajectoryLogger:
    """Logs agent trajectories to disk for evaluation and training."""

    def __init__(self, working_dir: str) -> None:
        self.working_dir = working_dir
        self.trajectory_dir = os.path.join(working_dir, ".deepdesk", "trajectories")
        os.makedirs(self.trajectory_dir, exist_ok=True)
        self._current: Trajectory | None = None

    def start(self, task: str, model: str) -> Trajectory:
        trajectory = Trajectory(
            id=str(uuid.uuid4())[:8],
            task=task,
            model=model,
            start_time=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        )
        self._current = trajectory
        return trajectory

    def log_step(
        self,
        observation: dict[str, Any],
        thought: str,
        action: dict[str, Any] | None,
        result: dict[str, Any],
    ) -> None:
        if self._current is None:
            raise RuntimeError("No active trajectory. Call start() first.")
        self._current.steps.append(
            {
                "observation": observation,
                "thought": thought,
                "action": action,
                "result": result,
                "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            }
        )

    def finish(self, success: bool, final_result: str) -> Trajectory:
        if self._current is None:
            raise RuntimeError("No active trajectory. Call start() first.")
        self._current.success = success
        self._current.final_result = final_result
        self._current.end_time = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        self._save(self._current)
        trajectory = self._current
        self._current = None
        return trajectory

    def _save(self, trajectory: Trajectory) -> None:
        path = os.path.join(self.trajectory_dir, f"{trajectory.id}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(trajectory.to_dict(), f, indent=2, ensure_ascii=False)

    def list_trajectories(self) -> list[str]:
        files = []
        if os.path.exists(self.trajectory_dir):
            for name in sorted(os.listdir(self.trajectory_dir)):
                if name.endswith(".json"):
                    files.append(name)
        return files

    def load(self, trajectory_id: str) -> Trajectory | None:
        path = os.path.join(self.trajectory_dir, f"{trajectory_id}.json")
        if not os.path.exists(path):
            return None
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return Trajectory(**data)
