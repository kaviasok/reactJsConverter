"""Conversion Memory partition — EXTJS→React mapping rules and recurring patterns.
   Supports feedback loop: append validated mappings after PASS; lower confidence after FAIL."""

from __future__ import annotations

from typing import Any, Dict, List, Set

from .memory_interfaces import MemoryBackend, PartitionName


class ConversionMemory:
    """Exactly one partition: conversion. Stores store/controller/view/listener/ajax/plugin mappings."""

    PARTITION = PartitionName.CONVERSION

    def __init__(self, backend: MemoryBackend) -> None:
        self._backend = backend

    def write_from_kb(
        self,
        store_mappings: List[Dict[str, Any]],
        controller_mappings: List[Dict[str, Any]],
        view_mappings: List[Dict[str, Any]],
        listener_mappings: List[Dict[str, Any]],
        ajax_mappings: List[Dict[str, Any]],
        plugin_mappings: List[Dict[str, Any]],
        unknowns_template: List[str],
        run_id: str = "default",
    ) -> None:
        payload = {
            "store_mappings": store_mappings,
            "controller_mappings": controller_mappings,
            "view_mappings": view_mappings,
            "listener_mappings": listener_mappings,
            "ajax_mappings": ajax_mappings,
            "plugin_mappings": plugin_mappings,
            "unknowns_template": unknowns_template,
            "run_id": run_id,
        }
        self._backend.write(self.PARTITION, run_id, payload)

    def read(self, run_id: str = "default") -> Dict[str, Any]:
        return self._backend.read(self.PARTITION, run_id) or {}

    def append_validated_mappings(
        self, run_id: str, conversion_manifest: Dict[str, Any], source_file: str = ""
    ) -> None:
        """After successful conversion + review PASS: merge validated mappings into conversion memory with high confidence."""
        current = self.read(run_id)
        validated = current.get("validated_mappings", [])
        entry = {
            "source_file": source_file,
            "component_mapping": conversion_manifest.get("component_mapping") or {},
            "state_store_mapping": conversion_manifest.get("state_store_mapping") or {},
            "events_handlers_mapping": conversion_manifest.get("events_handlers_mapping") or {},
            "confidence": 0.95,
        }
        validated.append(entry)
        current["validated_mappings"] = validated[-100:]  # keep last 100
        self._backend.write(self.PARTITION, run_id, current)

    def lower_confidence_for_patterns(self, run_id: str, pattern_keys: Set[str], delta: float = 0.2) -> None:
        """After reviewer FAIL: lower confidence for mappings that match given pattern keys (e.g. handler names, store names)."""
        if not pattern_keys:
            return
        current = self.read(run_id)
        for key in ("store_mappings", "controller_mappings", "view_mappings", "listener_mappings", "ajax_mappings", "plugin_mappings"):
            mappings = current.get(key) or []
            if not isinstance(mappings, list):
                continue
            new_list = []
            for m in mappings:
                if isinstance(m, dict):
                    p = m.get("pattern", "")
                    if p in pattern_keys:
                        m = dict(m)
                        m["confidence"] = max(0.0, (m.get("confidence") or 0.8) - delta)
                    new_list.append(m)
                else:
                    new_list.append(m)
            current[key] = new_list
        self._backend.write(self.PARTITION, run_id, current)
