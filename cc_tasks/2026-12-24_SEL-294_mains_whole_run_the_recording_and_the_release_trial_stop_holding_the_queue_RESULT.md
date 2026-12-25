# RESULT: SEL-294, main's whole run, the recording and the release trial stop holding the queue

**A pass no longer waits for any of the three.** When one is due the pass starts a separate process for it and goes on to
its launches. In the week to 2026-12-24 those waits held four queues for 33.9 hours. Predicted from now on: none.

**None of this has run in production yet.** It starts with the release that carries it. Every number below marked
"predicted" is still to be checked against the records.

Recall used: seldon:AD-034-R38, seldon:AD-034-R39, seldon:AD-037-R34, seldon:2026-12-23_SEL-276_filing_cee8e866_is_answered_no_merge_gate_runs_while_a_pass_holds_the_RESULT, seldon:LESSON-003, seldon:LESSON-004

**Addenda read:** ADDENDUM_01; every item is answered below. **Model calls from code:** zero. **Network:** none.
**Not done, per the launch instructions:** merge, push, `seldon cc complete`.

## Part A: why it waited, and the decision

R38 asked for an empty lane so that a merge could not race the closure a red run opens. The test itself needs no such
thing: it reads one commit in its own checkout. What a merge during the run did break was six readings and writes, from two
causes:

- **The record did not say which changes the tested commit held.** Three rules took the order of records for it.
- **The run wrote to the primary's tree**, to commit the reach table and the pass ledger.

Both are fixed at the cause, so the wait has no reason left. The decision is AD-034-R72 in AD-034 ADDENDUM 53, with
amendments of R38, R39, R58 and AD-037-R34. Their five register records are pending on this branch.

### Predicted, written before any code

| | Before | Predicted | Refuted when |
|---|---|---|---|
| Hours a week a queue is held | 33.9 (before SEL-293) | 0 | an eligible task waits for one of the three |
| Whole runs a week: seldon | 7 | 9 to 11 | over 14 |
| factory | 7 | 8 to 12 | over 14 |
| squiddy | 6 | 8 to 12 | over 14 |
| critical-thinking-ai | 0 | 7 to 11 | over 14 |
| aacps-ai-policy | 0 | 1 to 7, of about 16 s | over 14 |
| A run beside sessions, against alone | | 1.5 times as long | median over 3 times |
| Share of the week the machine's slot is in use | | 0.3 to 0.7 | over 0.9 |
| How long a due run waits for the slot | | median 0.5 h, longest 4 h | median over 3 h |

They fit: one slot serves all the repositories. If more than one main run in three is red, a run beside sessions is not as
good a reading as one alone. It was 7 of 32 since 12-10. The replay and its limits are in
`docs/evidence/mains_run_beside_the_queue/`.

## Part B: what was built

- **The child.** `seldon/commands/dispatch_main_run.py`. It holds its project's `main_run.lock` for its whole life, then
  waits in line for the machine's one slot. With the slot, it reads again what is due and which commit is main's head.
  `seldon gate main` by hand takes the same slot.
- **Lower priority, wider limits.** It runs at `nice` 10 and under three times the project's limits, which now protect only
  against a hang. A whole gate took about twice as long on a busy machine.
- **It writes records only.** The reach table and the ledger's line wait in `.seldon/` for the project's next pass, which
  commits them under its lease. In a repository with a session in flight that is after the session ends.
- **The gate's record comes before the recording**, so a red run closes merges at once.
- **Both passes start it**, the serial one and the parallel one, whatever session is in flight.
- **The recording and the release trial go the same way.** Nothing stops them.

| What can go wrong | What happens |
|---|---|
| The dispatcher restarts | the child is its own process and goes on; the next pass finds its lock and starts no second one |
| The child dies | the next pass records it once, stops what is left of its gate, and the run is due again |
| It dies while recording | the gate's record stands; the recording is made by the next run |
| The machine sleeps | the lock stays held, and nothing reads how old the child is |
| A second run comes due | not started while the first is alive |
| A stop file appears | a run still waiting for the slot does not start; one that has started ends |
| A merge lands during the run | the record names it in `landed_during`; it is not counted as covered |
| The run ends red | merges close from that moment; a change that landed during it makes the next run due at once |

