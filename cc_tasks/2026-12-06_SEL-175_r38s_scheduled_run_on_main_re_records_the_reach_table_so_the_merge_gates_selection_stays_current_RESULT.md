# RESULT: SEL-175, R38's scheduled run on main re-records the reach table, so the merge gate's selection stays current

**Done: Part A is built, measured and committed on this branch.**

- **The recorder is in the package.** `seldon.core.gate_reach.record` and `seldon/core/gate_reach_hook/` hold it, with
  its settings in `dispatch.gate.coverage_map.record`. What a row measures is unchanged: on files untouched since
  5c86077, 314 of 321 test files record exactly SEL-169's functions, and the other 7 differ only by one
  timing-dependent helper.
- **The scheduled run re-records.** After a passing gate, R38's run records the table in the same checkout and commits
  it on main as its own record commit. A red run writes no table.
- **The table is current again.** `state/reach_table.json.gz` was recorded on `38a53fb0` with the packaged recorder.
  It catches **22 of 22** of SEL-169's real seeds with **0 missed files**, and each seed selects the same number of
  test files as SEL-171's table did. The stop condition does not fire.
- **Decision: AD-034 ADDENDUM 33** (Amendment 33.1 of AD-034-R38). The recording is a second pass after the gate
  passes, not the gate itself (step 2).

**Date:** 2026-12-06. **Task:** `cc_tasks/2026-12-06_SEL-175_r38s_scheduled_run_on_main_re_records_the_reach_table_so_the_merge_gates_selection_stays_current.md`
(`b2f043dc`; no addenda). **Decision:** `docs/design/AD-034_ADDENDUM_33_the_scheduled_run_on_main_re_records_the_reach_table_after_its_whole_gate_passes.md`
(prior-art verify: PASS; register amend event pending in `docs/decisions/register/pending/`). **Evidence:**
`docs/evidence/sel175/README.md`.

Recall used: seldon:AD-034-R38

AD-034-R38 is the ruling this task amends. Its record's statement and consumers are carried whole into Amendment 33.1,
in ADDENDUM 25's amendment form, as SEL-171 did for R30 to R32.

## Part A

