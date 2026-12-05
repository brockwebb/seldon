# SEL-149 Part A: why factory's tree was dirty on 2026-12-05, from the record

**Cause, in one sentence.** The tick's `seldon cc file` of REVIEW-016 committed its task file while the dispatcher,
which had released the filing lock to launch `9a06e548`, was committing its own record (`e7672ba0`). Both writers
used the git index. The filer's path-scoped `git commit` failed on `index.lock`, and so did the `git rm --cached` meant
to undo its `git add`. Registration went ahead with `source_commit: null`, so the task was registered with its file
left **staged** (`A`). The reconciler counts the index as tracked, so it read that file as "a registered task file
edited after registration", and c7 refused all eight of factory's tasks.

The cause the thread stated is confirmed, with one correction. The unlocked writer is the dispatcher's **launch**
record commit. The pass releases the filing lock before it launches (`commands/dispatch.py:2017`,
`_release_filing(filing)` after `pass_alarms`), so every record commit made at launch or finish runs outside the lock.
The thread's second door is also confirmed. When a refused registration's commit fails, `file_task` removes the file.
When a registration succeeds but its commit fails, nothing is removed.

## The record, observation by observation

| # | Observation (task file) | Holds? | Record |
|---|---|---|---|
| 1 | Filed at 04:06:42Z by the tick with `seldon cc file`; mtime 04:07:26Z; registered as `455fcc46` | **Holds.** The tick's line was written at 04:06:42Z. The file mtime is `2026-12-04T23:07:26-0500` (`stat`). `artifact_created` is at 04:07:28.406Z with actor `coordinator-tick` | factory `logs/factory_pages.log:11332` ("filed factory: cc_tasks/2026-12-05_REVIEW-016_…"); factory `seldon_events.jsonl:19278` |
| 2 | Never committed; staged (`A`); the 04:13:20Z pass refused 8 tasks as `dirty_tree` for two passes until `3afd40a2` at 04:24:13Z | **Holds.** That `artifact_created` has `"source_commit": null`, the only null among 160 task registrations in factory since 2026-12-04 (`lock_hold.txt`). Eight `dispatch_stuck` events came at 04:13:20–21Z, and a ninth at 04:19:01Z (OODA-294, filed in between). Each was `criterion: dirty_tree`, `unreconciled: … "a registered task file edited after registration"`. `3afd40a2` (`desktop: task: …REVIEW-016…`, 04:24:13Z) is the only commit of the file | factory `logs/seldon_dispatch.log:13329-13338`; `seldon_events.jsonl:19298-19304, 19319`; `git log` in factory |
| 3 | The dispatcher committed a record at 04:07:29Z (`e7672ba0`), three seconds after the write. The pass takes the filing lock only to read the tree. An `index.lock` collision is on record once (line 9775) | **Holds.** `e7672ba0` committed at 04:07:29Z. Its subject says "4 line(s)" but it added 5: the dispatcher's 04:07:25.8–27.4Z launch lines for `9a06e548` and the tick's `artifact_created` at 04:07:28.4Z. So the dispatcher was reconciling, adding and committing the store from about 04:07:27.4Z to 04:07:29Z, the same window in which the filer's commit ran (between the 04:07:26Z write and the 04:07:28.4Z `artifact_created`, which registration writes after its commit). The lock is released at `commands/dispatch.py:2017`, before `_launch*` and its `_record_and_push` (`:2035`, `:2041`, `:2094`, `:2149`, `:2193`). Line 9775 is `record: seldon_events.jsonl NOT committed (git_add_failed): fatal: Unable to create '…/factory/.git/index.lock': File exists.`, the same collision seen from the dispatcher's side | factory `git show -s e7672ba0`; `seldon_events.jsonl:19273-19278`; `logs/seldon_dispatch.log:9775` |
| 4 | A refused registration removes its file; a registration whose commit fails removes nothing | **Holds.** `core/filing.py` `file_task` removes the file only in its `except (ValueError, FileNotFoundError)`. `commands/cc.py` `_register_task_file`, on `_commit_registered_file` failure, only says a warning ("the standing dispatcher's next pass commits it") and creates the artifact. The tick logs none of the `cc file` output except its own `filed` line (`coordinator_tick.py:1436-1450` captures it), so the warning was printed to nobody | code at base `03421b49` |
| 5 | Since SEL-130's addendum a filing runs the library look (about 25 s), maybe inside the lock or between write and commit | **Half holds.** The look runs **inside the filing lock** but **after** the commit. Registration commits the file, creates the artifact, then runs recall, then the look, then commits its event lines. So the look does not widen the write-to-commit window (about 2 s here). It does lengthen how long the lock is held. Measured on factory since 2026-12-04, from `artifact_created` to `filing_look_listed` (a lower bound on the hold after the commit): median **65.4 s**, p90 67.6 s, max 77.2 s. The look itself takes a median 60.5 s and timed out in 69 of 97 filings (`prior_art.filing_look.timeout_s`), so it runs about 60 s, not 25 s. No dispatcher pass in factory's log has yet been skipped on the lock ("this pass evaluated nothing": 0), and the lock wait is 120 s | `docs/evidence/sel149/lock_hold.py`, `lock_hold.txt`; `grep -c` on factory's dispatch log |

