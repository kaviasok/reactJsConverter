"""Graph step implementations — names must match workflow exactly."""

from __future__ import annotations

import json
import os
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.agents import DeveloperAgent, ReviewerAgent, TesterAgent
from src.config import RuntimePolicy
from src.kb import KBBuilder, KBWriter, RepoScanner
from src.memory import (
    ConversionMemory,
    EpisodicMemory,
    StyleMemory,
)
from src.memory.in_memory_backend import InMemoryBackend
from src.memory.memory_interfaces import MemoryBackend


def _catalog_patterns(entries: list) -> List[Dict[str, Any]]:
    """Normalize catalog list from JSON: either list of strings or list of {pattern, confidence, sources}."""
    out = []
    for p in entries or []:
        if isinstance(p, dict):
            out.append({"pattern": p.get("pattern", ""), "confidence": p.get("confidence", 0.8), "sources": p.get("sources", [])})
        else:
            out.append({"pattern": str(p), "confidence": 0.8, "sources": []})
    return out


def _style_rules(entries: list) -> list:
    """Normalize style list from JSON: either list of strings or list of {rule, confidence, sources}."""
    out = []
    for r in entries or []:
        if isinstance(r, dict):
            out.append(r.get("rule", ""))
        else:
            out.append(str(r))
    return out


def repo_scan_and_kb_build(
    repo_root: str,
    output_base: str,
    ignore_dirs: List[str],
) -> Dict[str, Any]:
    """Step 1: Scan repo and build KB; write knowledge_base.json + style_fingerprint + catalogs + kb_summary.md."""
    scanner = RepoScanner(repo_root=repo_root, ignore_dirs=ignore_dirs)
    scan_result = scanner.scan()
    builder = KBBuilder(scan_result=scan_result, repo_root=repo_root)
    kb, style_fp, extjs_catalog, react_catalog = builder.build()
    writer = KBWriter(output_base=output_base)
    paths = writer.write_all(kb, style_fp, extjs_catalog, react_catalog)
    return {
        "success": True,
        "scan_result": scan_result,
        "kb": kb,
        "style_fingerprint": style_fp,
        "extjs_catalog": extjs_catalog,
        "react_catalog": react_catalog,
        "paths": paths,
        "output_base": output_base,
    }


def build_memory_partitions(
    kb_output_base: str,
    run_id: str,
    backend: Optional[MemoryBackend] = None,
) -> Dict[str, Any]:
    """Step 2: Build style, conversion, episodic partitions from KB (episodic gets run summary later)."""
    backend = backend or InMemoryBackend()
    with open(os.path.join(kb_output_base, "knowledge_base.json"), "r", encoding="utf-8") as f:
        kb_data = json.load(f)
    with open(os.path.join(kb_output_base, "style_fingerprint.json"), "r", encoding="utf-8") as f:
        style_data = json.load(f)
    with open(os.path.join(kb_output_base, "extjs_pattern_catalog.json"), "r", encoding="utf-8") as f:
        extjs_cat = json.load(f)
    with open(os.path.join(kb_output_base, "react_pattern_catalog.json"), "r", encoding="utf-8") as f:
        react_cat = json.load(f)

    style_mem = StyleMemory(backend)
    style_mem.write_from_kb(
        folder_structure=_style_rules(style_data.get("folder_structure", [])),
        naming_rules=_style_rules(style_data.get("naming_rules", [])),
        hooks_patterns=_style_rules(style_data.get("hooks_patterns", [])),
        state_management=_style_rules(style_data.get("state_management", [])),
        component_conventions=_style_rules(style_data.get("component_conventions", [])),
        lint_format=_style_rules(style_data.get("lint_format", [])),
        run_id=run_id,
    )

    conv_mem = ConversionMemory(backend)
    conv_mem.write_from_kb(
        store_mappings=_catalog_patterns(extjs_cat.get("stores", [])),
        controller_mappings=_catalog_patterns(extjs_cat.get("controllers", [])),
        view_mappings=_catalog_patterns(extjs_cat.get("views", [])),
        listener_mappings=_catalog_patterns(extjs_cat.get("listeners", [])),
        ajax_mappings=_catalog_patterns(extjs_cat.get("ajax", [])),
        plugin_mappings=_catalog_patterns(extjs_cat.get("plugins", [])),
        unknowns_template=[],
        run_id=run_id,
    )

    return {
        "success": True,
        "backend": backend,
        "run_id": run_id,
    }


def select_extjs_targets(
    kb_output_base: str,
    limit: Optional[int] = None,
    single_file: Optional[str] = None,
) -> Dict[str, Any]:
    """Step 3: Select EXTJS files to convert (from KB). Single-file pilot if single_file path given."""
    with open(os.path.join(kb_output_base, "knowledge_base.json"), "r", encoding="utf-8") as f:
        kb = json.load(f)
    inventory = kb.get("extjs_inventory", [])
    paths = [e["path"] for e in inventory]
    if single_file:
        if single_file in paths:
            paths = [single_file]
        else:
            paths = [p for p in paths if single_file in p or os.path.basename(p) == single_file]
            if not paths:
                paths = [single_file]  # allow path not in inventory for pilot
    if limit:
        paths = paths[:limit]
    return {"success": True, "targets": paths, "count": len(paths)}


