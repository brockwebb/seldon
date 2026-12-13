# SEL-241 step 1: passes since 2026-12-09 that counted candidates and named none

**Read on:** 2026-12-13, base `6fd998f0`, by SEL-241 (task 2a9581dc). **Answers:** filing `47ed7cac` (factory DIAG-020
condition 3).

## Sources

- seldon's pass log, `$SELDON_PRIMARY_CHECKOUT/logs/seldon_dispatch.log` (14,044 lines). It is rotated: its first
  pass is **2026-12-10T04:49:18Z**, so the window the filing counted (to 2026-12-09T12:36Z) and the 16 hours after it
  are no longer in it. The count below starts at its first line.
- Parser: `docs/evidence/c2_refusal_line/passes.py <log> 2026-12-09T12:36Z`. A pass is a `=== <ts> | seldon-dispatch
  fire` block; its `nothing launched (N open, K candidate(s), R running)` line gives K; a candidate is named when a
  line of the form `  <8 hex> <reason>...` other than `not_a_candidate` carries its id (the refusal lines and the
  planner's `waits (...) on` lines both have that form).
- Who the unnamed candidates were: the graph's `precedes` edges (seldon database, 2026-12-13T07Z) and the state
  changes in seldon's event store (`read_events`, `artifact_state_changed`, `dispatch_launched`, `dispatch_finished`).

## Count

| | passes |
|---|---|
| passes since the log's first line that printed `nothing launched` with K >= 1 | 168 |
| ... of which no candidate was named at all | **113** (2026-12-11T23:52:09Z to 2026-12-12T23:40:44Z) |
| ... of which some, not all, were named | 10 (2026-12-13T02:40:43Z to 03:57:02Z), one or two unnamed each |
| ... the rest: every candidate named (`waits (overlap|max_parallel|exclusive|exclusive_waits) on`, `recurring_class_hold`) | 45 |

The 113 by day and K: 2026-12-11, K=1: 2; 2026-12-12, K=1: 83; K=2: 26; K=3: 2. One of them, 2026-12-12T22:20:02Z,
printed only a `HELD:` line for a blocked task (1581c3ec), which names no candidate.

## The unnamed candidates and what held each

Every unnamed candidate in these passes is one of three tasks, and each stood behind a `precedes` predecessor that had
not finished. No other criterion failed for them, or `first_refusal_reason` would have returned a reason and a line
would have been printed.

| candidate | predecessor (edge) | predecessor's state in the window | unnamed in |
|---|---|---|---|
| SEL-229 `a77e1280` (proposed) | SEL-223 `285562a4` (`**After:** 285562a4`) | `blocked` from 2026-12-10T11:34:59Z (merge_blocked at 10:33:15Z, re-held after one redrive) to 2026-12-12T23:47:48Z, then `superseded` | every K=1 pass from 2026-12-11T23:52Z to 2026-12-12T07:10Z, and one of K in each pass to 23:40Z |
| SEL-229 `a77e1280` | SEL-223R `b74b357b` (the edge re-pointed when SEL-223 was superseded) | created 2026-12-12T23:46:46Z, `in_progress` until it merged 2026-12-13T02:46:01Z | the 02:40:43Z pass |
| SEL-230 `4575b5b8` (proposed, created 2026-12-12T07:13:29Z) | SEL-229 `a77e1280` | `proposed`, then `in_progress`/`blocked` (launched 02:54:28Z, merge_blocked 02:59:35Z, completed 04:55:34Z) | from 2026-12-12T07:15:37Z (K went 1 to 2) to 23:40Z, and one in each of the 10 partial passes |
| SEL-232 `d427813d` (created 2026-12-12T22:30:26Z) | DIAG-009 `12009309` | running until it completed 2026-12-12T22:39:55Z | 22:30:41Z and 22:36:21Z (K went 2 to 3) |

SEL-230's second wait, `factory:92929b65` (c17), printed no `waits_on_unsatisfied` line in any of these passes, so it
held; c2 was its only unmet criterion.

## What this confirms or corrects in the filing

- **Confirmed, and still happening after its date.** The filing counted 43 passes in 14 days to 2026-12-09 whose only
  holder was an unfinished predecessor. In the 3 days the rotated log still holds there are 113 such passes with no
  name at all and 10 more that named some candidates but not this one, all from the same cause: `first_refusal_reason`
  has no branch for c2 (seldon/core/dispatch.py, line 3640 at `6fd998f0`), so `_refusal_lines` prints nothing and
  `.seldon/dispatch_last_pass.json`'s `refused` list leaves it out, while `candidates` counts it.
- **One correction to the filing's reading of a case.** The longest run here (SEL-229 behind SEL-223, 2026-12-10 to
  2026-12-12) is the filing's SEL-164 case again: a successor behind a predecessor held `blocked` for days. The
  dispatcher already knew the predecessor and its state (c2's recorded value names both); only the line was missing.
- c1, c3 and c6 also have no branch in `first_refusal_reason`. None of them held any candidate in these passes (each
  unnamed candidate is accounted for above by c2 alone), so this task does not change them.
