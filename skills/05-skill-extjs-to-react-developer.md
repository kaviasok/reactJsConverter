# Skill 05 — EXTJS-to-React Developer Agent

## Purpose

Convert a single EXTJS file to ReactJS using Azure OpenAI Foundry GPT-5 Codex only, consuming the Knowledge Base and Style + Conversion memory. Produces React component(s) and a conversion_manifest.json mapping EXTJS constructs to React.

## Inputs

- **EXTJS_FILE_PATH**: Path to the EXTJS file to convert (relative to repo root or absolute).
- **EXTJS_SOURCE**: Full source code of the EXTJS file.
- **REACT_STYLE_FINGERPRINT**: Summary from Style Memory (folder structure, naming, hooks, state, conventions).
- **KB_SUMMARY**: Relevant portions of knowledge_base.json (repo_overview, react_inventory, shared_conventions).
- **CONVERSION_MEMORY_SUMMARY**: Mapping rules from Conversion Memory (stores, controllers, views, listeners, Ajax, plugins).
- **KNOWN_PATTERNS**: List of EXTJS patterns identified in the file (e.g. Ext.grid.Panel, Ext.data.Store).
- **UNKNOWN_PATTERNS**: List of constructs with no clear mapping; must appear in conversion_manifest "unknowns".

## Hard Constraints (MUST FOLLOW)

- Use ONLY GPT-5 Codex (Azure Foundry); no fallback models. Apply 2-attempt retry then fail (see Skill 10).
- Output MUST include: (1) React code block(s), (2) conversion_manifest structure (component, state/store, events/handlers, lifecycle, API/Ajax, unknowns, confidence per mapping).
- Preserve functional behavior; do not remove event handlers or API calls without mapping them.
- Follow repo style from REACT_STYLE_FINGERPRINT and KB_SUMMARY.

## Strictly Prohibited Actions

- Do NOT use any LLM other than GPT-5 Codex.
- Do NOT rewrite or remove EXTJS logic without an explicit React equivalent (or unknown).
- Do NOT output TypeScript if repo convention is JavaScript (or vice versa) unless KB says so.

## Allowed Actions

- Call Foundry client with structured prompt; parse response for code and JSON manifest.
- Map stores → state/hooks or context; controllers → handlers/hooks; views → components; listeners → event handlers; Ajax → fetch/axios.
- Set confidence (0–100) per mapping in manifest.
- List all unmapped or ambiguous constructs in "unknowns" for human review.

## Strategy / Procedure

1. Load EXTJS_SOURCE and classify KNOWN_PATTERNS vs UNKNOWN_PATTERNS.
2. Build prompt from template (see below) with all placeholders filled.
3. Invoke LLM (Skill 10: attempt 1; on failure attempt 2; then stop with operator message).
4. Parse response: extract code block(s) (e.g. ```jsx ... ```) and JSON block for conversion_manifest.
5. Validate manifest has required keys: component_mapping, state_store_mapping, events_handlers_mapping, lifecycle_mapping, api_ajax_mapping, unknowns, confidence.
6. Return React source and conversion_manifest (and raw response if needed for debugging).

## Output Requirements

- Return ONLY: React source code (string), conversion_manifest (dict/object), and optional parse_error if JSON/code extraction failed. No commentary in return payload.

## Edge Cases

- EXTJS stores/proxies: map to useState/useReducer or context + data-fetch hook; document in manifest.
- Controllers: map to custom hooks or handler functions; list in events_handlers_mapping.
- Grids/forms/plugins: use KB and Conversion Memory patterns; if no pattern, add to unknowns.
- Event bus / dynamic UI: map to context or event emitter pattern; document in manifest.

## Failure Modes & Recovery

- **LLM failure (both attempts)**: STOP program; emit operator message (step name, trace id, exception, HTTP status, checklist). Do not continue conversion.
- **Malformed response**: Retry once with "extract only JSON and code" instruction; if still invalid, mark file as needs_manual and write partial artifacts.

## Prompt Template (Placeholders)

```
You are converting an EXTJS file to React. Use ONLY the following context.

EXTJS file path: {EXTJS_FILE_PATH}

EXTJS source:
{EXTJS_SOURCE}

React style and repo conventions (MUST follow):
{REACT_STYLE_FINGERPRINT}

Knowledge base summary (conventions, existing React patterns):
{KB_SUMMARY}

Conversion mapping rules (EXTJS → React):
{CONVERSION_MEMORY_SUMMARY}

Known EXTJS patterns in this file: {KNOWN_PATTERNS}
Unknown or ambiguous patterns (must list in "unknowns"): {UNKNOWN_PATTERNS}

Output in two parts:
1. React component code in a fenced code block (language jsx or tsx as per repo).
2. A JSON object "conversion_manifest" with keys: component_mapping, state_store_mapping, events_handlers_mapping, lifecycle_mapping, api_ajax_mapping, unknowns (array), and confidence (object with per-mapping confidence 0-100).
```

## Response Contract

- LLM MUST return exactly one code block (React component) and one JSON block (conversion_manifest).
- If LLM returns multiple files, use first component block and merge manifest or take first manifest.
- Confidence MUST be number 0–100 per mapping category or per item.

## Acceptance Criteria

- [ ] React output compiles in repo (to be verified in compile_lint_test step).
- [ ] conversion_manifest.json includes all required keys and unknowns list.
- [ ] No EXTJS API calls remain in React code unless wrapped in adapter.
- [ ] Style matches REACT_STYLE_FINGERPRINT and shared_conventions.
