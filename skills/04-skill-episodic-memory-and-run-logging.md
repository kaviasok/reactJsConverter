# Skill 04 — Episodic Memory and Run Logging

## Purpose

Build and update the **Episodic Run Memory** partition (exactly one of three). Store per-run and per-file outcomes: what succeeded, what failed, how it was resolved, reviewer/tester reports. Used for audit and for improving future runs.

## Inputs

- **run_id** (required): Unique identifier for this migration run.
- **memory_backend** (required): DeepAgents interface; exactly one partition "episodic".
- **per_file_results** (required): List of outcomes per file: file path, success/fail, reviewer result, tester result, resolution notes.
- **run_metadata** (optional): Timestamp, KB path, target count, operator.

## Hard Constraints (MUST FOLLOW)

- Exactly ONE partition for "Episodic Run Memory".
- Each run MUST be identifiable by run_id; per-file entries MUST reference run_id.
- Do NOT store raw file contents; store only outcomes, summaries, and references.

## Strictly Prohibited Actions

- Do NOT create a fourth partition.
- Do NOT log PII or secrets into episodic memory.
- Do NOT overwrite previous run data unless explicitly doing a run "append" or "replace" by run_id.

## Allowed Actions

- Append or upsert run summary: run_id, timestamp, file count, success/fail counts, artifact paths.
- Append per-file episodic entries: file_slug, status, review_risk_score, test_plan_id, resolution (e.g. "manual intervention needed").
- Integrate with LangSmith trace id for correlation.

## Strategy / Procedure

1. Resolve run_id; ensure it is unique for this run (or append mode).
2. Build run summary: run_id, run_metadata, total_files, succeeded, failed, needs_manual.
3. For each item in per_file_results: build episodic entry (file, outcome, reviewer summary, tester summary, resolution).
4. Write run summary to Episodic partition under run_id.
5. Write all per-file entries linked to run_id.
6. Optionally set LangSmith trace metadata with run_id for correlation.

## Output Requirements

- Return ONLY: success boolean, partition name "episodic", run_id, count of entries written. No code.

## Edge Cases

- First run: create new run_id; no merge with previous.
- Re-run same run_id with "replace": overwrite only that run_id's entries; do not delete other runs.

## Failure Modes & Recovery

- **Memory full**: Fail after writing run summary if possible; report; operator may increase quota or trim old runs.
- **Duplicate run_id in append mode**: Append file entries; do not duplicate run summary.

## Acceptance Criteria

- [ ] Episodic Memory partition exists and is exactly one.
- [ ] Each run has a run summary and per-file entries traceable to run_id.
- [ ] Reviewer/tester outcomes and resolution notes are stored for audit.
