# RESULT: SEL-162, a fix for a fault that has recurred launches after finished work and before the rest, as a class named once in configuration

**Task:** `9b2e3ae0`. **Decision:** AD-034 ADDENDUM 35
(`docs/design/AD-034_ADDENDUM_35_a_fix_for_a_fault_that_has_recurred_launches_after_finished_work_and_before_the_rest.md`).
**Evidence:** `docs/evidence/sel162/`.

Recall used: seldon:2026-12-04_SEL-142_filing_4584424b_is_answered_finished_work_lands_first_a_replay_says_what_it_lands_and_no_write_defaults_to_human_RESULT, seldon:2026-12-06_SEL-157_after_action_on_2026_12_01_to_12_06_what_went_wrong_in_what_order_what_fixed_it_and_how_a_fix_reaches_the_front_of_the_queue_RESULT

- SEL-142 gave the form: a set handed to `fifo` and sorted ahead of first filed. I added a second set (`fixes`) behind
  its `first`, so finished work still goes ahead.
- SEL-157 gave the readers: the replay imports the after-action's `evidence/lib.py` and the same window, so its
  numbers can be set beside section 2's.

## Second launch (2026-12-09 23:26 UTC)

The first launch (09:03 to 10:59 UTC, worktree `partitioned-greeting-pie`) finished, but its merge was blocked
`regate_red` (issue 9cd5d445). The gate ran 1 failed, 5711 passed, 8 skipped. The one failure was
`tests/test_dispatch_parallel.py::test_a_supervisor_killed_alone_has_its_orphaned_session_terminated`, which asserts
`orphaned_session_terminated is True` and got `False`.

That failure is not this task's:
- The test exercises the orphan-termination path (`dispatch_worktree._reap_stale`), which this change does not touch.
- The same test failed on the gate of SEL-136, an unrelated task (`logs/dispatch/2026-12-04_SEL-136_*.gate.log`).
- On this branch it passed 3 of 3 times alone.

I filed it as issue a639de6e. This launch carries the first launch's three commits unchanged (cherry-picked onto
today's main with no conflict), plus this section. Main added no new `fifo` caller or stub since then.

On this branch the task's tests and their neighbours pass: 251 passed. These are the SEL-162 tests, finished-work,
concurrency, `test_dispatch`, `test_sel054_launch_path`, both `test_sel098_*` and the three updated stub files.

## What was built

- **The class** (`seldon/core/fix_first.py`). `dispatch.recurring_fix_first: {min_seen: 2, register:
  ../factory/state/failure_classes.json}` in `seldon.yaml`, with its reason in the file. A candidate is a member when:
  - its `**Failure class:**` line (factory DN-019 D3) says "seen before" at least `min_seen` and "change: removes the
    cause"; the line is read with factory's own `LINE_RE`, copied with its FAC-246 amendment;
  - and the register holds the line's key as a failure class (not a candidate group, FAC-272) counting at least
    `min_seen` tasks.

  The register's count must reach the parameter as well as the author's. Without that, an author could set a
  priority by writing a number.
- **The order** (`dispatch.fifo(rows, lane, first, fixes)`): the lane, then finished work waiting to land, then the
  class, then the rest, first filed within each. `evaluate_queue` passes the members, so every pass and status view
  uses the same order. A project without the key orders exactly as before.
- **The one record.** A task that claims the class (count and change) without the register behind it is ordered as
  ordinary work. One `dispatch_fix_first_ordinary` record per task, key and reason says why (`no_register_entry`,
  `register_count_below_min_seen`, `register_unreadable`), written from `pass_alarms`, never on a dry run.
- **Config** is validated at load: unknown keys, `min_seen` < 1 or a bool, and an empty register path are refused.
  The register path resolves against the primary checkout, because factory's register is gitignored and lies only
  there.

## Step 1: the order before

`docs/evidence/sel162/observed.md`. The order was first filed, with two exceptions: the coordination lane (SEL-054)
and finished work waiting to land (SEL-142).

## Step 2: the share the class would have held

`replay.out.txt`, min_seen 2, with the register's count taken at each task's filing:

| repository | tasks in window | with a line | claiming | members | share |
|---|---|---|---|---|---|
| seldon | 94 | 29 | 11 | 5 | 5% |
| factory | 217 | 46 | 13 | 5 | 2% |
| squiddy | 65 | 16 | 1 | 1 | 2% |
| critical-thinking-ai | 73 | 6 | 1 | 0 | 0% |
| all four | 449 | | | 11 | 2% |

The share is far under a fifth, so the definition was not tightened. Reading the register as it stands today gives
the same members (`replay_register_now.out.txt`).

15 claims were ordered as ordinary work:
- 10 name a candidate group with 0 failures, not a failure class: `paths:factory:scripts/coordinator_tick.py` ×5,
  `paths:factory:scripts/age_watch.py` ×4 and `paths:critical-thinking-ai:findings.yaml`. Their "seen before"
  counted fixes, not failures.
