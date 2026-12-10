# SEL-219 Part A: seldon's register reads in one whole-suite run, counted before any change

**Verdict: REFUTED.** One whole-suite run, as the gate runs it, made **99** calls of `qc.parallel_records`. The plan's
seam 8 is refuted below 100 reads (`cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md`
section 8, repeated in the task). Part B is not built (`before_after.md`).

## How it was counted

- **Tree:** this branch at `e9bd1afe` (main at filing; no change made before the count).
- **Command:** seldon.yaml's `gate_command` as written (`python -m dotenv ... env PYTHONPATH="$(pwd -P)..." python -m
  pytest tests/ -q -p no:cacheprovider -n 6`), with `--junitxml` added. Started 2026-12-10 04:22 local time.
  It ran for 2,818 s (wall), with 6,005 passed, 3 failed and 8 skipped. JUnit test-seconds: 16,263.4 over 6,016
  test cases.
- **Counter:** a `sitecustomize.py` in the session's temporary directory (`/tmp/sel219/site`, not in the tree and not
  committed, as the task says). It was first on the run's `PYTHONPATH`. It wraps `seldon.core.qc.parallel_records` at
  import and appends one JSON line per call to `/tmp/sel219/log/<pid>.jsonl`. Each line holds the seconds, the record
  count, `PYTEST_CURRENT_TEST`, argv and the last five seldon/tests frames. SEL-172's test `sitecustomize` carries
  every other `sitecustomize` directory into each child's environment, so the counter loaded in xdist workers and in
  supervisor children too. Like SEL-172's sensor, it cannot see a child started with `-I`, `-E` or `-S`.
- **The 3 failures came from the counter, not from the tree.** They are all in
  `tests/test_sel175_the_scheduled_run_re_records_the_reach_table.py`: the counter's `sitecustomize` hides the reach
  recorder's own `sitecustomize` in those tests' children. Two of them, run alone without the counter, pass (20 s).
  None of the three reads the register (no line names them).
- **Raw lines:** `data/reads.jsonl` (99). **Summary:** `data/summary.txt`, made by a short summary script over the
  counter's lines.

## What was found

| | Plan (SEL-183, 2026-12-07) | Now (2026-12-10) |
|---|---|---|
| Reads in one suite run | not counted ("count first") | **99** |
| Records per read | 330 (545 files) | 355 / 356 |
| Seconds per read | 2.1 (alone) | median 6.8 (min 3.5, max 10.1) in the suite at load 45 to 65; 2.8 to 4.0 alone at load 15 |
| Seconds, all reads | not stated | **668.8** (4.1 % of 16,263 test-seconds) |
| Reads per `status` | 2 | 2 (`parallel_hold` reads twice when not opted in), 3 under `optimistic` |

Where the 99 reads come from (`data/summary.txt`):
- 36 + 1 from `seldon dispatch status`: 18 statuses at 2 reads each, and one `concurrency_state` read.
- 43 from `optimistic.load_settings` under `load_dispatch_config`: 15 in `sweep`, 10 in `dispatch supervise`, 9 in
  `dispatch once`, 8 in `sweep_stale_kept`, 1 in `_survey`, 1 in `commit_journal_append`. Each config load under
  `concurrency: optimistic` reads the register once.
- 14 from a pass held to one lane (`_pass` and `_held_to_one_lane`), up to 4 reads per held pass.
- 5 from tests that call `parallel_opted_in` or `parallel_hold` directly.

By file, 26 reads (183 s) are in `test_sel098_kept_hold.py` and 19 (112 s) in `test_sel098_optimistic_launch.py`.
13 test files read the register at all. The plan's reach share said 13 files are selected by a change to it.

## The saving, with bounds, had Part B been built

Part B would read once per pass and hand the records on. Only reads after the first in the same pass can be saved.
- **Upper bound: 61 reads.** Group the reads by (process, test). There are 38 groups, so 99 − 38 = 61 reads come after
  a group's first. This counts a test's several passes in one xdist worker as one pass, so it overstates.
- **Lower bound: about 28 reads.** The second read of each of the 18 statuses is 18. The one `concurrency_state` read
  is 1. The held passes give about 9: 4 reads per held pass, first one kept.
- **Seconds:** 28 to 61 reads × 2.1 s (the plan's quiet figure) = **59 to 128 s**. At this run's median of 6.8 s
  under load, it is **190 to 415 s**. That is 0.4 % to 2.6 % of the run's 16,263 test-seconds.
- **The stand-in would add little.** Most of the 13 files are about opt-in or `optimistic` (sel098 kept hold and
  launch, sel113, dispatch_parallel_held, sel075). Under the task's step 3 they keep the real read.

## Why the count is taken as the verdict, at one read under the line

The task registered the refutation as a count ("fewer than 100 reads"). The parenthetical "(under 200 s)" is the plan's
conversion at 2.1 s per read. This run's reads took 668.8 s because the machine's load (45 to 65 on 10 cores)
stretched each read to about 3.2 times the plan's figure. Load is not something the seam changes (SEL-186: state
savings in measured terms, not session-load terms). The count is the measure the gate binds.

The count is also not the whole reason. The plan's hypothesis was "2 s per read avoided". Even had the count been
over the line, at most 61 reads can be avoided, about 128 s at the plan's per-read time. Under the task's own rule, the
files about opt-in keep their real reads.

## What is left, for the coordinator

- The cost is real but it lives somewhere else. 43 of the 99 reads are one read per `load_dispatch_config` under
  `optimistic`, made in separate commands (`sweep`, `supervise`, `once`). A once-per-pass memory cannot remove them. A
  cheaper register read can. The read is 2 s alone and 7 s under load, for 355 records, and grows with the register.
  One read profiled with cProfile (6.9 s at the load then) made **1,172 `yaml.safe_load` calls for 4.65 s (67 %)**:
  - `Register.verify` parses every chain file once (`_read_chain`, SEL-155);
  - `Register.events` then parses each file again (`decisions.py`, the `chain = [yaml.safe_load(...)]` line after
    `verify`).
  So every file is parsed twice. The pure-Python loader does the parsing, although this interpreter has libyaml
  (`yaml.__with_libyaml__` is True, PyYAML 6.0.1, so `CSafeLoader` is available). A later task would look there,
  against `decisions.Register` and not against the dispatcher. Two changes are candidates: parse once and hand
  `events` the chain `verify` read, and use the C loader where it is present. Either must keep the register's
  verification findings unchanged.
- Per-read time has grown since the plan: 330 to 355 records in three days.