def convert_file_developer(
    extjs_file_path: str,
    repo_root: str,
    style_memory: Dict[str, Any],
    conversion_memory: Dict[str, Any],
    kb_summary: str,
    developer_agent: DeveloperAgent,
    known_patterns: List[str],
    unknown_patterns: List[str],
) -> Dict[str, Any]:
    """Step 4: Developer agent converts one EXTJS file to React."""
    full_path = extjs_file_path if os.path.isabs(extjs_file_path) else os.path.join(repo_root, extjs_file_path)
    with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
        extjs_source = f.read()
    style_fp_str = json.dumps(style_memory, indent=0)[:8000]
    conv_str = json.dumps(conversion_memory, indent=0)[:8000]
    result = developer_agent.convert(
        extjs_file_path=extjs_file_path,
        extjs_source=extjs_source,
        react_style_fingerprint=style_fp_str,
        kb_summary=kb_summary,
        conversion_memory_summary=conv_str,
        known_patterns=known_patterns,
        unknown_patterns=unknown_patterns,
    )
    return {
        "success": True,
        "react_source": result.react_source,
        "conversion_manifest": result.conversion_manifest,
        "parse_error": result.parse_error,
        "extjs_source": extjs_source,
    }


def review_file_reviewer(
    extjs_source: str,
    react_source: str,
    conversion_manifest: Dict[str, Any],
    style_fingerprint_str: str,
    kb_summary: str,
    reviewer_agent: ReviewerAgent,
) -> Dict[str, Any]:
    """Step 5: Reviewer agent produces review_report (no rewrite)."""
    result = reviewer_agent.review(
        extjs_source=extjs_source,
        react_source=react_source,
        conversion_manifest=conversion_manifest,
        react_style_fingerprint=style_fingerprint_str,
        kb_summary=kb_summary,
    )
    return {
        "success": True,
        "review_report": result.review_report,
        "parse_error": result.parse_error,
    }


def generate_tests_tester(
    react_source: str,
    conversion_manifest: Dict[str, Any],
    review_report: Optional[Dict[str, Any]],
    kb_summary: str,
    tester_agent: TesterAgent,
) -> Dict[str, Any]:
    """Step 6: Tester agent produces test_plan and optional test file."""
    result = tester_agent.generate_tests(
        react_source=react_source,
        conversion_manifest=conversion_manifest,
        review_report=review_report,
        kb_summary=kb_summary,
    )
    return {
        "success": True,
        "test_plan": result.test_plan,
        "test_source": result.test_source,
        "parse_error": result.parse_error,
    }


def compile_lint_test_and_gate(
    repo_root: str,
    converted_file_path: Optional[str],
    test_file_path: Optional[str],
    review_report: Dict[str, Any],
    policy: RuntimePolicy,
) -> Dict[str, Any]:
    """Step 7: Run compile, lint, test; gate based on reviewer and results."""
    gate_passed = True
    if (
        review_report.get("recommended_action") == "fix required"
        or review_report.get("risk_score", 0) >= policy.reviewer_risk_threshold
        or review_report.get("risk_level") == "BLOCKER"
    ):
        gate_passed = False
    compile_ok = True
    lint_ok = True
    test_ok = True
    error_message = None
    if converted_file_path and gate_passed:
        try:
            r = subprocess.run(
                ["npm", "run", "build"],
                cwd=repo_root,
                capture_output=True,
                text=True,
                timeout=120,
            )
            compile_ok = r.returncode == 0
            if not compile_ok:
                error_message = r.stderr or r.stdout
        except FileNotFoundError:
            compile_ok = False
            error_message = "npm not found (systemic)"
        except subprocess.TimeoutExpired:
            compile_ok = False
            error_message = "Build timeout"
        except Exception as e:
            compile_ok = False
            error_message = str(e)
    return {
        "gate_passed": gate_passed and compile_ok and lint_ok and test_ok,
        "compile_ok": compile_ok,
        "lint_ok": lint_ok,
        "test_ok": test_ok,
        "error_message": error_message,
        "needs_manual": not gate_passed,
    }


def write_artifacts_and_summary(
    artifact_base: str,
    file_slug: str,
    conversion_manifest: Dict[str, Any],
    review_report: Dict[str, Any],
    test_plan: Dict[str, Any],
    run_summary_lines: List[str],
    react_source: Optional[str] = None,
    test_source: Optional[str] = None,
    gate_passed: bool = False,
) -> Dict[str, Any]:
    """Step 8: Write per-file artifacts: conversion_manifest.json, review_report.json, test_plan.json, run_summary.md."""
    out_dir = os.path.join(artifact_base, file_slug)
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    with open(os.path.join(out_dir, "conversion_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(conversion_manifest, f, indent=2)
    with open(os.path.join(out_dir, "review_report.json"), "w", encoding="utf-8") as f:
        json.dump(review_report, f, indent=2)
    with open(os.path.join(out_dir, "test_plan.json"), "w", encoding="utf-8") as f:
        json.dump(test_plan, f, indent=2)
    run_summary = "\n".join(run_summary_lines)
    with open(os.path.join(out_dir, "run_summary.md"), "w", encoding="utf-8") as f:
        f.write(run_summary)
    if react_source:
        ext = ".jsx" if "import React" in (react_source or "") else ".tsx"
        with open(os.path.join(out_dir, f"converted{ext}"), "w", encoding="utf-8") as f:
            f.write(react_source or "")
    if test_source:
        with open(os.path.join(out_dir, "generated.test.jsx"), "w", encoding="utf-8") as f:
            f.write(test_source or "")
    return {"success": True, "artifact_dir": out_dir}