- 4 name one of two keys the register does not hold: SEL-130 `kind:governing_unverified`, where the register's key is
  `kind:stuck:governing_unverified`; and SEL-132, SEL-135 and SEL-145 `paths:seldon:seldon/commands/dispatch_worktree.py`.
- 1 names a class with 0 counted tasks: SEL-131 `seldon:filing`.

With the header alone (no register), seldon would have admitted 11 tasks (12%) and factory 13 (6%).

## Step 3: tests, red first

`tests/test_sel162_a_recurring_faults_fix_launches_first.py`, 22 tests. Red at first: collection failed with
`ImportError: cannot import name 'fix_first'` (`docs/evidence/sel162/red.txt`). All 22 now pass. They cover the
task's four cases with planted tasks:
- a member filed after ten ready tasks launches next when a slot frees (`plan_launches`, one free slot);
- within the class, the order is first filed;
- a claim with no register entry keeps its filed place, and the pass writes exactly one record for it (none on a dry
  run);
- finished work, and the lane before it, still go ahead of the class.

Other tests run:
- The neighbouring order and dispatch tests: `test_finished_work_lands_first`, `test_dispatch_concurrency`,
  `test_dispatch`, `test_sel054_launch_path` and both `test_sel098_*`. 83 + 133 passed.
- A wider set of 18 files that touch `evaluate_queue` or the config: 283 passed and 6 failed. All 6 failures were
  harness stubs of `D.fifo` with the old signature, in `test_sel086_part_a`, `test_sel083_held_reservation_remedy`
  and `test_sel075_parallel_ruling`. I updated the stubs (commit `cdd1b496`), and those three files now pass 34 of 34.
- The whole suite was not run in the session (constitution section 5: the merge gate selects and runs it).
  `seldon gate plan` says the gate will run the full tier (`coverage_map_stale`).

## Step 4: the week replayed

`replay.py` uses the shipped `fix_first.judge`. It re-walks each repository's actual launch slots: a relaunch keeps
its slot, the first-filed waiting member takes the next one, and displaced tasks follow in filing order.

| repository | members | filed to launch, median, actual | replayed | other tasks, actual to replayed |
|---|---|---|---|---|
| seldon | 5 | 6.7 h | **0.6 h** | 8.5 h to 8.8 h |
| factory | 5 | 0.8 h | 0.4 h | 4.4 h to 4.5 h |
| squiddy | 1 | 7.3 h | 2.4 h | 11.4 h to 11.4 h |

Against the after-action's 8.3 h for all 42 seldon fix tasks, a seldon member would have waited a median of 0.6 h.
The members were SEL-124 (7.4 to 0.1 h), SEL-134 (6.7 to 0.6 h), SEL-143 (6.3 to 0.6 h), SEL-147 (5.8 to 1.1 h) and
SEL-151 (24.8 to 0.7 h). Factory FAC-308 went from 72.8 to 0.4 h.

Limits:
- A member's own holds (`After:` edges, the spend band, premises) are not modelled, so the replayed wait is a lower
  bound.
- The register's classes and keys are today's.

## Stop condition

Not met. The register can be read from seldon's side through a configured path, and it holds instances from seven
repositories. A consumer that sets the key without a readable register admits no claim, and each claim is recorded as
`register_unreadable`. With no `register` key, the header alone decides (Amendment 35.3).

## Outside the Touches line

- `seldon/core/fix_first.py`: the class, kept as its own module the way `lane.py` is.
- `seldon/commands/dispatch.py`: `evaluate_queue` and `_fix_first_records`.
- The addendum.
- The three test stubs above.

## Spend

The task estimated 0.8M tokens. `seldon dispatch part-complete --part A` reports the reading.

## For factory

Seldon now launches a fix ahead of other work when its `**Failure class:**` line reaches two things: the
recurring-fix class (`seen before` ≥ 2, `change: removes the cause`), and a failure class in factory's register
(`state/failure_classes.json`) with ≥ 2 tasks. This holds once a repository sets `dispatch.recurring_fix_first` in
its `seldon.yaml` (seldon has).

The template line that makes a fix carry the class correctly is `templates/ooda_task.md` line 157, the same in
`review_task.md` line 104 and `diagnosis_task.md` line 80:

    **Failure class:** <key from the lookup> | seen before: first | cause: <the cause> (record: <path:line or event id>) | change: removes the cause | sfv: <...>

Two things in the week's lines kept 15 claims out of the class:
1. The key must be a failure class, not a candidate group. 10 of the 15 copied a `paths:` candidate key, e.g.
   `paths:factory:scripts/coordinator_tick.py`, `paths:factory:scripts/age_watch.py`. The paragraph above line 157
   already says a candidate offers no key. Proposed: say at line 157 that only a failure-class key orders the fix
   ahead.
2. `seen before` must be the lookup's count of the class's failures, not the count of fixes or tasks that touched
   the path. Its example reads `first`, so a fix that copies it literally is never in the class.

The ordering reads the register's own count as well as the line's, so a higher number on the line changes nothing.
