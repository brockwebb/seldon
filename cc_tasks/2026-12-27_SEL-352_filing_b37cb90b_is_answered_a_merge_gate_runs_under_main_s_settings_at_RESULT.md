# RESULT: SEL-352, a merge gate runs under main's settings when it starts

**Date:** 2026-12-27. **Outcome:** done, Part A. **Answers:** seldon:b37cb90b

A merge gate now runs under the gate settings that `seldon.yaml` holds on the main its branch was just moved onto.
The gap was met by 3 of 290 merge gates since 2026-12-11, and one of them, ARN-008, was ended by it.

Recall used: seldon:AD-034-R26, seldon:AD-037-R26, seldon:2026-12-03_SEL-114_a_dispatcher_process_runs_one_promoted_release_of_seldon_from_start_to_finish_and_a_finished_task_whose_supervisor_died_is_landed_by_the_next_pass_RESULT

**Failure class:** kind:merge_blocked:regate_red | seen before: 99 (hazbrief-mcp:HB-217, seldon:SEL-041, hazbrief-mcp:HB-221, hazbrief-mcp:HB-223, seldon:SEL-045, seldon:SEL-043, seldon:SEL-051, factory:FAC-73, ...) | cause: `dispatch_supervise` loads the dispatch settings once when the session starts and the merge gate uses that copy hours later, though the branch has been moved onto a newer main (record: docs/evidence/gate_settings_at_start/red.txt) | change: removes the cause | sfv: unclassed

## What changed

- **Read again at each attempt of the merge round:** `gate_command`, `gate_timeout_s`, `dispatch.gate`, `dispatch.gate_record` and
  `stations.interpreter`. The last is my addition: it names the python the gate command runs under, so the two belong together.
- **Everything else stays** as the session started with it. AD-034 ADDENDUM 66 section 4 gives the reason for each: lanes, leases,
  paths, the model and the rest.
- **A branch that changes `seldon.yaml`** is still gated under main's settings, as before.
- **When main's settings do not load,** the gate runs under the session's copy and its own result decides. The record says why. I chose this
  over a block because a block holds finished work for a fault it did not cause. Seldon meets the case by its own merges, when main's
  file gains a key that a running supervisor's older code does not know.
- **The record:** `gate_run` carries `gate_settings`, with the old and new value of each setting that differs. It is absent when none does. A
  pass record made at the merge has no `gate_run`, so `gate_recorded` carries it.
- **One more fix, found by the tests:** when main's file does not load, the sweep after the merge raised, and the merged work was not pushed.
  The sweep is now left to the next pass and the push goes on (`sweep_at_finish`).

The rule is AD-034-R79, in `docs/design/AD-034_ADDENDUM_66_a_merge_gate_runs_under_mains_settings_now.md`. Its register record is pending
and gets its number at the merge.

## The count

| | Merge gates | Settings had moved | Of those, red or timed out |
|---|---|---|---|
| arnold | 21 | 1 (`gate_timeout_s`) | 1 |
| factory | 106 | 2 (`dispatch.gate`) | 0 |
| six other repositories | 163 | 0 | 0 |

`docs/evidence/gate_settings_at_start/count.md` holds the table and how it was counted; `count.py` beside it runs again in about 40 s.

## The Stop gate

It has no such gap. The hook is a new process each time a session tries to end, and it loads `seldon.yaml` from the primary checkout then
(`stop_gate_command`, `seldon/commands/dispatch_stations.py`). I changed nothing there. Two things about it are different, and open:

- Its branch has not been moved onto the new main yet, so it can run new settings on an older tree. The merge round gates again when main
  changed a file the branch changed.
- The time the CLI gives the hook is fixed at launch (`_stop_hook_limit`). A larger limit on main does not lengthen it for a running session.

## Prior art

No held source says how a published merge queue chooses the configuration it tests under. The one held work that describes merge queues
(`juloori2025ci`) says they test each change before merging, and nothing of settings. No outside search was made. The saved receipts are in
the addendum. I started its `seldon prior-art verify` and stopped it after five minutes, because the machine was at a load of 120. It
gave no verdict.

## Not changed

- `record_pending`, the pass's own step for a pass record left waiting, runs under the settings that pass loaded when it began. The merge that
  follows reads main's.
- For kept work that a pass merges, "the session's copy" in the record is the pass's own, not the launch's.
- Files outside Touches: none. The searches also added lines to `state/prior_art_queries.jsonl` and `state/prior_art_receipts.jsonl`.

## For factory

**Nothing to build:** the fix is in seldon's dispatcher.

- **Release:** it holds from the first seldon release that contains SEL-352's merge, for sessions started under that release.
- **What it means:** a change to a project's gate settings on main reaches every merge gate that starts after it, also for sessions already
  running.
- **How you see it worked:** a `gate_run` with `gate_settings.moved` is a gate this reached. A gate ended by a limit that main had already
  raised would show the rule failed.

## Tests

- `tests/test_a_merge_gate_runs_under_mains_settings_now.py`: 15 passed. All 15 failed before the change
  (`docs/evidence/gate_settings_at_start/red.txt`).
- 28 files around the merge round: 461 passed, 1 failed. The failure was a planted control in `tests/test_sel114_promotion.py` that my first
  form of the sweep fix had disarmed. I moved the fix into the finishes. That file, the new one and
  `tests/test_a_finish_gives_the_lock_back_before_it_removes_the_merged_tree.py` then passed, 35 tests, and the other 25
  files passed again on the final code, 427 tests.
- `seldon decision check` had not finished in two minutes on the loaded machine, so I have no verdict from it. The register record was
  written by `seldon decision accept`, which holds it to the addendum's own text.
- By mistake I started the whole suite once, from an empty file list, and stopped it at about 2%.
