---
name: paper-authoring
description: Rules for prose in a Seldon project's paper/ directory. Use when writing or editing paper prose, putting a research number, figure or citation into a section, or committing paper sections.
---

# Paper Authoring

Moved from `~/GitHub/CLAUDE.md` section 13 (SEL-191). The section number still resolves there to a pointer here.

If a project has a `paper/` directory and Seldon is active, these rules apply to all prose writing and editing.

**Never write literal research numbers.** Use `{{result:NAME:value}}` references. The build step resolves them from the Seldon graph. This prevents number drift between sections and across editing sessions.

**Read `paper/conventions.md` before writing any prose.** It defines terminology, formatting, structure, and voice rules. Violations create janitorial cleanup work that wastes human review time.

**QC before committing:**
- `seldon paper audit paper/sections/*.md` — checks prose quality (Tier 2) and style (Tier 3) against YAML config files in `paper/`
- `seldon paper build --no-render` — resolves references against the graph, runs structural integrity checks (Tier 1)
- `seldon paper build` — full pipeline through Quarto rendering

**Reference syntax:**
- `{{result:NAME:value}}` — verified result value from graph
- `{{result:NAME:units}}` — units
- `{{figure:NAME:path}}` — figure file path
- `{{cite:NAME:bibtex_key}}` — BibTeX key

**Config files:** `paper/paper_qc_config.yaml` (prose rules), `paper/paper_style_config.yaml` (banned words, clichés). Project-level CLAUDE.md should list available result names.
