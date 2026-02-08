#!/usr/bin/env bash
# Scan repo + KB build + memory build only. No conversion, no LLM conversion calls.
set -e
REPO_ROOT="${REPO_ROOT:-.}"
cd "$(dirname "$0")/.."
export PYTHONPATH="${PYTHONPATH:-}:$(pwd)"
python -m src.orchestration.run_pipeline --repo "${REPO_ROOT}" --dry-run
