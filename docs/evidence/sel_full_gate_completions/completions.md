# SEL-139 Part A: a full gate of main, four completions, four returns

Run on 2026-12-04 (EST; store timestamps 2026-12-05Z) from the worktree `.claude/worktrees/replicated-percolating-raven`,
branch `worktree-replicated-percolating-raven`. Every seldon command ran as
`python -m dotenv -f <primary>/.env run -- python -m seldon <args>` with `PYTHONPATH=<worktree>` and the worktree as the
working directory, through `/tmp/sel139/run.py` (the gate) and `/tmp/sel139/completions.py` (the completion and
return verbs; the worktree guard refuses a Bash line that names the completion verb). No `--ungated` was used, nothing
was redriven, no recorded finish was rewritten, and no factory file was edited.

## Result

| Task | `seldon cc complete` | `seldon cc return` | effect |
|---|---|---|---|
| SEL-113 `a0f91444` | **completed** (blocked -> completed) | return already filed: factory FAC-242 (`75d4ffdc`) | filing `a16f4a24` closed (proposed -> completed; AD-036-R17); no new file |
| SEL-116 `6852ac41` | **completed** (blocked -> completed) | return already filed: factory FAC-244 (`a68175a7`) | filing `56b7439a` closed; no new file |
| SEL-112 `d0cedd1b` | **completed** (blocked -> completed) | return already filed: factory FAC-241R (`9a06e548`) | filing `dd54e2e6` closed; no duplicate written |
| SEL-115 `c22be401` | **completed** (blocked -> completed) | return already filed: factory FAC-243R (`35912534`) | filing `0ce7f383` closed; no duplicate written |

`seldon task list --all` afterwards shows all four `completed`.

## Step 1: the full gate of main

`seldon gate main`, detached, its own output in `gate_main.txt` (this directory). The pytest output went to the
primary's `logs/dispatch/scheduled.gate.log` (gitignored), whose tail read:

```
5294 passed, 8 skipped in 2632.76s (0:43:52)

EXIT=0
```

| field | value |
|---|---|
| `gate_run` | `adf8e96a` (2026-12-05T04:02:22Z, call site `scheduled`) |
| tier | `full` |
| verdict | `pass`, clean |
| commit | `a40aaeac1a05` (main's head at launch and at every completion) |
| tree | `d24366331968` (`main^{tree}` when the completions ran) |
| wall | 2,634 s |

Read back from the primary's store (`/tmp/sel139/fullruns.py`, a copy of SEL-132's reader), newest two full runs:

```
2026-12-05T01:12:49.766589Z 7041350e scheduled pass clean 9a058b208fed 998e13e906ee None
2026-12-05T04:02:22.253495Z adf8e96a scheduled pass clean d24366331968 a40aaeac1a05 None
main tree now: d24366331968
main head now: a40aaeac1a05
```

Main did not move between the gate and the completions, so step 4 (the race) did not arise and nothing was filed.

## Step 3: the completions, verbatim

### $ seldon cc complete cc_tasks/2026-12-02_SEL-113_a_pass_whose_parallel_opt_in_does_not_count_runs_at_one_lane_and_says_so.md

```
NOTE: commit cc_tasks/2026-12-02_SEL-113_a_pass_whose_parallel_opt_in_does_not_count_runs_at_one_lane_and_says_so.md together with its RESULT. A registered task whose source file never reaches a commit becomes an undescribable stub in the graph.
Found pre-registered task (id: a0f91444..., state: blocked). Walking to completed.
Completed: SEL-113 a pass whose parallel opt in does not count runs at one lane and says so
  source_file: cc_tasks/2026-12-02_SEL-113_a_pass_whose_parallel_opt_in_does_not_count_runs_at_one_lane_and_says_so.md
  id: a0f91444...
  state: completed
  recall used: none (cc_tasks/2026-12-02_SEL-113_a_pass_whose_parallel_opt_in_does_not_count_runs_at_one_lane_and_says_so_RESULT.md)
EXIT=0
```

