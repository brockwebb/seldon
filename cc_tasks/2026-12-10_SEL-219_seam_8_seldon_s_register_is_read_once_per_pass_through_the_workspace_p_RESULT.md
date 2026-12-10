# RESULT: SEL-219, seam 8 REFUTED, Part B not built: 99 register reads in one whole-suite run, under the plan's 100

**Count:** one whole-suite run made **99** calls of `qc.parallel_records`. The run used seldon.yaml's `gate_command`
at `-n 6` on `e9bd1afe`, and took 2,818 s wall and 16,263 JUnit test-seconds. The plan's line, repeated in the task, is
"refuted if fewer than 100 reads". So seam 8 is refuted, and Part B was not built.
**Seconds:** the 99 reads took **668.8 s** (4.1 % of test-seconds). That is a median of 6.8 s per read at load 45 to 65
on 10 cores. Alone at load 15, a read takes 2.8 to 4.0 s. The plan measured 2.1 s, when there were 330 records; there
are now 355. The parenthetical "(under 200 s)" is the plan's 100 × 2 s. Load is what put it above 200 s, and the
verdict follows the registered count (`prediction.md`, "Why the count is taken as the verdict").
**Predicted against found:** the plan stated no total and asked for a count first. Had Part B been built, a
once-per-pass read could have saved at most **61 reads** (lower bound about 28). That is **59 to 128 s** at the plan's
2.1 s per read, or 190 to 415 s at this run's load, which is 0.4 % to 2.6 % of the suite. The plan's per-read saving,
"2 s", still holds alone. The count of reads that could be saved is what fails.
**Seconds before and after:** none. No file under `seldon/` or `tests/` changed (`before_after.md`).
**Test outcomes:** 6,005 passed, 8 skipped and 3 failed. The 3 failures are all in
`tests/test_sel175_the_scheduled_run_re_records_the_reach_table.py`. The counter's `sitecustomize` hid the reach
recorder's own `sitecustomize`. Two of them pass when run alone without the counter. No register read came from them.

**Date:** 2026-12-10. **Task:** `cc_tasks/2026-12-10_SEL-219_seam_8_seldon_s_register_is_read_once_per_pass_through_the_workspace_p.md`
(no addenda).
**Governing:** AD-041 R3, R5, R7, R8; plan item 8 (`cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md`).
**Evidence:** `docs/evidence/seam8_register_read/`: `prediction.md` (the count, the bounds, the verdict),
`before_after.md` (not built), `data/reads.jsonl` (the 99 reads, one line each), `data/summary.txt`.
The counter (`/tmp/sel219/site/sitecustomize.py`) is not committed, as the task says.

Recall used: seldon:2026-12-08_SEL-192_seam_3_the_tree_is_read_once_per_pass_state_measured_first_RESULT

- **SEL-192** supplied the method: a `sitecustomize` process log, counting before any change, and refutation by count.
  It also supplied the trap of filtering frames on a substring that a `/tmp` copy also matches, so this counter
  filters on `/seldon/` and `/tests/` frames and logs its lines to `/tmp/sel219/log`.

## Where the reads come from

- `dispatch status`: 37. Each of 18 statuses reads twice (`parallel_hold`), and one `concurrency_state` read.
- `optimistic.load_settings`, under each `load_dispatch_config` with `concurrency: optimistic`: **43**. These are made
  by `sweep` (15), `supervise` (10), `once` (9), `sweep_stale_kept` (8) and two more. Most are in separate
  commands, one each, so a once-per-pass memory cannot remove them.
- A pass held to one lane: 14, up to 4 per pass. Direct test calls: 5.
- By file: 13 test files read the register. `test_sel098_kept_hold.py` accounts for 26 reads (183 s) and
  `test_sel098_optimistic_launch.py` for 19 (112 s). Most of the 13 are about opt-in or `optimistic`, so under
  step 3 of the task they would have kept the real read anyway.

## For the coordinator (not filed here)

- **The cost is in the read itself, not in reading it again.** One profiled read made 1,172 `yaml.safe_load` calls for
  586 register files, 4.65 s of 6.9 s (67 %). `Register.verify` parses each chain file, then `Register.events`
  parses it again. The parsing uses the pure-Python loader, although libyaml is present here (`CSafeLoader`, PyYAML
  6.0.1). A task against `decisions.Register` could address both: parse once, and use the C loader where present. It
  would have to keep verify's findings byte-equal. That task would reach every reader of the register, not only the
  dispatcher. This is a pointer, not a filing.
- The plan's section 8 has no "Landed" note yet. This task's Touches do not include the plan, so the coordinator adds
  it: refuted, 99 reads, 668.8 s at load.
- Seams 9 to 12 are next in the plan's order. Their numbers are to be re-read before filing, as the plan says.
