# SEL-228: seldon's graph reproduces from its event store: the 106 items replay-check finds are repaired by evented writes, or each one named why not

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**Date:** 2026-12-10. **Authored by:** factory coordinator, check-in OODA-377 (change 1: SEL-222 finished with no open successor), from SEL-222's RESULT "For the coordinator" item 1.
**Governing:** AD-001 (the graph is a projection rebuilt from the log); AD-040 section 8 (replay-check is a reading of the store); SEL-101 F-13 (`graph.create_link` is idempotent since 2026-12-02, so no new doubled edge is made); SEL-085 (`seldon issue dedupe-links`, the evented repair of a doubled edge); `~/GitHub/CLAUDE.md` section 16.
**Prior art:** internal and held: SEL-222's `docs/evidence/sel103_part_c/judgment.md` (the 106 items, each with its id and store line) and `replay_check_now_verbose.txt`; SEL-101's `docs/evidence/sel101/duplicate_edges_2026-12-02.txt` (the 78 doubled `REMEDIATED_BY` pairs); `tests/test_sel085_trace_links_idempotent.py::test_sel085_dedupe_links_collapses_a_repeated_edge_and_a_replay_agrees`.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: seldon's graph).
**Model:** primary
**Spend:** est. 0.4M tokens. Basis: SEL-222 read and classified all 106 items at 0.15M; this task runs one existing repair command, writes evented repairs for at most 28 more items, and one replay-check.
**Parts:** A 1.0.
**Network:** none
**Exclusive:** no
**Touches:** docs/evidence/sel228_replay_repair/
**Failure class:** first | seen before: first | cause: two older paths wrote the live graph outside the event log (the `CREATE` projection SEL-101 replaced, doubling 78 `REMEDIATED_BY` edges; and 2026-03 to 2026-04 writes of 2 DesignNotes, their 5 `INFORMS` edges, 18 state changes and 1 `PRECEDES` edge), and 2 ResearchTasks were created in the log with no live node (record: seldon `docs/evidence/sel103_part_c/judgment.md`, the replay-check table) | change: removes the cause | sfv: unclassed

Glob and read every sibling ADDENDUM of this file's own stem first (the number may have been changed at filing).

## Why

SEL-222 ran `seldon events replay-check --verbose` on seldon's store before and a week after its cut-over and found the
same 106 items both times: the graph does not reproduce from the log. None follows the cut-over, so the cut-over stood;
but AD-001 holds the graph to be a projection of the log, and every later replay-check reading (each consumer's cut-over
reading, factory's plan W2) will meet the same 106 as noise unless they are cleared. Of the 106, 78 already have an
evented repair that nobody has run.

## Part A: repair, then read replay-check again

1. Record the baseline: `seldon events replay-check --project-dir . --verbose` into `docs/evidence/sel228_replay_repair/before.txt`. If it differs from SEL-222's 106 items in anything but writes after 2026-12-10T09:38Z, stop and say so in the RESULT.
2. List the Issues that hold the 78 doubled `REMEDIATED_BY` pairs (from `before.txt` and SEL-101's `duplicate_edges` script) into `docs/evidence/sel228_replay_repair/dedupe_ids.txt`, then run `seldon issue dedupe-links <those ids>` (it has no dry-run; it checks every id before its first write, and an Issue with no repeat writes nothing). Each collapse is written to the event store as `link_removed` then `link_created`.
3. For the other 28 items (2 live-only DesignNotes and their 5 `INFORMS` edges, 2 replay-only ResearchTasks, 18 state differences, 1 `PRECEDES` edge), decide each by the record: write the compensating event through seldon's own commands where one exists (a live-only node or edge gets its `created` event, a replay-only node its state, as the log and the live graph agree it should be), or name it in `docs/evidence/sel228_replay_repair/not_repaired.md` with why no command can write it. Never remove a store line (AD-040-R4) and never write the live graph outside the event path.
4. Run replay-check again into `docs/evidence/sel228_replay_repair/after.txt`. Write `docs/evidence/sel228_replay_repair/summary.md`: items before, after, repaired by what, left and why.
5. The RESULT states the failure-class line again, flush left and outside a fence, with the cause found and its record:
   `**Failure class:** first | seen before: first | cause: <the cause found> (record: <path:line or event id>) | change: removes the cause`
6. Commit, then `seldon dispatch part-complete --part A`; the RESULT is the last commit.

Acceptance:
- `check: test -f docs/evidence/sel228_replay_repair/summary.md` passes.

## What NOT to do

- Do not touch the store's placement, the seal or `refs/seldon/events`, and do not run `seldon events cut-over`.
- Do not edit `docs/evidence/sel091/data.py`; its two over-counts (SEL-222 items 2 and 3) are carried by factory's W2 task.
- Do not write the live graph by Cypher or by any path that skips the event log.

## RESULT

`cc_tasks/<this file's stem>_RESULT.md`: the 106 items before, how many after, what repaired each, and the cause line.
