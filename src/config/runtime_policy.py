"""Retry and fail-fast rules for LLM and toolchain."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

# Default ignore directories for repo scan (Skill 01)
DEFAULT_IGNORE_DIRS: List[str] = [
    "node_modules",
    "dist",
    "build",
    "target",
    ".git",
    ".idea",
    ".vscode",
    "coverage",
    "__pycache__",
]


@dataclass(frozen=True)
class RuntimePolicy:
    """Runtime policy: retry count, backoff, fail-fast."""

    max_llm_attempts: int = 2
    backoff_seconds_first: int = 1
    backoff_seconds_second: int = 2
    reviewer_risk_threshold: int = 70  # above this => needs manual / no auto-commit
    ignore_dirs: List[str] = field(default_factory=lambda: list(DEFAULT_IGNORE_DIRS))

    @classmethod
    def default(cls) -> RuntimePolicy:
        return cls()
