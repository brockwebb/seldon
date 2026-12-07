# SEL-180 Part A step 1: "Observed" items 2 to 4 re-measured, and item 3 counted per coordinator thread

**Date:** 2026-12-07, 13:58 to 14:40 EST. **By:** SEL-180, a dispatched Claude Code session in worktree
`dazzling-conjuring-puzzle`. No model call was made by any measurement here. Every command is in this file or in
`tools/`. Each search was logged and committed where the arm logs it (AD-036-R11); one search was run with
`--project ~/GitHub/factory` and so committed its log line to factory's main (`173a619a`). That was a side effect, not
intended. It added one line and changed nothing else.

## Item 2: the search does not reach results. Confirmed

- `seldon.yaml` lines 125 and 126, `prior_art.internal.default_include`: `docs/design/**`, `docs/research/**`,
  `docs/decisions/**`, `handoffs/**`, `CLAUDE.md`, `DECISIONS_INHERITED.md`, `docs/*.md`, `docs/se/**`,
  `docs/requirements/**`. It does not include `cc_tasks/**`, `docs/after_action/**`, `docs/evidence/**`,
  `docs/evaluations/**` or `docs/reviews/**`. It also misses factory's top-level `decisions.md`, because `docs/*.md` covers only files directly under `docs/`.
- Two internal queries for CTAI-089's finding, on the critical-thinking-ai root alone:
  - `whole suite runs records-only merges changed nothing any test read`: `hits none`, 28 files searched
    (commit `47f47887`).
  - `merge gate slices whole suite code changes CTAI-089`: `hits none` (commit `a8214dce`).
  The answer is in critical-thinking-ai `cc_tasks/2026-12-06_CTAI-089_..._RESULT.md`, "What was found" item 6: six of
  the 17 merges in the 48 hours changed nothing any test read.
- Files the internal arm searches per root, today and with the three paths added (`h1_baseline.json`
  `files_per_root`): critical-thinking-ai 28 today (857 in a tier of those three paths alone), factory 241 (2,268),
  seldon 773 (1,025). Across the eleven roots, 4,281 files are searched today and 8,430 more sit under the three
  paths.
- factory-kg's manifest (`graphs/factory-kg/corpus/manifest.yaml`, `kind: local_document` by `repo`):
  critical-thinking-ai 18, factory 167 (62 decisions, 54 results, 18 design notes, 15 evaluations, 8 dictations, 8
  handoffs, 2 others). The claim stands as written.

## Item 3: a coordinator thread does not search. Confirmed, with counts per thread

**How it was counted** (`tools/item3_searches_per_thread.py`, output kept as `item3_searches_per_thread.txt`;
`tools/item3_primary_searches_per_day.py` lists each run with its query):
1. Every `state/prior_art_queries.jsonl` under `~/GitHub/*/` was read (13 logs).
2. A search run is one `(project, query, minute)` with `purpose: search`; the library arm writes one line per graph
   origin, so lines are grouped.
