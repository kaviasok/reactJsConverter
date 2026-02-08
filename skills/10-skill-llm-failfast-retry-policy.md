# Skill 10 — LLM Fail-Fast Retry Policy

## Purpose

Enforce LLM policy: only Azure OpenAI Foundry GPT-5 Codex; attempt #1, then one retry (attempt #2) on failure; if both fail, STOP the program and print an operator-grade error message. Never fall back to other models or providers.

## Inputs

- **step_name**: Name of the step making the LLM call (e.g. convert_file_developer, review_file_reviewer).
- **request_payload**: Messages or prompt sent to the model.
- **foundry_config**: Endpoint, deployment name (GPT-5 Codex), auth (key or MI).

## Hard Constraints (MUST FOLLOW)

- Only GPT-5 Codex deployed on Azure OpenAI Foundry. No fallback models, no alternate providers.
- Attempt #1: send request; on failure (network, 4xx/5xx, timeout, malformed response), wait with small exponential backoff (e.g. 1s), then attempt #2.
- Attempt #2: send same (or idempotent) request; on failure, STOP program.
- On STOP: print operator-grade error message including: failing step name, trace id / correlation id (from LangSmith if available), exception string, HTTP status if present, and action checklist.

## Strictly Prohibited Actions

- Do NOT use OpenAI direct, Anthropic, or any other model/provider.
- Do NOT retry more than twice (total 2 attempts).
- Do NOT fall back to another model after Codex failure.
- Do NOT continue the pipeline after both attempts fail for the same step.

## Allowed Actions

- Set timeout for each request (e.g. 60s or configurable).
- Use exponential backoff: 1s before attempt #2, then 2s if implementing extra delay.
- Propagate correlation_id from response headers or LangSmith to error message.
- Exit process with non-zero code after printing operator message.

## Strategy / Procedure

1. Resolve endpoint and deployment from foundry_config; validate auth present.
2. Attempt #1: call Foundry API (GPT-5 Codex); capture response or exception; if success and valid content, return.
3. On failure: log attempt 1 failure; sleep 1s (backoff); set correlation_id from response or LangSmith if available.
4. Attempt #2: same call; capture response or exception; if success, return.
5. On second failure: build operator message (see below); print to stderr; optionally write to run_summary or log file; exit program (e.g. sys.exit(1)).

## Operator Message (MUST Include)

- **failing_step**: step_name
- **trace_id** / **correlation_id**: from LangSmith trace or API response
- **exception**: exception string (e.g. str(e))
- **http_status**: if present (e.g. 429, 500)
- **action_checklist**: check endpoint, deployment name, auth (key/MI), network, quota, model health

## Output Requirements

- On success: return LLM response to caller.
- On STOP: no return; print operator message; exit process.

## Failure Modes & Recovery

- **Timeout**: Treat as failure; retry once; then STOP.
- **429 (quota)**: Same; operator must increase quota or wait.
- **401/403**: Auth failure; checklist: key vs MI, endpoint, deployment name.

## Acceptance Criteria

- [ ] Only GPT-5 Codex is ever called.
- [ ] Exactly 2 attempts per LLM call; no more.
- [ ] On both failures, program stops and operator message is printed with all required fields.
- [ ] Correlation id is propagated to LangSmith and to error message.
