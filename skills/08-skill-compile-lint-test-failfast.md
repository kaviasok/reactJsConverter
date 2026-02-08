# Skill 08 — Compile, Lint, Test and Fail-Fast Gate

## Purpose

Run compile, lint, and tests for the converted file (and optionally the whole project). Enforce quality gates: if reviewer FAIL or compile/lint/test fails, do not auto-commit; write artifacts and mark file as "needs manual intervention" where applicable. Systemic toolchain failure => STOP and provide operator message.

## Inputs

- **converted_file_path**: Path to the new React file.
- **test_file_path** (optional): Path to generated test file.
- **review_report**: From Reviewer; if recommended_action is "fix required" or risk_score above threshold, gate may fail.
- **repo_root**: For running npm/yarn build and test.
- **config**: Lint/format rules path if any.

## Hard Constraints (MUST FOLLOW)

- If reviewer FAIL (recommended_action "fix required" or risk_score ≥ threshold): do not auto-commit; write artifacts; mark file "needs manual intervention" in run_summary.
- If compile/lint/test fails for this file: stop conversion for that file; write artifacts; continue next file unless systemic failure.
- Systemic toolchain failure (e.g. build env broken, npm install fails globally): STOP whole run and provide operator message.
- Do NOT skip this step; always run at least compile (or typecheck) for the changed file.

## Strictly Prohibited Actions

- Do NOT auto-commit or push when reviewer FAIL or tests fail.
- Do NOT ignore lint errors for the converted file.
- Do NOT continue to next file if systemic failure (e.g. node missing, build script broken).

## Allowed Actions

- Run: npm run build (or tsc, or repo build command); npm run lint; npm test (or test for single file).
- Parse exit codes; classify as file-level failure vs systemic.
- Write gate result to artifacts (e.g. compile_ok, lint_ok, test_ok, gate_passed).
- Update run_summary and episodic memory with outcome.

## Strategy / Procedure

1. If review_report.recommended_action === "fix required" or review_report.risk_score >= 70: set gate_passed = false; write artifacts; mark "needs manual intervention"; do not run build/lint/test for auto-commit path (still run for diagnostics if desired).
2. Run compile: e.g. `npm run build` or `npx tsc --noEmit`; capture exit code and stderr.
3. Run lint on converted_file_path (and test_file_path if present): e.g. `npm run lint -- --max-warnings 0` or eslint path; capture exit code.
4. Run tests: e.g. `npm test -- --testPathPattern=ComponentName` or full test suite; capture exit code.
5. If any of 2–4 fail: file-level failure; set gate_passed = false; write artifacts; continue to next file (or stop if single-file run).
6. If build/lint/test commands not found or env broken: systemic failure; STOP; print operator message (step name, command, error, checklist: node version, npm install, env vars).

## Output Requirements

- Return: gate_passed (bool), compile_ok, lint_ok, test_ok (bools), and optional error_message. Persist to artifact (e.g. run_summary or gate_result.json).

## Edge Cases

- No test file generated: run only compile and lint; test_ok = N/A or skip.
- Partial test run (one test file): run that file only; document in run_summary.

## Failure Modes & Recovery

- **Systemic**: Node not found, npm install fails, build script missing. STOP; operator must fix env.
- **File-level**: Compile/lint/test fail for this file. Log; write artifacts; mark needs_manual; continue next file.

## Acceptance Criteria

- [ ] Compile and lint are executed for converted file.
- [ ] Tests are run when test file exists.
- [ ] Reviewer FAIL or high risk_score leads to needs_manual and no auto-commit.
- [ ] Systemic failure leads to STOP and operator message.
