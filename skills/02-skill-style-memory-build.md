# Skill 02 — Style Memory Build

## Purpose

Build the **Style Memory** partition (exactly one of three memory partitions) by learning repo React coding standards from already-converted React files. Learns folder structure, naming, patterns (hooks, state management, component conventions). Used by Developer and Reviewer agents.

## Inputs

- **kb_output_base** (required): Path to KB outputs; must contain `knowledge_base.json` and `style_fingerprint.json`.
- **react_inventory** (optional): Override or subset from KB; list of React file paths and extracted conventions.
- **memory_backend** (required): DeepAgents-style memory interface; exactly one partition labeled "style".

## Hard Constraints (MUST FOLLOW)

- Exactly ONE partition named/style for "Style Memory"; no additional partitions for style.
- Content MUST be derived from KB and existing React files only (no hallucination).
- Memory MUST be writable and readable by orchestration; partition key/namespace must be consistent.

## Strictly Prohibited Actions

- Do NOT create a fourth memory partition.
- Do NOT inject arbitrary or non-repo style rules.
- Do NOT overwrite partition with empty data if KB has valid React inventory.

## Allowed Actions

- Read `knowledge_base.json` and `style_fingerprint.json`.
- Parse React files referenced in KB for additional pattern sampling if needed.
- Write to DeepAgents Style Memory partition (e.g. keyed by repo id or run id).
- Store: folder structure, naming rules, preferred hooks, state approach, component conventions, lint/format hints.

## Strategy / Procedure

1. Load `knowledge_base.json`; validate presence of `react_inventory` and `shared_conventions`.
2. Load `style_fingerprint.json`.
3. Merge conventions: `shared_conventions` + style_fingerprint + react_inventory metadata.
4. Build structured payload for Style Memory: folder_structure, naming_rules, hooks_patterns, state_management, component_conventions, lint_format.
5. Call memory backend write for partition "style" with payload.
6. Verify read-back of partition; log success or failure.

## Output Requirements

- Return ONLY: success boolean, partition name "style", and optional message (e.g. "style memory updated with N conventions"). No code blocks.

## Edge Cases

- No React files in KB: write minimal style memory (e.g. from shared_conventions only); document in run log.
- Corrupt JSON: fail step; do not write partial data.

## Failure Modes & Recovery

- **Memory backend unavailable**: Fail step; operator must check DeepAgents connectivity and credentials.
- **KB path invalid**: Fail step; ensure repo_scan_and_kb_build completed successfully.

## Acceptance Criteria

- [ ] Style Memory partition exists and is exactly one.
- [ ] Content is traceable to KB/react inventory.
- [ ] Developer and Reviewer agents can read Style Memory in later steps.
