# Filing from factory: on the Desktop path the brief embeds the project CLAUDE.md whole, and no go setting bounds it

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-19. **Author:** factory FAC-484 (the coordinator thread's opening is its last handoff and what changed since), step 2: "If a section cannot be bounded by configuration, do not work around it: say so in the RESULT and file it to seldon as a filing."
Governing: seldon SEL-253 (AD-021 ADDENDUM 01: every listing bounded, `go.listing_bounds`, `go.ceiling_chars`, `go.handoff_chars`), PRUNE-002 Part B (the Desktop path embeds both CLAUDE.md files; the Claude Code path embeds neither).

**Failure class:** unbounded_brief_listing (seldon's name; its remainder) | seen before: yes, factory FCT-25 2026-12-12 and seldon SEL-253 | cause: `seldon/commands/go.py` `assemble_go_context` appends `_read_project_claude_md(project_dir)` whole as "## Project Context" when the context path is embedded; `listing_bounds` reads no key for it | change: none in seldon from factory; factory shortened its own CLAUDE.md (FAC-484) | sfv: none

This reports what factory measured. It names no fix and does not design seldon's change.

## 1. What factory measured

- `docs/evidence/fac484/sections_before.md` and `sections_after.md` in factory: `assemble_go_context(brief=True,
  in_claude_code=False)` for factory, the MCP tool's path. Before FAC-484, 84,618 characters, of which "## Project
  Context" (factory's CLAUDE.md) was 32,601, the largest section. After factory set every `go.*` key and moved its
  coordinator sections 3 to 5 out of CLAUDE.md, 56,898, of which the Project Context is still 22,074.
- Every other section the brief prints is now bounded by a `go.*` key, or is the role contract or the handoff, which
  FAC-484 keeps whole. The Project Context is the one section whose size only the project's own file sets.
- On the Claude Code path the same file is loaded by the CLI and not embedded, so the cost is only a Desktop thread's.
- The same holds for any project with a long CLAUDE.md: hazbrief-mcp's was 17,718 characters in SEL-253's
  `docs/evidence/go_brief_bound/after.md`.

## 2. What factory does meanwhile

Factory keeps in its CLAUDE.md only what a coordinator thread reads before its first action, and moved the rest
behind a named pointer (`docs/coordinator/sections_3_to_5.md`). Factory's tests pin about a dozen passages of
"The coordinator" section 2 in CLAUDE.md, so factory does not shorten it further by moving text.
