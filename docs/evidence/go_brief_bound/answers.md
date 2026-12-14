# SEL-253: answers to filing 8e66065e (factory, FCT-25)

The filing: `cc_tasks/2026-12-12_filing_from_factory_seldon_go_brief_returns_170000_to_295000_characters_and_a_desktop_thread_cannot_read_it.md`.
Measurements: `before.md` and `after.md` in this directory, taken back to back on 2026-12-14 by `measure.py`
(`assemble_go_context(brief=True, in_claude_code=False)`, the MCP tool's path); `before.md` ran the code at
`5ab14e93`. The history estimate is in `history.md`, written by `history.py`.

## 1. What `--brief` left out, read from the code

At `5ab14e93`, `seldon/commands/go.py` `assemble_go_context`:

- `brief=True` changed one thing. On the embedded path (not a Claude Code session, the path the MCP tool takes), it
  skipped section 2, "## Engineering Standards" (the system `~/GitHub/CLAUDE.md`): `if not brief:` at line 1272.
  Nothing else read `brief`. `assemble_go_context_as_dict` was the same (`system_standards` None when brief).
- On the Claude Code path (`CLAUDECODE=1`) neither CLAUDE.md is embedded with or without `brief` (PRUNE-002), so
  there `brief` changed nothing.
- Everything else was printed whole whether or not `brief` was set: the role contract (4,336 characters), the
  project CLAUDE.md, the latest handoff, its reconciliation, the project state, the prior-art backlog, the
  dispatcher section, agent roles and the command reference (21,088 characters in `before.md`, the same in every repository).
- No listing had a bound: open tasks (line 434), next ready (396), chains (404), waits on other projects (416), stale
  artifacts (446), incomplete provenance (460), open issues (483), the prior-art backlog (769, 787), the last pass's
  refusals (1118), last dispatch per task (1148), blocked by the dispatcher (1162), open huddles (996) and the handoff
  reconciliation (354) each printed every row.
- The MCP tool's description of `brief` (`seldon/mcp_server.py`): "If True, skip system CLAUDE.md for a shorter
  response". It named no bound, because there was none.

The filing's account (its Failure class line) is right on every point.

After SEL-253: `brief` also prints one line in place of the command reference, which `seldon go --listing commands`
prints. Every listing is bounded with or without `brief`. The handoff is cut at `go.handoff_chars`. The tool
description says all three (AD-021 ADDENDUM 01).

## 2. Was the April layered design accepted or built?

Neither. `docs/design/DN-session-continuity-graph-backed-handoffs.md` (2026-04-08) has one commit, `7dd54ce3`
(2026-04-18, "chore: commit accumulated docs ..."), and still says **Status:** Proposed. No decision record cites it:
`docs/decisions/` has no file naming it, and the only other files that name it are `docs/design/AD-036_baseline.txt`
(a list of files) and the two task files of this filing. Its mechanism was never built: no `SessionHandoff` node
type, no "compressed handoff" and no L0 to L3 levels exist anywhere under `seldon/` (`grep -rl SessionHandoff
seldon/` finds nothing).

What changed in `go.py` after it (`git log -- seldon/commands/go.py`, 2026-04-19 on) only added to the brief. The
audit pipeline (`5828ad2d`); precedence and chains (`ca454883`, AD-029); the dispatcher section and its last dispatch
per task (`4c348616`, `65a08748`, `977d3f2a`); stations and huddles (`671f4224`); `Moving:` (`f23b4d2f`); the
generated command reference (`e10e262b`, PRUNE-002, which also stopped embedding both CLAUDE.md files in a Claude
Code session, the one cut); waits on other projects (`39de6ad1`); the register and own-graph notices (`e22e6df4`,
`835a510f`); the gate lines (`c04abccb`, `dec79955`); the store-lock notice (`9be6f83e`, `ac2d071c`); the prior-art
backlog (`5f157984`); and handoff recall (`063aaccb`). No commit before this task bounded a listing.

## 3. The brief's size over time

No brief's size was ever recorded, so this is an ESTIMATE, from each repository's event log (`history.md`, method in
`history.py`'s docstring). The one listing that grew in every dispatching repository is last dispatch per task: one
row per task the dispatcher ever finished. Its rows on any date are counted from the log, at today's row size. Two
estimates bracket the rest of the brief. The high one holds every other part at today's size, which dates a crossing
early. The low one keeps only the role contract, the command reference and the project CLAUDE.md, which dates it late.
The ceiling is 100,000 characters: 25,000 tokens at four characters a token, Claude Code's default tool-response limit
(Anthropic, "Writing effective tools for agents", 2025-09-11).

| Repository | Brief today (before) | First dispatch finish | Over 100,000: high estimate | Over 100,000: low estimate |
|---|---|---|---|---|
| factory | 371,285 | 2026-11-01 | from its first dispatch | 2026-11-30 |
| squiddy | 251,439 | 2026-10-13 | from its first dispatch | not by dispatch rows alone |
| seldon | 177,248 | 2026-10-14 | from its first dispatch | not by dispatch rows alone |
| hazbrief-mcp | 137,582 | 2026-10-29 | from its first dispatch | not by dispatch rows alone |
| ai-readiness-kg | 103,443 | 2026-09-16 | 2026-10-10 | not by dispatch rows alone |
| critical-thinking-ai | 88,021 | 2026-11-26 | not crossed | not crossed |
| arnold | 74,743 | none | not crossed | not crossed |
| icsp_notebook | 58,015 | 2026-12-13 | not crossed | not crossed |
| aacps-ai-policy | 34,601 | 2026-11-27 | not crossed | not crossed |

Read with care. "From its first dispatch" under the high estimate means the rest of today's brief is already over the
ceiling (squiddy's 560 incomplete-provenance rows, 134,227 characters), so the log cannot say when that repository
crossed. It crossed when those other listings grew, and no record of their growth was kept. The record supports these
claims:

- factory crossed on dispatch rows alone by about 2026-11-30 (907 finished tasks by 2026-12-14, about 163 characters
  each). The filing's 806 lines in 42 days is the same growth.
- squiddy, seldon and hazbrief-mcp were over the ceiling on 2026-12-14. Dispatch rows explain only part of it:
  incomplete provenance in squiddy, and chains with dispatch rows in seldon and hazbrief-mcp. Their crossing date lies
  between their first dispatch and 2026-12-14, and the record does not narrow it.
- ai-readiness-kg was just over (103,443). Its estimate crosses on about 2026-10-10 if the rest held at today's size.
- The other four were under the ceiling and are under it now.

Below the ceiling, a brief enters a Desktop thread's context whole, so every thread opening paid for all of it (the
filing's "eating invisible tokens"). On 2026-12-14 that was about 22,000 tokens for critical-thinking-ai (88,021 characters) and 18,700 for
arnold, on every opening.

## 4. The other repositories' briefs (the filing's question 4)

Measured, not estimated: `before.md`. Five of the nine were over 100,000 characters (factory 371,285, squiddy 251,439,
seldon 177,248, hazbrief-mcp 137,582, ai-readiness-kg 103,443). critical-thinking-ai (88,021), arnold (74,743),
icsp_notebook (58,015) and aacps-ai-policy (34,601) were under. Every one had the same defect: an unbounded listing
and the 21,088-character command reference. The largest part in each:

| Repository | Largest single part, one listing or one file (before) | Its characters |
|---|---|---|
| factory | Last dispatch per task, 907 rows | 148,028 |
| squiddy | Incomplete Provenance, 560 rows | 134,227 |
| seldon | Last dispatch per task, 298 rows | 50,985 |
| hazbrief-mcp | Last dispatch per task, 189 rows; Chains 34,426 | 35,449 |
| ai-readiness-kg | Project CLAUDE.md; Chains 12,151 | 24,748 |
| critical-thinking-ai | Last dispatch per task, 154 rows | 27,730 |
| arnold | Project CLAUDE.md | 29,381 |
| icsp_notebook | Project CLAUDE.md; Incomplete Provenance 7,451 | 8,317 |
| aacps-ai-policy | the command reference | 21,088 |

After (`after.md`): every repository is under 100,000. factory 95,340, seldon 75,150, hazbrief-mcp 55,041,
ai-readiness-kg 54,818, squiddy 47,813, arnold 47,397, critical-thinking-ai 25,843, icsp_notebook 25,711,
aacps-ai-policy 13,727.

## 5. The decision, and the context manager

Kept: the listing defect is fixed now, apart from the context manager (factory `c63898fe`, `59574dfc`). The reason is
in AD-021 ADDENDUM 01 section 5. In short, a bound is reversible config that changes what the brief carries, not what
a thread needs. A context manager that later builds the brief another way can drop it in one edit. Waiting would have
left five repositories' briefs over a tool result's limit, and every thread paying for them, for as long as that work
takes.
