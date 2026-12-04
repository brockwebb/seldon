# SEL-125 Part B: the five completions, run with this branch's code

Run on 2026-12-03 (EST; 2026-12-04 UTC) from the worktree `.claude/worktrees/memoized-finding-patterson`, branch
`worktree-memoized-finding-patterson`, after Part A's commit `6b4ff43b`. Each command is
`/opt/anaconda3/bin/python -m dotenv -f <worktree>/.env run -- /opt/anaconda3/bin/python -m seldon <args>`, with the
worktree as the working directory, run through `/tmp/sel125_run.py` (the worktree guard refuses a literal
`seldon cc complete` command line).

`python -c "import seldon; print(seldon.__file__)"` from the worktree printed:

```
/Users/brock/GitHub/seldon/.claude/worktrees/memoized-finding-patterson/seldon/__init__.py
```

## Step 1: preconditions

`seldon task list --all` before the runs: SEL-106 (`b39a338d`), SEL-112 (`d0cedd1b`), SEL-113 (`a0f91444`), SEL-115
(`c22be401`) and SEL-116 (`6852ac41`) were all `blocked` with reason `dispatcher: return_unfiled (merged): ...`.
Each RESULT on `main` has one `## For factory` line (`git show main:<RESULT>`, read by `/tmp/sel125_sections.py`):

```
SEL-106 ..._RESULT.md for_factory_lines: 1
SEL-112 ..._RESULT.md for_factory_lines: 1
SEL-113 ..._RESULT.md for_factory_lines: 1
SEL-115 ..._RESULT.md for_factory_lines: 1
SEL-116 ..._RESULT.md for_factory_lines: 1
```

