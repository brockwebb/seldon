# RESULT: SEL-144, filing 16479e62 is answered: the merge round's own gate_record pass takes the computed check limit and stops on a stall

**Task:** SEL-144 (`156f9f96`). **Branch:** `worktree-jiggly-dreaming-sketch`.
**Commits:** `b242066d` (Part A: the code, its test, the decision and its measurement scripts, AD-034 ADDENDUM 31 and
the pending register record for AD-034-R55), then this RESULT.
**Addenda:** none (no `*SEL-144*ADDENDUM*.md` exists).

Recall used: seldon:2026-12-01_SEL-095_c14_judges_a_governing_addendum_by_its_familys_verdict_base_note_and_sibling_addenda_together_RESULT, seldon:AD-036-R16, seldon:AD-038-R48

- The SEL-095 hit pointed at `check_limits` as the computation to read, not re-derive. The round calls `limit_for` as is.
- AD-036-R16 set the form of the `## For factory` section below; the return is filed from it.
- AD-038-R48 is why the Touches mismatch (below) is recorded here and not fixed by editing the header.
- The SEL-104 hit (R38's `stalled_after_s`, 86,400 s, "no measured basis") is cited in the decision as the other
  stall interval. It did not change the approach. Neither did the SQ-172, SEL-124, SEL-126 and SEL-065 hits.

Spend: 192,749 tokens at the Part A boundary (`seldon dispatch part-complete --part A`, wall 3,787 s), against the 0.6M estimate.

## Part A: the round's pass is bounded by the computed limit and a stall interval

**Decision** (`docs/evidence/gate_record_limit/decision.md`). The rule is **AD-034-R55**, in
`docs/design/AD-034_ADDENDUM_31_the_merge_rounds_gate_record_pass_runs_under_the_computed_limit_and_stops_on_a_stall.md`.
It is registered with `seldon decision accept --decided-by cc:156f9f96`, as the pending record
`docs/decisions/register/pending/00001_ce36df72c8194c29_seldon-ad-034-r55_accept.yaml`.

**What changed:**
- `seldon/core/gate_record.py`:
  - `pass_limit` is `check_limits.limit_for` for the declared command. It uses the same event-store history, nested
    ledger and `dispatch.stations.check_limit` as the Stop gate, with `timeout_s` as `hand_s`. The gap stop is set to
    the stall interval.
  - `run` takes `limit`, `volatile` and `on_look`. A hang stop becomes outcome `stalled`, and its tail names
    `dispatch.gate_record.stall_s = <n> s`. Without `limit`, `run` behaves as it did before this task.
  - Two new optional keys: `stall_s` (default `GATE_RECORD_DEFAULTS["stall_s"]` = 600, basis stated beside it) and
    `progress_paths`.
  - `summary` now keeps the limit the pass ran under, plus `timed_out` and `limit_reason`.
- `seldon/core/stations.py` `_run_watched`:
  - It also wakes when the time since the last progress reaches `gap_stop_s`, not only at its RFC 6298 looks.
    squiddy's first look comes thousands of seconds in, which would leave a hang unchecked until then.
  - A new `progress` argument controls what counts as progress. `masks`: a line equal to its predecessor once
    masked is a heartbeat, not progress. `paths`: a change in a file's size or mtime counts as progress.
  - It records `max_progress_gap_s` on `limit_outcome`.
  - For a Stop-gate check (no `progress`, gap stop equal to the stop) the extra wake never comes before the point to
    stop, so the Stop gate is unchanged. `limit_for` is unchanged.
- `seldon/commands/dispatch_worktree.py` `record_pass`:
  - It computes the limit and passes the stations' `no_progress_volatile` as the heartbeat masks.
  - It emits the look and outcome rows with `call_site: gate_record`.
  - It prints the limit before the pass runs.

**The stall default is measured.** The source is squiddy's 12 passing merge-round kit passes in
`logs/dispatch/*.gate.log`, 2026-11-26 to 2026-12-05. The scripts are committed beside the decision.
- **Measured:**
  - The longest gap between progress lines was 88 s.
  - The longest time outside the runs' lines was 68.6 s.
  - The longest span with an unchanged masked progress line was **261 s**.
- **Default:** DN-013 4.4 (twice the longest gap) gives 522 s. That is rounded up to **600 s**, because 12 runs is
  below `min_samples`.
- **Why the heartbeat mask is needed:** the kit prints a 60-s timer line whether or not a test finished, e.g.
  `97/3659 tests ... 182s elapsed` then `97/3659 tests ... 242s elapsed`. Counting every line as progress would never
  catch a hung test.

**Prior art:**
- **Verified:** SEL-095 (code), DN-013 4.4 and 4.5 (read in factory's tree) and SEL-104's RESULT.
- **Not verified:** Jenkins' `timeout(activity: true)` and Build Timeout "No Activity", and GitLab's job `timeout`.
  - All three fetches were refused at the tool gate (Network `none`).
  - `seldon prior-art search --library` found no row for any of them (receipts in the decision file).
  - They are stated from memory. The build rests on DN-013, which states the same rule.

**Touches:** the header lists `seldon/core/check_limits.py`, which was not changed (the task forbids changing how
`limit_for` computes). It does not list these files, which were written:
- `docs/design/AD-034_ADDENDUM_31_...md`: the rule the task asked for, as the next rule of AD-034.
- the pending register record (the commit gate requires one for a labelled rule, AD-033-R2).

Both are undeclared writes, audited and not refused. The header is not edited (AD-038-R48).

**Tests** (`tests/test_gate_record_computed_limit.py`, 11, seconds-scale synthetic commands):
- **The limit:**
  - **History above `timeout_s`:** with three recorded 2.5-s runs, the stop is above `timeout_s` = 1. A 2-s
    printing pass passes, and runs longer than `timeout_s`.
  - **No history:** the stop is `timeout_s` (`basis: hand`). A printing pass is stopped at about 1 s, with
    `timed_out` and `limit_stop`.
  - The limit reads only the same command's history.
  - The limit's category, n, look, stop and basis equal `limit_for`'s for the Stop gate, and its gap stop is
    `stall_s`.
- **The stall bound:**
  - **Silent pass:** a pass that prints once and then sleeps 20 s with `stall_s` = 1 is `stalled` in under 6 s.
    `summary` keeps `stalled`.
  - **Printing pass:** a pass that keeps printing distinct lines is not stopped.
  - **Heartbeat:** a pass that repeats `97/3659 tests, {i}s elapsed` is `stalled`.
  - **Progress file:** a pass that only writes to a declared `progress_paths` file is not stopped.
- **Config and fallbacks:**
  - `stall_s` and `progress_paths` are validated, and the default comes from `GATE_RECORD_DEFAULTS`.
  - `run` without `limit` is the old pass bounded by `timeout_s` alone.
- **The merge round:** `record_pass` runs under the computed limit (hand 1, n 1, stop ≥ 6, gap 4). `gate_recorded`
  keeps the limit, and every look row carries `call_site: gate_record` and the task id.

**Red first:** before the build the file failed: `dispatch.gate_record has unknown key(s) ['stall_s']` at the first
test collected under pytest-randomly. The stall and limit APIs did not exist.

**Checks:**
- `test -f docs/evidence/gate_record_limit/decision.md`: present.
- `/opt/anaconda3/bin/python -m pytest tests/test_gate_record_computed_limit.py -q -p no:cacheprovider`: 11 passed.
- Related files: `test_sel024_gate_record`, `test_sel043_running_gate`, `test_sel095_check_limit`,
  `test_sel108_check_limit_path_scope`, `test_disp001r_stations` and `test_friction001_stations_tree`, 87 passed.
- pyflakes was clean on every changed Python file.
- Full suite at `b242066d`: 5396 passed, 8 skipped, EXIT 0, in 2,852 s. The command was `python -m dotenv -f .env run
  -- python -m pytest tests/ -q -p no:cacheprovider -n 8`, with `PYTHONPATH=<worktree>`.
- `seldon dispatch part-complete --part A` was recorded from this worktree.

## For factory

- **Rule:** **AD-034-R55** (seldon,
  `docs/design/AD-034_ADDENDUM_31_the_merge_rounds_gate_record_pass_runs_under_the_computed_limit_and_stops_on_a_stall.md`;
  decision and measurements in `docs/evidence/gate_record_limit/decision.md`).
- **The history the merge round now reads for the limit:**
  - It is the Stop gate's, for the same command in the same repository: `check_limits.limit_for` over the event
    store's `stop_gate` and `dispatch_regated` passing rows and the category's `limit_outcome` stops.
  - For squiddy's `python -m squiddy.kitpass record-pass`, it also reads the kit ledger (`kit/ledger/passes.jsonl`,
    read only) and the `kit.yaml` ceiling (10,800 s floor). This is SEL-095's default `nested_ceilings` entry.
  - It uses `dispatch.stations.check_limit` as config. At 20 or more passing runs the stop is twice the longest.
  - The round's own `gate_recorded` runs are not samples: adding them would change the Stop gate's limits.
- **Stall interval:**
  - **Config key:** `dispatch.gate_record.stall_s`. **Default:** 600 s. Its basis is twice the longest masked
    unchanged-progress span, 261 s, in squiddy's 12 passing merge-round passes, rounded up.
  - **What counts as progress:** a new output line that does not repeat its predecessor once the stations'
    `no_progress_volatile` patterns are masked, or a change to the ledger or a declared
    `dispatch.gate_record.progress_paths` file.
  - **On a stall:** the pass is stopped and recorded with outcome `stalled`, and the round refuses
    `pass_unrecorded`.
- **What squiddy may now drop:**
  - `gate_record.timeout_s` stays only as the no-history value, and the floor below 20 recorded runs.
  - squiddy's ledger holds well over 20 passing passes, so its stop is now computed. The next re-derivation of
    `timeout_s` is not needed: a run longer than `timeout_s` and under the computed stop merges.
  - Nothing in squiddy's `seldon.yaml` has to change. It may leave `stall_s` at the default or set its own.
- **How factory will know it held:**
  - A squiddy merge round whose pass runs longer than `timeout_s` and under the computed stop merges.
  - A pass that hangs is recorded `stalled` about 600 s after its last progress. The tail and the `limit_look` row
    (`call_site: gate_record`, `reason: limit_hang`) say so.
