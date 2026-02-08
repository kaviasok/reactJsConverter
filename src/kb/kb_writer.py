"""Write KB outputs to artifact directory (JSON + markdown).
   Validates KB against expected structure before write; enforces stable key ordering for diff-friendly outputs."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

from .kb_models import (
    ExtJSPatternCatalog,
    KnowledgeBase,
    ReactPatternCatalog,
    StyleFingerprint,
)

# Required top-level keys for knowledge_base.json (schema validation)
KB_REQUIRED_KEYS = frozenset({"repo_overview", "extjs_inventory", "react_inventory", "shared_conventions", "conversion_rules_seed"})


def _deep_sorted(obj: Any) -> Any:
    """Return a copy of obj with all dict keys sorted recursively for stable, diff-friendly JSON."""
    if isinstance(obj, dict):
        return {k: _deep_sorted(v) for k, v in sorted(obj.items())}
    if isinstance(obj, list):
        return [_deep_sorted(i) for i in obj]
    return obj


def _validate_kb_structure(data: Dict[str, Any]) -> None:
    """Validate KB dict has required keys and repo_overview has scan metadata. Raises ValueError if invalid."""
    missing = KB_REQUIRED_KEYS - set(data.keys())
    if missing:
        raise ValueError(f"Knowledge base validation failed: missing keys {missing}")
    ro = data.get("repo_overview") or {}
    if not isinstance(ro, dict):
        raise ValueError("repo_overview must be an object")
    # Scan metadata recommended for traceability
    if "scan_version" not in ro:
        ro["scan_version"] = "1.0"
    if "scan_timestamp" not in ro:
        ro["scan_timestamp"] = ""


class KBWriter:
    """Writes knowledge_base.json, style_fingerprint.json, catalogs, kb_summary.md."""

    def __init__(self, output_base: str) -> None:
        self.output_base = output_base.rstrip("/")
        Path(self.output_base).mkdir(parents=True, exist_ok=True)

    def write_all(
        self,
        kb: KnowledgeBase,
        style_fingerprint: StyleFingerprint,
        extjs_catalog: ExtJSPatternCatalog,
        react_catalog: ReactPatternCatalog,
    ) -> dict[str, str]:
        """Write all KB artifacts after validating KB structure; use stable key ordering for diffs."""
        kb_dict = kb.model_dump()
        _validate_kb_structure(kb_dict)
        paths = {}
        paths["knowledge_base"] = self._write_json("knowledge_base.json", kb_dict)
        paths["style_fingerprint"] = self._write_json("style_fingerprint.json", style_fingerprint.model_dump())
        paths["extjs_pattern_catalog"] = self._write_json(
            "extjs_pattern_catalog.json", extjs_catalog.model_dump()
        )
        paths["react_pattern_catalog"] = self._write_json(
            "react_pattern_catalog.json", react_catalog.model_dump()
        )
        paths["kb_summary"] = self._write_summary_md(kb, style_fingerprint)
        return paths

    def _write_json(self, filename: str, data: dict) -> str:
        """Write JSON with recursively sorted keys for stable, diff-friendly output."""
        path = os.path.join(self.output_base, filename)
        sorted_data = _deep_sorted(data)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(sorted_data, f, indent=2, sort_keys=False)  # already sorted by _deep_sorted
        return path

    def _write_summary_md(
        self, kb: KnowledgeBase, style_fingerprint: StyleFingerprint
    ) -> str:
        path = os.path.join(self.output_base, "kb_summary.md")
        lines = [
            "# Knowledge Base Summary",
            "",
            "## Repo Overview",
            f"- Total files: {kb.repo_overview.total_files}",
            f"- Top folders: {', '.join(kb.repo_overview.top_folders)}",
            f"- Counts by type: {json.dumps(kb.repo_overview.counts_by_type)}",
            "",
            "## EXTJS Inventory",
            f"- Files: {len(kb.extjs_inventory)}",
            "",
            "## React Inventory",
            f"- Files: {len(kb.react_inventory)}",
            "",
            "## Shared Conventions",
            f"- Naming: {len(kb.shared_conventions.naming_rules)} rules",
            f"- Folder: {len(kb.shared_conventions.folder_conventions)} conventions",
            "",
            "## Conversion Rules Seed",
            f"- Mappings: {len(kb.conversion_rules_seed)}",
            "",
            "## Style Fingerprint",
            f"- Hooks: {', '.join(getattr(r, 'rule', r) for r in style_fingerprint.hooks_patterns[:15])}",
            f"- State: {', '.join(getattr(r, 'rule', r) for r in style_fingerprint.state_management[:10])}",
        ]
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        return path
