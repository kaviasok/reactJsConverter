"""LangGraph orchestration — workflow steps in order."""

from __future__ import annotations

from typing import Any, Dict, TypedDict

try:
    from langgraph.graph import StateGraph, END, START
    LANGGRAPH_AVAILABLE = True
except ImportError:
    LANGGRAPH_AVAILABLE = False


class GraphState(TypedDict, total=False):
    repo_root: str
    output_base: str
    kb_output_base: str
    artifact_base: str
    run_id: str
    ignore_dirs: list
    dry_run: bool
    single_file: str
    limit: int
    # After scan
    scan_and_kb: dict
    # After memory
    memory_backend: Any
    # After select
    targets: list
    target_index: int
    # Per-file
    current_target: str
    current_react_source: str
    current_manifest: dict
    current_review_report: dict
    current_test_plan: dict
    current_test_source: str
    gate_result: dict
    # Accumulated
    file_results: list
    style_memory: dict
    conversion_memory: dict
    kb_summary: str


def create_graph(
    run_scan_and_kb: Any,
    run_build_memory: Any,
    run_select_targets: Any,
    run_convert: Any,
    run_review: Any,
    run_tests: Any,
    run_gate: Any,
    run_write_artifacts: Any,
) -> Any:
    """Build LangGraph with steps: repo_scan_and_kb_build -> build_memory_partitions -> select_extjs_targets -> (convert -> review -> generate_tests -> compile_lint_test_and_gate -> write_artifacts)* -> END."""
    if not LANGGRAPH_AVAILABLE:
        return None

    graph = StateGraph(GraphState)

    graph.add_node("repo_scan_and_kb_build", run_scan_and_kb)
    graph.add_node("build_memory_partitions", run_build_memory)
    graph.add_node("select_extjs_targets", run_select_targets)
    graph.add_node("convert_file_developer", run_convert)
    graph.add_node("review_file_reviewer", run_review)
    graph.add_node("generate_tests_tester", run_tests)
    graph.add_node("compile_lint_test_and_gate", run_gate)
    graph.add_node("write_artifacts_and_summary", run_write_artifacts)

    graph.add_edge(START, "repo_scan_and_kb_build")
    graph.add_edge("repo_scan_and_kb_build", "build_memory_partitions")
    graph.add_edge("build_memory_partitions", "select_extjs_targets")
    graph.add_edge("select_extjs_targets", "convert_file_developer")
    graph.add_edge("convert_file_developer", "review_file_reviewer")
    graph.add_edge("review_file_reviewer", "generate_tests_tester")
    graph.add_edge("generate_tests_tester", "compile_lint_test_and_gate")
    graph.add_edge("compile_lint_test_and_gate", "write_artifacts_and_summary")
    graph.add_edge("write_artifacts_and_summary", END)

    return graph.compile()
