# SEL-209R2 evidence: an untrusted reach table makes whole only a change it plans

Written by Claude Code, SEL-209R2 (task `cd4aacea`), 2026-12-09/10 (times UTC). Ruling: AD-034 ADDENDUM 37
(Amendment 37.1 of AD-034-R32).

| file | what it holds | made by |
|---|---|---|
| `replay_base_rule.txt` | the nine table-reason gates of 2026-12-09 03:00Z to 12:30Z replanned with the base planner: 9 full | `tools/replay_plans.py 2026-12-09T03:00 2026-12-09T12:30 <scratch>`, before the change |
| `replay_new_rule.txt` | the same nine with this task's rule: 5 scoped, 4 full, the five and four DIAG-008 predicted | the same command, after the change |
| `replay_new_rule_later_gates.txt` | the seven table-reason gates of 12:30Z to 18:02Z with this rule: 2 scoped, 5 full | `tools/replay_plans.py 2026-12-09T12:30 2026-12-10T23:59 <scratch>` |
| `measure_2026-12-09_base.txt` | the task's measure on the store before this change: 16 table-reason gates on 2026-12-09, 7 with no path the table plans | `docs/evidence/diag008/tools/with_store.py docs/evidence/diag008/tools/changed_paths.py STORE 2026-12-09T00:00` |
| `budget_check.txt` | what R56's budget would have done to the seven slice-only replayed plans with the stale table's unit seconds: binds on all (1,399.2 or 1,436.8 of 1,000) | `tools/budget_check.py < tools/scoped_plans.txt`, run after the replays (it reuses their scratch clone at `/tmp/sel209/clone`) |
| `tests_red_on_base.txt` | the task's test file on the base planner: 7 failed, 5 passed | `pytest tests/test_sel209_... -p no:randomly -rA` |
| `tests_green_on_rule.txt` | the same after the change: 12 passed | the same |

Run each tool from the repository root with `PYTHONPATH=$(pwd -P)`. `replay_plans.py` reads the event store through
`git rev-parse --git-common-dir` (the worktree guard refuses a command line naming `.git/`) and moves a scratch clone
(`git clone --shared --no-checkout`) to each record's commit; it changes nothing in the repository.

**The measure going forward** (the task's number; ADDENDUM 01 section 2): count, among the `gate_run` records that
name `coverage_map_stale`, `coverage_map_missing` or `coverage_map_unreadable`, those whose change had no path the
table plans, with `docs/evidence/diag008/tools/changed_paths.py` (from this task's merge on). Report it as "k of n
table-reason gates", never a bare 0: after SEL-208 the denominator is small by itself.
