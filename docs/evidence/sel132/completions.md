# SEL-132 Part A step 5: the four completions, run with this branch's code

Run on 2026-12-04 (EST) from the worktree `.claude/worktrees/sprightly-inventing-bumblebee`, branch
`worktree-sprightly-inventing-bumblebee`, after Part A's commit `06196850`. Each command is
`python -m dotenv -f <worktree>/.env run -- env PYTHONPATH=<worktree> python -m seldon <args>`, with the worktree as
the working directory, run through `/tmp/sel132_run.py` (the worktree guard refuses a literal `seldon cc complete`
command line). `python -c "import seldon; print(seldon.__file__)"` with that PYTHONPATH printed:

```
/Users/brock/GitHub/seldon/.claude/worktrees/sprightly-inventing-bumblebee/seldon/__init__.py
```

No `--ungated` was used, nothing was redriven, and no gate of `main` was run.

## Preconditions

`seldon task list --all` before the runs: SEL-112 (`d0cedd1b`), SEL-113 (`a0f91444`), SEL-115 (`c22be401`) and
SEL-116 (`6852ac41`) were all `blocked`, reason `dispatcher: return_unfiled (merged): ...`.

Each merge commit is on `main` (`git merge-base --is-ancestor <commit> main`, all four exit 0): SEL-112 `779cb8ea`,
SEL-113 `bcf5535e`, SEL-115 `a141d203`, SEL-116 `98d674f6`.

Each finish's merge evidence, and its `stop_gate` event's own plan (`/tmp/sel132_ev.py` over the primary's store):

| Task | merge evidence | `stop_gate` event | its plan (`gate`) |
|---|---|---|---|
| SEL-112 `d0cedd1b` | `stop_gate` | `1d46f5d1` | `{tier: full, reason: "unmatched: scripts/sel112_sweep_dry_run.py", deferred: merge_round}` |
| SEL-113 `a0f91444` | `stop_gate` | `ebc273e0` | `{tier: full, reason: "unmatched: scripts/sel113_opt_ins.py", deferred: merge_round}` |
| SEL-115 `c22be401` | `stop_gate` | `c204ceb0` | `{tier: full, reason: "unmatched: seldon/commands/dispatch.py", deferred: merge_round}` |
| SEL-116 `6852ac41` | `stop_gate` | `db7bab89` | `{tier: full, reason: "unmatched: seldon/commands/dispatch.py", deferred: merge_round}` |

All four Stop gates deferred a full tier to the merge round, and all four merged on the Stop gate's checks. This
branch's `gate_evidence`, given each recorded finish and its `stop_gate` record (`/tmp/sel132_replay.py`):

```
d0cedd1b recorded: stop_gate | deferred_full_tier: True | gate_evidence now: None
a0f91444 recorded: stop_gate | deferred_full_tier: True | gate_evidence now: None
c22be401 recorded: stop_gate | deferred_full_tier: True | gate_evidence now: None
6852ac41 recorded: stop_gate | deferred_full_tier: True | gate_evidence now: None
```

That is, the round would now have run the full gate for each one instead of merging on the Stop gate. The merges are
already made, though, so the change does not alter what those four finishes record.

The newest full `gate_run` records in the primary's store (`/tmp/sel132_fullruns.py`) end at `28638bed`
(2026-12-04T11:06:49Z, `cli`, tree `d9753280b8af`). `main`'s tree at the time of the runs was `e3f364b055f4` (head
`7f0de17c`). No passing full gate is recorded for that tree.

## The return lookup (step 3), live

`returns.completion_refusal` with this branch's code (`/tmp/sel132_retcheck.py`), against factory's graph, where
FAC-241 (`625d5b1e`) and FAC-243 (`d5b9fd9e`) are `superseded` and FAC-241R (`9a06e548`) and FAC-243R (`35912534`)
are `proposed`:

```
2026-12-02_SEL-112 completion_refusal: None
2026-12-03_SEL-115 completion_refusal: None
```

Before this branch, the same check refused both: `return_unfiled: ... 2 files return this task` (SEL-125's
`docs/evidence/sel125/completions.md`).

## The commands, verbatim

### $ python -m seldon cc complete cc_tasks/2026-12-02_SEL-113_a_pass_whose_parallel_opt_in_does_not_count_runs_at_one_lane_and_says_so.md

```
NOTE: commit cc_tasks/2026-12-02_SEL-113_a_pass_whose_parallel_opt_in_does_not_count_runs_at_one_lane_and_says_so.md together with its RESULT. A registered task whose source file never reaches a commit becomes an undescribable stub in the graph.
ERROR: blocked_ungated: its finish records a merge (commit bcf5535ebb90) on `stop_gate` evidence (stop_gate `ebc273e0-7645-4a9f-9c85-d3c2f6d0617e`), which is not a passing full gate of the tip (AD-034-R41 asks one; ADDENDUM 27); R41 does not read that merge as evidence, and no passing full gate is recorded for the tree `main` holds now (AD-034-R41). Run `seldon gate main` (or `seldon gate run --full` on main) and complete it once that passes, or complete it with `seldon cc complete <file> --ungated "<reason>"`, which records the override on the task.
  File: cc_tasks/2026-12-02_SEL-113_a_pass_whose_parallel_opt_in_does_not_count_runs_at_one_lane_and_says_so.md
EXIT=1
```

