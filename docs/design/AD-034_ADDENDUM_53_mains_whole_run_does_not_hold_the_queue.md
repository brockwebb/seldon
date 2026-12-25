# AD-034 ADDENDUM 53: main's whole run does not hold the queue

**Date:** 2026-12-24. **Status:** Accepted. Decided in the task that builds it, SEL-294
(`cc_tasks/2026-12-24_SEL-294_mains_whole_run_the_recording_and_the_release_trial_stop_holding_the_queue.md` and its
ADDENDUM 01), on the operator's words of 2026-12-24 10:52 EST: engineer the best way to fix the merge gate once and for
all, or the whole process stays slow. The operator may override it afterwards.
**Adds:** AD-034-R72.
**Amends:** AD-034-R38 (Amendment 53.1), as ADDENDUM 51's Amendment 51.3 left it; AD-034-R39 (53.2); AD-034-R58 (53.3);
AD-037-R34 (53.4).
**Code:** `seldon/commands/dispatch_main_run.py` (new); `seldon/commands/dispatch_gate.py`; `seldon/commands/dispatch.py`;
`seldon/commands/dispatch_worktree.py`; `seldon/commands/release.py`; `seldon/commands/gate.py`;
`seldon/core/gate_plan.py`; `seldon/core/gate_budget.py`; `seldon/core/gate_defaults.yaml`.
**Tests:** `tests/test_mains_whole_run_does_not_hold_the_queue.py`.
**Evidence:** `docs/evidence/mains_run_beside_the_queue/` (`prediction.md`, `simulate.txt`, `load.txt`, `nice.txt`).

## 1. Why

R38 runs the whole suite on main with no session in flight, and the pass that starts it waits for it. From 2026-12-17 to
12-24 that held four queues for 33.9 hours: 21.4 in whole runs and recordings, 12.5 in release trials. No task launched
inside any of the whole runs or recordings (0 of 292 launches). Since ADDENDUM 51 main's own run is where the whole suite
runs, so the wait would have moved, not ended.

## 2. Prior art

### External

