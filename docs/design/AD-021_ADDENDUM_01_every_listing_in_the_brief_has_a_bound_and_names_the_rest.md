# AD-021 ADDENDUM 01: every listing in the brief has a bound and names the rest

**Date:** 2026-12-14. **Written by:** SEL-253 (`cc_tasks/2026-12-14_SEL-253_filing_8e66065e_is_answered_every_listing_in_seldon_go_has_a_bound_and_names_the_rest.md`, task 182402f1).
**Answers:** factory's filing `8e66065e` (`cc_tasks/2026-12-12_filing_from_factory_seldon_go_brief_returns_170000_to_295000_characters_and_a_desktop_thread_cannot_read_it.md`).
**Amends:** AD-021 (session continuity fidelity). The brief is how a session starts, so its size is part of that
fidelity. This addendum adds one ruling, AD-021-R1.

## 1. Evidence

On 2026-12-14, `assemble_go_context(brief=True)` on the MCP tool's path measured 371,285 characters for factory,
251,439 for squiddy and 177,248 for seldon, and five of the nine portfolio repositories were over 100,000
(`docs/evidence/go_brief_bound/before.md`). No listing had a bound. Factory's last dispatch per task was 907 rows
(148,028 characters). Squiddy's incomplete provenance was 560 rows (134,227). Every brief carried the 21,088-character
command reference. `brief` removed only the system CLAUDE.md. A Desktop thread on factory had its result refused as
too large and worked from about 5% of it (the filing). Below the refusal, every thread opening paid for the whole of
it. The answers to the filing's questions 1 to 4 are in `docs/evidence/go_brief_bound/answers.md`.

## 2. Prior art followed

- Anthropic, "Writing effective tools for agents" (2025-09-11). A tool's response needs a sensible default size,
  with pagination, filtering and truncation, and a truncated result tells the agent how to get the rest. Claude Code
  restricts a tool response to 25,000 tokens by default. Followed: each listing has a count cap; a cut listing ends
  with the command that returns the rest; `--listing` pages with `--offset`/`--limit`; the ceiling is 25,000 tokens.
- Anthropic, "Effective context engineering for AI agents" (2025; held,
  `docs/evidence/sel191/sources/anthropic_effective_context_engineering.txt`). Load lightweight identifiers up front
  and the detail just in time. Followed: the brief keeps the rows a thread acts on and names the one command for
  each listing's detail. It does not load every row.
- hazbrief-mcp's `response_format` (concise by default) is this portfolio's own use of the first.
- `docs/design/DN-session-continuity-graph-backed-handoffs.md` (2026-04-08, Proposed, never built) proposed a layered
  bootstrap of 600 to 1,300 tokens with deep context on request. This addendum does not build its layers or its
  compressed handoff. It bounds what the brief prints today. The DN's levels remain the context manager's question.
- Departed from: MemGPT-style paging of the context itself (arXiv 2310.08560). It belongs to the context manager
  (factory `c63898fe`, `59574dfc`), not to the brief's assembler.

## 3. The rule

- **AD-021-R1. Every listing `seldon go` prints is cut at a bound read from the project's seldon.yaml `go.listing_bounds` (each key a positive integer; a project with no `go:` block gets `seldon.commands.go.DEFAULT_LISTING_BOUNDS`), keeps the most urgent rows first (blocked or failed before completed, then newest), and when cut ends with one line `N more: seldon go --listing <key>` naming the command, and the MCP call, that returns every row, pageable by `--offset` and `--limit`; a brief prints one line naming `seldon go --listing commands` in place of the command reference; the handoff is cut at a line past `go.handoff_chars` with a line naming its file and `seldon go --listing handoff`; and a brief over `go.ceiling_chars` says so on its second line, naming its largest sections.**
  The listings and their keys are: `handoff_reconciliation`, `open_tasks`, `next_ready`, `chains` (with
  `chain_lines` bounding the lines of one chain, because a chain is a whole component), `waits_on_other_projects`,
  `stale_artifacts`, `incomplete_provenance`, `open_issues`, `prior_art_notes`, `prior_art_unanswered`,
  `last_pass_refusals`, `last_dispatch`, `blocked_by_dispatcher` and `open_huddles`. A value that is not a positive
  integer, or a key that names no listing, is said on the brief's second line and the default is used. `seldon go`
  never fails to render. The bound applies with or without `brief`, in the text and the JSON forms. `--listing`
  prints unbounded, and reads without naming a handoff, so it commits nothing.
  Code: `seldon/commands/go.py` `ListingBounds`, `listing_bounds`, `listing_text`, `DEFAULT_LISTING_BOUNDS`,
  `DEFAULT_CEILING_CHARS`, `DEFAULT_HANDOFF_CHARS`; `seldon/mcp_server.py` `seldon_go(listing, listing_offset,
  listing_limit)`; tests `tests/test_go_brief_listings_are_bounded.py`.

## 4. The config keys and their values

In seldon's `seldon.yaml` `go:`, the same values as the code's defaults:

| Key | Value | Basis |
|---|---|---|
| `listing_bounds.*` | 10 to 30 rows each (see the file) | a row is 60 to 170 characters; together the listings stay near 25,000 characters |
| `listing_bounds.chain_lines` | 12 | hazbrief-mcp's ten largest chains printed 27,119 characters with only `chains` bounded (`after_listings_only.md`) |
| `ceiling_chars` | 100,000 | 25,000 tokens at four characters a token (Claude Code's default tool-response limit) |
| `handoff_chars` | 30,000 | with only the listings bounded, factory was 127,221, 59,525 of it its handoff; the ceiling less its CLAUDE.md (32,455), the role contract (4,336) and its bounded state (about 31,000) leaves about 32,000 |

The defaults live in code as named constants, and the project's config overrides them. The task said "read from
config, never a literal in code". This keeps the config as the place a value is set, and departs from the task in one
respect: a repository that declares no `go:` block still gets a bound. Factory's brief, the one the filing measured, is
bounded without factory editing its config, as `event_store.lock_wait_s` has its default.

Measured after (`docs/evidence/go_brief_bound/after.md`): every repository is under the ceiling. Factory 95,340,
seldon 75,150, hazbrief-mcp 55,041, ai-readiness-kg 54,818, squiddy 47,813, arnold 47,397, critical-thinking-ai
25,843, icsp_notebook 25,711, aacps-ai-policy 13,727. Factory's largest parts are now its handoff (cut at 30,000) and
its CLAUDE.md (32,455). The project CLAUDE.md is not cut: it is the project's own instructions, and a thread working
without part of them is the drift the filing describes. If it grows past the ceiling's room, the size line says so
on every brief.

## 5. The decision on the filing's question 5

**Kept.** The filer decided (OODA-427) that the listing defect is fixed now, apart from the context manager (factory
`c63898fe`, `59574dfc`). This session keeps that decision. A bound is config and reversible. It changes how much of
each listing the brief carries. It does not change what a thread needs or how a context manager would choose it. If
the context manager later assembles the brief another way, it can set the bounds high or drop them in one edit, and
`--listing` stays useful to it as a per-section reader. Waiting would have left five repositories' briefs over one
tool result, and every thread opening below that paying for all of it, for as long as the context manager takes. The
operator neither agreed nor disagreed that the two can be separated; that is recorded here, not asked again.