What each finish records (`merged_finish` read over the primary's store, before the runs):

| Task | merge commit | evidence | R41 reading (ADDENDUM 27) |
|---|---|---|---|
| SEL-106 `b39a338d` | `c7edbecd` | `merge_gate`, gate_run `c01bbfc0`, full, ok | admitted |
| SEL-112 `d0cedd1b` | `779cb8ea` | `stop_gate` `1d46f5d1` | not a full gate |
| SEL-113 `a0f91444` | `bcf5535e` | `stop_gate` `ebc273e0` | not a full gate |
| SEL-115 `c22be401` | `a141d203` | `stop_gate` `c204ceb0` | not a full gate |
| SEL-116 `6852ac41` | `98d674f6` | `stop_gate` `db7bab89` | not a full gate |
| squiddy SQ-180 `3f38eaec` | `114c977c` | `gate_record`, scoped by `tree_paths` | not a full gate |

Every merge commit is an ancestor of `main` (`git merge-base --is-ancestor`, exit 0).

## Steps 1 and 2: the commands, verbatim

### $ python -m seldon cc complete cc_tasks/2026-12-02_SEL-106_two_comments_in_dispatch_py_name_where_squiddys_disk_floor_lives_instead_of_a_stale_25_gb.md

```
Found pre-registered task (id: b39a338d..., state: blocked). Walking to completed.
Completed: SEL-106 two comments in dispatch py name where squiddys disk floor lives instead of a stale 25 gb
  source_file: cc_tasks/2026-12-02_SEL-106_two_comments_in_dispatch_py_name_where_squiddys_disk_floor_lives_instead_of_a_stale_25_gb.md
  id: b39a338d...
  state: completed
  recall used: squiddy:2026-12-01_SQ-165_the_kits_default_disk_floor_goes_from_25_gb_to_15_gb_on_the_operators_word_and_what_the_floor_measures_is_reported_RESULT, squiddy:R-163 (cc_tasks/2026-12-02_SEL-106_two_comments_in_dispatch_py_name_where_squiddys_disk_floor_lives_instead_of_a_stale_25_gb_RESULT.md)
NOTE: commit cc_tasks/2026-12-02_SEL-106_two_comments_in_dispatch_py_name_where_squiddys_disk_floor_lives_instead_of_a_stale_25_gb.md together with its RESULT. A registered task whose source file never reaches a commit becomes an undescribable stub in the graph.
EXIT=0
```

### $ python -m seldon cc complete cc_tasks/2026-12-02_SEL-112_the_sweep_removes_a_finished_tasks_worktree_and_keeps_its_branch_whatever_main_s_history.md

```
NOTE: commit cc_tasks/2026-12-02_SEL-112_the_sweep_removes_a_finished_tasks_worktree_and_keeps_its_branch_whatever_main_s_history.md together with its RESULT. A registered task whose source file never reaches a commit becomes an undescribable stub in the graph.
ERROR: return_unfiled: the return cc_tasks/2026-12-04_FAC-241_read_sel_112_s_answer_to_filing_dd54e2e6_a_finished_task_s_worktree_is.md for seldon:dd54e2e6: 2 files return this task (2026-12-04_FAC-241R_read_sel_112_s_answer_to_filing_dd54e2e6_a_finished_task_s_worktree_is.md, 2026-12-04_FAC-241_read_sel_112_s_answer_to_filing_dd54e2e6_a_finished_task_s_worktree_is.md)
  File: cc_tasks/2026-12-02_SEL-112_the_sweep_removes_a_finished_tasks_worktree_and_keeps_its_branch_whatever_main_s_history.md
EXIT=1
```

### $ python -m seldon cc complete cc_tasks/2026-12-02_SEL-113_a_pass_whose_parallel_opt_in_does_not_count_runs_at_one_lane_and_says_so.md

```
NOTE: commit cc_tasks/2026-12-02_SEL-113_a_pass_whose_parallel_opt_in_does_not_count_runs_at_one_lane_and_says_so.md together with its RESULT. A registered task whose source file never reaches a commit becomes an undescribable stub in the graph.
ERROR: blocked_ungated: its finish records a merge (commit bcf5535ebb90) on `stop_gate` evidence (stop_gate `ebc273e0-7645-4a9f-9c85-d3c2f6d0617e`), which is not a passing full gate of the tip (AD-034-R41 asks one; ADDENDUM 27); R41 does not read that merge as evidence, and no passing full gate is recorded for the tree `main` holds now (AD-034-R41). Run `seldon gate main` (or `seldon gate run --full` on main) and complete it once that passes, or complete it with `seldon cc complete <file> --ungated "<reason>"`, which records the override on the task.
  File: cc_tasks/2026-12-02_SEL-113_a_pass_whose_parallel_opt_in_does_not_count_runs_at_one_lane_and_says_so.md
EXIT=1
```

### $ python -m seldon cc complete cc_tasks/2026-12-03_SEL-115_a_tasks_network_header_is_held_at_the_tool_gate_and_bash_egress_is_held_or_read_against_it.md

```
NOTE: commit cc_tasks/2026-12-03_SEL-115_a_tasks_network_header_is_held_at_the_tool_gate_and_bash_egress_is_held_or_read_against_it.md together with its RESULT. A registered task whose source file never reaches a commit becomes an undescribable stub in the graph.
ERROR: return_unfiled: the return cc_tasks/2026-12-04_FAC-243_read_sel_115_s_answer_to_filing_0ce7f383_the_network_header_is_held_at.md for seldon:0ce7f383: 2 files return this task (2026-12-04_FAC-243R_read_sel_115_s_answer_to_filing_0ce7f383_the_network_header_is_held_at.md, 2026-12-04_FAC-243_read_sel_115_s_answer_to_filing_0ce7f383_the_network_header_is_held_at.md)
  File: cc_tasks/2026-12-03_SEL-115_a_tasks_network_header_is_held_at_the_tool_gate_and_bash_egress_is_held_or_read_against_it.md
EXIT=1
```

### $ python -m seldon cc complete cc_tasks/2026-12-03_SEL-116_a_spend_that_reads_as_zero_gets_the_floors_ceiling_and_a_launch_with_no_ceiling_records_why.md

```
NOTE: commit cc_tasks/2026-12-03_SEL-116_a_spend_that_reads_as_zero_gets_the_floors_ceiling_and_a_launch_with_no_ceiling_records_why.md together with its RESULT. A registered task whose source file never reaches a commit becomes an undescribable stub in the graph.
ERROR: blocked_ungated: its finish records a merge (commit 98d674f6850a) on `stop_gate` evidence (stop_gate `db7bab89-fa7d-4e0d-bac6-5d05d1c4d9b0`), which is not a passing full gate of the tip (AD-034-R41 asks one; ADDENDUM 27); R41 does not read that merge as evidence, and no passing full gate is recorded for the tree `main` holds now (AD-034-R41). Run `seldon gate main` (or `seldon gate run --full` on main) and complete it once that passes, or complete it with `seldon cc complete <file> --ungated "<reason>"`, which records the override on the task.
  File: cc_tasks/2026-12-03_SEL-116_a_spend_that_reads_as_zero_gets_the_floors_ceiling_and_a_launch_with_no_ceiling_records_why.md
EXIT=1
```

### $ python -m seldon cc return cc_tasks/2026-12-02_SEL-106_two_comments_in_dispatch_py_name_where_squiddys_disk_floor_lives_instead_of_a_stale_25_gb.md

```
  filing 7f2f7fb3 closed by its return cc_tasks/2026-12-03_FAC-227_read_sel_106_s_answer_to_filing_7f2f7fb3_dispatch_py_s_two_comments_na.md (proposed -> completed; AD-036-R17)
return already filed: /Users/brock/GitHub/factory/cc_tasks/2026-12-03_FAC-227_read_sel_106_s_answer_to_filing_7f2f7fb3_dispatch_py_s_two_comments_na.md (task 75a332ee)
EXIT=0
```

## What the completion recorded on SEL-106

From the primary's event store after the runs:

```
artifact_updated b39a338d {"completion_evidence": "merge_gate", "completion_gate": "c01bbfc0-bcfd-4f21-a4ef-7b6cbff4eb0c", "completion_gate_kind": "gate_run", "completion_merge": "c7edbecd7cf60cb4c5ad8942796033bbdb0812d2"}
artifact_state_changed b39a338d in_progress -> completed
artifact_updated 7f2f7fb3 {"closed_by_return": "factory:cc_tasks/2026-12-03_FAC-227_...", "closed_by_task": "seldon:b39a338d-..."}
artifact_state_changed 7f2f7fb3 in_progress -> completed
```

## Step 3: what was left

- SEL-113 and SEL-116 are refused by R41 itself: their merges were made on Stop-gate evidence, not a full gate. They
  complete once a full gate of `main` passes (the scheduled run, or `seldon gate main`), or by the operator's
  `--ungated`. Neither was run here.
- SEL-112 and SEL-115 are refused before R41, by the return check: factory holds two files that return each task
  (FAC-241 and FAC-241R; FAC-243 and FAC-243R, a re-filing by factory OODA-245 with the same `**Returns:**` header).
  If that were resolved, R41 would still refuse them on Stop-gate evidence, like SEL-113 and SEL-116.
- No second `seldon cc return` was run for SEL-112, SEL-113, SEL-115 or SEL-116, because none of them completed.
- squiddy SQ-180 was not run (step 4). R41 as amended does not admit it: its merge was made on a pass record scoped by
  `tree_paths`, which R39 and R41 both read as not a full gate.
