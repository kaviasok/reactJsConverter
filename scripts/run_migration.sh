#!/usr/bin/env bash
# Run full or single-file migration. KB build always runs first.
set -e
REPO_ROOT="${REPO_ROOT:-.}"
cd "$(dirname "$0")/.."
export PYTHONPATH="${PYTHONPATH:-}:$(pwd)"
if [[ -n "$1" && "$1" == "--single-file" ]]; then
  shift
  python -m src.orchestration.run_pipeline --repo "${REPO_ROOT}" --single-file "$1"
elif [[ -n "$1" && "$1" == "--limit" ]]; then
  shift
  python -m src.orchestration.run_pipeline --repo "${REPO_ROOT}" --limit "$1"
else
  python -m src.orchestration.run_pipeline --repo "${REPO_ROOT}"
fi
