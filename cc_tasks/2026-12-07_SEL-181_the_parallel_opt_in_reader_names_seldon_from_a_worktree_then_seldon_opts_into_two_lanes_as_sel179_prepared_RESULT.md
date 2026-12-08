# RESULT: SEL-181, the R9 readers name seldon from a worktree, and seldon opts into two lanes

**Task:** 09bb55c1. **Date:** 2026-12-08. **Session:** dispatched, worktree `quirky-inventing-kurzweil`.
**Outcome:** Parts A and B done, with every acceptance check green in this tree. ADDENDUM 01 read and applied: Part B
step 4 is extended below, `prediction.md` is unedited, and `seldon.yaml`'s `budget:` block is unchanged.
Recall used: none. The hits named the governing records, which the task file already cites. SEL-179's RESULT and
memory note gave the defect, and the task file quotes both.

## Part A: one name for the repository (commit `ee9427eb`)

- **Red first.** `docs/evidence/sel181/red_probe.py` builds a scratch repository `proj` with `max_parallel: 2`, adds a
  linked worktree at `.claude/worktrees/gentle-splashing-knuth`, and reads it with a record scoped `[proj]`.
  - On the code before the change (`red_probe_before.txt`): one finding ("... naming 'gentle-splashing-knuth' ..."),
    and opted in `False`.
  - After the change (`red_probe_after.txt`): no findings, and opted in `True`.
  - The test (`tests/test_dispatch_parallel_held.py::test_a_worktree_is_named_by_its_primary_checkout`) failed
    before the change, because `qc.repository_name` did not exist.
- **The function.** `seldon/core/qc.py` `repository_name(path)`:
  - It returns the primary checkout's directory name, by `worktree.primary_checkout`'s rule (the parent of the
    shared `.git` common dir).
  - A directory below the work tree's top maps onto the primary and keeps its own name.
  - A file names the repository of its directory.
  - A path in no git work tree, or in a bare repository, keeps its own directory name, which was the old reading.
  - It runs one `git rev-parse --show-toplevel --git-common-dir` itself, without `GIT_DIR`/`GIT_WORK_TREE`/
    `GIT_INDEX_FILE` etc. A test run inside a commit hook inherits those, and through them a `tmp_path` project
    would be named after the hook's repository. That is why it does not call `primary_checkout` directly; the rule
    is the same.
- **Where it is used:**
  - `qc.parallel_findings`;
  - `qc.parallel_opted_in`;
  - `seldon/commands/dispatch.py` `_held_to_one_lane`'s printed project name;
  - `parallel_hold`'s `first_max` comparison.

  Nothing else changed. No launch planning, lane or `plan_launches` change was needed (stop condition 1 not met).
- **The portfolio test** reads `primary_checkout(SELDON).parent/*/seldon.yaml`, with this tree's `seldon.yaml` in
  place of the primary's. It asserts:
  - no sibling worktree is read;
  - a planted `max_parallel: 2` with no record naming its repository is still a finding.
- Check: `python -m pytest tests/test_dispatch_parallel_held.py -q -p no:cacheprovider`: 9 passed.

## Part B: the opt-in (commit `dd9173cf`)

- **Record.** `seldon:SEL-181-OPT-IN`, accepted, anchored at AD-037-R9, scope `[seldon]`, consumer `seldon.yaml`,
  decided by `cc:09bb55c1`. It is pending in `docs/decisions/register/pending/` and is numbered at merge.
  - Source and rationale: `docs/evidence/sel181/opt_in.md` line 22.
  - The statement quotes the baseline line as `seldon dispatch status` printed it at 2026-12-08T05:59Z
    (`docs/evidence/sel181/dispatch_status_2026-12-08T0559Z.txt` line 7): last 7 days: 110 launch(es), wait median
    7.5 h, p80 10.7 h, 3 over 24 h; 99 merged, 8 merge-blocked (7% of finishes).
  - `qc.parse_baseline_words` reads it: blocks per finish 0.0748.
  - It states:
    - the value is 2;
    - the second slot is for tasks whose Touches name only `docs/evidence/**` or `docs/design/**`, until the
      operator says otherwise;
    - two code-changing tasks never run at once, by `Exclusive`, `Touches` and the `writes` edge (AD-034 R1,
      R45 to R48);
    - ADDENDUM 10's return rule, at 7 days with the same reading: above 8 of 107 means back to 1;
    - SEL-179's three refutation conditions;
    - the operator's words of 2026-12-07 10:24 EST.
- **Configuration.** `dispatch.max_parallel: 2` in `seldon.yaml`, with a comment naming the record. Nothing else in
  `seldon.yaml` changed.
