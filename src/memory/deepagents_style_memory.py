"""Style Memory partition — repo React coding standards from converted React files."""

from __future__ import annotations

from typing import Any, Dict

from .memory_interfaces import MemoryBackend, PartitionName


class StyleMemory:
    """Exactly one partition: style. Learns folder structure, naming, hooks, state, component conventions."""

    PARTITION = PartitionName.STYLE

    def __init__(self, backend: MemoryBackend) -> None:
        self._backend = backend

    def write_from_kb(
        self,
        folder_structure: list,
        naming_rules: list,
        hooks_patterns: list,
        state_management: list,
        component_conventions: list,
        lint_format: list,
        run_id: str = "default",
    ) -> None:
        payload = {
            "folder_structure": folder_structure,
            "naming_rules": naming_rules,
            "hooks_patterns": hooks_patterns,
            "state_management": state_management,
            "component_conventions": component_conventions,
            "lint_format": lint_format,
            "run_id": run_id,
        }
        self._backend.write(self.PARTITION, run_id, payload)

    def read(self, run_id: str = "default") -> Dict[str, Any]:
        return self._backend.read(self.PARTITION, run_id) or {}
