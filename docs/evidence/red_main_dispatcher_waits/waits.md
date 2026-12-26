# Main red on three dispatcher test files: the waits

**Cause: hypothesis B holds for all four, with one addition.** Nothing was dead, stuck or in a wrong state. Fixed times ran
out while the work went on. In two of the four the time that ran out was the dispatcher's own wait for its lock, which the
tests had set to 60 s where a real project has 600 s. After that nobody works on the task, so the test could never have
passed.

## The four failures, from `scheduled.gate.log` (run `20261226T033742Z-f7a25641`)

| Test | What each process was doing when the time ran out | Cause |
|---|---|---|
| `…status_shows_a_running_worktree…` | `a`'s session was a 12 s sleep. The test asks for `status` twice while `a` runs. By the second answer `a` had ended, so `b` waited on nothing and its row had no `deferred` | A sleep that had to outlast two commands. Its own cause, not the other three's |
| `…a_writes_edge_still_holds…` | `a` had merged, was `completed`, and its tree was removed: its log's last line is the sweep. Its supervisor had only the last commit and push left | 90 s for one task |
| `…launch_together_under_optimistic…` | `b` had merged and was finishing under the lock. `a` had waited 60 s for that lock, given up, and left its task `in_progress` for the next pass. A waiting test runs no pass | the tests' 60 s lock wait |
| `…a_merge_meeting_a_held_path…` | `m` had merged, pushed and ended. `n` had given up on the lock after 60 s, as above | the tests' 60 s lock wait |

The events of those runs are gone with their folders. The two other readings are from the runs below.

## Measured: the work outlasts the limits and still ends well

Three files, `-n 2`, 10 cores. Times in seconds, from each run's lock journal (`read_run.py`).

| Run | Load | Longest hold of the lock | Longest wait for it | Longest life of a supervisor | Result |
|---|---|---|---|---|---|
| main's tests (`before.txt`) | 90 to 147 | 49 | 39 | 130 | **1 failed**: both tasks `completed` when its 90 s ran out |
| this branch, run 1 (`after.txt`) | 161 to 209 | **64** | 57 | **179** | 49 passed |
| run 2 | 67 to 193 | 42 | 34 | 83 | 49 passed |
| run 3 | 63 to 234 | **107** | **73** | **176** | 49 passed |
| run 4 | 116 to 231 | 32 | 18 | 61 | 49 passed |
| run 5 | 36 to 117 | 22 | 14 | 53 | 49 passed |

- **Runs 1 and 3 go past the old limits and every task still merged.** In run 3 a finish waited 73 s for the lock, where the
  tests' 60 s would have made it give up. Both runs had supervisors that lived about twice the 90 s.
- **How long the tests take moves with the load.** In 128 recorded runs since 2026-12-02 the two `optimistic` tests with two
  tasks passed 248 times, in 41 s to 444 s, median 93 s (`order.jsonl` of each run). The red scheduled run took 243 s and
  273 s for them.
- **The longest time nothing moved** in a project with a supervisor at work: 45 s, at a load of 160 (`still.py`).

## What changed

1. **One wait, in the scaffold (`wait_settled`, `wait_until`).** It lasts while the project moves: logs, leases, lock journal,
   event store, branches. It fails after 180 s with nothing moving, four times the longest still stretch, or at 900 s.
2. **It fails at once when waiting is useless:** a dead holder (SEL-079's reading), a finish that died while deleting, or a
   finish that gave up its task. The message says which.
3. **The tests no longer set the lock wait to 60 s.** They run with the project default, 600 s. 15 files had it.
4. **The `status` test holds `a` until it has its two answers,** then lets it go. No sleep.
5. **A stub waits up to 150 s for its peer, not 60 s.** At a load of 120, `b` started 29 s after `a`.

## Is the 60 s a fault in the dispatcher

**No.** It is the tests' own setting. In a project the default is 600 s and the next pass takes the task up
(`_reap_stale`, `released_unfinished`).

**One cost in the dispatcher was found, and is left for its own task.** Under `concurrency: optimistic`, every load of the
dispatch config parses every record of seldon's own decision register, four times over: 1,383 YAML loads, 4.5 s of processor,
29 s to 41 s on the clock at a load of 212 (`config_load.txt`; 18 s at a load of 110, a reading not kept). A finish does that while it holds the lock. That is why the
`optimistic` tests held the lock for 14 s to 49 s in the run on main's tests where the others held it 2 s to 17 s, and it grows with the register.
No project runs `optimistic` today. A project with two lanes pays for the same read once per pass, in the opt-in check
(`qc.parallel_opted_in`), by reading the code; that one was not timed.
Where: `seldon/core/optimistic.py` `load_settings`, `seldon/core/qc.py` `parallel_records`, `seldon/core/decisions.py`
`Register.events`.

## What the older instances found

- **SEL-078:** a true race in the merge round, fixed there (AD-034-R43). Not seen here: no `ff_refused` in the four logs.
- **SEL-155:** the same `optimistic` test, the same 90 s. It traced the time to reading the register at every config load, and
  removed a second read its own branch had added. The first read, above, is what is left.
- **SEL-292, DIAG-004, DIAG-008:** the same tests, each red once inside a loaded suite and green when run alone.
- **SEL-079:** a slow supervisor and a dead one read alike at the time limit. Its check for a dead holder is kept and shared.
- **SEL-309:** met the same 90 s in `test_sel097_…` and made it 300 s in that file alone. **SEL-314** did the same in
  `test_sel098_optimistic_launch.py` on its branch.

## Limits still fixed

`test_sel054_launch_path`, `test_sel055_scheduled_gate`, `test_sel273_…`, `test_sel066_part_a_…`, `test_sel164_…` and
`test_a_serial_pass_launches_a_build_beside_its_check_in` wait 120 s for one finish's record. They passed here at a load of
up to 228, and none is in main's failures. `wait_until` is there for them if one fails.
