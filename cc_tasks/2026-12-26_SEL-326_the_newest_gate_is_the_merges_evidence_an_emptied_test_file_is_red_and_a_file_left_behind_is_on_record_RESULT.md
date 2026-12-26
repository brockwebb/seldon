# RESULT: SEL-326, the newest gate is the merge's evidence, an emptied test file is red, and a file left behind is on record

The three findings are fixed. An emptied test file no longer passes a gate that deselects tests, a merge names the gate of the
tip it merged, and a file left behind with a discarded task is in the record.

**Task:** `cc_tasks/2026-12-26_SEL-326_the_newest_gate_is_the_merges_evidence_an_emptied_test_file_is_red_and_a_file_left_behind_is_on_record.md` (no addenda). **Date:** 2026-12-26. **Part A** is done.

Recall used: seldon:2026-12-26_SEL-318_a_failed_commit_leaves_the_primary_clean_and_a_gate_that_deselects_a_file_is_not_red_RESULT, seldon:2026-12-25_SEL-315_a_red_main_stops_the_merge_already_under_way_and_a_dead_runs_cleanup_leaves_a_live_one_alone_RESULT, seldon:AD-034-R78, seldon:AD-034-R39, seldon:LESSON-004

## F-01: an emptied test file

- pytest's exit 5 passes only when every chosen file had at least one test deselected. Otherwise the gate stays red, and its
  step names the files in `without_tests`.
- pytest is asked a second time with `--collect-only`, only after an exit 5 under a derived `-m` or `-k`. The first answer is not
  enough: with parallel test workers (xdist), they do the collecting and the gate's recorder does not see it.
- If the second answer does not come, the gate is red.
- A file that skips itself whole as it is loaded is red too, as it already is without `-m`.

## F-02: the evidence of the newest attempt

- When an attempt gates its own tip again and passes, that gate replaces the earlier evidence. The tip is no longer gated twice
  when main turned red in between.
- **A full gate owed by the Stop gate:** the re-gate is full, and it is the evidence.
- **AD-034-R78:** the merge now names the line that main holds. On the old code it named the one that had given way
  (`docs/evidence/newest_gate_is_evidence/red_r78.txt`).
- **Added, same fault:** where a project records a pass at every merge (`gate_record.at: merge`), a second attempt makes a new
  record without a re-gate. That record is now the evidence too.

## F-04: files left behind

- Each file not brought is in the `kept_registrations` record's `not_landed`, with the new reason `parent_discarded`, or
  `main_holds_other_bytes` where main's own copy differs.
- When git does not track the task's file, the output says so and no longer says that main holds it.

## How often it has happened

In seldon's own event store (`count.py` and `count.txt` in the evidence folder):

- 351 merges, 29 of them of more than one attempt. None of the 29 named an older gate than its newest re-gate.
- 392 gate runs. None passed on an exit 5.

So F-01 and F-02 prevent a fault; they repair none on record here. The number to watch is the count of merges that name an older gate,
which should stay 0. Other projects' stores were not read.

## Tests

- **Red first:** 12 of the 13 new cases failed on the old code (`red.txt`). One of them, the AD-034-R78 case, had failed on a wrong
  key in the test; corrected, it was run again on the old dispatcher code and failed for the right reason. The 13th holds what must stay.
- **The acceptance check's file:** 13 passed.
- **The files the change touches:** 748 passed in 37 other test files, the gate plan's among them. SEL-318's and SEL-307's tests are unedited.
- The whole suite was not run here.

## Outside the task's Touches

`seldon/core/gate_recorder_plugin.py`: it now records which files had a deselected test.

## Review record

F-01, F-02 and F-04 are `fixed` with their new tests, and their Issues are updated. `red_tests_queued.py` keeps F-03's test for SEL-327.
