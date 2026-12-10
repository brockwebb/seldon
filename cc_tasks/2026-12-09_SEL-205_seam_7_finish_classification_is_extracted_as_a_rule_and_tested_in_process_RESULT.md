# RESULT: SEL-205, seam 7: finish classification is extracted as a rule and tested in process

**Done.** The if/return cascade in `finish_session` is now `classify_finish(facts, *, hard_stops, andon,
interruption)` in `seldon/core/finish_rule.py`. That module imports only the standard library.
`finish_session` gathers the facts (exit code, RESULT committed on the branch, Stop gate, `green`, the breaker,
database failure, graph state, terminal states, model receipt, the redrive limit). It then applies the outcome:
`_merge` on `merge`, `_finish_unreadable` on `database_unavailable`, and `_finish_unmerged` with the rule's record for
every other outcome.

Three facts are readers, asked only when the cascade reaches them, as the inline cascade read them: the hard stops
and the andon (each a full read of the event store), and the interruption reading (which stamps `ended_at`). This is
SEL-196's departure for `coverage_decision`.

No event, refusal, exit code or merge outcome changed (AD-041-R8). The finish set is green on the branch, both serial
transcript cases pass unedited, and 8 seeds fail the same tests on base and branch.

Of the plan's three whole-pass tests, **two were retired and one kept**, each decided by a hand-made break of its
wiring. The saving is **about 17 test-s in SEL-186's terms** (16.6 to 17.7). That is inside the predicted band of 0
to 26 s; the plan's 80 to 110 s is refuted.

