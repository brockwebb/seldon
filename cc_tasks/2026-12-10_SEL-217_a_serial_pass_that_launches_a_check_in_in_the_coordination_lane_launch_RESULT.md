# RESULT: SEL-217, a serial pass that launches a check-in in the coordination lane launches the first eligible build in the same pass

**Done, hypothesis held.** The serial pass now launches the first eligible build in place after it launches a lane
task, in the same pass and under the same lease. Replayed over factory's pass log for DIAG-007's window, all 19
passes that launched only a check-in had a build eligible at that pass by the record, so under the change they fall
from 19 to 0. Refutation needed fewer than 15.

**Date:** 2026-12-10. **Task:** `cc_tasks/2026-12-10_SEL-217_a_serial_pass_that_launches_a_check_in_in_the_coordination_lane_launch.md`
and ADDENDUM 01 (run the `check:` lines yourself), both read before starting.
**Commits on `worktree-ancient-wobbling-wand`:** `870a633b` (the change, its test, the replay), `3ce838e6` (two
defects the acceptance check found, each with a test).
**Recall used:** seldon:2026-12-09_DIAG-007_why_waiting_queue_factory_keeps_waiting_diagnosed_read_only, seldon:AD-038-R40
**Spend:** 172,141 tokens at `part_complete` Part A (est. 0.6M), wall 1616.6 s.

## Part A

### 1. Test first (`tests/test_a_serial_pass_launches_a_build_beside_its_check_in.py`)

Each scenario is a real `seldon dispatch once` against a scratch serial project with a coordination lane
(`^OODA-\d+`, one slot), using the stub `claude` and the per-process Neo4j test database. The pass itself is not stubbed.

