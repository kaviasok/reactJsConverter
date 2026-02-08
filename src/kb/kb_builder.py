"""Extract rules and patterns from scan result; build KnowledgeBase and catalogs.
   Implements majority-based pattern convergence and conflict registry with confidence downgrade."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Tuple

from .kb_models import (
    CatalogEntry,
    ConversionRulesSeed,
    ExtJSFileEntry,
    ExtJSPatternCatalog,
    KnowledgeBase,
    ReactFileEntry,
    ReactPatternCatalog,
    RepoOverview,
    RuleWithConfidence,
    SharedConventions,
    StyleFingerprint,
)
from .repo_scanner import ClassifiedFile, ScanResult


class KBBuilder:
    """Build KB and catalogs from ScanResult and file contents."""

    def __init__(self, scan_result: ScanResult, repo_root: str) -> None:
        self.scan_result = scan_result
        self.repo_root = repo_root

    def build(self) -> tuple[KnowledgeBase, StyleFingerprint, ExtJSPatternCatalog, ReactPatternCatalog]:
        """Build full KB, style fingerprint, and pattern catalogs."""
        overview = self._build_overview()
        extjs_inventory = self._build_extjs_inventory()
        react_inventory = self._build_react_inventory()
        shared = self._build_shared_conventions(react_inventory, extjs_inventory)
        conversion_seed = self._build_conversion_rules_seed(extjs_inventory, react_inventory)
        kb = KnowledgeBase(
            repo_overview=overview,
            extjs_inventory=extjs_inventory,
            react_inventory=react_inventory,
            shared_conventions=shared,
            conversion_rules_seed=conversion_seed,
        )
        style_fp = self._build_style_fingerprint(react_inventory, shared)
        extjs_catalog = self._build_extjs_catalog(extjs_inventory)
        react_catalog = self._build_react_catalog(react_inventory)
        return kb, style_fp, extjs_catalog, react_catalog

    def _build_overview(self) -> RepoOverview:
        return RepoOverview(
            top_folders=self.scan_result.top_folders,
            counts_by_type=dict(self.scan_result.counts_by_type),
            total_files=len(self.scan_result.files),
            scan_version=getattr(self.scan_result, "scan_version", "1.0"),
            scan_timestamp=getattr(self.scan_result, "scan_timestamp", ""),
        )

    def _build_extjs_inventory(self) -> List[ExtJSFileEntry]:
        out: List[ExtJSFileEntry] = []
        for f in self.scan_result.files:
            if f.classification != "extjs":
                continue
            content = self._read_file(f.path)
            entry = self._extract_extjs_signatures(f.rel_path, content)
            out.append(entry)
        return out

    def _build_react_inventory(self) -> List[ReactFileEntry]:
        out: List[ReactFileEntry] = []
        for f in self.scan_result.files:
            if f.classification != "react":
                continue
            content = self._read_file(f.path)
            entry = self._extract_react_conventions(f.rel_path, content)
            out.append(entry)
        return out

    def _build_shared_conventions(
        self, react_inventory: List[ReactFileEntry], extjs_inventory: List[ExtJSFileEntry]
    ) -> SharedConventions:
        # Majority-based convergence: count occurrences, use majority pattern with confidence by frequency
        naming_count: Counter = Counter()
        folder_count: Counter = Counter()
        naming_sources: Dict[str, List[str]] = {}
        folder_sources: Dict[str, List[str]] = {}
        for r in react_inventory:
            if r.naming_convention:
                naming_count[r.naming_convention] += 1
                naming_sources.setdefault(r.naming_convention, []).append(r.path)
            if r.folder_convention:
                folder_count[r.folder_convention] += 1
                folder_sources.setdefault(r.folder_convention, []).append(r.path)
        total_n = max(len(react_inventory), 1)
        naming_rules = [
            RuleWithConfidence(rule=k, confidence=min(1.0, 0.5 + 0.5 * (v / total_n)), sources=naming_sources.get(k, [])[:5])
            for k, v in naming_count.most_common(20)
        ]
        folder_rules = [
            RuleWithConfidence(rule=k, confidence=min(1.0, 0.5 + 0.5 * (v / total_n)), sources=folder_sources.get(k, [])[:5])
            for k, v in folder_count.most_common(20)
        ]
        coding = [RuleWithConfidence(rule="ESLint", confidence=0.8, sources=[]), RuleWithConfidence(rule="Prettier", confidence=0.8, sources=[])]
        return SharedConventions(
            naming_rules=naming_rules,
            folder_conventions=folder_rules,
            coding_standards=coding,
            lint_patterns=[],
            formatting=[],
            error_handling=[],
        )

    def _build_conversion_rules_seed(
        self, extjs_inventory: List[ExtJSFileEntry], react_inventory: List[ReactFileEntry]
    ) -> List[ConversionRulesSeed]:
        seeds: List[ConversionRulesSeed] = []
        for r in react_inventory:
            base = Path(r.path).stem
            for e in extjs_inventory:
                if Path(e.path).stem == base or base in e.path:
                    seeds.append(
                        ConversionRulesSeed(
                            react_path=r.path,
                            extjs_path_or_pattern=e.path,
                            mapping_summary=f"React {r.path} <-> EXTJS {e.path}",
                            confidence=0.8,
                            sources=[r.path, e.path],
                        )
                    )
                    break
        return seeds[:50]

    def _build_style_fingerprint(
        self, react_inventory: List[ReactFileEntry], shared: SharedConventions
    ) -> StyleFingerprint:
        hooks_count: Counter = Counter()
        state_count: Counter = Counter()
        comp_count: Counter = Counter()
        hooks_src: Dict[str, List[str]] = {}
        state_src: Dict[str, List[str]] = {}
        comp_src: Dict[str, List[str]] = {}
        for r in react_inventory:
            for h in r.hooks_used:
                hooks_count[h] += 1
                hooks_src.setdefault(h, []).append(r.path)
            if r.state_pattern:
                state_count[r.state_pattern] += 1
                state_src.setdefault(r.state_pattern, []).append(r.path)
            for c in r.component_names:
                comp_count[c] += 1
                comp_src.setdefault(c, []).append(r.path)
        n = max(len(react_inventory), 1)
        hooks_rules = [
            RuleWithConfidence(rule=k, confidence=min(1.0, 0.5 + 0.5 * (v / n)), sources=hooks_src.get(k, [])[:5])
            for k, v in hooks_count.most_common(30)
        ]
        state_rules = [
            RuleWithConfidence(rule=k, confidence=min(1.0, 0.5 + 0.5 * (v / n)), sources=state_src.get(k, [])[:5])
            for k, v in state_count.most_common(20)
        ]
        comp_rules = [
            RuleWithConfidence(rule=k, confidence=min(1.0, 0.5 + 0.5 * (v / n)), sources=comp_src.get(k, [])[:5])
            for k, v in comp_count.most_common(20)
        ]
        return StyleFingerprint(
            folder_structure=shared.folder_conventions,
            naming_rules=shared.naming_rules,
            hooks_patterns=hooks_rules,
            state_management=state_rules,
            component_conventions=comp_rules,
            lint_format=shared.lint_patterns + shared.formatting,
        )

    def _build_extjs_catalog(self, inventory: List[ExtJSFileEntry]) -> ExtJSPatternCatalog:
        # Collect with sources for each pattern
        def collect_with_sources(key: str) -> Tuple[List[CatalogEntry], List[Dict[str, Any]]]:
            count: Counter = Counter()
            sources: Dict[str, List[str]] = {}
            for e in inventory:
                items = getattr(e, key, None) or []
                if isinstance(items, list):
                    for it in items:
                        if isinstance(it, str):
                            count[it] += 1
                            sources.setdefault(it, []).append(e.path)
            entries = [
                CatalogEntry(pattern=k, confidence=0.8, sources=sources.get(k, [])[:5])
                for k, _ in count.most_common(50)
            ]
            return entries, []

        stores_entries, _ = collect_with_sources("stores")
        controllers_entries, _ = collect_with_sources("controllers")
        views_entries, _ = collect_with_sources("views")
        listeners_entries, _ = collect_with_sources("listeners")
        grids_entries, _ = collect_with_sources("grids")
        forms_entries, _ = collect_with_sources("forms")
        plugins_entries, _ = collect_with_sources("plugins")
        ajax_entries, _ = collect_with_sources("ajax_calls")

        # Majority-based convergence and conflict detection: same pattern from different sources -> downgrade
        all_entries = stores_entries + controllers_entries + views_entries
        conflict_registry: List[Dict[str, Any]] = []
        conflicting_patterns: set = set()
        pattern_to_entries: Dict[str, List[CatalogEntry]] = {}
        for ent in all_entries:
            pattern_to_entries.setdefault(ent.pattern, []).append(ent)
        for pattern, entries in pattern_to_entries.items():
            if len(entries) > 1 and len({tuple(e.sources) for e in entries}) > 1:
                conflict_registry.append({"pattern": pattern, "occurrences": len(entries), "reason": "multiple_sources"})
                conflicting_patterns.add(pattern)

        def downgrade(l: List[CatalogEntry]) -> List[CatalogEntry]:
            return [
                CatalogEntry(pattern=e.pattern, confidence=max(0.0, e.confidence - 0.2), sources=e.sources)
                if e.pattern in conflicting_patterns else e
                for e in l
            ]

        return ExtJSPatternCatalog(
            stores=downgrade(stores_entries),
            controllers=downgrade(controllers_entries),
            views=downgrade(views_entries),
            listeners=downgrade(listeners_entries),
            grids=downgrade(grids_entries),
            forms=downgrade(forms_entries),
            plugins=downgrade(plugins_entries),
            ajax=downgrade(ajax_entries),
            patterns=[],
            conflict_registry=conflict_registry,
        )

    def _build_react_catalog(self, inventory: List[ReactFileEntry]) -> ReactPatternCatalog:
        comp_count: Counter = Counter()
        hooks_count: Counter = Counter()
        state_count: Counter = Counter()
        comp_src: Dict[str, List[str]] = {}
        hooks_src: Dict[str, List[str]] = {}
        state_src: Dict[str, List[str]] = {}
        for r in inventory:
            for c in r.component_names:
                comp_count[c] += 1
                comp_src.setdefault(c, []).append(r.path)
            for h in r.hooks_used:
                hooks_count[h] += 1
                hooks_src.setdefault(h, []).append(r.path)
            if r.state_pattern:
                state_count[r.state_pattern] += 1
                state_src.setdefault(r.state_pattern, []).append(r.path)
        n = max(len(inventory), 1)
        components = [
            CatalogEntry(pattern=k, confidence=min(1.0, 0.5 + 0.5 * (v / n)), sources=comp_src.get(k, [])[:5])
            for k, v in comp_count.most_common(50)
        ]
        hooks = [
            CatalogEntry(pattern=k, confidence=min(1.0, 0.5 + 0.5 * (v / n)), sources=hooks_src.get(k, [])[:5])
            for k, v in hooks_count.most_common(50)
        ]
        state_patterns = [
            CatalogEntry(pattern=k, confidence=min(1.0, 0.5 + 0.5 * (v / n)), sources=state_src.get(k, [])[:5])
            for k, v in state_count.most_common(30)
        ]
        return ReactPatternCatalog(
            components=components,
            hooks=hooks,
            state_patterns=state_patterns,
            patterns=[],
        )

    def _read_file(self, path: str, limit: int = 256 * 1024) -> str:
        full = path if path.startswith("/") else str(Path(self.repo_root) / path)
        try:
            with open(full, "r", encoding="utf-8", errors="ignore") as f:
                return f.read(limit)
        except Exception:
            return ""

    def _extract_extjs_signatures(self, rel_path: str, content: str) -> ExtJSFileEntry:
        stores = re.findall(r"Ext\.define\s*\(\s*['\"]([^'\"]+)['\"].*?(?:Store|store)", content)
        stores += re.findall(r"Ext\.create\s*\(\s*['\"]Ext\.data\.Store", content)
        proxies = re.findall(r"proxy\s*:\s*\{[^}]*type\s*:\s*['\"]([^'\"]+)['\"]", content)
        controllers = re.findall(r"Ext\.define\s*\(\s*['\"]([^'\"]+)['\"].*?Controller", content)
        controllers += re.findall(r"controllers\s*:\s*\[([^\]]+)\]", content)
        views = re.findall(r"Ext\.define\s*\(\s*['\"]([^'\"]+)['\"].*?(?:View|Panel)", content)
        listeners = re.findall(r"listeners\s*:\s*\{([^}]+)\}", content)
        grids = re.findall(r"Ext\.(?:grid\.|create\s*\(\s*['\"]Ext\.grid)", content)
        forms = re.findall(r"Ext\.(?:form\.|create\s*\(\s*['\"]Ext\.form)", content)
        plugins = re.findall(r"plugins\s*:\s*\[([^\]]+)\]", content)
        ajax = re.findall(r"Ext\.(?:Ajax\.request|request)", content)
        ajax += re.findall(r"url\s*:\s*['\"]([^'\"]+)['\"]", content)
        events = re.findall(r"(?:click|handler|listener)\s*:\s*['\"]?(\w+)['\"]?", content)
        return ExtJSFileEntry(
            path=rel_path,
            stores=list(dict.fromkeys(stores))[:30],
            proxies=list(dict.fromkeys(proxies))[:20],
            controllers=list(dict.fromkeys(controllers))[:20],
            views=list(dict.fromkeys(views))[:30],
            listeners=list(dict.fromkeys(listeners))[:20],
            grids=list(dict.fromkeys(grids))[:20],
            forms=list(dict.fromkeys(forms))[:20],
            plugins=list(dict.fromkeys(plugins))[:20],
            ajax_calls=list(dict.fromkeys(ajax))[:30],
            events=list(dict.fromkeys(events))[:30],
            handlers=[],
            api_endpoints=[],
            data_models=[],
            raw_signatures={},
        )

    def _extract_react_conventions(self, rel_path: str, content: str) -> ReactFileEntry:
        comp = re.findall(r"(?:export\s+)?(?:default\s+)?(?:function|const)\s+([A-Z][a-zA-Z0-9]*)\s*(?:\(|\{)", content)
        comp += re.findall(r"export\s+default\s+([A-Z][a-zA-Z0-9]+)", content)
        hooks = re.findall(r"(use[A-Z][a-zA-Z0-9]*)", content)
        state = "useState" in content and "useState" or ("useReducer" in content and "useReducer") or None
        folder = str(Path(rel_path).parent)
        return ReactFileEntry(
            path=rel_path,
            component_names=list(dict.fromkeys(comp))[:20],
            hooks_used=list(dict.fromkeys(hooks))[:20],
            state_pattern=state,
            folder_convention=folder,
            naming_convention=Path(rel_path).stem,
            raw_conventions={},
        )
