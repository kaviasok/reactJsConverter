# Skill 07 — Minimal Test Generation (Tester Agent)

## Purpose

Create minimal but meaningful tests (smoke + interaction + render assertions) and a test plan for the converted React component. Uses GPT-5 Codex only; outputs test_plan.json and optionally test file content.

## Inputs

- **REACT_SOURCE**: Converted React component source.
- **CONVERSION_MANIFEST**: From Developer (events, handlers, API, lifecycle).
- **REVIEW_REPORT** (optional): Parity checks and risk areas; use to prioritize tests.
- **KB_SUMMARY**: Test framework and conventions from KB (e.g. Jest, RTL).

## Hard Constraints (MUST FOLLOW)

- Tests MUST be minimal but meaningful: smoke (component mounts), interaction (key user actions), render assertions (critical DOM/text).
- Output test_plan.json MUST include: smoke_tests (list), interaction_tests (list), render_assertions (list), mocks_needed, constraints_notes (for hard-to-test behavior).
- Use ONLY GPT-5 Codex; 2 attempts then fail (Skill 10).

## Strictly Prohibited Actions

- Do NOT generate exhaustive or redundant tests; keep set minimal.
- Do NOT use another test framework than the one specified in KB (e.g. if repo uses Jest + RTL, do not output Cypress).
- Do NOT include secrets or real API URLs in test code.

## Allowed Actions

- Generate Jest + React Testing Library (or KB-specified) test code.
- List mocks for API, router, or context.
- Document constraints (e.g. "timer-dependent logic needs jest.useFakeTimers").

## Strategy / Procedure

1. Load REACT_SOURCE, CONVERSION_MANIFEST, REVIEW_REPORT, KB_SUMMARY.
2. Identify: props, state, handlers, API calls, lifecycle from manifest.
3. Build prompt requesting test_plan (JSON) and optional test code block.
4. Invoke LLM (Skill 10); parse test_plan JSON and code.
5. Validate test_plan: smoke_tests, interaction_tests, render_assertions, mocks_needed, constraints_notes.
6. Return test_plan and optional test file content.

## Output Requirements

- Return ONLY: test_plan (dict matching schema), optional test_source (string). No commentary in payload.

## Edge Cases

- Async handlers / API: list in mocks_needed; add interaction test for "loading then content".
- Event bus or global state: note in constraints_notes; mock in tests.
- Third-party plugins: document in constraints_notes; smoke test only if possible.

## Failure Modes & Recovery

- **LLM failure (both attempts)**: STOP program; operator message. Write test_plan with placeholder "tests not generated" and constraints_notes.
- **Invalid test_plan JSON**: Retry once; else output minimal plan (smoke: "mount", interaction: "user actions", mocks: "API").

## Prompt Template

```
You are a Tester. Generate a minimal test plan and test code for this React component.

React source:
{REACT_SOURCE}

Conversion manifest (handlers, API, lifecycle):
{CONVERSION_MANIFEST}

Review report (optional, for risk areas):
{REVIEW_REPORT}

KB test conventions:
{KB_SUMMARY}

Output:
1. A JSON object "test_plan" with: smoke_tests (array), interaction_tests (array), render_assertions (array), mocks_needed (array), constraints_notes (string or array).
2. Optional: test code in a fenced code block (e.g. .test.jsx or .spec.jsx) using repo test framework (Jest + RTL if not specified).
Keep tests minimal but meaningful.
```

## Response Contract

- test_plan MUST be valid JSON with the keys above.
- Test code MUST use the framework from KB; no inline secrets or production URLs.

## Acceptance Criteria

- [ ] test_plan.json exists and has smoke_tests, interaction_tests, render_assertions, mocks_needed, constraints_notes.
- [ ] Generated test file (if any) compiles and is runnable in repo (verified in compile_lint_test step).
- [ ] Mocks and constraints are documented for operator and CI.
