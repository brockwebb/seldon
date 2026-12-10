# RESULT: SEL-222, right: no AD-040 section 8 reading follows seldon's event store cut-over

**right.** No reading follows the cut-over. The plan's W2 can proceed: seldon's cut-over (2026-12-03T04:53:22Z,
`d98960d6`, first seal `40d0364d`) read right a week after it, by every AD-040 section 8 reading.

**Date:** 2026-12-10. **Task:** `cc_tasks/2026-12-10_SEL-222_sel_103_part_c_is_judged_seldon_s_store_reading_a_week_after_its_cut_o.md`
(task `0420b54d`). No addenda (globbed: none exists).
**Recall used:** none. The hits (SEL-216, SEL-103, AD-040-R5, SEL-091, SEL-096, SEL-092, issue `eff501be`,
arnold ADR-009) are the task's own citations or unrelated. The work read the committed evidence and AD-040 directly.
**Spend:** 147,160 tokens at `part_complete` Part A (est. 0.3M), wall 1041.4 s.
**Evidence:** `docs/evidence/sel103_part_c/judgment.md` (the judgment, in full), `replay_check_now_verbose.txt`,
`replay_check_cut_over_store_verbose.txt`, `trace.py`, `trace_output.txt`. Commit `09cafb96`.

## Each reading's row

| AD-040 section 8 reading | before (`data_before_cut_over.txt`) | a week after (`week_after_cut_over.txt`) | follows the cut-over? |
|---|---|---|---|
| a merge block, stuck entry or refusal names the store | 8 store-related rows | 10: the same 8 plus `f3515640` (2026-12-04) and `9b2e3ae0` (2026-12-09), both `regate_red` | **no**: SEL-136's red is its own network limit control (`limit_control_failed`, 28; `IndexError`, 50; every seal in the captured output succeeded). SEL-162's red is the orphan-termination flake, issue `a639de6e`. Neither names the store |
| seal compare-and-swap refuses more than once a day | no seal | "refusals by day {'2026-12-02': 2}" | **no**: both are lines 430 and 431 of SEL-103's session transcript, where `data.py`'s own reader code was written, and they date from before the cut-over. `logs/seldon_dispatch.log`: 39 seals, 0 retries, 0 `NOT sealed` |
| retries on more than one day | none | none | **no** |
| replay-check disagreement | 106 items (a replay-check of the cut-over's sealed store) | 106 items, the same | **no**: all 106 are present before the cut-over (below) |
| a sealed line is lost | none | none | **no**: the store is an append to ref head `35bf06ab` (704 seals), which is an append to the cut-over blob. The origin-tracking ref = `35bf06ab` |
| a reader needs the store at a past commit of main | none | none | **no** |

## The replay-check, before and after

**No replay-check from before the cut-over was held.** I searched with `git log -S "did not reproduce" --all`, and
the RESULTs of SEL-091, SEL-096 and SEL-103 have none. The cut-over's `verify` skipped replay.

**So one was run, read-only.** The cut-over's first sealed blob (`dcd8ec08`, 18262 lines; the same blob as main's
tracked file at `03a66c7d`) went into `/tmp/sel222_before/` with seldon's `seldon.yaml` set to `placement:
working_tree`. `seldon events replay-check --project-dir /tmp/sel222_before --verbose` replayed it into a scratch
database and diffed it against the live graph. Today's check ran with `--verbose` on the live store, 2026-12-10T09:38Z,
and reproduced factory's five counts exactly.

The before run also counts the week's new writes (345 live-only artifacts), so the test is item by item:

| MISMATCH line | today | identical in the before run | touched after store line 18262 | follows the cut-over? |
|---|---|---|---|---|
| relationship count live 7092, replayed 7008 | difference 84 | the same 84 | no | no: the sum of the last row |
| 2 live-only artifacts | DesignNote `a3defc3f`, `c28689c9` (live since 2026-04-05; created events at store lines 2842, 2793) | 2 | 0 | no: present before; written outside the event path |
| 2 replay-only artifacts | ResearchTask `b90ebeef`, `c8e02c9f` (created at lines 11329 and 11330, 2026-10-15; no live node) | 2 | 0 | no: present before |
| 18 state differences | 9 AgentRole/Workflow from 2026-03-16 (e.g. `6813530a`: its state change is line 1, before its creation at line 31), 6 ResearchTask from 2026-04-18, 3 DesignNote | 18 | 0 | no: present before |
| 84 live-only relationships | 78 `REMEDIATED_BY` pairs held twice live (SEL-101's 78 doubled pairs of 2026-12-02; created 2026-11-24 to 12-01), 5 `INFORMS` from the two live-only DesignNotes, 1 `PRECEDES` `481d2c09`→`3dffb4f2` (2026-11-28) | 84 | 0 | no: present before; written outside the event path |

What the cut-over could have done to the store, checked directly:
- **Lost:** no events.
- **Duplicated:** 0 duplicate event ids, and 0 events after the cut-over reuse an earlier id.
- **Reordered:** 0 events after the cut-over are stamped before it. There are 47 adjacent timestamp inversions after
  the cut-over, against 176 in the same number of lines before it.

## Reversal job

None. The verdict is right, so `seldon events cut-over --back` is not proposed.

## For the coordinator (candidate filings, none fixed here)

1. **Seldon's graph does not reproduce from its log: 106 items, all from before the cut-over.**
   - 78 doubled `REMEDIATED_BY` edges. The existing evented repair is `seldon issue dedupe-links`.
   - 2 live-only DesignNotes, with 5 `INFORMS` edges.
   - 2 replay-only ResearchTasks.
   - 18 legacy state differences.
   - 1 `PRECEDES` edge.

   This is a Recoverability finding for seldon's graph, filed to seldon. It is not about the store's placement.
2. **`docs/evidence/sel091/data.py`'s `seal_readings` counts its own source text.** It matches `refs/seldon/events
   NOT sealed` in session transcripts under `logs/dispatch/`, which gave the 2 false refusals. This session's
   transcript adds more on the next run, so a re-run after a consumer's cut-over would misread too. Count: 2 false so
   far. Fix: read only the pass's `seal:` / `NOT sealed` output lines.
3. **`data.py`'s store-related `regate_red` rows are a proxy.** Any `test_dispatch_parallel.py` red counts, and the
   row is read from the task's newest gate log. Both post-cut-over rows were other faults (2 of 2). The consumers' own
   cut-over readings will meet the same over-count.

## Acceptance

- `check: test -f docs/evidence/sel103_part_c/judgment.md` passes (run in this worktree before `part-complete`).
- Nothing ran `seldon events cut-over` in either direction. Nothing wrote to the live graph, the store or the ref. The
  committed `week_after_cut_over.txt` is the reading judged; `data.py` was not re-run.
