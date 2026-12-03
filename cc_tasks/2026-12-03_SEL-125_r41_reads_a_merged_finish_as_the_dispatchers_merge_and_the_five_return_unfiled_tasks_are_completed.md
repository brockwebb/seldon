# SEL-125: R41 reads a merged finish as the dispatcher's merge, so a task blocked `return_unfiled (merged)` completes on its own merge gate, and SEL-106, SEL-112, SEL-113, SEL-115 and SEL-116 are completed

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-03. **Authored by:** factory OODA-233 (the coordinator's check-in), from SEL-117's RESULT, step 4 and its "Observation (not built)" section.
**Governing:** AD-034-R41 as amended (the completion guard, `seldon/core/completion_gate.py`); AD-034-R26 (a merge is made on a passing gate); SEL-083 (`held_remedy` for `return_unfiled`: "its merge stands; file its return with `seldon cc return`, then `seldon cc complete`"); AD-036-R16 and R17 (the return closes the answered filing once the work is on main and the task is completed); SEL-124 (lands the returns of SEL-112, SEL-113, SEL-115 and, by its ADDENDUM 01, SEL-116).
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.5M tokens. Basis: SEL-112, one check in one core module with its tests, measured 157,567 tokens at its Part A boundary; this is one guard branch in `completion_gate.py` with its tests plus an AD-034 addendum (about 0.3M), and Part B is five `seldon cc complete` runs and one `seldon cc return` (SEL-117 measured 77,154 tokens for a section and two commands).
**Parts:** A 0.7, B 0.3.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/completion_gate.py, tests/test_sel125_r41_reads_a_merged_finish.py, docs/design/AD-034_ADDENDUM_27_r41_reads_a_merged_finish_as_the_dispatchers_merge.md, docs/evidence/sel125/
**After:** 2026-12-03_SEL-124_sel112s_sel113s_and_sel115s_returns_are_filed_and_an_answering_session_cannot_stop_without_its_for_consumer_section
**Premises:**
- premise: the completion guard is on main | check: test -f seldon/core/completion_gate.py

**Failure class:** blocked_ungated | seen before: first | cause: `blocked_completion` reads a task blocked after its newest launch as one "the dispatcher did not merge", and never reads the merge its own `dispatch_finished` records, so a block set at a merged finish (`return_unfiled`) asks a fresh full gate of main for work a passing full merge gate already admitted (record: seldon/core/completion_gate.py:129; SEL-106's `dispatch_finished` carries `merge.commit c7edbecd` and `merge.gate_evidence` gate_run `c01bbfc0`, ok, tier full) | change: removes the cause

Glob and read every sibling `*SEL-125*ADDENDUM*.md`.

## Why

SEL-106 (`b39a338d`) merged (commit `c7edbecd`) on a passing full merge gate (gate_run `c01bbfc0-bcfd-4f21-a4ef-7b6cbff4eb0c`)
and was then blocked `return_unfiled (merged)` because its RESULT had no `## For factory` section. SEL-117 added the
section and filed the return (factory FAC-227), then ran `seldon cc complete` on SEL-106 as SEL-083's `held_remedy`
says. R41 refused it:

```
ERROR: blocked_ungated: this task is blocked, so the dispatcher did not merge it, and no passing full gate is recorded for the tree `main` holds now (AD-034-R41). ...
```

The message is false here: the dispatcher did merge it, on R26's evidence. `r41_held` holds any task blocked after
its newest launch, and `blocked_completion` asks only for a full `gate_run` of main's current tree. The merge record on
the task's own finish is not read. So every task blocked `return_unfiled (merged)` (SEL-106, SEL-112, SEL-113, SEL-115,
SEL-116, squiddy SQ-180) cannot be completed after its return is filed, except by the operator's `--ungated`, which a
session does not take (`~/.claude/CLAUDE.md` section 3), or after a scheduled full gate of main happens to pass. The
filing SEL-106 answers (factory `7f2f7fb3`) stays open meanwhile.

## Part A: R41 reads a merged finish

1. Read `seldon/core/completion_gate.py` in full, `artifacts.plan_task_transition`'s call to `guard`, SEL-083's
   `held_remedy`, AD-034-R41 and its addenda, and the `dispatch_finished` record of SEL-106 in the event store (its
   `merge` object: `commit`, `gate`, `gate_evidence`).
2. Test first, in `tests/test_sel125_r41_reads_a_merged_finish.py`, on synthetic event logs in `tmp_path` and a small
   git repository built there:
   - a task launched, then finished with `merge.commit` set and a passing full `merge.gate_evidence`, then blocked
     (`return_unfiled`), completes with no `--ungated` and no gate of main's current tree, when that merge commit is an
     ancestor of the dispatch branch (`main`); the completion records the evidence (the merge commit and its
     `gate_run`) on the task, as `completion_gate` records a gate run;
   - the same with the merge commit NOT an ancestor of `main` (a merge that did not reach main) is still refused;
   - a finish with no `merge` (a stop gate, a failed session) blocked after launch is still refused `blocked_ungated`;
   - a merged finish whose gate evidence is not `ok` or not tier `full` is still refused;
   - a redrive after the merged finish (a newer `dispatch_launched`) is read by the newest launch's finish only.
   Run it and see it fail first.
3. Change `blocked_completion` (or `r41_held`, whichever the tests show is the right seam) so a held task whose newest
   `dispatch_finished` after its newest launch records a merge, with a passing full gate, whose commit is on the
   dispatch branch, passes as the dispatcher's merge, the way `completion={"by": "merge", ...}` passes. Fix the
   refusal's wording so it no longer says "the dispatcher did not merge it" of a task whose finish records a merge
   that did not reach main.
4. Write the AD-034 addendum named in Touches: what R41 now reads, the case that made it, and which prior art it keeps
   (the guard on the transition, as the module's docstring cites). Register it as that decision's addendum the way
   AD-034's earlier addenda were.
5. Run the completion-gate tests and the full suite the gate runs; record both in the RESULT.

Acceptance:
- `check: test -f tests/test_sel125_r41_reads_a_merged_finish.py` passes.
- `check: /opt/anaconda3/bin/python -m pytest tests/test_sel125_r41_reads_a_merged_finish.py -q` passes.

## Part B: the five completions, with this branch's code

Run each command from this worktree with this branch's code, `/opt/anaconda3/bin/python -m seldon ...` (the
worktree's `seldon/` package is first on the path when run from here; confirm with `python -c "import seldon;
print(seldon.__file__)"` and record it). Record each command's output in `docs/evidence/sel125/completions.md`.

1. For each of SEL-106 (`b39a338d`), SEL-112, SEL-113, SEL-115 and SEL-116 (`6852ac41`): if `seldon task list --all`
   shows it still `blocked` with reason `return_unfiled (merged)` and its RESULT on main has its `## For factory`
   section (SEL-117 landed SEL-106's; SEL-124 lands the others), run `seldon cc complete <its task file>`. A task whose
   section is not on main is skipped and named; it is not edited here.
2. Then, for SEL-106, run `seldon cc return cc_tasks/2026-12-02_SEL-106_two_comments_in_dispatch_py_name_where_squiddys_disk_floor_lives_instead_of_a_stale_25_gb.md`
   once more. SEL-117's RESULT ("For the next check-in" item 2) says it finds the existing return (factory FAC-227),
   writes no second one, and closes filing `7f2f7fb3` once SEL-106 is completed. Do the same for each other task just
   completed whose answered filing is still open.
3. A completion that still refuses is recorded verbatim and left; do not use `--ungated`, do not redrive any of them,
   and do not run `seldon gate main`.
4. squiddy SQ-180 (`3f38eaec`) is blocked the same way; squiddy SQ-190 lands its return. It is not completed here; say
   in the RESULT that R41 now admits it, for squiddy's next step.

Acceptance:
- `check: test -f docs/evidence/sel125/completions.md` passes.

## What NOT to do

- No `--ungated` and no change to what the operator's `--ungated` does.
- No change to `returns.py`, `stations.py` or `dispatch.py` (SEL-124 owns the Stop-gate side of this class).
- Do not edit any other task's RESULT.
