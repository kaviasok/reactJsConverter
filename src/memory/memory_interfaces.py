"""Memory partition interfaces — exactly 3 partitions: style, conversion, episodic."""

from __future__ import annotations

from abc import ABC, abstractmethod
from enum import Enum
from typing import Any, Dict, List, Optional


class PartitionName(str, Enum):
    STYLE = "style"
    CONVERSION = "conversion"
    EPISODIC = "episodic"


class MemoryBackend(ABC):
    """Abstract backend for DeepAgents-style memory (3 partitions only)."""

    @abstractmethod
    def write(self, partition: PartitionName, key: str, payload: Dict[str, Any]) -> None:
        """Write payload to partition under key."""
        ...

    @abstractmethod
    def read(self, partition: PartitionName, key: Optional[str] = None) -> Any:
        """Read from partition; if key is None, read full partition summary."""
        ...

    @abstractmethod
    def list_partitions(self) -> List[PartitionName]:
        """Return exactly [style, conversion, episodic]."""
        ...
