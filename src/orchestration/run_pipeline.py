"""Run full migration pipeline: KB first, then per-file convert/review/test/gate/artifacts."""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.config import FoundryClientConfig, LangSmithConfig, RuntimePolicy
from src.llm import FoundryClient, FoundryError
from src.agents import DeveloperAgent, ReviewerAgent, TesterAgent
from src.memory.in_memory_backend import InMemoryBackend
from src.memory import StyleMemory, ConversionMemory, EpisodicMemory
from . import steps


def run_pipeline(
    repo_root: str,
    dry_run: bool = False,
    single_file: Optional[str] = None,
    limit: Optional[int] = None,
    artifact_root: Optional[str] = None,
    run_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Execute workflow:
    1) repo_scan_and_kb_build
    2) build_memory_partitions
    3) select_extjs_targets
    4) For each target: convert_file_developer -> review_file_reviewer -> generate_tests_tester
       -> compile_lint_test_and_gate -> write_artifacts_and_summary
    KB build is never skipped, even for single-file.
    On LLM double-failure: exit with operator message (fail-fast).
    """
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    run_id = run_id or f"run_{timestamp}"
    _src_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    artifact_root = artifact_root or os.path.join(_src_root, "artifacts")
    artifact_base = os.path.join(artifact_root, timestamp)
    kb_output_base = os.path.join(artifact_base, "kb")
    Path(kb_output_base).mkdir(parents=True, exist_ok=True)
    policy = RuntimePolicy.default()

    result = {
        "run_id": run_id,
        "timestamp": timestamp,
        "dry_run": dry_run,
        "artifact_base": artifact_base,
        "kb_build_status": None,
        "memory_partitions_status": None,
        "selected_targets_count": 0,
        "file_results": [],
        "artifacts_output_path": artifact_base,
    }

    # Step 1: Repo scan and KB build (mandatory)
    try:
        step1 = steps.repo_scan_and_kb_build(
            repo_root=repo_root,
            output_base=kb_output_base,
            ignore_dirs=policy.ignore_dirs,
        )
        result["kb_build_status"] = "ok"
        result["kb_paths"] = step1.get("paths", {})
        kb = step1.get("kb")
        result["file_counts"] = kb.repo_overview.counts_by_type if kb else {}
    except Exception as e:
        result["kb_build_status"] = "failed"
        result["error"] = str(e)
        return result

    if dry_run:
        result["memory_partitions_status"] = "skipped (dry run)"
        result["selected_targets_count"] = 0
        _print_run_summary(result, policy)
        return result

    # Step 2: Build memory partitions
    backend = InMemoryBackend()
    try:
        step2 = steps.build_memory_partitions(kb_output_base=kb_output_base, run_id=run_id, backend=backend)
        result["memory_partitions_status"] = "ok"
    except Exception as e:
        result["memory_partitions_status"] = "failed"
        result["error"] = str(e)
        return result

    # Load style and conversion memory for agents
    style_mem = StyleMemory(backend)
    conv_mem = ConversionMemory(backend)
    style_memory = style_mem.read(run_id)
    conversion_memory = conv_mem.read(run_id)
    with open(os.path.join(kb_output_base, "kb_summary.md"), "r", encoding="utf-8") as f:
        kb_summary = f.read()

    # Step 3: Select targets
    step3 = steps.select_extjs_targets(
        kb_output_base=kb_output_base,
        limit=limit,
        single_file=single_file,
    )
    targets = step3.get("targets", [])
    result["selected_targets_count"] = len(targets)

    if not targets:
        _print_run_summary(result, policy)
        return result

    # LLM clients and agents (fail-fast on first LLM failure)
    try:
        config = FoundryClientConfig.from_env()
        config.validate()
    except Exception as e:
        result["error"] = f"Foundry config invalid: {e}"
        return result

    client = FoundryClient(config, policy=policy)
    dev_agent = DeveloperAgent(client)
    rev_agent = ReviewerAgent(client)
    test_agent = TesterAgent(client)

    succeeded = 0
    failed = 0
    needs_manual = 0
    episodic = EpisodicMemory(backend)

    for target in targets:
        file_slug = Path(target).stem + "_" + Path(target).parent.name.replace(os.sep, "_")
        if not file_slug.replace("_", "").isalnum():
            file_slug = "file_" + str(len(result["file_results"]))
        file_result = {"target": target, "file_slug": file_slug, "status": "pending", "gate_passed": False}
        try:
            # Step 4: Convert
            step4 = steps.convert_file_developer(
                extjs_file_path=target,
                repo_root=repo_root,
                style_memory=style_memory,
                conversion_memory=conversion_memory,
                kb_summary=kb_summary,
                developer_agent=dev_agent,
                known_patterns=[],
                unknown_patterns=[],
            )
            react_source = step4.get("react_source", "")
            conversion_manifest = step4.get("conversion_manifest", {})
            extjs_source = step4.get("extjs_source", "")
        except FoundryError as e:
            print(e.to_operator_message(), file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            file_result["status"] = "failed"
            file_result["error"] = str(e)
            result["file_results"].append(file_result)
            failed += 1
            continue

        try:
            # Step 5: Review
            style_fp_str = json.dumps(style_memory, indent=0)[:8000]
            step5 = steps.review_file_reviewer(
                extjs_source=extjs_source,
                react_source=react_source,
                conversion_manifest=conversion_manifest,
                style_fingerprint_str=style_fp_str,
                kb_summary=kb_summary,
                reviewer_agent=rev_agent,
            )
            review_report = step5.get("review_report", {})
        except FoundryError as e:
            print(e.to_operator_message(), file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            review_report = {"risk_score": 100, "recommended_action": "manual review"}

        try:
            # Step 6: Tests
            step6 = steps.generate_tests_tester(
                react_source=react_source,
                conversion_manifest=conversion_manifest,
                review_report=review_report,
                kb_summary=kb_summary,
                tester_agent=test_agent,
            )
            test_plan = step6.get("test_plan", {})
            test_source = step6.get("test_source")
        except FoundryError as e:
            print(e.to_operator_message(), file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            test_plan = {"smoke_tests": [], "interaction_tests": [], "render_assertions": [], "mocks_needed": [], "constraints_notes": ""}
            test_source = None

        # Step 7: Gate
        converted_path = None
        test_path = None
        gate_result = steps.compile_lint_test_and_gate(
            repo_root=repo_root,
            converted_file_path=converted_path,
            test_file_path=test_path,
            review_report=review_report,
            policy=policy,
        )
        file_result["gate_passed"] = gate_result.get("gate_passed", False)
        file_result["needs_manual"] = gate_result.get("needs_manual", False)
        if file_result["needs_manual"]:
            needs_manual += 1
        elif file_result["gate_passed"]:
            succeeded += 1
        else:
            failed += 1
        file_result["status"] = "needs_manual" if file_result["needs_manual"] else ("ok" if file_result["gate_passed"] else "failed")

        # Step 8: Write artifacts
        file_artifact_base = os.path.join(artifact_base, file_slug)
        run_summary_lines = [
            f"# Run summary: {file_slug}",
            f"Target: {target}",
            f"Status: {file_result['status']}",
            f"Gate passed: {file_result['gate_passed']}",
            f"Risk score: {review_report.get('risk_score', 'N/A')}",
            f"Risk level: {review_report.get('risk_level', 'N/A')}",
            f"Recommended action: {review_report.get('recommended_action', 'N/A')}",
        ]
        steps.write_artifacts_and_summary(
            artifact_base=artifact_base,
            file_slug=file_slug,
            conversion_manifest=conversion_manifest,
            review_report=review_report,
            test_plan=test_plan,
            run_summary_lines=run_summary_lines,
            react_source=react_source,
            test_source=test_source,
            gate_passed=file_result["gate_passed"],
        )
        # Feedback loop: on PASS update Conversion Memory with validated mappings; on FAIL record failure and lower confidence
        failure_pattern = None
        if file_result["gate_passed"]:
            conv_mem.append_validated_mappings(run_id, conversion_manifest, source_file=target)
        if file_result["needs_manual"]:
            failure_pattern = {
                "missing_handlers": review_report.get("missing_handlers", []),
                "risk_level": review_report.get("risk_level"),
                "blocker_justification": review_report.get("blocker_justification", ""),
                "risk_score": review_report.get("risk_score", 0),
            }
            # Lower confidence for related rules in Conversion Memory
            pattern_keys = set(review_report.get("missing_handlers", []))
            for k, v in (conversion_manifest.get("events_handlers_mapping") or {}).items():
                if isinstance(v, str):
                    pattern_keys.add(v)
                pattern_keys.add(str(k))
            for k in (conversion_manifest.get("state_store_mapping") or {}).keys():
                pattern_keys.add(str(k))
            conv_mem.lower_confidence_for_patterns(run_id, pattern_keys, delta=0.2)
        episodic.write_file_outcomes(
            run_id=run_id,
            file_slug=file_slug,
            status=file_result["status"],
            review_risk_score=review_report.get("risk_score", 0),
            test_plan_id=file_slug,
            resolution="needs manual intervention" if file_result["needs_manual"] else ("ok" if file_result["gate_passed"] else "failed"),
            failure_pattern=failure_pattern,
        )
        result["file_results"].append(file_result)

    episodic.write_run_summary(
        run_id=run_id,
        timestamp=timestamp,
        total_files=len(targets),
        succeeded=succeeded,
        failed=failed,
        needs_manual=needs_manual,
        artifact_path=artifact_base,
        metadata={"single_file": single_file, "limit": limit},
    )
    result["succeeded"] = succeeded
    result["failed"] = failed
    result["needs_manual"] = needs_manual
    _print_run_summary(result, policy)
    return result


def _print_run_summary(result: Dict[str, Any], policy: RuntimePolicy) -> None:
    print("\n--- Run summary ---")
    print(f"KB build status: {result.get('kb_build_status', 'N/A')}")
    if result.get("file_counts"):
        print(f"File counts: {result['file_counts']}")
    print(f"Memory partitions build status: {result.get('memory_partitions_status', 'N/A')}")
    print(f"Selected targets count: {result.get('selected_targets_count', 0)}")
    print(f"Artifacts output path: {result.get('artifacts_output_path', 'N/A')}")
    if not result.get("dry_run"):
        print(f"Succeeded: {result.get('succeeded', 0)}, Failed: {result.get('failed', 0)}, Needs manual: {result.get('needs_manual', 0)}")
    print("Fail-fast policy: 2 LLM attempts then STOP; no fallback models.")
    print("---\n")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="EXTJS-to-React migration pipeline")
    parser.add_argument("--repo", default=".", help="Repository root path")
    parser.add_argument("--dry-run", action="store_true", help="Scan + KB + memory build only, no conversion")
    parser.add_argument("--single-file", default=None, help="Convert only this EXTJS file (path)")
    parser.add_argument("--limit", type=int, default=None, help="Max number of files to convert")
    parser.add_argument("--artifact-root", default=None, help="Base directory for artifacts (default: src/artifacts)")
    args = parser.parse_args()
    repo_root = os.path.abspath(args.repo)
    run_pipeline(
        repo_root=repo_root,
        dry_run=args.dry_run,
        single_file=args.single_file,
        limit=args.limit,
        artifact_root=args.artifact_root,
    )
