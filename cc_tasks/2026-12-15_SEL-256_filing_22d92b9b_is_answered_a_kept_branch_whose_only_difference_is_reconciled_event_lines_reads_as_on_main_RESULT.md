# RESULT: SEL-256, filing 22d92b9b is answered: a kept branch whose only difference from main is reconciled event lines reads as on main after a cherry-pick

**The decision, and what the gate reads now.** `completion_gate.branch_on_main` still asks `git cherry` first. Then,
for each `+` commit, it removes from the commit's patch every added store line that main's store holds byte for byte
under an event id a `kept_events_reconciled` record names. It compares the filtered patch's `git patch-id --stable`
with the patch ids of main's commits since the fork, filtered the same way. A match counts as on main. So does a
commit that held nothing but such lines.

This implements git-cherry(1)'s rule, with git-patch-id(1) as the comparison, after one stated normalisation. It
departs from git-range-diff(1)'s cost pairing, because that tolerates arbitrary differences.

Every other difference still keeps a commit off main:

- another line
- a removed store line
- a store line no record names
- a named id whose bytes differ from main's

Decision: `docs/evidence/reconciled_branch_on_main/decision.md`. Code commit `61d93138`.

Returned to factory as FAC-460 (`60a3c77f`, `factory/cc_tasks/2026-12-15_FAC-460_filing_22d92b9b_is_answered_a_kept_branch_whose_only_difference_from_m.md`).
Filing 22d92b9b closes when this task merges.

**Failure class:** kind:parts_not_in_merge | seen before: 5 | cause: `branch_on_main` compared kept commits by `git cherry` alone, and a commit whose store hunk `kept_events_reconciled` had already put on main had a different patch id once cherry-picked (reproduced red: `docs/evidence/reconciled_branch_on_main/red.txt`; was `seldon/core/completion_gate.py:108`) (record: cc_tasks/2026-12-13_filing_from_factory_a_kept_branch_whose_event_lines_were_reconciled_reads_as_not_on_main_after_a_cherry_pick.md:18) | change: removes the cause

Recall used: seldon:2026-12-12_SEL-233_filing_b155487f_is_answered_an_earlier_launch_s_part_counts_as_landed_RESULT, seldon:AD-038-R25, seldon:LESSON-004

## What changed

- **`seldon/core/completion_gate.py`**
  - `branch_on_main` passes `git cherry`'s `+` commits to `reconciled_patch_on_main`.
  - The new functions are `without_lines` (the hunk filter, which rewrites the counts), `_patch_ids` and `_commits`.
  - `PATCH_LOG_ARGS` fixes the diff form: fixed prefixes, and no colour, external diff, textconv or renames. A user's
    git config therefore cannot change what is hashed.
- **`seldon/core/kept_events.py`**: `reconciled_lines(store_file)` returns the raw store lines under every id a
  reconcile record names.
- **Both callers inherit the change** (SEL-135, one definition): R41's `blocked_completion` and the merge finish's
  `parts_reading.contained` (SEL-233).
- **Fail closed.** A git read that fails, or an event store block that does not load, leaves the commits as
  `git cherry` read them and names why.
- **`common_dir` stores are unchanged.** Such a store is never in a diff.
- **Configuration:** no new tunable. The store path comes from `seldon.yaml` `event_store`.
- **Cost:** the extra reads run only when a `+` commit's patch touches the store and main holds reconciled lines.

## Tests

- **Red first** (`docs/evidence/reconciled_branch_on_main/red.txt`): 3 failed, 5 passed.
  - The 3 failures were the on-main cases: the filing's shape, the end-to-end Part count through `parts_reading`, and
    a commit of only reconciled lines.
  - The 5 passes were the guard cases, which held before the change and must still hold after it.
- **After the change**, the new file and SEL-233's
  `tests/test_a_part_on_a_cherry_picked_branch_counts_as_landed.py` gave **13 passed**:
  - `check: /opt/anaconda3/bin/python -m pytest tests/test_a_reconciled_kept_branch_reads_as_on_main_after_a_cherry_pick.py -q`
- **Regression:** the test files that import the completion gate, `parts_reading` or `kept_events`, run with `.env`
  and `-n 4`, gave **146 passed in 85 s**. The files were sel034, sel046, sel058, sel062 part C, sel070 A and B,
  sel111, sel125 and sel135.
- **Not run:** the whole suite, as the standards say.
- **The fixture is git's own cherry-pick.** Its premise is asserted in the test: the copy on main lacks the store hunk
  and `git cherry` prints `+`, as the filing found.

## Not done

- icsp_notebook and factory were not touched, and ICSP-013 was not redriven (What not to do).

## For factory

0. Before acting on this, check that the code is merged:
   `grep -q "def reconciled_patch_on_main" ../seldon/seldon/core/completion_gate.py`. That checks a function name,
   never a commit sha, because the dispatcher rebases.
1. A kept branch whose only differences from main are store lines that `kept_events_reconciled` already put on main
   now reads as on main in `completion_gate.branch_on_main`. That covers both R41 completion and the merge finish's
   Part count (`parts_reading`).
   - A launch's `part_complete` records now count at a replay's merge when the replay cherry-picked that launch's
     commits.
   - This holds whether the cherry-pick dropped the store hunk or the commit held only those lines.
2. The gate is loosened for nothing else. It still counts each of these as a difference:
   - any other line
   - a store line no reconcile record names
   - a named id whose line differs from main's byte for byte
3. ICSP-013 was not redriven and icsp_notebook was not changed. factory's ADDENDUM 02 workaround stands as filed. A
   new instance of `kind:parts_not_in_merge` whose `git cherry` `+` commits differ only by reconciled event lines would
   be a defect in this change.