3. A run counts as a coordinator's when its `project` is a repository's primary checkout name (`factory`, `seldon`,
   ...), not a worktree name (a dispatched session's).
4. Each run is placed in the coordinator thread whose `**Session window:**` (stamped on each factory handoff by
   `seldon handoff`) holds its minute.

| Thread | Window (UTC) | Hours | Searches | Per day |
|---|---|---:|---:|---:|
| FCT-6 | 11-26 13:13 to 11-26 18:07 | 4.9 | 1 | 4.9 |
| FCT-7 | 11-26 18:07 to 11-28 11:43 | 41.6 | 0 | 0 |
| FCT-8 | 11-28 11:43 to 11-28 14:57 | 3.2 | 0 | 0 |
| FCT-9 | 11-28 14:57 to 11-29 23:17 | 32.3 | 0 | 0 |
| FCT-10 | 11-29 23:17 to 11-30 14:40 | 15.4 | 0 | 0 |
| FCT-11 | 11-30 14:40 to 12-01 17:06 | 26.4 | 0 | 0 |
| FCT-12 | 12-01 17:06 to 12-02 11:43 | 18.6 | 0 | 0 |
| FCT-13 | 12-02 11:43 to 12-03 11:43 | 24.0 | 0 | 0 |
| FCT-14 | 12-03 11:43 to 12-05 04:36 | 40.9 | 3 | 1.76 |
| FCT-15 | 12-05 04:36 to 12-06 00:01 | 19.4 | 3 | 3.71 |
| FCT-16 | 12-06 00:01 to 12-06 16:22 | 16.3 | 0 | 0 |
| FCT-17 | 12-06 16:22 to 12-07 01:51 | 9.5 | 0 | 0 |
| FCT-18 | 12-07 04:25 to 12-07 16:04 | 11.6 | 7 | 14.4 |
| **All** | 13 threads | 264.3 | 14 | 1.27 |

- Ten of the thirteen threads ran no search. FCT-18's seven all came after the operator's words at 07:00 EST (12:00Z):
  "spend estimate actual statistical quality control" and "test files read sliced paths merges" (12:01Z),
  "claude-mem" and "memory across threads shared" (12:15Z), "SEL-179 max_parallel opt-in" (16:08Z). FCT-18 ran none
  in the first 7.6 hours of its stamped window, or in about the first ten hours counted from its opening at 20:57 EST on 2026-12-06 (its marker handoff).
- factory's own log for 2026-12-06 holds 8 search lines (4 queries times 2 graph origins), all from one dispatched
  session (`jiggly-hopping-hinton`): none from a coordinator, on the day FCT-16 and FCT-17 decided DN-022 and DN-023.
- **Limits.** (a) A Desktop thread that looks things up another way (the Filesystem tools, Wintermute, a web search, reading a file it already knows) leaves no line in these logs. So these counts are of seldon searches, not of all lookups. (b) A run from a primary
  checkout could be a person or a hand-run Claude Code session, not the coordinator; that would make the
  coordinator's true count lower, not higher. (c) Until about 2026-12-02 the Desktop thread's shell could not run
  seldon (FCT-7's "WHAT FCT-7 GOT WRONG" item 3), so the zeros for FCT-7 to FCT-12 are partly zeros of ability.

### Questions put to the operator whose answer was already on record

Counted from the "WHAT FCT-N GOT WRONG, DO NOT REPEAT" lists in the resume lines of the FCT-6 to FCT-18 handoffs (98
items in all; `tools/item3_went_wrong_lists.py` prints each list one item per line, kept as
`item3_went_wrong_lists.txt`). Each item was read and classified by hand into one of three classes:

- **A: a question or a wait put to him whose answer was on record** (a repository file, a log, a standing rule, or his own
  earlier words).
- **B: a statement to him, or a filing, that the record contradicted and that was made without reading it.**
- **Other.**

| Class | Count | Items |
|---|---:|---|
| A | 3 items (4 questions) | FCT-14 (2) asked whether to use the browser and whether drafting could start, both answered by standing rules; FCT-16 (3) stopped and waited for a decision he had given at 22:27; FCT-18 (1) asked how many whole-suite runs were code changes (CTAI-089's RESULT) |
| B | 21 items | FCT-9 (5) FC-26 cited as adopted; FCT-10 (2) laptop sleep (event log), (5) last pass as outage start; FCT-11 (1) placement "his decision", (3) "three times" was two, (5) FAC-95 from its title; FCT-12 (2) FAC-158 "free to launch"; FCT-13 (3) replays "landed" (RESULTs said HALTED), (5) checks "not done" that were one read each; FCT-14 (5) prior-art look "his rule", (6) argued from state three hours old, (8) counts not re-read; FCT-15 (1) usage "not checked" seven times; FCT-16 (5) kept a runaway stop after "monitoring only", (7) "eight proposals waiting on him", (8) "only one book task free"; FCT-17 (5) parameter from a replay table against standing words, (7) wrote a skill without reading the existing one, (8) "test runs burn tokens"; FCT-18 (2) spend decision summarized loosely (SEL-158, SEL-170, DN-022), (4) a check naming a file that does not exist |
| Other | 74 items | |

So in 264 coordinator-hours, 3 items of class A and 21 of class B were recorded: 24 in all, or 2.2 per coordinator-day,
against 1.27 searches per coordinator-day. **Limits:** a list holds what the thread or the operator noticed, so these
are lower bounds; the classification is one reader's, with each item's id given so it can be re-read; FCT-2 to FCT-5 have
neither a stamped window nor a list in this form and are not counted (FCT-4's "What FCT-4 got wrong" item 2 is a
class B miss of the same kind: a literature search re-run that the repository already held).

## Item 4: when asked, the store answers. Confirmed

`python -m seldon prior-art search --internal --top 3 --project ~/GitHub/factory "spend estimate actual statistical
quality control"`: 5 hits in 5.295 s (6.59 s wall). factory's first hit:
`docs/design/2026-12-06_DN-022_what_fct16_decided_the_gate_runs_what_a_change_touched_spend_is_monitored_and_the_record_is_a_time_series.md:18`.
seldon's first is `docs/design/AD-032_factory_control_design.md:86`.

## What this adds to the cause

The record already names this cause and its fix. seldon's own recall module (`seldon/core/recall.py`, lines 14 to 19)
adopts Weber, Aha and Becerra-Fernandez 2001: "a repository a user must remember to query is rarely queried, so the
lesson is pushed into the process at the decision point". RECALL-001 pushes recall to a dispatched session when its task is filed. Nothing pushes it to a coordinator
thread. The counts above are what that paper predicts for a repository nobody pushes from.
