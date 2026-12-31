# RESULT: SEL-387R, SEL-387's repair is replayed onto main, and the andon test has a session id of its own

**SEL-387's commit is on this branch.** `5b5ca0e4` was cherry-picked as `e1394e5b`. It conflicted only in the sel290 file, where main's
version (SEL-383's) is kept whole, so that file does not change here.
**The andon reap test no longer runs as `child-1`.** Its `_run` call has the id `child-andon-<uuid4>`. The `child-1` that another line of
that file sets as `SELDON_SESSION_ID` is left.

**The Stop gate is red, on a fault main already has.** This branch cannot merge until SEL-388 lands (below).

Recall used: none
**Failure class:** test:seldon:tests/test_sel290_a_failed_record_a_refused_claim_and_a_dead_supervisor.py | seen before: 2 (seldon:, seldon:SEL-387) | cause: as filed | change: removes the cause | sfv: none
**Addenda to the task:** none. **Date:** 2026-12-30.

## What was seen, and what was not

- **The git half holds after the replay.** `test_git_never_packs_a_fixtures_repository_by_itself` passes. With both `maintenance.auto`
  lines taken out of `tests/dispatch_scaffold.py` it fails, with a `FileNotFoundError` on a loose object; with them back it passes.
- **The andon fault was found by reading and has not been seen to fail**, by SEL-387 or here. No test holds that change: two tests under
  one id again would fail only by chance.

## Checks

| acceptance command | outcome |
|---|---|
| sel356, sel290 and andon files | 78 passed, 3 min 25 s |
| review017 and serial transcript files | 12 passed, 3 min 27 s |
| `maintenance.auto` in the scaffold | present |

The two test commands ran side by side. The whole suite was not run, as the task says. `seldon/core/own_processes.py`, SEL-387's task file,
Issue `83aa2288` and SEL-374 were not touched.

## The Stop gate's one failure

The Stop gate ran more tests than the acceptance commands: 233 passed and 1 failed.
`tests/test_moving.py::test_tasks_leaves_future_out_unless_asked` ends in `KeyError: 'carries'` at `seldon/commands/dispatch.py:198`.

- **It is main's fault, not this branch's.** This branch changes neither file, and the test fails every time (run again alone: 1 failed, 20
  passed). SEL-386 (`f2331930`) added the column `carries` to a query, and the test's hand-written rows lack it.
- **SEL-388 (`ad837e9b`) is filed for this repair, and I did not make it here.** Its premise looks for the unrepaired line on main. A repair
  landed from this branch would refuse SEL-388, as SEL-383's merge did SEL-387. The file is also outside this task's `Touches`.
- **What is left:** SEL-388 is proposed and both lanes were taken when I looked, one of them by this session. Once it has merged, this branch
  needs its gate run again on the new main. Nothing in it needs to change for that.

### Found on the way: this red gate does not count as a repeat

The Stop gate lets a stuck session go when a round's output repeats the one before. Three rounds ended in the same single failure and none
counted as a repeat. The budgeted selection ran a different number of tests each time (233, 220 and 235 passed), and the count stands in the
200 characters that are compared. `no_progress_volatile` in `seldon/core/stations.py` masks pytest's durations and not its counts. I read
this from the code and the three outputs; I did not test a repair, changed nothing there, and filed no Issue for it.

**AI use:** a Claude session did this work and wrote this RESULT. No person has reviewed it.
