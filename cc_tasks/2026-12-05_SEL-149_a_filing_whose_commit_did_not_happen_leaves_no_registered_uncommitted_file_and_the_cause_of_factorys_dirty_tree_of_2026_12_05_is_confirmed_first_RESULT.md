# RESULT: SEL-149. The cause was confirmed, then fixed: a filing commits its task file, or leaves nothing registered and nothing on disk

**The cause stated in the task is the cause, with one correction.** The unlocked writer was the dispatcher's
**launch** record commit (`e7672ba0`), made after the pass had released the filing lock. The tick's `seldon cc file`
of REVIEW-016 met that commit on the git index. Its `git commit` failed on `index.lock`, and so did the
`git rm --cached` meant to undo its `git add`. The task was registered with `source_commit: null` and its file left
**staged**. The reconciler counts the index as tracked, so it read the file as "a registered task file edited after
registration", and c7 refused all eight of factory's tasks for two passes.

**Date:** 2026-12-05. **Task:** `cc_tasks/2026-12-05_SEL-149_…_confirmed_first.md`. There were no addenda.
**Recall used:** seldon:AD-038-R20, seldon:AD-038-R1. R20 is the contract (write, commit and register under the
filing lock, and delete the file on refusal) that the fix completes. R1 points to the dispatcher's own record commits
as the second writer.

## Part A: the cause, from the record

Full write-up: `docs/evidence/sel149/cause.md`. In short:

- Each observation was checked against an event or a log line. Observations 1 to 4 hold as the thread read them.
  Number 5 half holds. The library look runs **inside** the filing lock but **after** the commit, so it does not widen
  the write-to-commit window (about 2 s here).
- The lock hold was measured from factory's store since 2026-12-04 (`docs/evidence/sel149/lock_hold.py`,
  `lock_hold.txt`), from `artifact_created` to `filing_look_listed`, a lower bound. Median 65.4 s, p90 67.6 s, max
  77.2 s. The look takes a median 60.5 s, not the 25 s the thread saw, and timed out in 69 of 97 filings. No factory
  pass has yet been skipped on the lock; the pass waits up to 120 s.
- REVIEW-016 is the only task registration among 160 in factory since 2026-12-04 with `source_commit: null`.
- Reproduction: `docs/evidence/sel149/reproduction_today.txt` shows the base code (`03421b49`) with the planted held
  index ending in `A  cc_tasks/…REVIEW-016_planted.md` and `source_commit` null, which is factory's state at 04:13Z.
  All 8 tests were red on the base code (`red.txt`).
