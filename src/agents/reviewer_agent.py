"""Reviewer Agent: functional parity + style adherence (Skill 06). Does NOT rewrite unless requested.
   Uses risk levels LOW/MEDIUM/HIGH/BLOCKER; rule-based checks where possible; BLOCKER requires explicit justification."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from src.llm import FoundryClient

# Risk levels for deterministic gating
RISK_LEVELS = ("LOW", "MEDIUM", "HIGH", "BLOCKER")


@dataclass
class ReviewerResult:
    review_report: Dict[str, Any]
    parse_error: Optional[str] = None


class ReviewerAgent:
    """Reviews converted React vs EXTJS; outputs review_report only (no code rewrite)."""

    def __init__(self, llm: FoundryClient) -> None:
        self._llm = llm

    def review(
        self,
        extjs_source: str,
        react_source: str,
        conversion_manifest: Dict[str, Any],
        react_style_fingerprint: str,
        kb_summary: str,
    ) -> ReviewerResult:
        prompt = self._build_prompt(
            extjs_source=extjs_source,
            react_source=react_source,
            conversion_manifest=conversion_manifest,
            react_style_fingerprint=react_style_fingerprint,
            kb_summary=kb_summary,
        )
        messages = [{"role": "user", "content": prompt}]
        response = self._llm.chat(messages, step_name="review_file_reviewer")
        return self._parse_response(response)

    def _build_prompt(
        self,
        extjs_source: str,
        react_source: str,
        conversion_manifest: Dict[str, Any],
        react_style_fingerprint: str,
        kb_summary: str,
    ) -> str:
        import json as _json
        return f"""You are a Reviewer. Compare EXTJS and React for functional parity and style. Do NOT rewrite code.

EXTJS source:
{extjs_source[:15000]}

React source:
{react_source[:15000]}

Conversion manifest (EXTJS→React mapping):
{_json.dumps(conversion_manifest)[:8000]}

Repo style (MUST adhere):
{react_style_fingerprint[:4000]}

KB conventions:
{kb_summary[:4000]}

Output a single JSON object "review_report" with:
- parity_checks: array of {{ check: string, result: "PASS"|"FAIL", reason: string }} (use rule-based checks: handler coverage, state coverage, lifecycle, API calls)
- missing_handlers: array of strings (handler names or descriptions)
- changed_side_effects: array of strings (what changed)
- style_deviations_from_repo: array of strings
- risk_score: number 0-100
- risk_level: one of "LOW", "MEDIUM", "HIGH", "BLOCKER" (LOW=0-25, MEDIUM=26-50, HIGH=51-75, BLOCKER=76-100)
- blocker_justification: string REQUIRED when risk_level is "BLOCKER" — explicitly justify why this blocks approval
- recommended_action: string (e.g. "approve", "manual review", "fix required")
Prefer rule-based checks over narrative: e.g. "All EXTJS handlers mapped" PASS/FAIL with reason.
"""

    def _parse_response(self, response: str) -> ReviewerResult:
        report = self._extract_review_report(response)
        parse_error = None
        if not report:
            parse_error = "No review_report JSON found"
            report = {
                "parity_checks": [],
                "missing_handlers": [],
                "changed_side_effects": [],
                "style_deviations_from_repo": [],
                "risk_score": 100,
                "risk_level": "BLOCKER",
                "blocker_justification": "Review output missing",
                "recommended_action": "manual review",
            }
        # Ensure risk_level set from risk_score if missing
        report = self._ensure_risk_level(report)
        return ReviewerResult(review_report=report, parse_error=parse_error)

    def _ensure_risk_level(self, report: Dict[str, Any]) -> Dict[str, Any]:
        """Set risk_level from risk_score if not present; require blocker_justification when BLOCKER."""
        if "risk_level" not in report or report["risk_level"] not in RISK_LEVELS:
            score = report.get("risk_score", 0)
            if score <= 25:
                report["risk_level"] = "LOW"
            elif score <= 50:
                report["risk_level"] = "MEDIUM"
            elif score <= 75:
                report["risk_level"] = "HIGH"
            else:
                report["risk_level"] = "BLOCKER"
        if report.get("risk_level") == "BLOCKER" and not report.get("blocker_justification"):
            report["blocker_justification"] = report.get("blocker_justification") or "No justification provided for BLOCKER."
        return report

    def _extract_review_report(self, text: str) -> Optional[Dict[str, Any]]:
        m = re.search(r"review_report\s*:\s*(\{.*?\})(?=\s*$|\s*```)", text, re.DOTALL)
        if not m:
            m = re.search(r"(\{\s*\"parity_checks\".*?\"recommended_action\".*?\})", text, re.DOTALL)
        if m:
            try:
                return json.loads(m.group(1))
            except json.JSONDecodeError:
                pass
        try:
            return json.loads(text.strip())
        except json.JSONDecodeError:
            return None
