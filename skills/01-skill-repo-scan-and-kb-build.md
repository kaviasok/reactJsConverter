# Skill 01 — Repo Scan and Knowledge Base Build

## Purpose

Scan the entire repository recursively, classify every relevant file (EXTJS, ReactJS, tests, configs, others), extract style conventions, EXTJS usage patterns, and functional signatures, then produce structured KB outputs (JSON + optional markdown summary). The conversion step MUST consume this KB before any conversion.

## Inputs

- **repo_root** (required): Absolute or relative path to repository root.
- **ignore_dirs** (optional): List of directory names to ignore. Default: `node_modules`, `dist`, `build`, `target`, `.git`, `.idea`, `.vscode`, `coverage`, `__pycache__`.
- **output_base** (required): Base path for KB outputs, e.g. `/src/artifacts/<timestamp>/kb/`.

## Hard Constraints (MUST FOLLOW)

- Scan MUST be recursive and include every file except those under ignore_dirs.
- DO scan: all `src/`, `app/`, and any custom folders where EXTJS or React code lives.
- File classification MUST assign exactly one of: `extjs`, `react`, `test`, `config`, `other`.
- KB builder MUST extract: React style conventions, EXTJS patterns (stores, proxies, controllers, views, listeners), naming/lint/format/error-handling conventions, and functional signatures (events, handlers, API endpoints, data models, store schemas, form validations).
- Output MUST include at least: `knowledge_base.json`, `style_fingerprint.json`, `extjs_pattern_catalog.json`, `react_pattern_catalog.json`, `kb_summary.md`.
- `knowledge_base.json` MUST include: `repo_overview`, `extjs_inventory`, `react_inventory`, `shared_conventions`, `conversion_rules_seed`.

## Strictly Prohibited Actions

- Do NOT skip any non-ignored directory when scanning.
- Do NOT run conversion or call LLM before KB build completes.
- Do NOT invent or hallucinate file contents; extraction must be from actual file content only.

## Allowed Actions

- Read all non-ignored files (with size/safety limits if needed to avoid OOM).
- Parse JS/TS/JSX/TSX for structure (e.g. regex or AST-based extraction).
- Infer conventions from existing React and EXTJS code.
- Write JSON and Markdown under `output_base`.

## Strategy / Procedure

1. Resolve `repo_root` to absolute path; validate it exists and is a directory.
2. Walk directory tree recursively; skip any path segment in `ignore_dirs`.
3. For each file: determine type by extension and/or content heuristics; classify as extjs | react | test | config | other.
4. Build `repo_overview`: top-level folders, counts by file type.
5. For EXTJS files: extract functional signatures (stores, proxies, controllers, views, listeners, grids, forms, plugins, Ajax); append to `extjs_inventory`.
6. For React files: extract component signatures, hooks usage, state patterns, folder/naming conventions; append to `react_inventory` and feed style extraction.
7. Derive `shared_conventions`: naming rules, folder conventions, coding standards.
8. Build `conversion_rules_seed`: map React files that correspond to EXTJS patterns (e.g. same feature name or path).
9. Produce `style_fingerprint.json` (React-only conventions summary).
10. Produce `extjs_pattern_catalog.json` and `react_pattern_catalog.json`.
11. Write `knowledge_base.json` with all required top-level keys.
12. Write `kb_summary.md` (human-readable summary).

## Output Requirements

- Return ONLY success/failure plus paths to generated files. No code in output.
- All paths in JSON must be relative to `repo_root` or absolute as configured.

## Edge Cases

- Empty repo: emit KB with empty inventories and zero counts.
- No React files: `react_inventory` and `style_fingerprint` may be minimal; document in kb_summary.
- Mixed EXTJS/React in same file: classify by dominant pattern or mark as `other` and note in inventory.
- Very large files: apply read limits and document truncated extraction in KB.

## Failure Modes & Recovery

- **Permission denied**: Log path, skip directory, continue; report in kb_summary.
- **Invalid repo_root**: Fail step; return clear error; do not proceed to conversion.
- **Disk full on write**: Fail step; return error; operator must free space.

## Acceptance Criteria

- [ ] Every non-ignored file is visited and classified.
- [ ] `knowledge_base.json` exists and contains `repo_overview`, `extjs_inventory`, `react_inventory`, `shared_conventions`, `conversion_rules_seed`.
- [ ] `style_fingerprint.json`, `extjs_pattern_catalog.json`, `react_pattern_catalog.json`, `kb_summary.md` exist under output_base.
- [ ] Conversion step can load KB and use it as single source of truth before converting any file.