### $ seldon cc complete cc_tasks/2026-12-03_SEL-116_a_spend_that_reads_as_zero_gets_the_floors_ceiling_and_a_launch_with_no_ceiling_records_why.md

```
NOTE: commit cc_tasks/2026-12-03_SEL-116_a_spend_that_reads_as_zero_gets_the_floors_ceiling_and_a_launch_with_no_ceiling_records_why.md together with its RESULT. A registered task whose source file never reaches a commit becomes an undescribable stub in the graph.
Found pre-registered task (id: 6852ac41..., state: blocked). Walking to completed.
Completed: SEL-116 a spend that reads as zero gets the floors ceiling and a launch with no ceiling records why
  source_file: cc_tasks/2026-12-03_SEL-116_a_spend_that_reads_as_zero_gets_the_floors_ceiling_and_a_launch_with_no_ceiling_records_why.md
  id: 6852ac41...
  state: completed
  recall used: none (cc_tasks/2026-12-03_SEL-116_a_spend_that_reads_as_zero_gets_the_floors_ceiling_and_a_launch_with_no_ceiling_records_why_RESULT.md)
EXIT=0
```

### $ seldon cc complete cc_tasks/2026-12-02_SEL-112_the_sweep_removes_a_finished_tasks_worktree_and_keeps_its_branch_whatever_main_s_history.md

```
NOTE: commit cc_tasks/2026-12-02_SEL-112_the_sweep_removes_a_finished_tasks_worktree_and_keeps_its_branch_whatever_main_s_history.md together with its RESULT. A registered task whose source file never reaches a commit becomes an undescribable stub in the graph.
Found pre-registered task (id: d0cedd1b..., state: blocked). Walking to completed.
Completed: SEL-112 the sweep removes a finished tasks worktree and keeps its branch whatever main s history
  source_file: cc_tasks/2026-12-02_SEL-112_the_sweep_removes_a_finished_tasks_worktree_and_keeps_its_branch_whatever_main_s_history.md
  id: d0cedd1b...
  state: completed
  recall used: none (cc_tasks/2026-12-02_SEL-112_the_sweep_removes_a_finished_tasks_worktree_and_keeps_its_branch_whatever_main_s_history_RESULT.md)
EXIT=0
```

### $ seldon cc complete cc_tasks/2026-12-03_SEL-115_a_tasks_network_header_is_held_at_the_tool_gate_and_bash_egress_is_held_or_read_against_it.md

```
NOTE: commit cc_tasks/2026-12-03_SEL-115_a_tasks_network_header_is_held_at_the_tool_gate_and_bash_egress_is_held_or_read_against_it.md together with its RESULT. A registered task whose source file never reaches a commit becomes an undescribable stub in the graph.
Found pre-registered task (id: c22be401..., state: blocked). Walking to completed.
Completed: SEL-115 a tasks network header is held at the tool gate and bash egress is held or read against it
  source_file: cc_tasks/2026-12-03_SEL-115_a_tasks_network_header_is_held_at_the_tool_gate_and_bash_egress_is_held_or_read_against_it.md
  id: c22be401...
  state: completed
  recall used: none (cc_tasks/2026-12-03_SEL-115_a_tasks_network_header_is_held_at_the_tool_gate_and_bash_egress_is_held_or_read_against_it_RESULT.md)
EXIT=0
```

## Step 3: the returns, verbatim

Each was first run with `--dry-run`. All four reported the live return as already filed, so a real run would write no new file:

### $ seldon cc return --dry-run cc_tasks/2026-12-02_SEL-113_a_pass_whose_parallel_opt_in_does_not_count_runs_at_one_lane_and_says_so.md

```
return already filed: /Users/brock/GitHub/factory/cc_tasks/2026-12-04_FAC-242_read_sel_113_s_answer_to_filing_a16f4a24_a_pass_whose_parallel_opt_in.md (task 75d4ffdc)
EXIT=0
```

### $ seldon cc return --dry-run cc_tasks/2026-12-03_SEL-116_a_spend_that_reads_as_zero_gets_the_floors_ceiling_and_a_launch_with_no_ceiling_records_why.md

