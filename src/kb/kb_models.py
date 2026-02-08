"""Pydantic models for Knowledge Base and KB outputs."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class RuleWithConfidence(BaseModel):
    """Single rule/pattern with confidence score and source traceability."""

    rule: str
    confidence: float = Field(ge=0.0, le=1.0, description="0-1 confidence score")
    sources: List[str] = Field(default_factory=list, description="File paths or identifiers where rule was extracted")


class RepoOverview(BaseModel):
    """Top-level folder and file type counts; includes scan metadata for outputs."""

    top_folders: List[str] = Field(default_factory=list)
    counts_by_type: Dict[str, int] = Field(default_factory=dict)
    total_files: int = 0
    scan_version: str = "1.0"
    scan_timestamp: str = ""


class ExtJSFileEntry(BaseModel):
    """Single EXTJS file in inventory with functional signatures."""

    path: str
    stores: List[str] = Field(default_factory=list)
    proxies: List[str] = Field(default_factory=list)
    controllers: List[str] = Field(default_factory=list)
    views: List[str] = Field(default_factory=list)
    listeners: List[str] = Field(default_factory=list)
    grids: List[str] = Field(default_factory=list)
    forms: List[str] = Field(default_factory=list)
    plugins: List[str] = Field(default_factory=list)
    ajax_calls: List[str] = Field(default_factory=list)
    events: List[str] = Field(default_factory=list)
    handlers: List[str] = Field(default_factory=list)
    api_endpoints: List[str] = Field(default_factory=list)
    data_models: List[str] = Field(default_factory=list)
    raw_signatures: Dict[str, Any] = Field(default_factory=dict)


class ReactFileEntry(BaseModel):
    """Single React file in inventory with conventions."""

    path: str
    component_names: List[str] = Field(default_factory=list)
    hooks_used: List[str] = Field(default_factory=list)
    state_pattern: Optional[str] = None
    folder_convention: Optional[str] = None
    naming_convention: Optional[str] = None
    raw_conventions: Dict[str, Any] = Field(default_factory=dict)


class SharedConventions(BaseModel):
    """Naming, folder, coding standards inferred from repo; all rules have confidence and sources."""

    naming_rules: List[RuleWithConfidence] = Field(default_factory=list)
    folder_conventions: List[RuleWithConfidence] = Field(default_factory=list)
    coding_standards: List[RuleWithConfidence] = Field(default_factory=list)
    lint_patterns: List[RuleWithConfidence] = Field(default_factory=list)
    formatting: List[RuleWithConfidence] = Field(default_factory=list)
    error_handling: List[RuleWithConfidence] = Field(default_factory=list)
    raw: Dict[str, Any] = Field(default_factory=dict)


class ConversionRulesSeed(BaseModel):
    """Initial mapping rules from existing conversions; each mapping has confidence and sources."""

    react_path: str
    extjs_path_or_pattern: Optional[str] = None
    mapping_summary: Optional[str] = None
    component_mapping: Dict[str, str] = Field(default_factory=dict)
    store_mapping: Dict[str, str] = Field(default_factory=dict)
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)
    sources: List[str] = Field(default_factory=list)
    raw: Dict[str, Any] = Field(default_factory=dict)


class KnowledgeBase(BaseModel):
    """Full knowledge_base.json structure."""

    repo_overview: RepoOverview = Field(default_factory=RepoOverview)
    extjs_inventory: List[ExtJSFileEntry] = Field(default_factory=list)
    react_inventory: List[ReactFileEntry] = Field(default_factory=list)
    shared_conventions: SharedConventions = Field(default_factory=SharedConventions)
    conversion_rules_seed: List[ConversionRulesSeed] = Field(default_factory=list)


class StyleFingerprint(BaseModel):
    """React-only conventions summary; each pattern has confidence and sources."""

    folder_structure: List[RuleWithConfidence] = Field(default_factory=list)
    naming_rules: List[RuleWithConfidence] = Field(default_factory=list)
    hooks_patterns: List[RuleWithConfidence] = Field(default_factory=list)
    state_management: List[RuleWithConfidence] = Field(default_factory=list)
    component_conventions: List[RuleWithConfidence] = Field(default_factory=list)
    lint_format: List[RuleWithConfidence] = Field(default_factory=list)
    raw: Dict[str, Any] = Field(default_factory=dict)


class CatalogEntry(BaseModel):
    """Single catalog pattern with confidence and sources."""

    pattern: str
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)
    sources: List[str] = Field(default_factory=list)


class ExtJSPatternCatalog(BaseModel):
    """extjs_pattern_catalog.json — patterns extracted from EXTJS files; each with confidence and sources."""

    patterns: List[Dict[str, Any]] = Field(default_factory=list)
    stores: List[CatalogEntry] = Field(default_factory=list)
    controllers: List[CatalogEntry] = Field(default_factory=list)
    views: List[CatalogEntry] = Field(default_factory=list)
    listeners: List[CatalogEntry] = Field(default_factory=list)
    grids: List[CatalogEntry] = Field(default_factory=list)
    forms: List[CatalogEntry] = Field(default_factory=list)
    plugins: List[CatalogEntry] = Field(default_factory=list)
    ajax: List[CatalogEntry] = Field(default_factory=list)
    conflict_registry: List[Dict[str, Any]] = Field(default_factory=list, description="Conflicting patterns detected; confidence downgraded")


class ReactPatternCatalog(BaseModel):
    """react_pattern_catalog.json — patterns from React files; each with confidence and sources."""

    patterns: List[Dict[str, Any]] = Field(default_factory=list)
    components: List[CatalogEntry] = Field(default_factory=list)
    hooks: List[CatalogEntry] = Field(default_factory=list)
    state_patterns: List[CatalogEntry] = Field(default_factory=list)
