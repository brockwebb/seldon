# SEL-210: FAC-330's answer, applied on seldon's side

FAC-330 (factory `e4a13d0e`, commit `8206fd13`, on factory's main) answered seldon's filing `43fd9c4a`. SEL-149 filed
it after finding a pass that read `bank/grants/2026-12-05.yaml` between the tick's write and its commit (`c6199fc9`;
`docs/evidence/sel149/cause.md`, second table). The tick now writes and commits each grants file, and its day-limit
item, while it holds seldon's pass lease and then the filing lock. That is the order a pass takes them in.

## What seldon checked

1. **factory's commit is on its main.** `git merge-base --is-ancestor 8206fd13 main` in factory returns 0.
   `8206fd13 2026-12-09 10:27:56 -0500 fix: FAC-330 the tick writes and commits the grants and its day-limit item
   holding seldon's pass lease and filing lock`.
2. **The filing is closed.** In `seldon-factory`, `43fd9c4a` is `completed`, with `closed_by_return` set to this
   task's file and `closed_by_task: factory:e4a13d0e`. FAC-330 carries `answers_external: factory:43fd9c4a`.
   `seldon cc return` closed the filing when it filed this task (AD-036-R17), so nothing is left to close. The
   reading is in `filing_state.txt`, made with `docs/evidence/sel164/tools/filing_state.py seldon-factory 43fd9c4a
   e4a13d0e`.
3. **The dependency the return names holds in seldon's code, and seldon now has a check for it.** FAC-330 works only
   while `seldon commit-governed` takes neither lock. Otherwise the tick's commit would wait on a lock its own process
   holds, and would be refused.
   - Source, at this branch's base `2f792c2b`: the only code that takes the filing lock is `core/filing.py` (`cc
     file`, lines 820 and 894), `core/returns.py:886` (`cc return`) and `commands/dispatch.py:825` (the pass).
     `core/desktop_commit.py` and `commands/commit_governed.py` take neither the filing lock nor a lease. The one
     call they can make into registration, `commands/cc.py` `register_task_file`, runs only for `cc_tasks/` paths
     and takes no lock either (`grep filing_lock seldon/commands/cc.py`: no lines). The tick's paths are `bank/` and
     `for_operator/`.
   - Run: `commit_governed_takes_no_lock.py` runs *this checkout's* `desktop_commit.commit_governed` inside a
     throwaway repository while holding the pass lease and then the filing lock. It uses factory's scan program
     (squiddy's secret scan) and a `bank/` path, as the tick does. `run.txt` shows it committed in 0.21 s with a
     clean tree, exit 0. factory's own probe tests the same thing through factory's installed seldon. This one
     tests the code a seldon branch is about to merge.
   - The control: inside the held locks, a second take of each with a 1 s wait is refused. Both refusals are in
     `run.txt`. `planted_lock_taking_commit.py` replaces `commit_governed` with one that takes the filing lock (a 2 s
     wait) and runs the same check. `planted_run.txt` shows it refused with `filing_lock_timeout`, exit 1. So the
     check turns red on the change it is there to catch.

## What was not done

- **No seldon code, test or decision changed.** The return asks for none. A test that fixes "commit_governed takes
  no lock" in place would sit in `tests/`, outside this task's Touches (`docs/evidence/sel210/`). For now the probe
  is the check, to be run as factory's return says: "if `commit-governed` ever takes the filing lock itself". Whether
  it should become a standing test is a separate filing, and none was made. No seldon change has proposed taking a
  lock in `commit_governed`.
- **No recurrence reading.** FAC-330 merged at 2026-12-09 15:27Z, a few hours before this task. Too few tick writes
  have happened since for a count of `dirty_tree` refusals naming `bank/` or `for_operator/` to mean anything.
  The reading belongs to factory, whose tick and dispatch log hold it.
