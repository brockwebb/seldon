# AD-034 ADDENDUM 56: two tasks that change one named path never run at once

**Date:** 2026-12-25. **Status:** Accepted. Decided in the task that builds it, SEL-310
(`cc_tasks/2026-12-25_SEL-310_the_planner_itself_keeps_two_tasks_that_change_seldons_code_from_running_at_once.md`).
The operator may override it afterwards.
**Adds:** AD-034-R75.
**Reads, does not amend:** AD-034-R1 (independence is declared, never inferred); AD-034-R48 (a `writes` edge holds one
pair apart); AD-034-R49 (a `dispatch.resources` entry binds only a task that names it); seldon:SEL-309-OPT-IN (the rule for
seldon's second lane, which this puts in the planner).
**Code:** `seldon/core/dispatch.py` (`plan_launches`, `_held_apart`, `_reached`, `_waiting_for_a_path`,
`PARALLEL_DEFAULTS`); `seldon/commands/dispatch_worktree.py` (`_plan`); `seldon/commands/dispatch.py` (`status`);
`seldon.yaml` (`dispatch.one_at_a_time`).
**Tests:** `tests/test_two_code_tasks_never_run_at_once.py`.
**Evidence:** `docs/evidence/second_lane/` (`red.txt`, `one_at_a_time.py`, `one_at_a_time.txt`,
`older_releases_load_the_key.txt`).

## 1. Why

Seldon's second lane is for work that changes no code. The planner kept two tasks apart only where their `Touches` share a
file, so two fixes in different files under `seldon/` launched side by side (`red.txt`). SEL-181 stated the rule in its
record and nothing enforced it: 26 of the 52 overlapping pairs in its week both changed code (SEL-263). SEL-309 joined each
open pair by a `writes` edge, and a task filed after that day has none. Of seldon's 69 non-exclusive code tasks since
2026-12-11, 1,639 of 2,346 pairs share no path.

## 2. Prior art

### External

- **GitHub Actions `concurrency` groups**, as AD-034 section 2 cites them: the author names a key, and one run holds it at
  a time. *Followed* for the form: a name with room for one. *Departed from:* the key is named once by the project and
  met through each task's declared paths, not written on each task. A task whose author forgets the key is the fault this
  closes. The vendor's page was not read again; this task has no network.
- **Bazel's declared outputs**, as the same section cites them: what a step writes is declared. *Followed:* the task's
  own `Touches` decides, and nothing else about it is read.
- **Courtois, Heymans and Parnas 1971**, as `plan_launches` cites it: a waiting writer is not overtaken. *Followed* among
  the tasks that reach the named path. *Departed from* for the rest, in section 4.
- saved receipt: a7ce3a1acabcf53a

  By the lines the search printed, no row is about locks or job scheduling.
- saved receipt: 92cd7894b1b09caa

  The same, for a scheduler that lets a later job use a slot the first one cannot.

### Internal

- AD-034-R49: a resource binds only a task that names it, and seldon declares none. *Followed:* this is a key of its own,
  and `dispatch.resources` is unchanged.
- AD-034 ADDENDUM 22 (R48): exclusion, not order. *Followed:* either of two tasks may go first.
- SEL-263's rulings: "a second slot the dispatcher itself keeps". *Followed.*
- saved receipt: 65bd50f7d33f3e91

## 3. Ruling

- <a id="AD-034-R75"></a>**AD-034-R75. Of a path a project names in `dispatch.one_at_a_time`, one running task holds any part.** Two tasks whose Touches both reach into such a path never run at once, whatever files they name inside it. The wait is recorded as an overlap is, and it names the path: the reason is `overlap` where the two also share a file or a resource, and `one_at_a_time` where the path is all they share. Either may go first, so the first filed goes first. A task waiting for such a path keeps its place among the tasks that reach a named path, and holds back no other task: the free slot goes to a diagnosis, a review or a release move, also where the two share a record folder. Once nobody holds the path, it reserves everything it declared, as every waiting task does. What a task reaches is read from its declared Touches and from nothing else (AD-034-R1). The key is a list of repository-relative paths, read at `max_parallel` above 1; a project that names none plans as before. Seldon names `seldon/`.

## 4. What follows from it

- **Why a waiting code task reserves less.** Every other waiting task reserves all it declared. Many code tasks name the
  register's pending folder, and so does SEL-311, which only reads a week. With the usual reservation a waiting code task
  would stop such a task in 1,859 of 80,933 replayed cases where nothing that runs is in its way. The cost: when its
  turn comes, the code task may wait for one such task on the shared folder. Nothing passes it then, because it reserves
  everything again.
- **An exclusive task is unchanged.** It runs alone, and while it waits it still stops everything behind it.
- **A task that declares no `Touches` under `optimistic` concurrency** reaches nothing and is not held. Its writes are
  judged at the merge, as R45 says.
- **`writes` edges stay for what they are for:** one pair, whatever it touches. None is needed between two code tasks.
- **Older releases load the key and do not act on it.** So `seldon.yaml` carries it in the same change, and the rule
  starts with the first release that holds this code.
- **Rejected: a `seldon_code` entry in `dispatch.resources`.** It binds only a task whose author names it (R49).

## 5. What to watch

Overlapping pairs of launches that both reach `seldon/`, from the first pass on the new release: 26 of 52 in the week of
2026-12-09; predicted 0. One is a refutation. SEL-311 reads the week on 2027-01-01.