1. **The recorder moved** (`seldon/core/gate_reach.py`, last section; `seldon/core/gate_reach_hook/sitecustomize.py`).
   - It comes from `reach_run.py`, `reads_rebuild.py` and the hook, plus SEL-171's `make_table.py` as
     `table_from_checkpoint`. The hook's environment names were renamed `SEL169_` to `SELDON_REACH_`. An empty
     `__init__.py` makes setuptools ship the hook directory (`packages.find` skips a directory without one).
   - Roots and settings come from configuration: `coverage_map.record`, every key required, SEL-169's `reach.toml`
     values. That closes SEL-171's open item 2 ("the recorder is seldon's shape").
   - It is checkpointed as CLAUDE.md section 15 requires (the task's checkpoint plan, as written):
     - persist per unit: one fsynced line per unit;
     - key: test file, commit and recorder version; resume by skip;
     - pilot of 20, with the projection printed;
     - progress every 60 s to stdout and `progress.log`;
     - ceilings `unit_timeout_s` 3,600 and `wall_ceiling_s` 14,400;
     - a failed unit is a row, retried a bounded number of times;
     - tokens 0.
   - The SIGKILL kill-and-resume check is now a test. It kills the driver after its first unit lands, re-runs the
     same command, and checks three things against an uninterrupted run: one row per unit, no landed unit run again,
     and equal rows.
   - **Three things differ from `reach_run.py`, none in a row** (ADDENDUM 33 section 5):
     - A unit whose pytest exits non-zero is retried in the same call, as an error is. This run's first pass lost
       18 functions of `test_dispatch_disk` to one load-sensitive failure. The retry passed and recorded them.
     - The wall ceiling is checked as each unit starts.
     - In the scheduled run, units get the primary as `SELDON_PRIMARY_CHECKOUT`, as the gate's tests do.
2. **Measured, then chosen: (b), a second pass** (`docs/evidence/sel175/measurement.md`, ADDENDUM 33 section 3).

   | | wall time |
   |---|---|
   | the scheduled whole gate (`-n 6`) | 2,445 s and 2,634 s (the two on record); median full pass 2,449 s, n 45 |
   | one whole recording, 322 files, 5 workers, `38a53fb0` | 3,960 s, plus 451 s re-running the 7 that had failed |
   | (a) the recording IS the scheduled run | about 4,000 to 4,400 s |
   | (b) the recording after a passing gate | about 6,400 to 6,900 s |

   (a) is shorter and is Ekstazi's form. It is not taken for three reasons:
   - R38's run is the instrument R39 and R41 read.
   - ADDENDUM 32 assigns the misses no record removes (test order and shared state: Zhang 2014, Bell 2015,
     Gyori 2015) to R38's whole suite. A one-file-per-process recording in fixed order would stop seeing them.
   - In (b), a red main writes no table just by the order of the two passes.

   (b) costs the recording's time once a day. R38 runs on an idle pass unless it is overdue, so most days that time
   is idle.
3. **The scheduled run writes and commits the table** (`dispatch_gate.record_reach`, called by `run_scheduled` only when
   the gate passed).
   - It records into `.seldon/reach_record/<commit>/`. That directory is kept per commit, so a killed run resumes.
   - It writes the table with `gate_reach.write_table` (through `table_from_checkpoint`) and copies it to the path
     `coverage_map.table` names.
   - It commits that path alone with `D.commit_paths`:
     `record: reach table re-recorded on <sha> by the scheduled run, N test files (AD-034-R38, AD-034 ADDENDUM 33)`.
   - Each outcome is one `gate_reach_recorded` record: `recorded` (with the record commit), `current` (main's tree is
     the recorded tree but for the table, as on the run right after a record commit) or `not_recorded` with its
     reason (ceiling, a unit in error, a commit that failed; the primary is then put back).
   - A red run writes nothing (tested). The table path is in R32's forced set, so the next task that changes it is
     full.
4. **`forced` moved** in `seldon.yaml`. `docs/evidence/sel163/tools/**` and `docs/evidence/sel171/tools/make_table.py`
   are replaced by `seldon/core/gate_reach_hook/**` and `seldon/core/gate_reach.py`. The table moved from
   `docs/evidence/sel171/reach_table.json.gz` (left in place as SEL-171's evidence) to `state/reach_table.json.gz`, the
   file the scheduled run rewrites.

## Stop conditions

- **Seeds:** SEL-171's own `seed_check.py`, unchanged, against the new table gives 22 of 22 real seeds caught, 0 missed
  files and 0 full plans (`docs/evidence/sel175/seed_check.md`). Not triggered.
- **What a row measures, the selection, which tests exist:** unchanged. No test was edited except this task's new file.

## Checks

- `python -m pytest tests/test_sel175_the_scheduled_run_re_records_the_reach_table.py -q -p no:cacheprovider` (Part A's
  check): 18 passed. The tests run the real recorder (pytest under coverage, a child process, a file read) on a scaffold
  project. No Neo4j is needed.
- The gate's neighbouring files (`test_sel055_scheduled_gate`, `test_sel171_...`, `test_sel041_gate_plan`,
  `test_sel041_gate_call_sites`): 88 passed.
- `seldon prior-art verify` on ADDENDUM 33: PASS (the AD-034 family with ADDENDUM 33 in it).
- Whole suite on this branch's code (`30cae9cf`; later commits are documents only), `-n 6`, the primary's `.env`:
  5,542 passed, 8 skipped in 2,341 s (39 min), exit 0.

## Open items

1. **The 5 test files that fail in a clone under `/tmp`**: `test_dispatch_first_article`, `test_go`, `test_qc_chart`,
   `test_sel063_part_b` and `test_sel114_promotion`. They failed the same way in SEL-169's recording. Their rows are a
   little short in both tables. In the scheduled run they run in the real checkout, where the gate passes them; if one
   still fails there, `gate_reach_recorded` names it in `failing_tests`.
2. **The first scheduled run after this merges** costs about 4,000 s more than today's, under the pass lease. To check
   that it recorded, in a shell in the primary checkout `/Users/brock/GitHub/seldon`, paste:

   ```
   python -c "from pathlib import Path; from seldon.core.events import read_events; print([e['payload'] for e in read_events(Path('.')) if e['event_type'] == 'gate_reach_recorded'][-1:])"
   ```

   The newest record should say `'outcome': 'recorded'` and `'committed': True`. `git log -1 -- state/reach_table.json.gz`
   shows the record commit. Nothing reports this record by itself yet; `seldon dispatch status` does not show it.

3. **The record commit changes main's tree, so R41 waits one more cadence on a quiet day.**
   - `gate_plan.completion_evidence` (R41) wants a passing full gate of main's exact tree. The scheduled run gates X
     and then commits the table, so main becomes Y and X's pass is no evidence for Y.
   - A task blocked on R41 then completes on the next scheduled run, about a day later. That run gates Y, and its
     recording says `current`, so it makes no commit.
   - Before this task, the same thing happened whenever any merge landed after the scheduled run. Now it also happens
     on days with no merges.
   - Not changed here. Y differs from X only by the table, but two test files read the table
     (`test_sel171_...`, this task's), so X's pass is not strictly evidence for Y.
   - The choices are: carry R41 evidence across a commit that changes only the table, or keep it strict. That is a
     change to R41 for a later task. Until then, `seldon gate main` in the primary gates Y by hand.

## Spend

The recorder makes no model calls (tokens 0). The session's own tokens are as the dispatcher records them.

## For factory

- **What changed for you:** nothing until you name a table.
- **Steps to switch it on**, in a Claude Code session in the factory repository, after this merges:
  1. Add `dispatch.gate.coverage_map` with `table`, `copies`, `forced`, `source_readers`, `max_age_s` and a `record`
     block (your code roots, test roots and unit command; seldon's block in `seldon.yaml` is the worked example).
  2. On a clean checkout of main: `python -m seldon.core.gate_reach record . /tmp/reach --primary . --table <table
     path>`. Re-running the same line resumes.
  3. Run your seed check (SEL-171's RESULT, "For factory", steps 2 and 3) before you commit the map.
  4. After that, your scheduled run keeps the table current.

## For squiddy

- **What changed for you:** nothing. `coverage_map` still requires slices. Your steps are SEL-171's, and the recorder
  command is now step 2 above.

## For hazbrief-mcp

- **What changed for you:** nothing until you name a table. Follow factory's steps.
  - Your `unit_command` must match how your gate runs a file (two pytest steps). Use one command with no marker
    filter, so a unit runs every test in its file.