**Why it was the index lock and not some other refusal.** A hook that refuses a commit refuses it the same way every
time. The `git rm --cached` after it would then have succeeded and left the file **untracked**. The reconciler admits
an untracked registered task file (`core/reconcile.py:377`, class `task_files`, "cc register") and commits it on the
next pass, with no refusal. The file was found **staged**, so the unstage failed too. Only a git-level failure on the
index fails both `commit` and `rm --cached`, and git's only such failure that clears by itself is a held
`index.lock`. The tick dropped the registration's warning (observation 4), so the exact stderr is not on record. The
reproduction below shows that a held index produces exactly the observed state.

## Reproduction (Part A step 2)

`tests/test_sel149_a_filing_leaves_no_registered_uncommitted_file.py` plants a second git writer. When the task file's
`git add` returns, the test writes `<git dir>/index.lock`, and a timer removes it 0.6 s later (1.0 s in the `file_task`
case). Git itself then refuses the commit. On the base code (`03421b49`), `docs/evidence/sel149/reproduction_today.txt`:

```
AssertionError: the commit gave up on a lock held 0.6 s: git commit failed: fatal: Unable to create '…/repo/.git/index.lock': File exists.
AssertionError: registered with source_commit null; tree: 'A  cc_tasks/2026-12-05_REVIEW-016_planted.md\n M seldon_events.jsonl\n'
```

The second line is factory's state at 04:13Z, reproduced: registered, `source_commit` null, file staged. Every test in
the file was red on the base code (`red.txt`: 8 failed).

## The earlier dirty-tree refusals: two other causes, neither this one

From factory's `dispatch_stuck` events since 2026-12-02 with `criterion: dirty_tree`, grouped by dirty path:

| Count | Path | When | Passes | `why` | Cause |
|---|---|---|---|---|---|
| 23 | `seldon_events.jsonl` | 2026-12-02 06:43:43Z – 07:36:57Z | 2 | "written after this pass reconciled (class event_store); the next pass commits it (AD-038-R1)" | **Another cause.** Another process appended event lines while the pass was between its reconcile and c7. The pass committed the store and then read it dirty again. `_written_after` (`commands/dispatch.py:550`, SEL-066) names this state, and the next pass commits it. Nothing was registered and nothing failed to commit. It persists because factory's store is still tracked in its tree. The change that removes it is factory's event-store cut-over to git's common directory (AD-040), already filed in factory as `000205ed`, "filing from seldon: the event store cut over in every repository after SEL-096". No new filing is needed. It has not recurred since 2026-12-02 07:36Z. |
| 10 | `bank/grants/2026-12-05.yaml` | 2026-12-02 01:50:17Z | 1 | "not machine-written governed state" | **Another cause.** The coordinator tick wrote the week's grants file and committed it with `seldon commit-governed` (`c6199fc9`, `desktop: bank: 2026-12-05.yaml`, 01:49:35Z). The pass that fired at 01:49:13Z read the tree between that write and that commit. The tick's bank write and commit do not hold seldon's filing lock. Its operator-move step does (`coordinator_tick.py` `seldon_primary_locks`, FAC-67 N4). Nothing failed to commit, and the next pass was clean. **Filed** to factory as a consumer report: `43fd9c4a`, `cc_tasks/2026-12-05_filing_from_seldon_the_ticks_bank_write_was_read_by_a_pass_before_its_commit.md` (factory commit `ea5152dd`). |
| 8 (+1) | `cc_tasks/2026-12-05_REVIEW-016_…md` | 2026-12-05 04:13:20Z – 04:19:01Z | 2 | "a registered task file edited after registration" | **This cause** (above). |

## What Part B builds, and what it files

- **Built (inside Touches).** In `core/filing.py`, a git write that meets a held index waits and retries:
  `git_index_waiting`, bounded by `filings.index_lock_wait_s` (default 30 s, ten times the longest dispatcher record
  commit seen), with a backoff from 0.05 s to 1 s, the way git's own `lockfile.c` waits for the ref locks it is told
  to wait for. Any other failure is returned at once. The task file's add, commit and unstage go through it, in both
  `commands/cc.py` `_commit_registered_file` and `file_addendum`. `seldon cc file` registers with `require_commit`, so
  a commit that still fails refuses (`filing_not_committed`) before anything is created, and the file is unstaged and
  removed. The cleanup tests HEAD, not the index, so a staged leftover is no longer kept.
- **Named, not built (outside Touches).** The other side of the same collision is the dispatcher's own record commits
  meeting a filer's or a session's index (`git_add_failed`, factory dispatch log line 9775). The smallest change that
  makes the two writers take turns there is for `core/dispatch.py` `commit_paths` (its `stage`, `rm --cached` and
  `commit`) to go through the same `filing.git_index_waiting`. It is filed as SEL-153 (`d1ad3ae7`, `cc_tasks/2026-12-05_SEL-153_the_dispatchers_record_commits_wait_for_a_held_index_as_a_filings_commit_does_since_sel149.md`). Holding
  the filing lock around every record commit would be a heavier change: it would stall each launch behind a filing's
  roughly 65 s hold.
