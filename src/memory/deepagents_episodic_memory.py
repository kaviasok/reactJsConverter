"""Episodic Run Memory partition — per-run and per-file outcomes."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from .memory_interfaces import MemoryBackend, PartitionName


class EpisodicMemory:
    """Exactly one partition: episodic. Per-run summary and per-file outcomes."""

    PARTITION = PartitionName.EPISODIC

    def __init__(self, backend: MemoryBackend) -> None:
        self._backend = backend

    def write_run_summary(
        self,
        run_id: str,
        timestamp: str,
        total_files: int,
        succeeded: int,
        failed: int,
        needs_manual: int,
        artifact_path: str,
        metadata: Dict[str, Any],
    ) -> None:
        payload = {
            "run_id": run_id,
            "timestamp": timestamp,
            "total_files": total_files,
            "succeeded": succeeded,
            "failed": failed,
            "needs_manual": needs_manual,
            "artifact_path": artifact_path,
            "metadata": metadata,
        }
        self._backend.write(self.PARTITION, f"run:{run_id}", payload)

    def write_file_outcomes(
        self,
        run_id: str,
        file_slug: str,
        status: str,
        review_risk_score: int,
        test_plan_id: Optional[str],
        resolution: str,
        trace_id: Optional[str] = None,
        failure_pattern: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Record per-file outcome; failure_pattern stores reason for reviewer FAIL (for feedback loop)."""
        payload = {
            "run_id": run_id,
            "file_slug": file_slug,
            "status": status,
            "review_risk_score": review_risk_score,
            "test_plan_id": test_plan_id,
            "resolution": resolution,
            "trace_id": trace_id,
            "failure_pattern": failure_pattern or {},
        }
        self._backend.write(self.PARTITION, f"file:{run_id}:{file_slug}", payload)

    def read_run(self, run_id: str) -> Dict[str, Any]:
        return self._backend.read(self.PARTITION, f"run:{run_id}") or {}
