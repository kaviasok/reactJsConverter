"""Azure OpenAI Foundry client configuration — GPT-5 Codex only."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class FoundryClientConfig:
    """Configuration for Azure OpenAI Foundry (GPT-5 Codex)."""

    endpoint: str
    deployment_name: str
    api_key: Optional[str] = None
    api_version: str = "2024-02-15-preview"
    timeout_seconds: int = 60

    @classmethod
    def from_env(cls) -> FoundryClientConfig:
        return cls(
            endpoint=os.environ["AZURE_OPENAI_FOUNDRY_ENDPOINT"].rstrip("/"),
            deployment_name=os.environ["AZURE_OPENAI_FOUNDRY_DEPLOYMENT"],
            api_key=os.environ.get("AZURE_OPENAI_FOUNDRY_API_KEY"),
            api_version=os.environ.get("AZURE_OPENAI_API_VERSION", "2024-02-15-preview"),
            timeout_seconds=int(os.environ.get("FOUNDRY_TIMEOUT_SECONDS", "60")),
        )

    def validate(self) -> None:
        if not self.endpoint or not self.deployment_name:
            raise ValueError("Foundry endpoint and deployment_name are required")
        if not self.api_key:
            raise ValueError("AZURE_OPENAI_FOUNDRY_API_KEY or managed identity must be configured")