- The other refusals had two other causes, and nothing was built for either:
  - **23 on `seldon_events.jsonl`** (2026-12-02, 2 passes): another process appended event lines between a pass's
    reconcile and its c7 (`_written_after`, SEL-066), and the next pass cleared them. This is already filed in factory
    as `000205ed` (the event-store cut-over to git's common directory, AD-040), so no new filing was made.
  - **10 on `bank/grants/2026-12-05.yaml`** (2026-12-02, 1 pass): the tick wrote the grants file and committed it via
    `seldon commit-governed` 22 s later (`c6199fc9`), without holding seldon's filing lock. A pass read the tree in
    between. **Filed** to factory as consumer report `43fd9c4a`
    (`cc_tasks/2026-12-05_filing_from_seldon_the_ticks_bank_write_was_read_by_a_pass_before_its_commit.md`, factory
    commit `ea5152dd`).

## Part B: the fix

Tests came first: `tests/test_sel149_a_filing_leaves_no_registered_uncommitted_file.py`, 8 tests, all red on the base
code and green after the fix. The planted collision is real: the test writes `<git dir>/index.lock` when the task
file's `git add` returns, and git itself refuses the commit.

- `seldon/core/filing.py`:
  - `git_index_waiting` retries a git write that fails **only** on `index.lock`. It backs off from 0.05 s to 1 s,
    following git's `lockfile.c` timeout backoff. It is bounded by `filings.index_lock_wait_s`, default 30 s, which is
    ten times the longest dispatcher record commit seen (under 3 s on factory's 26 MB store). Any other failure, such
    as a hook's refusal, returns at once and is tested.
  - `file_task` registers with `require_commit=True`.
  - Its cleanup checks HEAD rather than the index, so a staged leftover is unstaged (with the same wait) and deleted.
    An unstage that still fails is named in the error, with the command that clears it.
  - `file_addendum` goes through the same wait.
- `seldon/commands/cc.py`:
  - `_commit_registered_file` sends add, commit and unstage through the wait, and says how long it waited.
  - `register_task_file(require_commit=…)`: a commit that still fails refuses with `filing_not_committed` before
    anything is created. Without the flag (`seldon cc register`), registration goes ahead as before, but its file is
    now left **untracked**, never staged, and the reconciler admits and commits untracked files.
  - A malformed `filings:` block refuses registration before anything is created.
- **What the output says.** On success, `seldon cc file` prints `filed: <repo>/<path> (task <id8>, commit <sha12>)`;
  under `require_commit` a success always has a commit. On failure it prints
  `ERROR: <path> was refused and removed: filing_not_committed: … git commit failed (after N tries over S s), the index
  held past W s: …; nothing was registered`.
- **The dispatcher's side**, the other writer, is outside Touches. It is named in `cause.md` and filed as **SEL-153**
  (`d1ad3ae7`): `core/dispatch.py` `commit_paths` should go through the same `git_index_waiting`. Holding the filing
  lock around record commits was rejected, because it would stall each launch behind a filing's roughly 65 s hold.
- No new decision. This completes AD-038-R20's own contract ("a refused filing leaves the project's tree as it was")
  for the one door that was open.

**Checks.**
- `test -f docs/evidence/sel149/cause.md`: passes.
- `python -m pytest tests/test_sel149_a_filing_leaves_no_registered_uncommitted_file.py -q -p no:cacheprovider`:
  8 passed.
- The related suites (`test_cc_register_commits*`, `test_desk002_registration_event_lines`, `test_sel023…`,
  `test_sel040_addendum…`, `test_sel014r…`, `test_above_band…`, `test_sel130…`, `test_sel011…`, `test_sel029…`):
  147 passed.
- Full suite (`python -m dotenv -f .env run -- python -m pytest tests/ -q -p no:cacheprovider -n 6`, with
  PYTHONPATH set to the worktree): **5438 passed, 8 skipped in 2751.74 s (45:51), EXIT 0**.

## For factory

- **What factory does with what landed: nothing to build.** The tick files with `seldon cc file`
  (`coordinator_tick.py:1436-1450`). Once this merges, that call either commits the task file (waiting up to 30 s for
  an index held by the dispatcher's record commit) or exits 1 with `filing_not_committed … was refused and removed`,
  leaving nothing registered and nothing on disk. The tick already turns a non-zero exit into a `TickError` naming
  the output. Its FAC-39 R-03 crash-recovery path, which handles a filing whose `cc file` did not return cleanly, now
  never finds a registered and uncommitted file to recover.
- **Whether the tick's own filings need a change: no change is required.** One observation for factory to weigh: the
  tick discards `cc file`'s output when the call succeeds. Before this fix, that output carried the only warning that
  the commit had failed, and nobody saw it. After this fix that state cannot arise from `cc file`, so the remaining
  output is informational.
- `filings.index_lock_wait_s` can be set in factory's `seldon.yaml` if 30 s is ever too short for its store. Check one
  number. The tick's `command_timeout_s` is 180 s (`coordinator_tick.yaml:64`). A filing's worst case is the filing
  lock wait (120 s, only if a pass holds the lock that long; a pass holds it for seconds), plus this wait (30 s, only
  against a held index), plus about 65 s of recall and look. That totals 215 s. The typical case is about 70 s. A
  timeout that kills `cc file` mid-filing is the case FAC-39 R-03 recovers.
- The bank write window is factory's to answer: filing `43fd9c4a`.

**Spend:** 208,209 tokens in all, against an estimate of 0.7M (part_complete: Part A 192,689 at 840 s, Part B
208,209 cumulative at 3,788 s, most of it the 46-minute suite).