`seldon dispatch status` has a line for it: what is running, the commit, for how long, and who holds the slot.

### ADDENDUM 01, answered

- **"Nothing eligible to launch" stays**, and "no session in flight" goes. The first keeps the machine for work that waits,
  until the run is overdue.
- **What stops an owed landing starting a run each time:** a run for that cause waits until 12 hours after the last one
  started (`owed_every_s`).
- **The three readings all held**, each with a test that failed before: a landing between checkout and gate start was
  counted as covered; a red run charged a change its commit did not hold, and a change that landed during a green run was
  never charged; a change that landed during a red run did not make the next one due.
- **When main moves on:** the ledger's line goes after what landed. If the ledger changed in any other way, or the table was
  replaced, nothing is committed and the record says why.
- `scheduled_run_held` was not brought back.

## Tests

- **The new file:** 26 tests pass, by the task's own command.
- **Existing tests of what changed:** 113 test files were run on this branch. They gave four failures caused by the change, the four
  tests in the table below; all four pass as changed. The files are those for the schedule, the recorder, the merge gate's
  budget, releases, both passes, every pass test that declares its own gate, and about half of the other pass tests.
- **Two others failed on a machine at a load of 100 to 180** (10 cores, mostly other work), each a wait that ran out.
  `test_sel078_store_lock.py::test_an_append_inside_the_merge_window…` passed when run again.
  `test_sel098_kept_hold.py::test_a_merge_meeting_a_held_path…` failed again, and failed the same way on the code before this
  change, side by side. It has not been seen passing on this branch.
- **Not run:** the rest of the suite. About 50 more files drive a pass on a project with no schedule, where the child is
  never started. Main's own run covers them.

Red first: seven of the new tests fail on the code before the change (`red.txt`). In the main one, the pass waited for the
whole suite before it launched the task.

**Existing tests changed,** each for a sentence of ADDENDUM 53 it now quotes:

| Test | Sentence |
|---|---|
| `test_no_merge_gate_falls_back…::test_a_landing_with_owed_causes_brings_mains_run_forward_once` | "for a landing with `owed` causes once `owed_every_s` (12 hours by default) has passed since the last run started" |
| `test_sel062_part_b…` (renamed `…the_schedule_is_asked_while_a_lane_session_is_in_flight`) | "The run on main no longer needs a pass with no session in flight." |
| `test_sel266…::test_a_ledger_main_moved_during_the_run_is_not_overwritten` | "main's ledger has grown meanwhile, they are appended after what is there; if it changed in any other way" |
| `test_sel055…::test_an_idle_pass_runs_the_scheduled_gate…` | "it never waits for it" |

The serial transcript and the SEL-208 tests passed unchanged.

**Changed outside the task's Touches line:** `seldon/commands/dispatch_worktree.py` (the second caller),
`seldon/commands/gate.py`, `seldon/core/gate_budget.py`, `seldon/core/gate_defaults.yaml`,
`seldon/commands/dispatch_main_run.py` (new), `tests/conftest.py` (a pass in a test does the child's work in its own process,
so no test leaves one behind), the four test files above, `state/prior_art_*.jsonl`.

## To watch

- **The number that shows it worked:** the time from an eligible task's evaluation to its launch, while a scheduled run,
  recording or trial is on. Predicted: it does not wait. Beside it, `slot_wait_s` and `seconds` on each `gate_run` and
  `release_trial` record.
- **The first release trial that carries this** still runs the old way in each consumer: the pass that makes it is on the old
  release.
- **Unknown:** what low priority costs. Three pairs of the same 53 tests gave 0.9 to 1.9 times as long, too far apart to
  say.
- **A pass may refuse once** when the child writes a record in the seconds between the pass's commit and its reading of the
  tree. The next pass goes on, five minutes later.
