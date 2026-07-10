"""Cross-platform cleanup script for build artifacts and caches."""

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PATTERNS = [
    "__pycache__",
    "*.egg-info",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
]

DIRS = [
    ROOT / ".deepdesk",
    ROOT / "build",
    ROOT / "dist",
]


def main() -> int:
    removed = 0
    for pattern in PATTERNS:
        for path in ROOT.rglob(pattern):
            if path.is_dir():
                shutil.rmtree(path, ignore_errors=True)
                print(f"Removed directory: {path.relative_to(ROOT)}")
                removed += 1
            elif path.is_file():
                path.unlink()
                print(f"Removed file: {path.relative_to(ROOT)}")
                removed += 1

    for directory in DIRS:
        if directory.exists():
            shutil.rmtree(directory, ignore_errors=True)
            print(f"Removed directory: {directory.relative_to(ROOT)}")
            removed += 1

    print(f"\nCleanup complete. Removed {removed} item(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