**Date:** 2026-12-09. **Task:** `cc_tasks/2026-12-09_SEL-205_seam_7_finish_classification_is_extracted_as_a_rule_and_tested_in_process.md` and its ADDENDUM 01 (resume on the kept branch after the operator's restart; applied, see "Resumed" below).
**Recall used:** SEL-196. Its `hand_made_breaks.txt` and `tools/breaks_report.py` set the form of this seam's breaks record and report: per-label failing tests, each marked as in-process or whole-pass, then a verdict per test. The other hits (SEL-203, SEL-190, SEL-187, SEL-195, SEL-184, SEL-192, SEL-193) were read by title and reason. The Part A session had already taken the rule-seam method from them, and it is in `prediction.md`.
**Spend:** 145,502 tokens at `part_complete` Part B (this session, est. 0.6M for the task, Part B share 0.7), wall 3,398.5 s. Part A's `part_complete` was recorded at 14:03:07Z by the session the restart ended.

## Resumed (ADDENDUM 01)

- **Cherry-pick needed: yes.** The launch gave a fresh worktree (`eventual-yawning-waterfall`) from main at
  `8203eaa2` without `a07683f6`, so I cherry-picked it as `21f56f37`. Part A was not redone, and
  `part-complete --part A` was not run again.
- **The old worktree `serialized-forging-koala` still existed.** I read its uncommitted files there:
  - `tests/test_finish_rule.py`: **kept, changed.** `green` is now a fact (`facts["green"]`), not something the rule
    computes. The gate-never-ran case now passes `green=False`, which is what the shell computes for it. Before any
    module existed, it was **seen red here** (collection ImportError, `data/red_before_module.txt`, re-run in this
    session) and committed red (`e78fcaa6`).
  - `seldon/core/finish_rule.py`: **kept, changed.** The draft rule called `is_green` itself. The cut-off session's
    last step was to make `green` a fact the shell computes. I finished that step: the breaker branch reads
    `facts["green"]`. `is_green` stays in the module as a pure function. `dispatch_worktree.is_green` is the same
    object, kept for its other readers (`lost_landing`, `remerge_breaker_green`).
  - `seldon/commands/dispatch_worktree.py`: **kept, changed.** The shell computes `green = is_green(...)` once. It
    uses `green` for the breaker's record or stop, as before, and passes it to the rule. Two lines over 120
    characters were rewrapped.
  - `docs/evidence/sel205/data/red_before_module.txt`: **replaced** by this session's own red run of the test file.
  - `docs/evidence/sel205/tools/breaks.py`, `launch.sh`, `run.sh`: **kept.** I changed `breaks.py`'s branch RB6 to
    match the `green` fact. I added two wiring breaks: WB6 drops the log path and WB7 drops the observed graph state,
    both from the finish record. The first plan test asserts both fields, and the prediction had not listed them.
  - Added in this session: `tools/breaks_report.py` (SEL-196's, re-pointed) and `tools/seed_compare.py`.

## This seam

**Tests moved and kept** (`docs/evidence/sel205/hand_made_breaks.txt`, `before_after.md` section 1):

| test (`tests/test_dispatch_launch.py`) | SEL-186 s | verdict | deciding break |
|---|---:|---|---|
| `test_a_failing_session_blocks_the_task_and_is_never_retried` | 10.70 | **retired** | it catches WB2, WB3, WB4, WB6, WB7, and the serial transcript catches each of them too. It does not catch WB5 (a blocked task relaunched), so its "never retried" assertion had no force of its own |
| `test_a_zero_exit_with_no_result_file_still_blocks` | 7.76 | **retired** | it catches WB2 and WB3, and the transcript and others catch both too |
| `test_a_result_not_committed_on_the_branch_still_blocks` | 7.43 | **kept** | WB1 (the RESULT read from the worktree's disk instead of the branch) is caught by this test **alone** |

- The rule claims now live in `tests/test_finish_rule.py`: 37 in-process tests, with at least one per outcome of the
  cascade, plus its order, which readers are asked, and the names it shares with `interruption`, `models`, `stations`
  and `dispatch_worktree`.
- `tests/test_finish_rule.py` catches all six rule breaks (RB1 to RB6) on the branch.

**Seconds** (`before_after.md` section 2). These are JUnit test-seconds at `-n 4`, from runs back to back. The load
was 38 to 73 on 10 cores, from other sessions. The touched files plus the serial transcript took **536.0 test-s on
the base and 472.3 on the branch**.

That difference is mostly load. The two retired tests held 23.0 s of the base run. So the saving is stated in
SEL-186's terms: **18.46 s retired, less 0.8 to 1.9 s for the rule file**.

**Predicted against actual** (`before_after.md` section 3):

| | verdict |
|---|---|
| H1, the rule is cheap (sum under 0.5 s, each under 0.05 s) | **refuted as stated.** The sum was 0.80 s and 1.95 s under xdist. The two pin tests (one imports `dispatch_worktree`) and first-on-worker setup cost the most; without them the sum was 0.12 s and 0.66 s. Serial at load 190, the name-pin import alone took 17 s |
| H2, the first two retired, the third kept | **holds** |
| H3, about 18.5 s saved, band 0 to 26 s; the plan's 80 to 110 s unreachable | **holds** (about 17 s) |
| H4, rule breaks caught in process; RB1 caught by nothing on the base | **branch half holds; base half refuted.** RB1 was caught on the base by three whole-pass tests about other things (SEL-042 rebase, FRICTION-002 kept worktree, DISP-004R unmerged push) |
| H5, no behaviour change; seeds unchanged; S01 and S11 catch nothing | **holds for behaviour.** The finish set is green (168 passed, 1 skipped, the same skip as the base). Every seed catches the same tests on both trees. **S11 catches 5 tests on both trees**, so the side claim about S11 was wrong |

**Finish-outcome assertions left for a later task** (`before_after.md` section 4): 22 files hold 50 assertion
statements that name an outcome of the cascade. They are listed by file and outcome, and this task did not edit
them. `launch_failed` (3) is decided before the cascade and stays in `finish_session`.

**Architecture** (`docs/architecture/dispatcher_architecture.md`): the finish-classification, gate-record and
merge-decision rows now name `core/finish_rule.py`, `core/gate_record_rule.py` and `core/merge_rule.py`, each marked
landed with its task. The `interruption.py` module row says the finish rule reads it.

## Replayed (ADDENDUM 02)

- Confirmed on main before acting: `git log --oneline main -- seldon/core/finish_rule.py tests/test_finish_rule.py`
  lists `e78fcaa6` and `f319112c`, and the RESULT on main (`3f60ac0e`) has its "Resumed (ADDENDUM 01)" section.
  Nothing was rebuilt, and no measurement was re-run.
- `seldon dispatch part-complete --part A` was run again in this launch (`worktree-ticklish-yawning-candy`), and
  passed its check: "Part A: planned share 0.3, tokens so far 53380, wall 26.4s". Part B was not recorded again: the
  merging launch's B (17:29:22Z) counts, because its finish landed.
- Part A was recorded again only because the earlier record (14:03:07Z) was on `worktree-serialized-forging-koala`,
  a branch the rule does not read as landed: its commit reached main as the cherry-pick `21f56f37`, so the branch is
  not an ancestor of main (`parts_reading`).
- **This second record's 53,380 tokens are this replay's, not Part A's work.** A Part CPI reading should not add them
  to Part A; Part A's work is the 14:03:07Z record.

## Checks

- `test -f docs/evidence/sel205/prediction.md`: passes.
- `test -f seldon/core/finish_rule.py`: passes.
- `grep -q classify_finish seldon/commands/dispatch_worktree.py`: passes.
- `test -f docs/evidence/sel205/before_after.md`: passes.
- `tests/test_dispatch_launch.py`, `tests/test_dispatch_serial_transcript.py` and `tests/test_finish_rule.py`, on the
  branch: 72 passed. On the base, the first two files: 37 passed.
- The finish set plus the rule file, on the branch: 168 passed, 1 skipped, EXIT=0.
- The whole suite was not run, and the reach table was not re-recorded (What NOT to do).

## What happens next

- The dispatcher rebases, gates, merges and completes. The dispatcher runs a promoted release, so the finish runs
  through `classify_finish` once a release holding this merge is promoted.
- **For the next finish-outcome task:** judge the 50 assertions listed in `before_after.md` section 4, each against
  `tests/test_finish_rule.py`. The RB1 finding names three whole-pass tests that carry "a non-zero exit with a
  committed RESULT blocks" as a side claim. None of them is a candidate to retire on that claim alone.

## Filed

Nothing filed.
