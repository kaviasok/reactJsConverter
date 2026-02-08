# Skill 03 — Conversion Memory Build

## Purpose

Build the **Conversion Memory** partition (exactly one of three) by learning EXTJS→React mapping rules and recurring patterns across EXTJS files: stores, controllers, listeners, grids, forms, plugins, Ajax. Feeds the Developer agent.

## Inputs

- **kb_output_base** (required): Path to KB; must contain `knowledge_base.json`, `extjs_pattern_catalog.json`, `react_pattern_catalog.json`.
- **conversion_rules_seed** (optional): From KB; initial mapping rules from existing conversions.
- **memory_backend** (required): DeepAgents interface; exactly one partition labeled "conversion".

## Hard Constraints (MUST FOLLOW)

- Exactly ONE partition for "Conversion Memory".
- Content MUST be derived from KB catalogs and conversion_rules_seed only.
- Store mapping rules: component, state/store, events/handlers, lifecycle, API/Ajax, and pattern-level mappings.

## Strictly Prohibited Actions

- Do NOT create extra memory partitions.
- Do NOT invent mappings not present in KB or existing conversions.
- Do NOT run LLM during this step (build from KB only).

## Allowed Actions

- Read KB JSON files; parse extjs and react pattern catalogs.
- Compute mapping rules (e.g. Ext.grid.Panel → React table/grid component pattern).
- Write to Conversion Memory partition; structure: store_mappings, controller_mappings, view_mappings, listener_mappings, ajax_mappings, plugin_mappings.

## Strategy / Procedure

1. Load `knowledge_base.json`; extract `extjs_inventory`, `conversion_rules_seed`.
2. Load `extjs_pattern_catalog.json` and `react_pattern_catalog.json`.
3. Build mapping tables: for each EXTJS construct type, list known React equivalents from conversion_rules_seed and catalogs.
4. Assemble Conversion Memory payload: store_mappings, controller_mappings, view_mappings, listener_mappings, ajax_mappings, plugin_mappings, unknowns_template.
5. Write to partition "conversion"; verify read-back.

## Output Requirements

- Return ONLY: success boolean, partition name "conversion", optional count of rules per category. No code.

## Edge Cases

- No conversion_rules_seed: use only pattern catalogs; document "no prior conversions" in memory metadata.
- New EXTJS construct with no catalog entry: add to unknowns_template for human review.

## Failure Modes & Recovery

- **Missing catalog files**: Fail step; re-run KB build.
- **Memory write failure**: Retry once; then fail and report.

## Acceptance Criteria

- [ ] Conversion Memory partition exists and is exactly one.
- [ ] Developer agent can query mapping rules for stores, controllers, views, listeners, Ajax, plugins.
- [ ] Unknowns are explicitly represented for human review.
