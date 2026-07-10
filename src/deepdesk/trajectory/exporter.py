"""Export trajectories as training data for SFT and RL."""

import json
import os

from deepdesk.trajectory.logger import Trajectory


class TrajectoryExporter:
    """Converts trajectories into training data formats."""

    def __init__(self, trajectory_dir: str, output_dir: str) -> None:
        self.trajectory_dir = trajectory_dir
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def export_sft(self, trajectory: Trajectory) -> str:
        """Export trajectory as supervised fine-tuning data (conversations)."""
        messages = [
            {"role": "user", "content": trajectory.task},
        ]
        for step in trajectory.steps:
            if step.get("action"):
                action = step["action"]
                messages.append(
                    {
                        "role": "assistant",
                        "content": f"Using tool: {action['name']} with arguments {action['arguments']}",
                    }
                )
                messages.append(
                    {
                        "role": "user",
                        "content": f"Tool result: {json.dumps(step['result'], ensure_ascii=False)}",
                    }
                )
        messages.append({"role": "assistant", "content": trajectory.final_result})

        sample = {
            "messages": messages,
            "metadata": {
                "trajectory_id": trajectory.id,
                "model": trajectory.model,
                "success": trajectory.success,
            },
        }
        path = os.path.join(self.output_dir, f"{trajectory.id}_sft.jsonl")
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps(sample, ensure_ascii=False) + "\n")
        return path

    def export_rl(self, trajectory: Trajectory) -> str:
        """Export trajectory as RL preference-style data."""
        sample = {
            "prompt": trajectory.task,
            "completion": trajectory.final_result,
            "reward": 1.0 if trajectory.success else 0.0,
            "trajectory_id": trajectory.id,
            "model": trajectory.model,
        }
        path = os.path.join(self.output_dir, f"{trajectory.id}_rl.jsonl")
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps(sample, ensure_ascii=False) + "\n")
        return path

    def export_all(self, trajectories: list[Trajectory]) -> dict[str, list[str]]:
        sft_paths = []
        rl_paths = []
        for traj in trajectories:
            sft_paths.append(self.export_sft(traj))
            rl_paths.append(self.export_rl(traj))
        return {"sft": sft_paths, "rl": rl_paths}
