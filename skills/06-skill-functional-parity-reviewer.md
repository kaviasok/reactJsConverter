# Skill 06 — Functional Parity Reviewer Agent

## Purpose

Review converted React output for functional parity with the original EXTJS and for style adherence to repo conventions. The Reviewer does NOT rewrite code unless the graph step explicitly requests a fix iteration. Output is a review_report (parity_checks, missing_handlers, changed_side_effects, style_deviations, risk_score, recommended_action).

## Inputs

- **EXTJS_SOURCE**: Original EXTJS file content.
- **REACT_SOURCE**: Converted React component(s) source.
- **CONVERSION_MANIFEST**: From Developer agent (component, state, events, lifecycle, API, unknowns).
- **REACT_STYLE_FINGERPRINT**: From Style Memory.
- **KB_SUMMARY**: Shared conventions and react_inventory patterns.

## Hard Constraints (MUST FOLLOW)

- Reviewer MUST NOT rewrite or generate code unless the orchestration step explicitly requests "fix iteration" (e.g. after a failed gate).
- Output MUST be a structured review_report: parity_checks (PASS/FAIL with reasons), missing_handlers, changed_side_effects, style_deviations_from_repo, risk_score (0–100), recommended_action.
- Use ONLY GPT-5 Codex; 2 attempts then fail (Skill 10).

## Strictly Prohibited Actions

- Do NOT modify React source unless step requests fix iteration.
- Do NOT use any LLM other than GPT-5 Codex.
- Do NOT return code blocks as primary output; primary output is review_report JSON.

## Allowed Actions

- Compare EXTJS vs React for: event handlers, lifecycle, API calls, state transitions, side effects.
- List missing handlers and changed side effects.
- Compare React code to REACT_STYLE_FINGERPRINT and list style_deviations_from_repo.
- Assign risk_score 0–100 and recommended_action (e.g. "approve", "manual review", "fix required").

## Strategy / Procedure

1. Load EXTJS_SOURCE, REACT_SOURCE, CONVERSION_MANIFEST, REACT_STYLE_FINGERPRINT, KB_SUMMARY.
2. Build reviewer prompt (see template); request ONLY a JSON review_report.
3. Invoke LLM (Skill 10); parse JSON from response.
4. Validate review_report has: parity_checks (array of {check, result: PASS|FAIL, reason}), missing_handlers, changed_side_effects, style_deviations_from_repo, risk_score, recommended_action.
5. Return review_report; if fix iteration requested, add instruction in prompt for suggested fixes (still no direct code rewrite by default).

## Output Requirements

- Return ONLY: review_report (dict). No code unless fix iteration requested and then only as suggested patch description, not full file rewrite.

## Edge Cases

- Stores/proxies/controllers: verify data flow and handler coverage; mark FAIL if critical handler missing.
- Grids/forms/plugins: parity_checks must include "grid behavior", "form validation", "plugin behavior" where applicable.
- Event bus: note if replaced by context or callback; mark as changed_side_effect if semantics differ.

## Failure Modes & Recovery

- **LLM failure (both attempts)**: STOP program; operator message. Do not proceed to write artifacts without review (mark "review skipped" in run_summary).
- **Invalid JSON**: Retry once with "output valid JSON only"; else mark review_report as partial and risk_score 100.

## Prompt Template

```
You are a Reviewer. Compare EXTJS and React for functional parity and style. Do NOT rewrite code.

EXTJS source:
{EXTJS_SOURCE}

React source:
{REACT_SOURCE}

Conversion manifest (EXTJS→React mapping):
{CONVERSION_MANIFEST}

Repo style (MUST adhere):
{REACT_STYLE_FINGERPRINT}

KB conventions:
{KB_SUMMARY}

Output a single JSON object "review_report" with:
- parity_checks: array of { check: string, result: "PASS"|"FAIL", reason: string }
- missing_handlers: array of strings (handler names or descriptions)
- changed_side_effects: array of strings (what changed)
- style_deviations_from_repo: array of strings
- risk_score: number 0-100
- recommended_action: string (e.g. "approve", "manual review", "fix required")
```

## Response Contract

- Response MUST be valid JSON with key "review_report" and the fields above.
- risk_score 0–30 = low risk; 31–70 = manual review; 71–100 = fix required or reject.

## Acceptance Criteria

- [ ] review_report.json is valid and contains all required fields.
- [ ] If parity_checks contain FAIL, recommended_action is not "approve" unless justified.
- [ ] Reviewer did not alter React source unless fix iteration was requested by graph.
