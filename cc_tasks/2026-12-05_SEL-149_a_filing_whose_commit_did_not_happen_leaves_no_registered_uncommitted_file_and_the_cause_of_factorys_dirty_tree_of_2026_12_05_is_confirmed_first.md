# SEL-149: a filing whose commit did not happen leaves no registered, uncommitted task file, and the cause of factory's dirty tree of 2026-12-05 is confirmed from the record first

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-04 23:50 EST. **Authored by:** factory coordinator, Desktop thread FCT-14, from a read-only diagnosis in the thread after he asked why eight refused tasks had not started an investigation.
**Governing:** AD-038-R20 (`seldon cc file` writes, commits and registers in one call, under the filing lock) and AD-038-R1 (the dispatcher reconciles its own records); factory F-052 and F-071 (the cause is found and stated before the fix). No new decision unless Part A finds one is needed.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.7M tokens. Basis: the build reference class (median actual 215k, 80th percentile 341k); a read-only diagnosis, then a change in one module with planted-case tests.
**Parts:** A 0.4, B 0.6.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/filing.py, seldon/commands/cc.py, tests/test_sel149_a_filing_leaves_no_registered_uncommitted_file.py, docs/evidence/sel149/

**Failure class:** kind:refused:dirty_tree | seen before: 41 stuck refusals in factory's dispatcher log since 2026-12-02 (23 on `seldon_events.jsonl`, 10 on `bank/grants/2026-12-05.yaml`, 8 on this task file) | cause: stated below as read by the thread, to be confirmed in Part A before anything is built (record: factory logs/seldon_dispatch.log lines 13329 to 13338; factory logs/factory_pages.log line 11332) | change: removes the cause once confirmed

Glob and read every sibling `*SEL-149*ADDENDUM*.md` first.

## His words (2026-12-04 23:31 EST, Desktop thread FCT-14)

"We had something refused twice. We got these dirty trees that should have triggered an investigation ... Eight tasks refused. What was causing that? Again, I'd rather not wait till it happens again and then say, oh my goodness, we had 8 things refused."

## What was observed (reproduce every line in Part A; the thread read it in about ten minutes and may be wrong)

- At 2026-12-05T04:06:42Z factory's tick filed `cc_tasks/2026-12-05_REVIEW-016_review_616_changed_lines_of_factory_code_merged_since_cc0b16ae.md` with `seldon cc file`. The file's mtime is 04:07:26Z. It was registered (task `455fcc46`).
- It was never committed. `git status` showed it staged (`A`). The dispatcher's pass of 04:13:20Z printed "NOT committed: a registered task file edited after registration" and refused every factory task as `dirty_tree`, eight of them, for two passes, until the coordinator committed the file by hand at 04:24:13Z (`3afd40a2`).
- The dispatcher committed a record of its own at 04:07:29Z (`e7672ba0`), three seconds after the file was written. The dispatcher takes the filing lock where its pass reads the tree (`commands/dispatch.py` line 770); the thread did not find it held around the record commits a pass makes while it launches and finishes work. An `index.lock` collision between two git writers is on record once in the same log (line 9775, `git_add_failed`).
- In `core/filing.py` `file_task`, a registration that is refused removes the file it wrote, and the comment there says why: a file left on disk dirties the tree and the dispatcher refuses the whole queue. A registration that succeeds while its path-scoped commit does not (`source_commit` null, which `commands/cc.py` documents as "registration did not commit") removes nothing. So the state the comment names as fatal is reachable by a second door.
- Since SEL-130's addendum, a filing also runs the library look, about 25 seconds in this thread's filings of 2026-12-04. If that runs inside the filing lock or between the write and the commit, the window in which another writer can meet the index is far wider than before 2026-12-04. Not checked.

## Part A: the cause, from the record

1. Read `core/filing.py`, `register_task_file` and its commit in `commands/cc.py`, `core/reconcile.py` line 389, and every place a dispatcher pass runs `git add` or `git commit` with whether the filing lock is held there. Read REVIEW-016's `artifact_created` event for its `source_commit`.
2. Reproduce in a temporary repository: a filing whose commit fails for a held `index.lock`. State what the code does today, with the test output.
3. Say which of the observations hold, with the event or line for each, and what the cause is in one sentence. Say whether the library look runs inside the lock and how long the lock is now held per filing, measured. Say what the 23 and 10 earlier dirty-tree refusals were and whether they share this cause or are another one; if another, name it and file it, and build nothing for it here. Write all of it to `docs/evidence/sel149/cause.md`. If the cause is not the one stated above, stop after this Part and say so in the RESULT's first line.

Acceptance:
- `check: test -f docs/evidence/sel149/cause.md` passes.

## Part B: the fix the cause calls for

Expected, if Part A confirms: a filing either commits its task file or leaves nothing registered and nothing on disk, and says which in its output; a commit that meets a held index waits and retries inside the call, within a stated bound. Tests first, seen red, in the file named in Touches. If Part A shows the dispatcher's own commits are the unlocked writer, name the smallest change that makes the two writers take turns, and build it only if it is inside these Touches; otherwise file it.

Acceptance:
- `check: python -m pytest tests/test_sel149_a_filing_leaves_no_registered_uncommitted_file.py -q -p no:cacheprovider` passes.

## What not to do

- Do not add a refusal or a gate. The fix removes a state; it does not police one.
- A check only reads.

## For factory

Write this section in the RESULT: what factory does with what landed, and whether the tick's own filings need any change.
