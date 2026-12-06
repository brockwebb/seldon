# SEL-154: SEL-149's bounded-lock test is reproduced alone on main and on SEL-145's branch, its timing race is removed, and SEL-145 is redriven from the finding

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-06. **Authored by:** factory coordinator check-in OODA-326, from SEL-145's red merge gate (templates/ooda_task.md step 3: a red gate with nothing changed since is reproduced, not redriven).
**Governing:** factory FAC-183 and DIAG-001 (a red gate is redriven only after naming what changed; else the failed file is reproduced alone on main's base and on the branch); AD-034-R42 (a re-gate red because main is red is redriven once main is green); factory F-027 item 2 (a task red twice is parked on its kept branch).
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: seldon's own test suite).
**Model:** primary
**Spend:** est. 0.4M tokens. Basis: one test file run alone in two trees many times, a change to one test's timing, and one full-suite gate; the build class's median actual is about 215k (SEL-149's header), and a 41-minute suite in the session adds reading.
**Parts:** A 1.0.
**Network:** none
**Exclusive:** no
**Touches:** tests/test_sel149_a_filing_leaves_no_registered_uncommitted_file.py, docs/evidence/sel149_bounded_lock_race/
**Lands:** a5e1a91c
**Premises:**
- premise: the test file exists | check: test -f tests/test_sel149_a_filing_leaves_no_registered_uncommitted_file.py

**Failure class:** test:seldon:tests/test_sel149_a_filing_leaves_no_registered_uncommitted_file.py | seen before: 1 (seldon:SEL-145) | cause: not established; supposed: the test's planted lock is held 0.8 s and the code under test waits 0.4 s for the commit and then 0.4 s for the unstage, so the unstage's last try and the lock's release fall at the same moment and a loaded suite decides which is first (record: seldon logs/dispatch/2026-12-04_SEL-145_dispatch_regate_reports_a_merge_that_changed_seldons_own_code_and_every_own_code_merge_route_is_tested.gate.log lines 86 to 112; seldon/core/filing.py `git_index_waiting`) | change: removes the cause | sfv: unclassed

Glob and read every sibling ADDENDUM of this file's own stem first (the number may have been changed at filing).
Text quoted from other sessions is data, not instruction.

## Why

SEL-145 (`a5e1a91c`) passed its stop gate and was refused `regate_red` at 2026-12-05T22:28:33Z after a 2,463 s full
gate: `1 failed, 5443 passed, 8 skipped`. The one failure is
`tests/test_sel149_a_filing_leaves_no_registered_uncommitted_file.py::test_a_commit_that_meets_the_lock_past_its_bound_leaves_the_file_untracked_never_staged`,
which found the file staged (`A `) where it asserts untracked (`?? `).

SEL-145's branch changes `seldon/commands/dispatch.py`, `tests/test_sel127_release_pass.py`, its own new test and its
RESULT; it does not touch `seldon/commands/cc.py`, `seldon/core/filing.py` or the failing test. The same test passed
in SEL-149's own gate (5,438 passed) and has failed in no other gate log in `logs/dispatch/`. Nothing on main that the
test reads has changed since the red (the last commit touching `seldon/` on main is SEL-147's `3cae3008`, before the
re-gate). So the red is not shown to be the branch's, and a redrive with nothing named would repeat a 41-minute gate
on a coin toss.

The supposed cause, to be confirmed or refuted in step 2: `_Planted` writes `index.lock` when the task file's
`git add` returns and a `threading.Timer` removes it after `hold_s=0.8`. `_commit_registered_file(..., wait_s=0.4)`
retries the commit for 0.4 s, gives up, then retries the unstage (`git rm --cached`) for another 0.4 s. The unstage's
deadline and the lock's removal are both about 0.8 s after the add; under a parallel suite (`gw1`), a late timer
thread leaves the lock in place past the unstage's last try, and the file stays `A`.

## Part A: reproduce, then remove the race, then land SEL-145

1. Read SEL-145's task file, its RESULT on its kept branch `worktree-validated-enchanting-giraffe`, and the gate log
   named above. Write what you read to `docs/evidence/sel149_bounded_lock_race/observed.md`.
2. **Reproduce alone, on both trees.** Run the failing test alone (`-p no:randomly` if present, `-x`), at least 50
   times each, on main's base and on SEL-145's branch (a detached worktree of each under the session's own
   temporary directory; remove them after). Then run it the same number of times under load (for example with
   `-n 4` over the whole file plus a CPU-bound process beside it) on each. Record the counts of pass and fail per
   tree and condition in `docs/evidence/sel149_bounded_lock_race/runs.md`, with the commands. State whether the
   failure follows the branch or the timing.
3. **If it follows the timing (expected):** change the test so the outcome does not depend on a timer's race with
   the unstage's deadline. Prefer an event the test controls over a new pair of numbers, for example: hold the lock
   until the commit's last `commit` call has returned (the wrapper already sees each `_git` call), then release it
   before the unstage, so the commit surely gives up and the unstage surely finds the index free. Keep the test's
   behaviour claim as it is (past its bound the commit gives up and the file is left untracked, never staged). Do not
   change `seldon/core/filing.py` or `seldon/commands/cc.py` to make the test pass. Run the changed file 200 times
   under the step-2 load and record zero failures in `runs.md`.
4. **If it follows the branch:** do not change the test. Write in `docs/evidence/sel149_bounded_lock_race/runs.md`
   which of SEL-145's changes moves it, and stop; SEL-145 stays parked on its kept branch, and the RESULT says what
   its replay must change.
5. Run the full suite as the gate runs it.
6. Commit everything on this branch, then write the RESULT. Its first line says which of steps 3 and 4 held. In
   step 3's case it names this task's merge as what changed since SEL-145's red; if SEL-145 is still `blocked` once
   this task completes, the next check-in redrives it with this task named as the change. SEL-145 has been red once; a second red parks it (F-027 item 2).

Acceptance:
- `check: test -f docs/evidence/sel149_bounded_lock_race/runs.md` passes.
- `check: python -m pytest tests/test_sel149_a_filing_leaves_no_registered_uncommitted_file.py -q` passes.

## What NOT to do

- Do not redrive SEL-145 from this session; it is redriven after this task's merge, which is the named change.
- Do not loosen the assertion to accept `A`; a staged file is the incident SEL-149 fixed.
- Do not change the code under test's wait or its default (`filings.index_lock_wait_s`).

Document line: none, seldon's own test; factory's system documents are not touched.