- **Memon and others 2017** (`memon2017googletesting`, held in factory's `corpus/inbox/`, p. 1): TAP's strategy "is to
  bundle a number of consecutive code commits together, and run (or cut) a milestone as frequently as possible given the
  available compute resources". Commits go on landing meanwhile. *Followed:* one run over the commits that landed before
  it started, beside the queue, with the machine's one slot as the available resource. *Departed from:* "as frequently as
  possible". Nothing here needs an answer every 45 minutes, and the slot is shared with release trials.
- **Ananthanarayanan and others 2019** (`ananthanarayanan2019green`, as ADDENDUM 34 section 2.2 read it, p. 2): after a
  late red, "several patches could have been committed in the meantime". *Followed:* the record says which changes the
  tested commit did not hold, so none is charged with a failure it had no part in.
- saved receipt: a028456c30cb9428

  By the lines the search printed, `memon2017tap` is on this subject and is named above by its held copy. The other rows
  share words with the query and are about other things.

### Internal

- ADDENDUM 13: the run needs an empty lane, since a session's merge could race the closure the run opens. *Answered* in
  section 3.
- ADDENDUM 35, section 2: the same as readers and writers (Courtois and others 1971), the run being the writer.
  *Answered* in section 3: what a writer excludes is a shared thing that readers read, and there is none.
- ADDENDUM 51: when the run is due, and the end of the hold on launches. *Followed.*
- AD-034-R5 and AD-037-R26: the supervised child that runs a worktree session, its lease, and the release it is pinned
  to. *Followed:* the same start, the same lease, the same test of whether it is alive.
- AD-038-R57: what every repository's dispatcher must read is kept beside the model registry's `refresh.holds_dir`.
  *Followed* for the machine's slot.
- saved receipt: 9fd18e48e4a880f6

## 3. The race, answered

The run reads one commit, in a checkout of its own that no session and no merge touches. A change that lands while it is
on does not alter what it tests. What it says is about that commit. A red run closes merges from the moment it is
recorded, and a change that landed before that moment landed on a main nobody knew was red, as it would have the minute
before the run started. So the test needs no empty lane.

Two things did need one, and both are fixed at their cause:

1. **Readers took the order of records for the order of commits.** Three rules asked "did this change land before the
   run's record?" when they meant "did the tested commit hold it?". Now the record says so (R72), read from git.
2. **The run wrote to the primary's tree.** It copied the reach table and the pass ledger there and committed them. A
   merge does the same under the pass lease. Now only a pass commits, holding that lease.

## 4. Rulings

- <a id="AD-034-R72"></a>**AD-034-R72. Main's whole run, its recording and the release trial run beside the queue, one at a time on the machine.** A pass that finds one due starts a detached child and goes on to its launches; it never waits for it. The child holds its project's `main_run.lock` for its whole life, so a second one is not started, and then waits in line for the machine's one slot (`main_run.slot`, beside the model registry's `refresh.holds_dir`). With the slot it reads again what is due, whether a stop file stops it, and which commit is main's head. It runs at the priority `dispatch.gate.main_nice` adds, under `main_limit_factor` times the project's own limits, since the limit now protects only against a hang. `seldon gate main` takes the same slot. The gate's record is written when the gate ends, before the recording starts. The child changes nothing in the primary's tree: the reach table and the ledger's lines wait in `.seldon/`, and the project's next pass commits them, under the pass lease. A child that died is found by its lock, recorded once as `gate_scheduled_error`, and what is left of its gate is stopped. If its gate had no record yet the run is due again; if it had, only the recording is lost and the next run makes it. A stop file stops a run that has not started; one that has started ends as a session in flight does. `seldon dispatch status` shows the run, its commit and how long it has been going.
- <a id="AD-034-R38-SEL-294"></a>Amendment 53.1, of AD-034-R38: The run on main no longer needs a pass with no session in flight. It is due on any pass once `full_overdue_s` has passed, once the reach table is past `full_every_s`, once a landing with `owed` causes is older than `full_every_s`, or at once when a change landed under a red main. On a pass with nothing eligible to launch it is also due once `full_every_s` has passed, and for a landing with `owed` causes once `owed_every_s` (12 hours by default) has passed since the last run started. A run covers the changes its commit held: its record names in `landed_during` the finishes, up to that record, whose merge commit is not in the commit it tested, and those are not covered. When the pass comes to commit the ledger's new lines and main's ledger has grown meanwhile, they are appended after what is there; if it changed in any other way, or the reach table is no longer the one the run started from, nothing is committed and the record says why.
- <a id="AD-034-R39-SEL-294"></a>Amendment 53.2, of AD-034-R39: A change that landed during a red run landed under that closure: main's next run is due at once, as after any merge under closure.
- <a id="AD-034-R58-SEL-294"></a>Amendment 53.3, of AD-034-R58: A red run on main charges the changes its commit held that the last green run's commit did not. A change that landed during the red run is not charged by it. One that landed during the green run, or whose gate ran before the green run ended, is charged by the next red one.
- <a id="AD-037-R34-SEL-294"></a>Amendment 53.4, of AD-037-R34: The trial is made by the child of AD-034-R72, for a repository at any `max_parallel`, and it moves the link while sessions may be in flight. A session keeps the release it was launched with. The trial stays whole.

## 5. What follows from it

- **"Nothing eligible to launch" stays, and "no session in flight" goes.** The first now keeps the machine for work that
  waits. The second had no reason left.
- **What stops an owed landing from starting a run each time:** `owed_every_s`. In the replayed week, with no such rule
  and every landing owing, the slot is in use 0.91 of the time and a due run waits a median of 3.2 hours. At 12 hours it is
  0.70 and 0.5 hours. The price is that a fault a gate left out may be found 12 hours later.
- **The table is committed a little later.** It waits for the next pass, which in a repository with a session in flight
  is after that session. A gate meanwhile plans from the older table and says so in `owed` if it is too old.
- **Main's run now meets the load of its own repository's sessions.** Tests that fail only on a busy machine can turn it
  red. `prediction.md` says how many reds would refute this.
- **Rejected: running it less often.** The task forbids it, and R58's escapes would be found later.
- **Rejected: a run for each repository at once.** Whole gates on a busy machine take about twice as long.

## 6. What to watch

The waits: launches of eligible tasks that waited for one of the three (33.9 hours of held queue a week before; wanted 0).
Beside it, from each `gate_run` and `release_trial`: `slot_wait_s` and `seconds`.
