# RESULT: SEL-253, every listing in `seldon go` has a configured bound and says how to get the rest

Answers filing `8e66065e`
(`cc_tasks/2026-12-12_filing_from_factory_seldon_go_brief_returns_170000_to_295000_characters_and_a_desktop_thread_cannot_read_it.md`).
Ruled in AD-021 ADDENDUM 01 (AD-021-R1, registered pending by `seldon decision accept`, numbered at merge). The
filing's questions 1 to 4 are answered in `docs/evidence/go_brief_bound/answers.md`, and question 5 in the addendum,
section 5.

Recall used: seldon:LESSON-003, seldon:LESSON-004

- LESSON-004: I wrote every compound shell step (the before/after measurement with a swapped `go.py`, the red check
  against the previous commit, the record's YAML) as a /tmp script run as one plain command, and made one git call
  per command.
- LESSON-003: this RESULT is named with the task file's full stem.

**Failure class:** unbounded_brief_listing | seen before: first | cause: confirmed: `seldon/commands/go.py` at `5ab14e93` printed every row of every listing with no cap. These included last dispatch per task (line 1148: factory 907 rows, 148,028 characters), chains (404), incomplete provenance (460: squiddy 560 rows, 134,227), waits on other projects (416), open issues (483), open tasks (434), the prior-art backlog (769, 787), the handoff reconciliation (354) and five more. Every brief also printed the 21,088-character command reference, and `brief` removed only the system CLAUDE.md (line 1272). Measured on all nine portfolio repositories in `docs/evidence/go_brief_bound/before.md` | change: removes the cause

## What changed

- **`seldon/commands/go.py`.**
  - `ListingBounds` holds each listing's cap. `bound(key, rows)` prints at most the cap, with the most urgent rows
    first, then one line `- N more: \`seldon go --listing <key>\` (MCP: \`seldon_go(listing="<key>")\`)`.
  - `listing_bounds(project_dir)` reads `go.listing_bounds`, `go.ceiling_chars` and `go.handoff_chars` over the
    named defaults (`DEFAULT_LISTING_BOUNDS`, `DEFAULT_CEILING_CHARS`, `DEFAULT_HANDOFF_CHARS`). A bad value or an
    unknown key is said on the brief's second line and the default is used.
  - The fourteen listings are bounded. Urgent-first ordering:
    - last dispatch per task: a task blocked or failed, or whose failed finish nobody has closed, then newest first
      (it was newest last);
    - chains: a chain with a blocked or running member first;
    - open tasks: blocked, in_progress, accepted, then proposed;
    - prior-art notes: a recorded FAIL before no verdict;
    - waits on other projects: an unread or missing target first;
    - huddles and blocked-by-dispatcher: newest first.
  - `chain_lines` bounds the lines inside one chain. A chain is a whole component, and hazbrief-mcp's ten printed
    27,119 characters with only `chains` bounded.
  - A brief prints `_commands_pointer()`, one line, in place of the command reference.
  - The handoff is cut at a line past `handoff_chars`, with a line naming its absolute path and
    `seldon go --listing handoff`.
  - A brief over `ceiling_chars` says so on its second line and names its three largest sections.
  - `seldon go --listing <key> [--offset N --limit M]` (`listing_text`) prints one listing whole, or a page of it.
    A page that stops short names the next page. `--listing` names no handoff, so it never runs the handoff recall,
    which commits.
  - The bounds apply in the text form and the JSON form, with or without `brief`.
- **`seldon/mcp_server.py`.** `seldon_go` gains `listing`, `listing_offset` and `listing_limit`. Its description
  now says what `brief` leaves out (the system CLAUDE.md, and the command reference, replaced by one line), that the
  project CLAUDE.md and the handoff (up to its bound) are printed either way, and that every listing is bounded with
  an `N more:` line.
- **`seldon.yaml`** declares `go.listing_bounds` (all fifteen keys), `go.ceiling_chars: 100000` and
  `go.handoff_chars: 30000`, each with its basis.
- **`docs/design/AD-021_ADDENDUM_01_every_listing_in_the_brief_has_a_bound_and_names_the_rest.md`** gives the rule
  (AD-021-R1), the keys, the prior art followed and departed from, and the decision on question 5. The record is
  `docs/decisions/register/pending/00001_0116f5cef23f4fd3_seldon-ad-021-r1_accept.yaml`.
- **`docs/evidence/go_brief_bound/`** holds:
  - `measure.py`, `before.md` (`go.py` at `5ab14e93`) and `after.md` (this branch), measured back to back;
  - `after_listings_only.md` (`go.py` at `bbb01cf7`), the measurement the handoff and chain-line bounds rest on;
  - `history.py` and `history.md`, the size-over-time estimate;
  - `answers.md`.

## Measured (`assemble_go_context(brief=True)`, the MCP tool's path, characters)

| Repository | Before | After |
|---|---|---|
| factory | 371,285 | 95,340 |
| squiddy | 251,439 | 47,813 |
| seldon | 177,248 | 75,150 |
| hazbrief-mcp | 137,582 | 55,041 |
| ai-readiness-kg | 103,443 | 54,818 |
| critical-thinking-ai | 88,021 | 25,843 |
| arnold | 74,743 | 47,397 |
| icsp_notebook | 58,015 | 25,711 |
| aacps-ai-policy | 34,601 | 13,727 |

Step 7: with only the listings bounded, factory was still 127,221, over the 100,000 ceiling. The rest was its
handoff, 59,525 characters (`after_listings_only.md`). So `handoff_chars` was set, and every repository is now under
the ceiling. Factory's two largest parts are its handoff (cut at 30,000) and its CLAUDE.md (32,455). The CLAUDE.md is
not cut, for the reason in ADDENDUM 01 section 4.

## Tests

`tests/test_go_brief_listings_are_bounded.py` has 37 tests. They were written first and seen to fail. At collection
the whole file failed on the missing `DEFAULT_LISTING_BOUNDS`. Tests added later (the handoff, the chain lines) were
run against the previous commit's `go.py` and failed there (the handoff cut and its listing; the chain-line bound).
They cover:

- past the bound: at most the bound and one `N more:` line, for the dispatcher listing, the seven project-state
  listings, the two prior-art listings and a chain's lines;
- the command each `N more:` line names exists and prints every row, both from the CLI and from the MCP tool;
- paging;
- under the bound: every row, no `N more:` line;
- changing the config value changes the output;
- failed before completed, then newest;
- the brief omits the command reference and names its command;
- an unknown listing is refused, naming the known ones;
- a malformed bound is said in the brief;
- the over-ceiling line;
- the handoff cut and its listing;
- the MCP description;
- seldon declares every key.

Runs:

- `/opt/anaconda3/bin/python -m pytest tests/test_go_brief_listings_are_bounded.py tests/test_go.py -q`: 74 passed.
- Every test file that imports `seldon.commands.go` or calls `seldon_go` (24 files, with Neo4j): 639 passed and 1
  failed. The failure was `test_dispatch_stuck_and_journal.py::test_a_project_with_no_dispatch_block_is_left_alone`,
  which asserts "committed" is not in a tool output that says "uncommitted changes under seldon/" while the tree is
  dirty. It passed (17 of 17) once the change was committed.
- `tests/test_go.py`, `test_prune002_go_generated.py`, `test_sel052_mcp_stale_schema.py` and
  `test_mcp001_fresh_process.py` pass after the paging change (93 passed).

`seldon verify`: the decision register passes ("every label registered ... 1 pending record(s), numbered at merge:
seldon:AD-021-R1 accept"), and so does prior art. The two ✗ are not this change's:
- file hashes of three files this branch does not touch (`seldon_architectural_decisions.md`,
  `2026-09-15_standing_dispatcher.md`, `AD-036_ADDENDUM_01_self_test.md`);
- 995 governed documents "never cataloged", because the `governed/` catalog is not in this worktree.

## Departures

1. **The defaults are named constants in code; the config overrides them.** The task said "a bound read from
   config, never a literal in code". Seldon's `seldon.yaml` declares every value, and any project's `go:` block
   overrides any of them. A project with no block (factory, the filer, has none) still gets bounded briefs, as
   `event_store.lock_wait_s` has its default. Otherwise the fix would have reached no consumer until each edited its
   config. Recorded in ADDENDUM 01 section 4.
2. **Three bounds beyond the listings the task named.** The task named six listings; all fourteen are bounded, per
   "every listing". `chain_lines` was added because a chain is a component of any size. `handoff_chars` is step 7's
   bound for the section that held factory's rest.
3. **`--offset`/`--limit` on `--listing`.** Factory's whole `last_dispatch` is 148,042 characters, more than one tool
   result, so "the command that prints them all" also pages (the prior art's pagination).
4. **Order changes.** Last dispatch per task printed newest last; it now prints failed first, then newest first, so
   the bound keeps what a thread acts on. Open tasks are ordered by state.
5. **Question 5: kept**, with the reason in ADDENDUM 01 section 5.

## For factory

0. Before acting on this, check that the code is merged: `grep -q "def listing_text"
   ../seldon/seldon/commands/go.py`. That checks a function name, never a commit sha, because the dispatcher rebases.
1. Your brief (`seldon_go(project_dir=<factory>, brief=True)`) measured 95,340 characters after the change, against
   371,285 before (`docs/evidence/go_brief_bound/after.md`, `before.md`), under the 100,000-character ceiling (25,000
   tokens).
   - Every listing ends, when cut, with `N more:` and the call that returns it whole:
     `seldon_go(listing="<key>")`. A large one pages with `listing_offset` and `listing_limit`.
   - The command reference is one line; `seldon_go(listing="commands")` returns it.
   - Your handoff is cut at 30,000 characters with a line naming the file. Your latest is 57,243 characters.
     `seldon_go(listing="handoff")` returns it whole.
2. The filing's questions 1 to 4 are answered in seldon's `docs/evidence/go_brief_bound/answers.md`:
   - Question 1: what `brief` left out, read from the code.
   - Question 2: the April DN was never accepted or built.
   - Question 3: the size over time, an estimate. Factory crossed on its dispatch rows alone by about 2026-11-30.
   - Question 4: all nine repositories measured. Five were over the ceiling.
3. Question 5: seldon kept the filer's decision. The listing defect is fixed now, apart from the context manager
   (`c63898fe`, `59574dfc`). The bounds are config (`go.listing_bounds`, `go.ceiling_chars`, `go.handoff_chars` in a
   repository's `seldon.yaml`). If the context manager assembles the brief another way, it can raise or drop them in
   one edit, and `seldon_go(listing=...)` is a per-section reader it can use. AD-021 ADDENDUM 01 section 5.
4. Your brief stays near the ceiling mainly because of your CLAUDE.md (32,455 characters) and your handoffs (57,000
   to 85,000 characters each). Seldon does not cut the CLAUDE.md. If either grows, the brief's second line will say
   `**Brief size:** ... above go.ceiling_chars` and name the largest sections.
