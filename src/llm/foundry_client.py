"""Azure OpenAI Foundry client — GPT-5 Codex only; retry; timeouts; structured errors."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from src.config import FoundryClientConfig, RuntimePolicy


@dataclass
class FoundryError(Exception):
    """Structured error for Foundry LLM calls."""

    step_name: str
    attempt: int
    http_status: Optional[int] = None
    message: str = ""
    correlation_id: Optional[str] = None
    exception: Optional[Exception] = None

    def to_operator_message(self) -> str:
        lines = [
            "[FAIL-FAST] LLM step failed after 2 attempts",
            f"  failing_step: {self.step_name}",
            f"  attempt: {self.attempt}",
            f"  message: {self.message}",
        ]
        if self.correlation_id:
            lines.append(f"  trace_id / correlation_id: {self.correlation_id}")
        if self.http_status is not None:
            lines.append(f"  http_status: {self.http_status}")
        if self.exception:
            lines.append(f"  exception: {self.exception}")
        lines.append("  action_checklist: check endpoint, deployment name, auth (key/MI), network, quota, model health")
        return "\n".join(lines)


class FoundryClient:
    """Client for Azure OpenAI Foundry (GPT-5 Codex). 2 attempts with backoff then raise."""

    def __init__(
        self,
        config: FoundryClientConfig,
        policy: Optional[RuntimePolicy] = None,
        correlation_id_callback: Optional[Any] = None,
    ) -> None:
        self._config = config
        self._policy = policy or RuntimePolicy.default()
        self._correlation_id_callback = correlation_id_callback
        self._last_correlation_id: Optional[str] = None

    @property
    def last_correlation_id(self) -> Optional[str]:
        return self._last_correlation_id

    def chat(
        self,
        messages: List[Dict[str, Any]],
        step_name: str = "llm_call",
        temperature: float = 0.2,
        max_tokens: int = 4096,
    ) -> str:
        """
        Send chat request to GPT-5 Codex. Attempt 1, then retry with backoff (1s then 2s).
        On second failure, raise FoundryError with operator-grade details.
        """
        last_exc: Optional[Exception] = None
        http_status: Optional[int] = None
        correlation_id: Optional[str] = None

        for attempt in range(1, self._policy.max_llm_attempts + 1):
            try:
                response = self._do_request(
                    messages=messages,
                    step_name=step_name,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    attempt=attempt,
                )
                self._last_correlation_id = getattr(response, "correlation_id", None) or correlation_id
                return response.content
            except Exception as e:  # noqa: BLE001
                last_exc = e
                correlation_id = getattr(e, "correlation_id", None) or getattr(e, "request_id", None)
                if hasattr(e, "status_code"):
                    http_status = int(e.status_code)
                if attempt < self._policy.max_llm_attempts:
                    backoff = self._policy.backoff_seconds_second if attempt == 2 else self._policy.backoff_seconds_first
                    time.sleep(backoff)
                continue

        err = FoundryError(
            step_name=step_name,
            attempt=self._policy.max_llm_attempts,
            http_status=http_status,
            message=str(last_exc) if last_exc else "Unknown error",
            correlation_id=correlation_id,
            exception=last_exc,
        )
        raise err

    def _do_request(
        self,
        messages: List[Dict[str, Any]],
        step_name: str,
        temperature: float,
        max_tokens: int,
        attempt: int,
    ) -> _FoundryResponse:
        """Perform one HTTP request. Override or wrap for real Azure OpenAI Foundry API."""
        try:
            import openai
        except ImportError:
            raise FoundryError(
                step_name=step_name,
                attempt=attempt,
                message="openai package not installed; pip install openai",
            ) from None

        client = openai.AzureOpenAI(
            api_key=self._config.api_key,
            api_version=self._config.api_version,
            azure_endpoint=self._config.endpoint,
            timeout=float(self._config.timeout_seconds),
        )

        try:
            resp = client.chat.completions.create(
                model=self._config.deployment_name,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
        except Exception as e:  # noqa: BLE001
            request_id = getattr(e, "request_id", None)
            status = getattr(e, "status_code", None)
            raise FoundryError(
                step_name=step_name,
                attempt=attempt,
                http_status=int(status) if status is not None else None,
                message=str(e),
                correlation_id=request_id,
                exception=e,
            ) from e

        choice = resp.choices[0] if resp.choices else None
        if not choice or not getattr(choice.message, "content", None):
            raise FoundryError(
                step_name=step_name,
                attempt=attempt,
                message="Empty or invalid response from model",
                correlation_id=getattr(resp, "request_id", None),
            )

        return _FoundryResponse(
            content=choice.message.content or "",
            correlation_id=getattr(resp, "request_id", None),
        )


@dataclass
class _FoundryResponse:
    content: str
    correlation_id: Optional[str] = None
