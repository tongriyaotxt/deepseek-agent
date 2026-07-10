"""Configuration management for DeepDesk."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv


def _load_dotenv_from_paths(*paths: str) -> None:
    """Load .env from the first path that exists."""
    for path in paths:
        if os.path.exists(path):
            load_dotenv(path, override=True, encoding="utf-8-sig")
            return


@dataclass(frozen=True)
class Config:
    deepseek_api_key: str | None
    deepseek_base_url: str
    default_model: str
    working_dir: str

    @classmethod
    def from_env(cls, working_dir: str = ".") -> "Config":
        # Load .env from working directory first, then fallback to current directory.
        abs_working_dir = os.path.abspath(working_dir)
        cwd = os.path.abspath(os.getcwd())
        _load_dotenv_from_paths(
            os.path.join(abs_working_dir, ".env"),
            os.path.join(cwd, ".env"),
        )
        return cls(
            deepseek_api_key=os.environ.get("DEEPSEEK_API_KEY"),
            deepseek_base_url=os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
            default_model=os.environ.get("DEEPSEEK_MODEL", "deepseek-chat"),
            working_dir=abs_working_dir,
        )