- `test_one_pass_launches_the_check_in_under_its_supervisor_and_the_build_in_place`: one lane task and one eligible
  build. One pass launches OODA-010 under a supervisor (`lane: true`) and then FAC-1-build in place, in that order,
  and the build completes. **Red on main's code** (`f37d09c6` lineage, before `870a633b`): `'cc_tasks/FAC-1-build.md'
  in launched` failed because only the check-in launched.
- `test_a_pass_with_a_check_in_and_no_eligible_build_launches_the_check_in_and_ends`: one launch, as before. Green on
  main and after the change.
- `test_a_build_refused_at_its_premise_review_does_not_hold_back_the_check_in`: the build has a false `check:`
  premise. The check-in launches and the build is refused `premise_false` at station (a), with its statement. Red on
  main, because main never reviewed the build in that pass so no refusal was recorded. Green after.
- Each scenario waits for the lane task's finish record **and** for its supervisor process to exit (see defect 1 below).

### 2. The change (`seldon/commands/dispatch.py` only, for the dispatcher)

After `LANE.launch`, `_pass` calls a new `_build_beside_lane`, which does the following:
- re-reads the claims (`LANE.split_claims`) and gives up if an in-place claim is in flight;
- evaluates the queue again with `evaluate_queue`, so the check-in now counts as running, its disk allowance is
  counted (AD-037-R9 as amended) and the tree is read after its claim commit;
- takes the eligible rows that are not lane tasks;
- applies the same usage-limit gate (`_usage_limit_holds`), the project's launch gates (`_launch_gates`) and
  station (a)'s premise review (`review_launches`, `want=1`);
- returns the first build, which `_pass` hands to the unchanged `_launch_inplace`.

Each refusal is printed (`lane: no build beside …`) and recorded at its own site. The pass outcome is re-written as
`launched`, because the check-in did launch even when a gate refused the build. The lease stays phase `pass` until
`_launch_inplace` marks `session` (AD-037-R17), as the holder's look marks it.

There is no new configuration key, no new event type, no threshold, no wait and no retry. `fifo`, the lane's slots,
the parallel pass and the holder's look (`dispatch_lane.launch_beside`) are unchanged.

I chose to evaluate the queue again rather than reuse the rows from the evaluation that chose the check-in. With
reused rows, a build could be admitted against free disk that the check-in's allowance has just reserved. The holder's
look evaluates again for the same reason.

### 3. The recorded serial transcript

`tests/test_dispatch_serial_transcript.py` passed and its recording did not change (the project in it has no lane).

### 4. The replay (`docs/evidence/serial_lane_and_build/replay.md`; tool `tools/replay.py`, read-only over factory)

The tool reads factory's pass log and its rotations and its event store, using DIAG-007's own readers
(`docs/evidence/diag007/tools/episodes.py`). The window is 2026-12-08T22:56Z to 2026-12-10T03:32Z.

| | predicted | found |
|---|---|---|
| passes that launched only a check-in | 19 (DIAG-007) | 19 |
| …the next pass launched a build registered before, with no event naming it between | | 16 |
| …a later pass did, after `d` passes only (refused whole for a sibling's lease) | | 3 |
| …the build became eligible later | | 0 |
| passes that launched only a check-in while a build was eligible, under SEL-217 | 0 | 0 of 19 |
| DIAG-007's 5 long rows that lost only an `L` pass | under the point (about 0.10 h) | 0.12, 0.10, 0.10, 0.10, 0.10 h: all 5 under 0.196 h |
| the other 9 long rows with such a pass | one poll shorter | all 9 shorter, by 362 to 4821 s; 4 of them under the point |

What "eligible at the check-in's pass" means here: the build was registered before that pass fired, and no event
names the build between that fire and the launch. A pass-wide `environment_in_flight` or `lease_held` refusal does not
count against the build, because the check-in's own pass had already passed that review. I added that exclusion after
the first run showed OODA-345's and OODA-349's builds named only by such refusals. Before the exclusion the count was 17.

The replayed hours are the watch's counted hours less the time from the check-in's `dispatch_launched` record to the
row's end. One row (13:05Z, 1.18 h) replays to 0.00: its counted hours begin after the check-in's launch, so the count
would not hold that row at all.

### 5. The number that shows it worked

In factory's pass log (`logs/seldon_dispatch.log` and its rotations), after the release holding this change is
promoted to factory: count the passes that print a `(supervisor pid` launch of a lane task and no other launch while
the next pass launches a build that was registered before them. **Predicted: 0 of the first 20 check-ins.** The
counting rule is `docs/evidence/serial_lane_and_build/tools/replay.py` run with a window that starts at the promotion,
section 1's "eligible at the check-in's pass" count. A new pass also shows the change working when it prints
`lane: launching <id> in place beside <id> (AD-038-R40, SEL-217)`.

### 6. Tests run (only those the change touches, plus the launch tests)

| file | result |
|---|---|
| `tests/test_a_serial_pass_launches_a_build_beside_its_check_in.py` | 4 passed, exit 0, five runs in a row |
| `tests/test_dispatch_serial_transcript.py` | 2 passed, exit 0 |
| `tests/test_sel054_launch_path.py` | 17 passed, exit 0 |
| `tests/test_sel187_a_copied_scaffold_project_equals_a_built_one.py` (the scaffold I changed) | 13 passed, exit 0 |

### Two defects the acceptance check found (`3ce838e6`)

1. **Session exit 1 with every test passed.** After its finish record, a lane task's supervisor goes on writing under
   the test's directory (removing its worktree, its log). SEL-166's `pytest_unconfigure` then failed to remove the
   private basetemp with `OSError: Directory not empty`, and the run exited 1. My scenarios now wait for the
   supervisor process to exit. The same message appeared once in `tests/test_sel054_launch_path.py` (exit 0 that
   run, noise only). Its scenarios wait only for the finish record, so it can hit the same race. I left it alone: it
   is outside this task.
2. **`make_project` raised `PermissionError` in 1 of 4 runs** (`tests/dispatch_scaffold.py` `_copy_template`,
   SEL-187). When the copy is made in the same second the template was built, the re-timed `init` commit is the
   template's own commit, which the copy already holds read-only, and writing it over itself failed. The fix
   re-times nothing in that case. `test_a_project_copied_in_the_second_its_template_was_built_is_made` pins the
   clock to the template's second: red before (`PermissionError`), green after. The file is outside the
   task's Touches. It is an undeclared write, which is audited, not refused (`dispatch_worktree._undeclared`).

**Failure class:** factory:queue | seen before: first | cause: in a project whose pass is serial the pass reviews one launch, the coordination lane's task goes first in the order, and the pass returns after launching it, so each check-in filed while no build runs takes the pass and the first eligible build waits for the next fire, a median of 386 s later over 19 such passes (record: seldon docs/evidence/diag007/checkins_since_lift.md; seldon seldon/commands/dispatch.py lines 2343 to 2349 at commit f37d09c6) | change: removes the cause | sfv: none (a deterministic rule in the dispatcher's code; no state of the pipeline was lost, invented or superseded)

## Checks

Each `check:` command was run exactly as written, in this worktree, after the last code commit (`3ce838e6`), through
`python -m dotenv -f .env run --` for the Neo4j credentials:

| check | exit |
|---|---|
| `python -m pytest tests/test_a_serial_pass_launches_a_build_beside_its_check_in.py -q -p no:cacheprovider` | 0 (4 passed; five runs, all exit 0) |
| `python -m pytest tests/test_dispatch_serial_transcript.py -q -p no:cacheprovider` | 0 (2 passed) |
| `test -f docs/evidence/serial_lane_and_build/replay.md` | 0 |

ADDENDUM 01 item 3: I ran these myself. Whether this launch's release carries SEL-224 (the reader for this list form)
and the Stop gate also ran them is not something this session can see. If it did, the gate's record shows them.

## What happens next

- The dispatcher's merge of this branch, then the release that carries it promoted to factory. Section 5's count is
  read from factory's log after that.
- Not done, outside this task: `tests/test_sel054_launch_path.py`'s two lane scenarios have the same
  supervisor-outlives-the-test race as defect 1 (wait for the supervisor pid, not only the finish record).