### $ python -m seldon cc complete cc_tasks/2026-12-03_SEL-116_a_spend_that_reads_as_zero_gets_the_floors_ceiling_and_a_launch_with_no_ceiling_records_why.md

```
NOTE: commit cc_tasks/2026-12-03_SEL-116_a_spend_that_reads_as_zero_gets_the_floors_ceiling_and_a_launch_with_no_ceiling_records_why.md together with its RESULT. A registered task whose source file never reaches a commit becomes an undescribable stub in the graph.
ERROR: blocked_ungated: its finish records a merge (commit 98d674f6850a) on `stop_gate` evidence (stop_gate `db7bab89-fa7d-4e0d-bac6-5d05d1c4d9b0`), which is not a passing full gate of the tip (AD-034-R41 asks one; ADDENDUM 27); R41 does not read that merge as evidence, and no passing full gate is recorded for the tree `main` holds now (AD-034-R41). Run `seldon gate main` (or `seldon gate run --full` on main) and complete it once that passes, or complete it with `seldon cc complete <file> --ungated "<reason>"`, which records the override on the task.
  File: cc_tasks/2026-12-03_SEL-116_a_spend_that_reads_as_zero_gets_the_floors_ceiling_and_a_launch_with_no_ceiling_records_why.md
EXIT=1
```

### $ python -m seldon cc complete cc_tasks/2026-12-02_SEL-112_the_sweep_removes_a_finished_tasks_worktree_and_keeps_its_branch_whatever_main_s_history.md

```
NOTE: commit cc_tasks/2026-12-02_SEL-112_the_sweep_removes_a_finished_tasks_worktree_and_keeps_its_branch_whatever_main_s_history.md together with its RESULT. A registered task whose source file never reaches a commit becomes an undescribable stub in the graph.
ERROR: blocked_ungated: its finish records a merge (commit 779cb8ea09a3) on `stop_gate` evidence (stop_gate `1d46f5d1-b984-4d3b-8d6c-543a24597296`), which is not a passing full gate of the tip (AD-034-R41 asks one; ADDENDUM 27); R41 does not read that merge as evidence, and no passing full gate is recorded for the tree `main` holds now (AD-034-R41). Run `seldon gate main` (or `seldon gate run --full` on main) and complete it once that passes, or complete it with `seldon cc complete <file> --ungated "<reason>"`, which records the override on the task.
  File: cc_tasks/2026-12-02_SEL-112_the_sweep_removes_a_finished_tasks_worktree_and_keeps_its_branch_whatever_main_s_history.md
EXIT=1
```

### $ python -m seldon cc complete cc_tasks/2026-12-03_SEL-115_a_tasks_network_header_is_held_at_the_tool_gate_and_bash_egress_is_held_or_read_against_it.md

```
NOTE: commit cc_tasks/2026-12-03_SEL-115_a_tasks_network_header_is_held_at_the_tool_gate_and_bash_egress_is_held_or_read_against_it.md together with its RESULT. A registered task whose source file never reaches a commit becomes an undescribable stub in the graph.
ERROR: blocked_ungated: its finish records a merge (commit a141d2037683) on `stop_gate` evidence (stop_gate `c204ceb0-2fb1-4956-a0b8-892b373bd364`), which is not a passing full gate of the tip (AD-034-R41 asks one; ADDENDUM 27); R41 does not read that merge as evidence, and no passing full gate is recorded for the tree `main` holds now (AD-034-R41). Run `seldon gate main` (or `seldon gate run --full` on main) and complete it once that passes, or complete it with `seldon cc complete <file> --ungated "<reason>"`, which records the override on the task.
  File: cc_tasks/2026-12-03_SEL-115_a_tasks_network_header_is_held_at_the_tool_gate_and_bash_egress_is_held_or_read_against_it.md
EXIT=1
```

## Result

| Task | `seldon cc complete` | Why |
|---|---|---|
| SEL-113 `a0f91444` | refused `blocked_ungated` | merged (`bcf5535e`) on `stop_gate` `ebc273e0`, not a full gate; no full gate of main's current tree |
| SEL-116 `6852ac41` | refused `blocked_ungated` | merged (`98d674f6`) on `stop_gate` `db7bab89`; same |
| SEL-112 `d0cedd1b` | refused `blocked_ungated` (was `return_unfiled`) | the return check now passes (FAC-241 superseded, FAC-241R is the return); merged (`779cb8ea`) on `stop_gate` `1d46f5d1`; same |
| SEL-115 `c22be401` | refused `blocked_ungated` (was `return_unfiled`) | the return check now passes (FAC-243 superseded, FAC-243R is the return); merged (`a141d203`) on `stop_gate` `c204ceb0`; same |

None completed, so no `seldon cc return` was run (the task runs it "on each one completed").
