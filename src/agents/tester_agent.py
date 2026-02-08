"""Tester Agent: minimal smoke + interaction + render tests and test plan (Skill 07).
   Each test case must reference EXTJS behavior it validates; mark manual_verification_required when behavior cannot be tested."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from src.llm import FoundryClient


@dataclass
class TesterResult:
    test_plan: Dict[str, Any]
    test_source: Optional[str] = None
    parse_error: Optional[str] = None


class TesterAgent:
    """Generates test plan and optional test file for converted React component."""

    def __init__(self, llm: FoundryClient) -> None:
        self._llm = llm

    def generate_tests(
        self,
        react_source: str,
        conversion_manifest: Dict[str, Any],
        review_report: Optional[Dict[str, Any]],
        kb_summary: str,
    ) -> TesterResult:
        prompt = self._build_prompt(
            react_source=react_source,
            conversion_manifest=conversion_manifest,
            review_report=review_report,
            kb_summary=kb_summary,
        )
        messages = [{"role": "user", "content": prompt}]
        response = self._llm.chat(messages, step_name="generate_tests_tester")
        return self._parse_response(response)

    def _build_prompt(
        self,
        react_source: str,
        conversion_manifest: Dict[str, Any],
        review_report: Optional[Dict[str, Any]],
        kb_summary: str,
    ) -> str:
        import json as _json
        rr = _json.dumps(review_report or {})[:3000]
        return f"""You are a Tester. Generate a minimal test plan and test code for this React component.

React source:
{react_source[:12000]}

Conversion manifest (handlers, API, lifecycle):
{_json.dumps(conversion_manifest)[:6000]}

Review report (optional, for risk areas):
{rr}

KB test conventions:
{kb_summary[:3000]}

Output:
1. A JSON object "test_plan" with:
   - smoke_tests: array of {{ description: string, extjs_behavior_reference: string (which EXTJS behavior this validates), manual_verification_required: boolean }}
   - interaction_tests: array of {{ description: string, extjs_behavior_reference: string, manual_verification_required: boolean }}
   - render_assertions: array of {{ description: string, extjs_behavior_reference: string, manual_verification_required: boolean }}
   - mocks_needed: array of strings
   - constraints_notes: string or array
   - manual_verification_required: boolean (true if any behavior cannot be automated)
   Each test case MUST include extjs_behavior_reference (e.g. "EXTJS grid load", "EXTJS form submit"). If a behavior cannot be tested automatically, set manual_verification_required: true for that item.
2. Optional: test code in a fenced code block (e.g. .test.jsx or .spec.jsx) using repo test framework (Jest + RTL if not specified).
Keep tests minimal but meaningful.
"""

    def _parse_response(self, response: str) -> TesterResult:
        test_plan = self._extract_test_plan(response)
        test_source = self._extract_code_block(response)
        parse_error = None
        if not test_plan:
            parse_error = "No test_plan JSON found"
            test_plan = {
                "smoke_tests": [{"description": "Component mounts", "extjs_behavior_reference": "EXTJS view render", "manual_verification_required": False}],
                "interaction_tests": [{"description": "User actions", "extjs_behavior_reference": "EXTJS handlers", "manual_verification_required": False}],
                "render_assertions": [{"description": "Critical DOM/text", "extjs_behavior_reference": "EXTJS UI", "manual_verification_required": False}],
                "mocks_needed": ["API"],
                "constraints_notes": "Generated placeholder",
                "manual_verification_required": False,
            }
        test_plan = self._normalize_test_plan_traceability(test_plan)
        return TesterResult(test_plan=test_plan, test_source=test_source or None, parse_error=parse_error)

    def _normalize_test_plan_traceability(self, plan: Dict[str, Any]) -> Dict[str, Any]:
        """Ensure each test entry has extjs_behavior_reference and manual_verification_required."""
        for key in ("smoke_tests", "interaction_tests", "render_assertions"):
            entries = plan.get(key) or []
            normalized = []
            for e in entries:
                if isinstance(e, str):
                    normalized.append({"description": e, "extjs_behavior_reference": "EXTJS behavior", "manual_verification_required": False})
                elif isinstance(e, dict):
                    e.setdefault("extjs_behavior_reference", e.get("description") or "EXTJS behavior")
                    e.setdefault("manual_verification_required", False)
                    normalized.append(e)
                else:
                    normalized.append({"description": str(e), "extjs_behavior_reference": "EXTJS behavior", "manual_verification_required": False})
            plan[key] = normalized
        plan.setdefault("manual_verification_required", any(
            e.get("manual_verification_required") for k in ("smoke_tests", "interaction_tests", "render_assertions") for e in (plan.get(k) or []) if isinstance(e, dict)
        ))
        return plan

    def _extract_test_plan(self, text: str) -> Optional[Dict[str, Any]]:
        m = re.search(r"test_plan\s*:\s*(\{.*?\})(?=\s*```|\s*$)", text, re.DOTALL)
        if m:
            try:
                return json.loads(m.group(1))
            except json.JSONDecodeError:
                pass
        if "smoke_tests" in text:
            for block in re.finditer(r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", text):
                try:
                    d = json.loads(block.group(0))
                    if "smoke_tests" in d:
                        return d
                except json.JSONDecodeError:
                    continue
        return None

    def _extract_code_block(self, text: str) -> str:
        m = re.search(r"```(?:jsx|tsx|javascript|typescript)?\s*\n(.*?)```", text, re.DOTALL)
        if m:
            return m.group(1).strip()
        return ""
