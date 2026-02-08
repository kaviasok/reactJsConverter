"""Recursive repo scan and file classification (Skill 01)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Set

# Scan metadata version for KB/output compatibility
SCAN_VERSION = "1.0"

# EXTJS indicators in content
EXTJS_INDICATORS = (
    "Ext.",
    "Ext.define",
    "Ext.create",
    "Ext.data.Store",
    "Ext.grid",
    "Ext.form",
    "Ext.Controller",
    "Ext.app.Application",
    "Ext.Component",
    "Ext.panel",
    "Ext.tree",
    "Ext.window",
)

# React indicators
REACT_INDICATORS = (
    "import React",
    "from 'react'",
    'from "react"',
    "useState",
    "useEffect",
    "useCallback",
    "useMemo",
    "createElement",
    "jsx",
    "tsx",
)


@dataclass
class ClassifiedFile:
    """Single file with path, classification, and semantic tags."""

    path: str
    rel_path: str
    classification: str  # extjs | react | test | config | other
    extension: str
    # Semantic tags for EXTJS: controller, store, proxy, view, plugin
    extjs_tags: List[str] = field(default_factory=list)
    # Semantic tags for React: container|presentational, hooks usage, state_owner
    react_tags: List[str] = field(default_factory=list)


@dataclass
class ScanResult:
    """Result of repository scan; includes scan_version and scan_timestamp for outputs."""

    repo_root: str
    files: List[ClassifiedFile] = field(default_factory=list)
    counts_by_type: dict = field(default_factory=dict)
    top_folders: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    scan_version: str = SCAN_VERSION
    scan_timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))


class RepoScanner:
    """Walks repo recursively; classifies files; applies ignore rules."""

    def __init__(self, repo_root: str, ignore_dirs: List[str]) -> None:
        self.repo_root = os.path.abspath(repo_root)
        self.ignore_dirs = set(ignore_dirs)

    def scan(self, max_file_size: int = 2 * 1024 * 1024) -> ScanResult:
        """Scan repository; return ScanResult with classified files."""
        result = ScanResult(repo_root=self.repo_root)
        top_folders_set: Set[str] = set()

        if not os.path.isdir(self.repo_root):
            result.errors.append(f"repo_root is not a directory: {self.repo_root}")
            return result

        for dirpath, dirnames, filenames in os.walk(self.repo_root, topdown=True):
            # Skip ignored directories
            dirnames[:] = [d for d in dirnames if d not in self.ignore_dirs]
            rel_dir = os.path.relpath(dirpath, self.repo_root)
            if rel_dir != ".":
                parts = rel_dir.split(os.sep)
                if parts:
                    top_folders_set.add(parts[0])

            for fname in filenames:
                full_path = os.path.join(dirpath, fname)
                try:
                    if os.path.getsize(full_path) > max_file_size:
                        result.errors.append(f"Skip (size): {full_path}")
                        continue
                except OSError:
                    result.errors.append(f"Skip (stat): {full_path}")
                    continue

                rel_path = os.path.relpath(full_path, self.repo_root)
                ext = os.path.splitext(fname)[1].lower()
                content = self._read_safe(full_path) if ext in (".js", ".jsx", ".ts", ".tsx") else ""
                classification, extjs_tags, react_tags = self._classify_with_tags(full_path, rel_path, ext, content)
                result.files.append(
                    ClassifiedFile(
                        path=full_path,
                        rel_path=rel_path,
                        classification=classification,
                        extension=ext,
                        extjs_tags=extjs_tags,
                        react_tags=react_tags,
                    )
                )

        result.top_folders = sorted(top_folders_set)
        for f in result.files:
            result.counts_by_type[f.classification] = result.counts_by_type.get(f.classification, 0) + 1
        return result

    def _classify(self, full_path: str, rel_path: str, ext: str) -> str:
        """Legacy classify; delegates to _classify_with_tags and returns classification only."""
        classification, _, _ = self._classify_with_tags(
            full_path, rel_path, ext, self._read_safe(full_path) if ext in (".js", ".jsx", ".ts", ".tsx") else ""
        )
        return classification

    def _classify_with_tags(
        self, full_path: str, rel_path: str, ext: str, content: str
    ) -> tuple[str, List[str], List[str]]:
        """Classify file and return (classification, extjs_tags, react_tags) for semantic tagging."""
        extjs_tags: List[str] = []
        react_tags: List[str] = []

        # Config by path/name
        if any(
            part in rel_path
            for part in ("config", "webpack", "babel", "jest.config", "package.json", ".env", "tsconfig", "vite.config")
        ):
            return "config", extjs_tags, react_tags
        if "test" in rel_path or "spec" in rel_path or "__tests__" in rel_path or ext in (".test.js", ".test.jsx", ".test.ts", ".test.tsx", ".spec.js", ".spec.jsx"):
            return "test", extjs_tags, react_tags

        # By extension and content
        if ext in (".js", ".jsx", ".ts", ".tsx"):
            if content:
                has_extjs = any(x in content for x in EXTJS_INDICATORS)
                has_react = any(x in content for x in REACT_INDICATORS)
                if has_extjs and not has_react:
                    extjs_tags = self._tag_extjs(content)
                    return "extjs", extjs_tags, react_tags
                if has_react:
                    react_tags = self._tag_react(content)
                    return "react", extjs_tags, react_tags
                if has_extjs:
                    extjs_tags = self._tag_extjs(content)
                    return "extjs", extjs_tags, react_tags
            if ext in (".jsx", ".tsx"):
                return "react", extjs_tags, react_tags
            if ("src" in rel_path or "app" in rel_path) and ext in (".js", ".ts"):
                return "other", extjs_tags, react_tags
        return "other", extjs_tags, react_tags

    def _tag_extjs(self, content: str) -> List[str]:
        """Semantic tags: controller, store, proxy, view, plugin."""
        tags: List[str] = []
        if "Controller" in content or "controllers:" in content or "Ext.app.Application" in content:
            tags.append("controller")
        if "Store" in content or "Ext.data.Store" in content:
            tags.append("store")
        if "proxy" in content and ("type" in content or "url" in content):
            tags.append("proxy")
        if "View" in content or "Panel" in content or "Ext.panel" in content or "Ext.grid" in content or "Ext.form" in content:
            tags.append("view")
        if "plugins" in content or "ptype" in content or "Ext.plugin" in content:
            tags.append("plugin")
        return list(dict.fromkeys(tags))

    def _tag_react(self, content: str) -> List[str]:
        """Semantic tags: container|presentational, hooks usage, state_owner."""
        tags: List[str] = []
        # State owner: has useState/useReducer and passes props down
        has_state = "useState" in content or "useReducer" in content
        has_effects = "useEffect" in content
        passes_props = "props." in content or "children" in content
        if has_state or has_effects:
            tags.append("hooks_usage")
        if has_state and (passes_props or has_effects):
            tags.append("state_owner")
        # Heuristic: container fetches data or has context; presentational mostly props
        if "useEffect" in content and ("fetch" in content or "axios" in content or "api" in content.lower()):
            tags.append("container")
        elif not has_state and not has_effects and passes_props:
            tags.append("presentational")
        elif has_state:
            tags.append("container")
        return list(dict.fromkeys(tags))

    def _read_safe(self, path: str, limit: int = 8192) -> str:
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                return f.read(limit)
        except Exception:
            return ""
