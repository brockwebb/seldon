# RESULT: SEL-307, a task registered on a kept branch reaches main with its file

**Done: Part A.** When a session's branch is kept, the tasks that session registered now reach main with their files. In a replay of arnold's case the
repair task launches on the next pass. If the kept task was withdrawn, superseded or rejected, its registered tasks are withdrawn too.

**It is not running anywhere yet.** Each repository gets it when its dispatcher runs a seldon release that holds this change.

**Date:** 2026-12-25. **Task:** `cc_tasks/2026-12-25_SEL-307_filing_cb542863_is_answered_a_task_registered_by_a_session_whose_branc.md`. No addendum.
**Failure class:** none (no class holds source_file_missing) | seen before: first | cause: a kept finish carries a session's registration line into main's store and leaves the registered task file on the kept branch (record: arnold seldon_events.jsonl event 535c1ed2-82f2-4614-9584-b666ccda2f80) | change: removes the cause | sfv: unclassed
Recall used: seldon:AD-038-R25, seldon:AD-038-R20, seldon:AD-040-R4, seldon:2026-12-15_SEL-256_filing_22d92b9b_is_answered_a_kept_branch_whose_only_difference_is_reconciled_event_lines_reads_as_on_main_RESULT
**Decision:** AD-038-R25 as amended by `docs/design/AD-038_ADDENDUM_34_a_kept_sessions_registered_task_reaches_main_with_its_file.md` (33 was taken). Its register record is pending.

## What was decided

- **The file is brought, not the task held.** Holding the task would leave arnold's deadlock in place: the branch can be waiting for that very task.
- **A task that needs its parent's work waits only if it says so** in `After:`. 15 of the 19 tasks a kept branch ever left without a file did. The other four
  could run alone.
- **An unwanted parent's tasks are withdrawn,** with a reason that names the parent and the branch. If the file is already on main, the task is left alone.
- **Nothing main holds is overwritten.** Other bytes under the same name are recorded and left.
- Only the task file and its addenda are brought, in one commit per task, through main's hooks. If the hooks refuse, the finish stands, the refusal is recorded,
  and `seldon dispatch reconcile-kept <task>` tries again.

## How often it happened

From the event stores of ten repositories (`docs/evidence/kept_registrations/history.jsonl`): kept sessions had registered 48 tasks. 17 waited for their file,
median 1.8 hours and longest 5.6. 2 never got it.

## The look back

One open task has a file main lacks: icsp_notebook `fdbc99ac`, a parked idea in an ignored folder. It has nothing to do with a kept branch, and nothing is needed while it
stays parked (`docs/evidence/kept_registrations/open_without_a_file.md`).

## The hypothesis

| Would refute it | Seen |
|---|---|
| The task is still `source_file_missing` on the next pass | No: it launches, in both store placements |
| The kept branch fails to merge later, or lands the file twice | No: `regate` merges it, one copy |
| Any other file of the branch reaches main | No |

This is a replay in temporary repositories. The first real kept finish on a release that holds the change is the live test. `survey.py` counts what is left without a file.

## Tests

- **Red first:** 23 of the first 25 cases failed before the change. The other two are the task left alone, which already held (`red.txt`).
- **The new file, the two acceptance files, and the four files that had a failure:** 85 passed on the committed code.
- **28 neighbouring test files** (the reconcile, the regate, the alarms, the passes): 379 passed and 4 failed. Two called a function whose arguments I had changed, so I
  gave the arguments a default. One lists the alarm defaults and now holds the new one. One failed only because the code was not committed yet. All four pass now.
  The other files were not run again after those fixes.
- **The whole suite was not run.** The merge gate selects its own.
- `seldon prior-art verify` passes on ADDENDUM 34 (event `2cb9d603`).

**Files outside Touches:** `seldon/core/dispatch.py` and `seldon/commands/dispatch.py` (the alarm, and `reconcile-kept`), `tests/test_sel022_standing_pre_lease_refusals.py`
(it lists the alarm defaults), and `state/prior_art_queries.jsonl` (the search receipts).

## Still open

- **A file the session never committed** cannot be brought. It is recorded as `not_on_the_branch`.
- **A second session may file its own task on a subject the first one filed.** It can now see the first one's task on main, but nothing compares them.
- **The outbox pattern** was looked for in both graphs and is in neither, so the addendum names it from memory and says so.

## For factory

**Nothing to build:** the change is in seldon's dispatcher; factory gets it with its next seldon release.

Filing `cb542863` is answered, ask by ask:

1. **A registration never without its file:** done, by bringing the file at the kept finish. Main's store gets one `kept_registrations` event that lists what was
   `landed`, `withdrawn` and `not_landed`, each with its reason.
2. **A fresh redrive:** nothing of the first session's is abandoned now. Its tasks are on main with their files, and the second session starts from that main. One that
   names its parent in `After:` waits for the second run.
3. **Raised after two passes:** done. `dispatch_stuck` did not do this, because it counted candidates only. Your age watch lists such a task by age, in factory's
   record. The dispatcher now writes one `dispatch_stuck` with criterion `source_file_missing` on the second pass in a row, and runs `notify`. A task a live session has
   just filed is not counted.

**Which release:** the first one built from a seldon main that holds the commit `feat(SEL-307): a task registered on a kept branch reaches main with its file`. No
release holds it yet. `python -m seldon release status` shows what each repository runs.
