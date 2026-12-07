# RESULT: SEL-179, stopped at condition 2: a record alone cannot opt seldon in where its gate runs; measured, predicted, and SEL-181 filed to fix the reader and make the opt-in

**Task:** a9499a5d. **Date:** 2026-12-07. **Session:** dispatched, worktree `gentle-splashing-knuth`.
**Outcome:** stop condition 2. Steps 1, 2, 5 and 6 done (read-only); steps 3 and 4 (the record, the value) not made.
No code under `seldon/`, no key in `seldon.yaml` and no test changed. Follow-up filed and registered: SEL-181 (task
09bb55c1), which fixes the reader and then makes the opt-in with this task's prediction as its pre-registration.
Recall used: none (the hits named the governing records, which the task file already cites; SEL-113's memory note,
not a recall hit, is what pointed at the trap).

## Step 1: the condition is met

- R6 (a) to (d) and the worktree station: `seldon/core/stations.py:2794` `stations_live()`, read from this tree:
  `{'a': True, 'b': True, 'c': True, 'd': True, 'worktree': True, 'all': True}`.
- The disk preflight: `seldon/core/dispatch.py:3028` `disk_state` (c12), with the reservation of running launches at
  `seldon/core/dispatch.py:2980` `disk_reserved` (ADDENDUM 10, erratum 02).
- `seldon dispatch status` agrees: "every station is live; held only by the absence of an accepted record anchored at
  AD-037-R9 naming this project" (`docs/evidence/sel179/dispatch_status_2026-12-07.txt` line 7).

Stop condition 1 does not apply.

## Step 2: the demand, measured

- Baseline line, as `seldon dispatch status` prints it (line 7): last 7 days: 107 launch(es), wait median 7.9 h,
  p80 10.7 h, 3 over 24 h; 97 merged, 9 merge-blocked (8% of finishes).
- The lane, 2026-11-30T00:00Z to 2026-12-07T16:00Z (184.0 h), by factory's FAC-296 instrument run unchanged: busy
  161.24 h (88%), sessions 124.55 h, merge gates 28.53 h; idle 22.76 h (12%), 20.24 h of it with a task open
  (`docs/evidence/sel179/flow_7d.md` section 5). No seldon command prints busy share; FAC-296's script is the
  instrument on record for it.
- Factory's filing (`cc_tasks/2026-12-05_filing_from_factory_seldons_one_lane_is_ninety_percent_busy_and_a_filing_takes_a_median_of_31_hours_to_close.md`):
  busy 80% of the 191-hour window and 21.1 to 22.5 h of every 24 from 11-30; created to first launch median 7.24 h
  (p80 9.80 h); filings close in a median 31.6 h.

## Steps 3 and 4: not made (stop condition 2)

The acceptance test cannot pass with seldon opted in by a record alone, where the gate runs.

- `qc.parallel_findings` names the repository by the parent directory of the `seldon.yaml` it reads
  (`seldon/core/qc.py:454`, `repo = Path(seldon_yaml).resolve().parent.name`); `qc.parallel_opted_in` uses
  `Path(project_dir).resolve().name` (`qc.py:445`).
- `test_every_dispatch_block_in_the_portfolio_is_held_at_one` globs `SELDON.parent/*/seldon.yaml`. In a worktree that
  is `.claude/worktrees/*`, and the repository reads as the worktree's name.
- The probe (`docs/evidence/sel179/probe_repo_name.py`, output beside it): a record scoped `[seldon]` with
  `max_parallel: 2` gives the finding "no accepted record ... naming 'gentle-splashing-knuth'" for this worktree's
  `seldon.yaml`, and no finding for the same contents under a directory named `seldon`.
- Every seldon session and merge gate runs in a worktree. After a merge, every new worktree would carry
  `max_parallel: 2`, so every later seldon gate would go red on this test. The dispatcher's own pass runs from the
  primary (directory `seldon`), so the opt-in would have worked at run time. The defect is in the readers run from a
  worktree, and fixing it is a code change. The task forbids that here (stop conditions 2 and 3).

The acceptance test passes on this branch as left (8 passed, 48.6 s), because nothing was opted in.

## Step 5: the sensors (no stop, alert or check-in added)

One read-only command counts all three: `docs/evidence/sel179/sensors.py` (usage in its docstring). Baseline over
2026-11-30T16:00Z to 2026-12-07T16:00Z: `docs/evidence/sel179/sensors_baseline_7d.md`.

- **(a) Two code-changing tasks launched together.** The records are `dispatch_launched` and `dispatch_finished`. The
  sensor counts overlapping launch intervals of two tasks and reads each task's `**Touches:**` (code-changing unless
  every entry is under `docs/evidence/` or `docs/design/`; no header counts as code-changing). Baseline: 0 pairs.
  Nothing in code stops a code-changing task that declares `Exclusive: no` with disjoint `Touches` from pairing with
  another. The record's "second slot for read-only work only" rests on authors' headers, and this sensor is what
  shows a breach.
- **(b) A red gate only under a second task's load.** The records are `gate_run` at `merge_gate` and `regate`
  (`outcome`, `failed_files`, `load1_start`, `load1_end`). A red counts as attributable to load when its failed files
  all lie in ADDENDUM 01's list (`sensors.LOAD_SENSITIVE`, from SEL-172's RESULT) while another task's launch
  interval overlapped the gate. Baseline: 8 red of 44 (18.2%), 0 confined to the list.
- **(c) A merge refused for the other lane's change.** The records are `dispatch_finished` `merge_blocked` (with
  `merge.reason`: `regate_red`, `rebase_conflict`) whose interval overlapped another task that merged first.
  Baseline: 8 merge-blocked, 0 with another task merged under it.

**Most likely first sign under two lanes** (ADDENDUM 01 item 3):
`tests/test_dispatch_first_article.py::test_plant_a_first_article_pass_continues_the_loop`, a one-shot inspection
after `time.sleep(0.3)` that SEL-172 saw red 3 of 3 at load average about 6. It is not fixed here: no code changed.

## Step 6: the prediction

`docs/evidence/sel179/prediction.md`, written before any change. It binds from the commit that sets the value
(SEL-181). Over the first ten launches: zero code-changing pairs; red gates no higher than 18.2% (8 of 44; at most 3
of about 10, since P(X >= 4) = 0.091 at the baseline rate) both with and without the load-sensitive list, and zero
reds attributable to load; and a read-only task waits no longer than one pass interval while the second slot is
free. It is refuted by any code-changing pair, any red attributable to load, or 4 or more reds of the first ten. The
remedy is `max_parallel` back to 1 by a one-line task and a record saying why.

## Follow-up filed

- **SEL-181** (`cc_tasks/2026-12-07_SEL-181_the_parallel_opt_in_reader_names_seldon_from_a_worktree_then_seldon_opts_into_two_lanes_as_sel179_prepared.md`,
  task 09bb55c1, `After:` this task). Part A names a repository by `worktree.primary_checkout` in `qc` and the R9
  sites of `commands/dispatch.py`, and makes the portfolio test read the primary's siblings plus the branch's own
  `seldon.yaml`, test first. Part B makes SEL-179's record and value as written.

## For the operator

You don't need to do anything. Two lanes arrive when SEL-181 merges. Until then seldon runs one task at a time.

## Spend

About 0.15M tokens in session (estimate 0.3M). The measurements made no model calls.
