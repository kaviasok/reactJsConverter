"""LangSmith tracing and observability configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class LangSmithConfig:
    """Configuration for LangSmith tracing and logging."""

    api_key: Optional[str] = None
    project_name: str = "extjs-to-react-migration"
    endpoint: Optional[str] = None
    tracing_enabled: bool = True

    @classmethod
    def from_env(cls) -> LangSmithConfig:
        api_key = os.environ.get("LANGSMITH_API_KEY")
        tracing_env = os.environ.get("LANGSMITH_TRACING", "true").lower() in ("1", "true", "yes")
        # No API key => tracing disabled (run without LangSmith)
        tracing_enabled = bool(api_key) and tracing_env
        return cls(
            api_key=api_key,
            project_name=os.environ.get("LANGSMITH_PROJECT", "extjs-to-react-migration"),
            endpoint=os.environ.get("LANGSMITH_ENDPOINT"),
            tracing_enabled=tracing_enabled,
        )

    def is_configured(self) -> bool:
        return bool(self.api_key and self.tracing_enabled)
