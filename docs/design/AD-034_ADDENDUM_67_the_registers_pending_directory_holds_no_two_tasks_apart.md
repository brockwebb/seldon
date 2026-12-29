# AD-034 ADDENDUM 67: the register's pending directory holds no two tasks apart

**Date:** 2026-12-29. **Status:** Accepted. Decided in the task that builds it, SEL-359
(`cc_tasks/2026-12-28_SEL-359_two_tasks_that_each_add_a_decision_record_run_side_by_side_the_registe.md`), from factory's diagnosis
DIAG-049. The operator may override it afterwards.
**Adds:** AD-034-R80.
**Reads, does not amend:** AD-034-R75 (one task at a time on a named path); AD-033-R17 (an id is taken when its record is written);
AD-037-R9 (what a second lane is opened for).
**Code:** `seldon/core/dispatch.py` (`_only_new_files`, `touches_overlap`, `plan_launches`, `load_dispatch_config`);
`seldon/core/decisions.py` (`pending_dir`); `seldon/commands/dispatch_worktree.py` (`_plan`).
**Tests:** `tests/test_two_tasks_that_each_add_a_decision_record_run_side_by_side.py`.
**Evidence:** `docs/evidence/pending_register_holds_no_task_apart/replay.md`.

## 1. What was wrong

The planner holds two tasks apart when their Touches share a path. A task that will record a decision declares
`docs/decisions/register/pending/`. Two such tasks write only new files there, and each file's name carries its content's hash, so the
files cannot meet. In squiddy nearly every build task records a decision. Its second lane stood empty in 25 of the 36 passes where one
build ran and work waited, for this directory alone (factory `docs/evidence/diag049/second_lane_use.md`).

## 2. Prior art

- Seldon's `merge=union` files are declared by no task and hold none apart, because concurrent appends to them merge by design
  (AD-034 decision 5). *Followed*: the directory is the same case, with the files' names doing what the union does.
- ADDENDUM 56 (R75) gave the planner one named exception to comparing files, in the stricter direction. This one goes in the other
  direction, so it is not a setting: no project can widen it.
- Gray, Lorie, Putzolu and Traiger 1976, on two writers of different files under one directory, is named by the task. Factory's Library
  answers the title with a seldon record that cites it, not with a copy. Not read, not relied on: requires verification.
- saved receipt: cc66ae1df71b208f
- saved receipt: 7ff09dd79407f639
- saved receipt: f764b6d33b6a1589

## 3. The ruling

**AD-034-R80.** Two tasks that share only the decision register's pending directory are not held apart. The directory is `pending/` under the project's own `decisions.register_dir`, and a declaration counts as inside it when it names the directory, a glob in it or a file in it. A declaration that can reach anything else, such as the register's numbered files or a directory above, is held apart on every path as before, and so are two that name one same file. The rule is read where `dispatch.max_parallel` is above 1. It holds because an id is taken when its record is written (AD-033-R17).

## 4. What follows from it

- **A shared resource, a shared real file, a `writes` edge, `one_at_a_time` and an exclusive task** hold as they did.
- **What is given up.** The wait also ran such tasks one after another, so the second session read the first one's ruling on main. Side by
  side it does not, and two rulings may be written that do not know of each other. Tasks on one subject are kept apart by the files they
  share or by a declared `after` edge, not by this directory.
- **Factory is changed less than squiddy.** Its tasks that record a decision also name `decisions.md`, one real file, and stay apart.
- **In seldon** two tasks that change its code stay apart by `one_at_a_time: [seldon/]`.
- **A reader that asks the planner outside a pass** gives it `register_pending=decisions.pending_dir(config)`. Without it the planner
  answers as before: it says a task waits that the dispatcher will launch.

## 5. What to watch

Squiddy's passes with one build running and a waiting task held by the pending directory alone, by factory's
`docs/evidence/diag049/tools/second_lane_use.py` over squiddy's dispatch logs: 25 of 36 from 2026-12-26T14:52Z to 2026-12-28T01:36Z.
Expected 0 from the first pass on the release that holds this.
