"""In-memory implementation of MemoryBackend for testing and dry runs."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from .memory_interfaces import MemoryBackend, PartitionName


class InMemoryBackend(MemoryBackend):
    """Stores all three partitions in memory. No persistence."""

    def __init__(self) -> None:
        self._store: Dict[str, Dict[str, Any]] = {
            PartitionName.STYLE: {},
            PartitionName.CONVERSION: {},
            PartitionName.EPISODIC: {},
        }

    def write(self, partition: PartitionName, key: str, payload: Dict[str, Any]) -> None:
        self._store[partition][key] = payload

    def read(self, partition: PartitionName, key: Optional[str] = None) -> Any:
        if key is None:
            return dict(self._store[partition])
        return self._store[partition].get(key)

    def list_partitions(self) -> List[PartitionName]:
        return [PartitionName.STYLE, PartitionName.CONVERSION, PartitionName.EPISODIC]