```
return already filed: /Users/brock/GitHub/factory/cc_tasks/2026-12-04_FAC-244_read_sel_116_s_answer_to_filing_56b7439a_a_spend_that_reads_as_zero_ge.md (task a68175a7)
EXIT=0
```

### $ seldon cc return --dry-run cc_tasks/2026-12-02_SEL-112_the_sweep_removes_a_finished_tasks_worktree_and_keeps_its_branch_whatever_main_s_history.md

```
return already filed: /Users/brock/GitHub/factory/cc_tasks/2026-12-04_FAC-241R_read_sel_112_s_answer_to_filing_dd54e2e6_a_finished_task_s_worktree_is.md (task 9a06e548)
EXIT=0
```

### $ seldon cc return --dry-run cc_tasks/2026-12-03_SEL-115_a_tasks_network_header_is_held_at_the_tool_gate_and_bash_egress_is_held_or_read_against_it.md

```
return already filed: /Users/brock/GitHub/factory/cc_tasks/2026-12-04_FAC-243R_read_sel_115_s_answer_to_filing_0ce7f383_the_network_header_is_held_at.md (task 35912534)
EXIT=0
```

Then the real runs, which closed each filing and wrote no return file:

### $ seldon cc return cc_tasks/2026-12-02_SEL-113_a_pass_whose_parallel_opt_in_does_not_count_runs_at_one_lane_and_says_so.md

```
  filing a16f4a24 closed by its return cc_tasks/2026-12-04_FAC-242_read_sel_113_s_answer_to_filing_a16f4a24_a_pass_whose_parallel_opt_in.md (proposed -> completed; AD-036-R17)
return already filed: /Users/brock/GitHub/factory/cc_tasks/2026-12-04_FAC-242_read_sel_113_s_answer_to_filing_a16f4a24_a_pass_whose_parallel_opt_in.md (task 75d4ffdc)
EXIT=0
```

### $ seldon cc return cc_tasks/2026-12-03_SEL-116_a_spend_that_reads_as_zero_gets_the_floors_ceiling_and_a_launch_with_no_ceiling_records_why.md

```
  filing 56b7439a closed by its return cc_tasks/2026-12-04_FAC-244_read_sel_116_s_answer_to_filing_56b7439a_a_spend_that_reads_as_zero_ge.md (proposed -> completed; AD-036-R17)
return already filed: /Users/brock/GitHub/factory/cc_tasks/2026-12-04_FAC-244_read_sel_116_s_answer_to_filing_56b7439a_a_spend_that_reads_as_zero_ge.md (task a68175a7)
EXIT=0
```

### $ seldon cc return cc_tasks/2026-12-02_SEL-112_the_sweep_removes_a_finished_tasks_worktree_and_keeps_its_branch_whatever_main_s_history.md

```
  filing dd54e2e6 closed by its return cc_tasks/2026-12-04_FAC-241R_read_sel_112_s_answer_to_filing_dd54e2e6_a_finished_task_s_worktree_is.md (proposed -> completed; AD-036-R17)
return already filed: /Users/brock/GitHub/factory/cc_tasks/2026-12-04_FAC-241R_read_sel_112_s_answer_to_filing_dd54e2e6_a_finished_task_s_worktree_is.md (task 9a06e548)
EXIT=0
```

### $ seldon cc return cc_tasks/2026-12-03_SEL-115_a_tasks_network_header_is_held_at_the_tool_gate_and_bash_egress_is_held_or_read_against_it.md

```
  filing 0ce7f383 closed by its return cc_tasks/2026-12-04_FAC-243R_read_sel_115_s_answer_to_filing_0ce7f383_the_network_header_is_held_at.md (proposed -> completed; AD-036-R17)
return already filed: /Users/brock/GitHub/factory/cc_tasks/2026-12-04_FAC-243R_read_sel_115_s_answer_to_filing_0ce7f383_the_network_header_is_held_at.md (task 35912534)
EXIT=0
```
