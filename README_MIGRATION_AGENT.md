# EXTJS-to-React Migration Agent — Operator Guide

Python-only hybrid agentic migration framework. Uses Azure OpenAI Foundry **GPT-5 Codex** only, LangGraph for orchestration, DeepAgents-style memory (3 partitions), and LangSmith for observability.

## Prerequisites

- **Python**: 3.10+
- **Dependencies**: See `requirements.txt`. Install with `pip install -r requirements.txt`
- **Node/npm**: Required for compile/lint/test gate (optional for dry run)
- **LangSmith**: Optional. You can run without a LangSmith API key; tracing is simply disabled.

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `AZURE_OPENAI_FOUNDRY_ENDPOINT` | Yes | Azure OpenAI Foundry endpoint (e.g. `https://your-resource.openai.azure.com`) |
| `AZURE_OPENAI_FOUNDRY_DEPLOYMENT` | Yes | Deployment name for **GPT-5 Codex** |
| `AZURE_OPENAI_FOUNDRY_API_KEY` | Yes* | API key for Foundry (* or use Managed Identity if supported) |
| `AZURE_OPENAI_API_VERSION` | No | Default `2024-02-15-preview` |
| `FOUNDRY_TIMEOUT_SECONDS` | No | Default `60` |
| `LANGSMITH_API_KEY` | No | **Optional.** For tracing; if missing, pipeline runs without LangSmith (tracing disabled) |
| `LANGSMITH_PROJECT` | No | Default `extjs-to-react-migration` (only used when API key is set) |

## Commands

### Dry scan (no conversion)

Scan repo, build KB, build memory partitions only. No LLM calls for conversion.

```bash
./scripts/run_dry_scan.sh
# or
python -m src.orchestration.run_pipeline --repo . --dry-run
```

### Run conversion

- **Single-file pilot**: Convert one EXTJS file (KB is still built first).

```bash
./scripts/run_migration.sh --single-file path/to/MyPanel.js
# or
python -m src.orchestration.run_pipeline --repo . --single-file path/to/MyPanel.js
```

- **Limit N files**:

```bash
python -m src.orchestration.run_pipeline --repo . --limit 5
```

- **Full run** (all EXTJS targets from KB):

```bash
./scripts/run_migration.sh
```

## Where outputs are written

- **KB outputs** (always under artifacts):  
  `src/artifacts/<timestamp>/kb/`  
  - `knowledge_base.json`  
  - `style_fingerprint.json`  
  - `extjs_pattern_catalog.json`  
  - `react_pattern_catalog.json`  
  - `kb_summary.md`

- **Per-file artifacts** (after conversion):  
  `src/artifacts/<timestamp>/<file_slug>/`  
  - `conversion_manifest.json`  
  - `review_report.json`  
  - `test_plan.json`  
  - `run_summary.md`  
  - `converted.jsx` (or `.tsx`)  
  - `generated.test.jsx` (optional)

## Fail-fast policy (2 attempts then stop)

- Every LLM call uses **GPT-5 Codex** only. No fallback models.
- **Attempt 1**: Request sent. On failure (network, 4xx/5xx, timeout): wait 1s, then **Attempt 2**.
- **Attempt 2**: Same request. On failure: **STOP** the program and print operator message.
- Operator message includes: failing step name, trace id / correlation id (LangSmith if available), exception, HTTP status, and action checklist.

**Action checklist** (when LLM fails):  
Check endpoint, deployment name, auth (key/MI), network, quota, model health.

## Quality gates

- **Reviewer FAIL** (e.g. `recommended_action` = "fix required" or `risk_score` ≥ 70): do not auto-commit; write artifacts; mark file "needs manual intervention" in run_summary.
- **Compile/lint/test failure** for that file: stop conversion for that file only; write artifacts; continue next file unless systemic failure (e.g. npm not found).
- **Systemic LLM failure**: STOP whole program (see fail-fast above).
- **Systemic toolchain failure**: STOP and print operator message (e.g. node missing, build script broken).

## Troubleshooting matrix

| Symptom | Likely cause | Fix |
|---------|----------------|-----|
| `FAIL-FAST LLM step failed after 2 attempts` | Wrong endpoint/deployment, bad key, quota | Verify env vars; check Azure portal for deployment and quota |
| `openai package not installed` | Missing dependency | `pip install openai` |
| `repo_root is not a directory` | Wrong path to repo | Pass absolute or correct relative path to `--repo` |
| `npm not found` (during gate) | Node not in PATH or not installed | Install Node; or run without gate (e.g. dry run) |
| Empty `extjs_inventory` | No EXTJS files detected | Ensure repo has JS/JSX files with Ext.* patterns under src/ or app/ |
| LangSmith 401/403 | Invalid API key (when tracing enabled) | Fix key or leave unset to run without LangSmith |

## Workflow steps (exact names)

1. `repo_scan_and_kb_build`  
2. `build_memory_partitions`  
3. `select_extjs_targets`  
4. `convert_file_developer`  
5. `review_file_reviewer`  
6. `generate_tests_tester`  
7. `compile_lint_test_and_gate`  
8. `write_artifacts_and_summary`

KB build cannot be skipped, even for single-file runs.
