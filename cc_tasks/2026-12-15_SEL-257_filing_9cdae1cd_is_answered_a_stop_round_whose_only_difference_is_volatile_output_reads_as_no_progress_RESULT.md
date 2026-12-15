# RESULT: SEL-257, filing 9cdae1cd is answered: a Stop round whose only difference is volatile output, in a passing check or in the scoped gate's own row, reads as no progress

**The decision, and what the fingerprint reads now.** `round_fingerprint` still hashes every row of a Stop round,
passing rows included: part, command, outcome, exit and output. A row with `output_sha256` (every `check:`) is
hashed as before, but the scrub list it was masked with now also names pip's temporary directories
(`pip-<kind>-<8 chars>`) and pytest's clock form (`(0:01:32)`). A row without one (the scoped gate's row, and the
gate's tree, merge, section and answers rows) is no longer hashed raw: `tail_fingerprint` masks its `tail` with the
same list, then keeps its last `no_progress_tail_chars` characters (new configurable key, default 200). The cut
comes after the mask and is narrower than the gate row's 300 characters, so a longer duration that moved the window
moves nothing inside the hashed text. "Fingerprint the failing checks only" was rejected: it does not answer
ADDENDUM 01, where the failing row was the volatile one.

This implements ApprovalTests' scrubbers (a list of regular expressions replacing a run-varying token by a
placeholder before comparison) in Reproducible Builds' order (normalise, then hash), with the task's fixed-width
window after the scrub. It departs from Reproducible Builds by scrubbing at comparison, not at the source, since
seldon cannot change what a project's check prints. Decision: `docs/evidence/no_progress_volatile_rounds/decision.md`.
Code commit `5445d5b4`.

Returned to icsp_notebook as ICSP-037 (`079a8812`, `icsp_notebook/cc_tasks/2026-12-15_ICSP-037_filing_9cdae1cd_is_answered_a_stop_round_whose_only_difference_is_vola.md`).
Filing 9cdae1cd closes when this task merges.

**Failure class:** stop_gate_no_progress | seen before: first | cause: `round_fingerprint` hashed a row without `output_sha256` (the scoped gate's) as its raw last 300 characters, so pytest's `in 92.45s (0:01:32)` and the window it shifted made every red-gate round differ, and the default `no_progress_volatile` list masked neither pip's `pip-build-env-<8 chars>` in a passing check's output nor pytest's clock form (reproduced red: `docs/evidence/no_progress_volatile_rounds/red.txt`; was `seldon/core/stations.py:1957`) (record: cc_tasks/2026-12-14_filing_from_icsp_notebook_the_stop_gate_s_no_progress_rule_never_fires.md:8) | change: removes the cause

Recall used: seldon:AD-034-R11, seldon:2026-10-20_LOOP-001_stop_hook_no_progress_rule_RESULT, seldon:LESSON-004

## What changed

- **`seldon/core/stations.py`**
  - `STATIONS_DEFAULTS["no_progress_volatile"]` gains two patterns. One is pip's temporary directories, the kinds pip
    names in its own source (`tempfile.mkdtemp(prefix=f"pip-{kind}-")`) followed by mkdtemp's 8 characters of
    `[a-z0-9_]`. The other is pytest's clock form `((N day(s), )H:MM:SS)`.
  - New key `no_progress_tail_chars` (200), validated as a whole number of at least 1. The basis and the assumption
    are in its comment.
  - New `tail_fingerprint(tail, volatile, tail_chars)`. `round_fingerprint(parts, volatile=None, tail_chars=None)`
    uses it for rows without `output_sha256`, and falls back to the defaults when a caller passes none.
  - `stop_gate` passes its loaded `scfg` values.
- **`tests/test_a_round_whose_only_difference_is_volatile_output_reads_as_no_progress.py`**: 18 tests over
  synthetic rounds and two through `stop_gate` with a red gate row. They check that these are not progress:
  - icsp_notebook's two pip paths
  - every pip temporary-directory kind
  - DIAG-028's three summary times, with the 300-character window shifted
  - the clock form with days

  They check that these are still progress:
  - a new line in a passing check
  - a non-temporary `pip-` word
  - a different failing test name in the gate row
  - different counts in the gate row
  - a changed exit or outcome in the gate row
  - a different path in a short row

  The test also checks the config key's validation.
- **`docs/evidence/no_progress_volatile_rounds/`**: `red.txt` (11 failed, 7 passed before the change) and
  `decision.md`.

## Verification

- `/opt/anaconda3/bin/python -m pytest tests/test_a_round_whose_only_difference_is_volatile_output_reads_as_no_progress.py tests/test_loop001_no_progress.py -q`:
  24 passed (18 new and LOOP-001's 6, unchanged).
- The ten other test files that call `stop_gate` or `run_station_check` with the volatile list passed: 204 tests, in
  `test_dispatch_milestone`, `test_sel132_*`, `test_sel065_*`, `test_sel158_*`, `test_friction001_*`,
  `test_sel170_*`, `test_sel017_*`, `test_sel041_gate_plan`, `test_sel095_check_limit`, `test_sel116_*`
  and `test_gate_record_computed_limit`.
- Acceptance: `test -f docs/evidence/no_progress_volatile_rounds/decision.md` passes.

## Not done

- icsp_notebook and factory are unchanged. ICSP-019 and DIAG-028 were not redriven.
- `seldon.yaml` was not changed, because it does not override `no_progress_volatile`. The defaults apply.

## For icsp_notebook

0. Before acting on this, check that the code is merged:
   `grep -q "def tail_fingerprint" ../seldon/seldon/core/stations.py`. That checks a function name, never a commit
   sha, because the dispatcher rebases.
1. A Stop round now reads as no progress (`no_progress`) when the only difference from the previous refused round
   is one of these:
   - a passing check's pip temporary directory (`pip-build-env-<8 chars>` and pip's other kinds)
   - pytest's duration, in either form (`in 92.45s (0:01:32)`)
   - a scoped gate row's text, once masked and cut to its last 200 characters

   A session like ICSP-019, whose `make ci-local` passes each round while a Part's check fails the same way, is let
   go on its second identical round. Its branch is not merged (`stop_gate_unpassed`), as LOOP-001 says.
2. Every other difference is still progress:
   - an outcome
   - an exit
   - any other output line, in a passing or a failing check
   - a different failing test name or count in the gate row
3. If a check prints another run-varying token, add a regular expression to `dispatch.stations.no_progress_volatile`
   in that repository's `seldon.yaml`, without waiting on a code change. A new instance of `stop_gate_no_progress`
   whose rounds differ only by a pip temporary directory or a pytest duration would be a defect in this change.
4. factory's ADDENDUM 01 instance (DIAG-028, the gate row) is answered by the same change. It is covered by
   `test_the_gate_rows_pytest_time_alone_is_not_progress_though_the_window_shifts` and
   `test_the_stop_gate_lets_a_session_go_when_only_the_gate_rows_time_moved`.
