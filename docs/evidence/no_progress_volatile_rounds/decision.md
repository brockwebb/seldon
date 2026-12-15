# SEL-257 decision: a Stop round whose only difference is volatile output reads as no progress

**Answers:** seldon filing `9cdae1cd` (icsp_notebook ICSP-019) and its ADDENDUM 01 (factory OODA-423, from DIAG-028).
**Governing:** LOOP-001 (AD-034-R11, AD-034 ADDENDUM 04), the no-progress rule. **Date:** 2026-12-15.

## Decision

1. **Scrub, do not narrow.** The round fingerprint keeps every row, passing ones included. "Fingerprint the failing
   checks only", the filing's second option, is rejected: it does not answer ADDENDUM 01, where the failing row (the
   scoped gate) was itself the volatile one, and it would make a passing check's new output (a new warning) invisible
   to the rule.
2. **Two patterns join the configurable default list** `dispatch.stations.no_progress_volatile`
   (`seldon/core/stations.py`, `STATIONS_DEFAULTS`), none in code:
   - pip's temporary directories: `pip-<kind>-<8 chars of [a-z0-9_]>`, the kinds pip itself names
     (`tempfile.mkdtemp(prefix=f"pip-{kind}-")`, `pip/_internal/utils/temp_dir.py`; read from the installed pip:
     build-env, build-env-install, build-tracker, ephem-wheel-cache, req-build, req-tracker, modern-metadata,
     metadata, install, uninstall, unpack, download, wheel, target). A closed list of kinds, not `pip-\w+`, so a word
     such as `pip-audit-reported` is not masked (tested).
   - pytest's clock form of the session duration, `(0:01:32)` and `(1 day, 1:01:01)`
     (`_pytest.terminal.format_session_duration` prints `f"{seconds:.2f}s ({timedelta})"`). The seconds form was
     already masked by LOOP-001's duration pattern.
3. **A row with no `output_sha256` is scrubbed and then windowed.** Before, `round_fingerprint` hashed such a row's
   raw `tail`. Now `tail_fingerprint` masks it with the same list, then keeps its last `no_progress_tail_chars`
   characters (new configurable key, default 200, validated as a whole number of at least 1). The scoped gate's row
   is the output's last 300 characters (`dispatch_stations._stop_gate_plan`): a duration one character longer moves
   that window one character into the stable text, so masking alone left round 3 of DIAG-028 different. Cut again
   after the mask, narrower than 300, the shift falls outside the hashed text. Rows shorter than the window (the
   gate's tree, merge, section and answers rows) are hashed whole, so a changed path in them is still progress.
   `stop_gate` passes its loaded `scfg` values; the defaults apply when a caller passes none.

What still reads as progress (tested): a changed outcome, a changed exit, a non-volatile line added to a passing
check's output, a different failing test name or different pass/fail counts in the gate's row, a different path in
a short row. LOOP-001's six cases pass unchanged.

## Prior art, and which this implements

- **ApprovalTests scrubbers** (`Scrubbers.scrubAll`, `RegExScrubber`): a list of regular expressions, each replacing
  a run-varying token by a placeholder before the received output is compared with the approved one. **Implemented**:
  `no_progress_volatile` is exactly such a list, applied to every row, with `<v>` as the placeholder; this change
  adds two scrubbers and applies the list to the rows it was not applied to.
- **Snapshot serializers** (Jest `expect.addSnapshotSerializer`, pytest-regressions' data normalisation): normalise
  paths and times before a snapshot compare. Same idea as the scrubbers; the list form is the one implemented.
- **Reproducible Builds** (`SOURCE_DATE_EPOCH`, `diffoscope`): remove timestamps and build paths before comparing
  or hashing artefacts. **Implemented in its order of operations**: normalise first, then hash. **Departed from** in
  one respect: Reproducible Builds removes the variation at the source (a fixed epoch, a fixed build path); seldon
  cannot change what a project's check prints, so it can only scrub at comparison.
- **Fixed-width window after the scrub**: the task's own suggestion; implemented. A scrubber over a truncated text
  has no other remedy for a truncation point that moved, since the text before the window was never kept.

## Limits, written down

- The 100-character room (300 minus 200) bounds how much the masked spans may shrink before the window's start moves
  again. DIAG-028's two duration spans total under 20 characters. A gate tail dominated by volatile text larger than
  that would still differ; the CLI's refusal cap stays the backstop, as LOOP-001 states.
- A volatile token the list does not name still defeats the rule. The list is configuration: a project adds a
  pattern in its `seldon.yaml` `dispatch.stations.no_progress_volatile` without a code change.

## Evidence

- Red: `docs/evidence/no_progress_volatile_rounds/red.txt` (11 failed, 7 passed, before the change).
- Green: `tests/test_a_round_whose_only_difference_is_volatile_output_reads_as_no_progress.py` (18 passed) and
  `tests/test_loop001_no_progress.py` (6 passed), and the ten other test files that call `stop_gate` (204 passed).
