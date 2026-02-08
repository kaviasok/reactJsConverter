# Skill 09 — LangSmith Observability and Quality Metrics

## Purpose

Integrate LangSmith for tracing, logging, and observability across all steps. Propagate correlation_id (and run_id) in trace metadata. Support quality metrics (e.g. conversion success rate, review risk distribution) for operators.

## Inputs

- **run_id**: Current migration run identifier.
- **step_name**: Name of the current graph step.
- **langsmith_config**: API key, project name, endpoint (from config).
- **payload** (optional): Step-specific payload to attach (e.g. file path, token counts).

## Hard Constraints (MUST FOLLOW)

- Every LLM call MUST be traced in LangSmith; trace MUST include metadata: run_id, step_name, correlation_id (from Foundry/LangSmith).
- On LLM or step failure, trace id / correlation id MUST be included in operator error message.
- Do NOT log raw secrets (API keys, tokens) in trace metadata; only identifiers.

## Strictly Prohibited Actions

- Do NOT disable tracing for production runs.
- Do NOT put secrets in span names or metadata.
- Do NOT create separate observability stack; use LangSmith only as specified.

## Allowed Actions

- Create trace per run or per step; add spans for sub-operations (e.g. KB scan, LLM call, memory write).
- Set metadata: run_id, step_name, file_slug (when applicable), correlation_id.
- Log quality metrics: files_converted, review_pass_count, review_fail_count, test_plan_count, gate_passed_count.
- Export trace URL or trace_id in run_summary for debugging.

## Strategy / Procedure

1. At run start: create or get LangSmith run/trace with run_id; set project from config.
2. For each step: create span with step_name; add run_id, file_slug (if any), and any correlation_id from Foundry client.
3. On LLM call: Foundry client receives callback or returns correlation_id; attach to span metadata.
4. On step end: record outcome (success/fail); attach quality metrics to run trace.
5. On failure: ensure trace is flushed; include trace_id and correlation_id in operator message.

## Output Requirements

- No direct return value; observability is side-effect. Run summary MAY include trace_url and correlation_ids for failed steps.

## Edge Cases

- LangSmith unavailable: Log warning; continue without trace; do not fail step solely due to LangSmith.
- High volume: Use sampling or aggregate spans if needed to avoid quota; document in config.

## Failure Modes & Recovery

- **LangSmith 401/403**: Log; continue; operator must check API key and project.
- **Timeout on flush**: Log; include last known trace_id in operator message.

## Acceptance Criteria

- [ ] Every LLM call has a LangSmith span with run_id and step_name.
- [ ] Operator error message includes trace id / correlation id when available.
- [ ] Quality metrics (counts) are attachable to the run trace for dashboards.
