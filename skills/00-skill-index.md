# Skill Index — EXTJS-to-React Migration Agent

## Purpose

This index lists all skills used by the hybrid agentic migration framework. Each skill is a single-responsibility, operationally specified procedure with strict inputs, constraints, outputs, and failure handling.

## Skill Inventory

| ID | Skill File | Responsibility |
|----|------------|----------------|
| 00 | 00-skill-index.md | This index; navigation and skill discovery |
| 01 | 01-skill-repo-scan-and-kb-build.md | Repository-wide scan, file classification, KB extraction and JSON output |
| 02 | 02-skill-style-memory-build.md | Build Style Memory partition from React files and KB |
| 03 | 03-skill-conversion-memory-build.md | Build Conversion Memory partition from EXTJS/React mappings |
| 04 | 04-skill-episodic-memory-and-run-logging.md | Build Episodic Run Memory; per-run/per-file outcomes and logging |
| 05 | 05-skill-extjs-to-react-developer.md | Developer Agent: convert EXTJS → React using KB + memory |
| 06 | 06-skill-functional-parity-reviewer.md | Reviewer Agent: functional parity + style adherence; no rewrite unless requested |
| 07 | 07-skill-minimal-test-generation-tester.md | Tester Agent: smoke + interaction + render tests and test plan |
| 08 | 08-skill-compile-lint-test-failfast.md | Compile, lint, test gate; fail-fast per file; quality gates |
| 09 | 09-skill-langsmith-observability-quality-metrics.md | LangSmith tracing, logging, quality metrics |
| 10 | 10-skill-llm-failfast-retry-policy.md | LLM policy: GPT-5 Codex only; 2 attempts then stop; operator message |

## Workflow Order (Graph Steps)

1. `repo_scan_and_kb_build`
2. `build_memory_partitions`
3. `select_extjs_targets`
4. `convert_file_developer`
5. `review_file_reviewer`
6. `generate_tests_tester`
7. `compile_lint_test_and_gate`
8. `write_artifacts_and_summary`

## Dependencies

- Skills 01–04 feed KB and memory into 05–07.
- Skill 10 applies to every LLM call used by 05, 06, 07.
- Skill 08 gates after 05–07 per file.
- Skill 09 wraps all steps for observability.

## When to Use

- **Single-file pilot**: Run full pipeline (KB build cannot be skipped).
- **Dry run**: Execute only 01 + 02 + 03 + 04 (scan + KB + memory build only).