- **Read from this worktree** after the change: `repository_name` gives `seldon`, `parallel_opt_ins` gives
  `{'seldon'}`, `parallel_opted_in` is `True`, and `parallel_findings` is `[]`.
- **Checks:**
  - the Part A test file: 9 passed;
  - `yaml ... max_parallel == 2`: passed;
  - related files (`test_sel075`, `test_sel083`, `test_sel086_part_a`, `test_sel113`, `test_sel052_status`):
    45 passed.
- **Full suite:** green (see "Full suite" below).

## Part B step 4: the sensors after ten launches

Take `<merge time>` from the timestamp of this branch's `dispatch_finished` (outcome `merged`). The ten launches are
the first ten `dispatch_launched` events after it (`prediction.md`).

```
python docs/evidence/sel179/sensors.py --store <primary>/.git/seldon/events.jsonl --tasks <primary>/cc_tasks --since <merge time> --until <now>
```

### ADDENDUM 01, item 1: the red-gate comparison spans two regimes

SEL-179's 18.2% (8 of 44) was measured on unbudgeted merge gates. The ten launches at two lanes run on gates budgeted
at 1,000 unit-seconds (SEL-186). Main's scheduled run catches what a budgeted gate left out. Count it over the same
window, and read it beside sensor (b):

```
python docs/evidence/sel181/scheduled_reds.py --store <primary>/.git/seldon/events.jsonl --tasks <primary>/cc_tasks --since <merge time> --until <now>
```

- It lists `gate_run` events at call site `scheduled` that are not `pass`, and every `gate_budget_escape`.
- A red scheduled run counts as possibly attributable to load when both hold:
  - its failed files all lie in `sensors.LOAD_SENSITIVE`;
  - two launch intervals overlapped it.

  It is not counted as a refutation.
- Tried on 2026-11-30T16:00Z to 2026-12-08T06:00Z: 2 scheduled runs, 0 red, 0 escapes
  (`docs/evidence/sel181/scheduled_reds_2026-11-30_to_2026-12-08.txt`).

### ADDENDUM 01, item 2: the two windows overlap

SEL-186 reads its first 20 budgeted merges from R59's `gate_budget_reading`. If that reading comes back above its
upper limit (441 s), a second lane running at the same time is a named alternative cause. Whoever reads SEL-186's
hypothesis checks sensor (a)'s overlapping intervals (the command above) before re-tuning `budget.seconds`.

## For whoever reads the sensors: the queue as it stands can trip refutation (a)

The record says the second slot is for work that changes no code, but the dispatcher does not enforce that. It
launches any two candidates that `Exclusive`, `Touches` and `writes` allow. Stop condition 1 forbids changing launch
planning here. The task file's own premise, "kept apart by Exclusive, Touches and the writes edge", depends on how
tasks are written.

In the candidates at 05:59Z (`dispatch_status_2026-12-08T0559Z.txt`):

- **SEL-178R** changes code (`seldon/core/`, `seldon/commands/`, ...) and declares `Exclusive: no`.
- **SEL-188** declares `Exclusive: no` and `Touches: docs/evidence/sel188/, cc_tasks/plans/`. Sensor (a)'s
  `changes_code` counts `cc_tasks/plans/` as code, because it is not under `docs/evidence/` or `docs/design/`.

If the two run at once, sensor (a) reports "both code-changing: 1", and that refutes hypothesis 1. The operator asked
for SEL-178R to run in parallel. Whether a `cc_tasks/plans/` write counts as "changes no code" is a definition that
sensor (a) and the record should share. Two ways to settle it:

- authoring: code-changing tasks declare `Exclusive: yes`;
- a follow-up: the dispatcher reserves the second slot by `Touches`. That is a launch-planning change and needs its
  own task.

Nothing was stopped or added for this (stop condition 2).

## Also seen, not changed

`seldon/core/optimistic.py` has the same worktree-naming defect at lines 124 and 256: it names the repository for
AD-034-R45's `concurrency: optimistic` opt-in by `Path(project_dir).resolve().name`. Seldon runs `declared`, so
nothing reads it wrong today. If a repository whose gates run in worktrees opts into `optimistic`, it fails the same
way R9 did. The fix is one call to `qc.repository_name` in each place. Its own task should carry a test like Part A's.

## Full suite

`python -m dotenv -f .env run -- python -m pytest tests/ -q -p no:cacheprovider -n 6` with `PYTHONPATH` set to
this worktree, at commit `dd9173cf`: 5585 passed, 8 skipped in 2125 s (35 min 25 s), EXIT 0.

## Spend

139,383 tokens at Part B's `part_complete` (Part A 111,547), against an estimate of 0.4M; wall 3,058 s, most of it the full suite.
