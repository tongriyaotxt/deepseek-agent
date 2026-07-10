"""Code verification utilities."""

import os
import subprocess
from dataclasses import dataclass


@dataclass
class VerificationResult:
    success: bool
    stdout: str
    stderr: str
    message: str


def run_pytest(working_dir: str, test_path: str = "tests") -> VerificationResult:
    """Run pytest in the working directory and return results."""
    target = os.path.join(working_dir, test_path)
    if not os.path.exists(target):
        return VerificationResult(
            success=False, stdout="", stderr="", message=f"Test path not found: {target}"
        )
    result = subprocess.run(
        ["python", "-m", "pytest", target, "-v"],
        cwd=working_dir,
        capture_output=True,
        text=True,
    )
    return VerificationResult(
        success=result.returncode == 0,
        stdout=result.stdout,
        stderr=result.stderr,
        message="Tests passed" if result.returncode == 0 else "Tests failed",
    )
