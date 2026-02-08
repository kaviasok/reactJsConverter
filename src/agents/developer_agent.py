"""Developer Agent: converts EXTJS → React using KB + memory (Skill 05).
   Requires conversion_manifest before code output; performs self-validation for missing handlers, state mappings, unresolved constructs."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from src.llm import FoundryClient


@dataclass
class DeveloperResult:
    react_source: str
    conversion_manifest: Dict[str, Any]
    parse_error: Optional[str] = None
    self_validation: Dict[str, Any] = field(default_factory=dict)


class DeveloperAgent:
    """Converts a single EXTJS file to React; outputs React source and conversion_manifest."""

    def __init__(self, llm: FoundryClient) -> None:
        self._llm = llm

    def convert(
        self,
        extjs_file_path: str,
        extjs_source: str,
        react_style_fingerprint: str,
        kb_summary: str,
        conversion_memory_summary: str,
        known_patterns: List[str],
        unknown_patterns: List[str],
    ) -> DeveloperResult:
        prompt = self._build_prompt(
            extjs_file_path=extjs_file_path,
            extjs_source=extjs_source,
            react_style_fingerprint=react_style_fingerprint,
            kb_summary=kb_summary,
            conversion_memory_summary=conversion_memory_summary,
            known_patterns=known_patterns,
            unknown_patterns=unknown_patterns,
        )
        messages = [{"role": "user", "content": prompt}]
        response = self._llm.chat(messages, step_name="convert_file_developer")
        result = self._parse_response(response, extjs_file_path)
        # Internal self-validation: missing handlers, missing state mappings, unresolved EXTJS
        result.conversion_manifest, result.self_validation = self._self_validate(
            result.conversion_manifest, result.react_source, extjs_source
        )
        return result

    def _build_prompt(
        self,
        extjs_file_path: str,
        extjs_source: str,
        react_style_fingerprint: str,
        kb_summary: str,
        conversion_memory_summary: str,
        known_patterns: List[str],
        unknown_patterns: List[str],
    ) -> str:
        return f"""You are converting an EXTJS file to React. Use ONLY the following context.

EXTJS file path: {extjs_file_path}

EXTJS source:
{extjs_source}

React style and repo conventions (MUST follow):
{react_style_fingerprint}

Knowledge base summary (conventions, existing React patterns):
{kb_summary}

Conversion mapping rules (EXTJS → React):
{conversion_memory_summary}

Known EXTJS patterns in this file: {known_patterns}
Unknown or ambiguous patterns (must list in "unknowns"): {unknown_patterns}

Output in this order (manifest first, then code):
1. First, output a JSON object "conversion_manifest" with keys: component_mapping, state_store_mapping, events_handlers_mapping, lifecycle_mapping, api_ajax_mapping, unknowns (array), and confidence (object with per-mapping confidence 0-100). You MUST output the conversion_manifest before any code.
2. Then, output the React component code in a fenced code block (language jsx or tsx as per repo).
"""

    def _parse_response(self, response: str, extjs_file_path: str) -> DeveloperResult:
        code_block = self._extract_code_block(response)
        manifest = self._extract_manifest(response)
        parse_error = None
        if not code_block:
            parse_error = "No React code block found in response"
        if not manifest:
            parse_error = (parse_error or "") + "; No conversion_manifest JSON found"
        if not manifest:
            manifest = {
                "component_mapping": {},
                "state_store_mapping": {},
                "events_handlers_mapping": {},
                "lifecycle_mapping": {},
                "api_ajax_mapping": {},
                "unknowns": [],
                "confidence": {},
            }
        return DeveloperResult(
            react_source=code_block or "",
            conversion_manifest=manifest,
            parse_error=parse_error,
            self_validation={},
        )

    def _extract_code_block(self, text: str) -> str:
        m = re.search(r"```(?:jsx|tsx|javascript|typescript)?\s*\n(.*?)```", text, re.DOTALL)
        if m:
            return m.group(1).strip()
        return ""

    def _self_validate(
        self, manifest: Dict[str, Any], react_source: str, extjs_source: str
    ) -> tuple[Dict[str, Any], Dict[str, Any]]:
        """Check missing handlers, missing state mappings, unresolved EXTJS; append to manifest and return validation summary."""
        validation: Dict[str, Any] = {"missing_handlers": [], "missing_state_mappings": [], "unresolved_extjs_constructs": []}
        # Unresolved: anything in unknowns
        unknowns = manifest.get("unknowns") or []
        validation["unresolved_extjs_constructs"] = list(unknowns)
        # Missing handlers: events_handlers_mapping vs common EXTJS handler patterns in source
        handlers_map = manifest.get("events_handlers_mapping") or {}
        if isinstance(handlers_map, dict):
            mapped = set(handlers_map.keys()) | set(handlers_map.values())
        else:
            mapped = set()
        # Heuristic: look for handler-like names in EXTJS (handler:, listener, onClick, etc.)
        handler_like = re.findall(r"(?:handler|listener|on\w+)\s*:\s*['\"]?(\w+)['\"]?", extjs_source)
        for h in set(handler_like):
            if h and h not in mapped and h not in (react_source or ""):
                validation["missing_handlers"].append(h)
        # Missing state: state_store_mapping empty but EXTJS has store/data
        state_map = manifest.get("state_store_mapping") or {}
        if (not state_map or (isinstance(state_map, dict) and len(state_map) == 0)) and (
            "Store" in extjs_source or "store" in extjs_source or bool(re.search(r"data\s*:", extjs_source))
        ):
            validation["missing_state_mappings"].append("EXTJS store/data detected but no state_store_mapping")
        # Persist validation into manifest for reviewer/artifact
        manifest["self_validation"] = validation
        return manifest, validation

    def _extract_manifest(self, text: str) -> Optional[Dict[str, Any]]:
        m = re.search(r"conversion_manifest\s*:\s*(\{.*?\})(?=\s*$|\s*```)", text, re.DOTALL)
        if not m:
            m = re.search(r"(\{\s*\"component_mapping\".*?\})\s*$", text, re.DOTALL)
        if m:
            try:
                return json.loads(m.group(1))
            except json.JSONDecodeError:
                pass
        # Try to find any JSON block with required keys
        for block in re.finditer(r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", text):
            try:
                d = json.loads(block.group(0))
                if "component_mapping" in d or "unknowns" in d:
                    return d
            except json.JSONDecodeError:
                continue
        return None
