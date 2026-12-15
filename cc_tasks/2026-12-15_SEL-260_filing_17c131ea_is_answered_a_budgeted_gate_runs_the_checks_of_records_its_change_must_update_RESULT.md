# RESULT: SEL-260, filing 17c131ea is answered: a budgeted gate runs the checks of records its change must update, an escape names how many changes share it, and the red run names them

**The decisions.** Decision record: `docs/evidence/first_red_scheduled_run_under_the_budget/decision.md`. Cause:
`docs/evidence/first_red_scheduled_run_under_the_budget/cause.md`.

1. **Changed.** A selected test that checks a record its change must update always runs under the budget. The new
   key is `dispatch.gate.budget.must_run`, a mapping `{test file: {record, when_changed?}}`.
   - A selected file in it joins R56's always-run set with reason `must_run`. That happens when it has no
     `when_changed`, or when a changed path matches one of its `when_changed` globs.
   - It never adds a file the selection did not hold.
   - seldon declares two entries:
     - the serial transcript, whenever selected;
     - the source-reader check, when `tests/**/test_*.py` changed.
   - This implements Memon 2017 p. 7 and Machalica 2019 p. 5: the change's kind predicts the break. It departs from
     them by declaring the relation rather than learning it, because seldon's record holds 2 to 6 failures per file.
   - Correction: the held Machalica copy has no literal "must-run set", which the task's prior-art line said it had.
2. **Changed in part.** Every R58 escape still names its change. Each now also carries:
   - `candidates`, how many changes the same red run charged for the same file;
   - `attributed`, true only when that number is 1 (Memon 2017 p. 6: the culprit is known "for sure" only with no
     change between the pass and the fail).

   R59's reading gains `escapes {red_runs, files, records, attributed}`. The series counts one escape per red run and
   failed file. Finding the transition among N > 1 candidates needs runs the record does not hold, so it is not built.
3. **Held as designed in who; changed in what seldon names.** The red run's `main_red` notification and Issue now
   name R58's candidates for each failed file. Seldon still launches and files no repair, because:
   - factory's tick offers the red main to its check-in;
   - ADDENDUM 34 section 6 reserves rollback-or-closure to the operator.

**The filing's measure holds** (`replay.txt`, `replay.py`). The replay rebuilds each gate's own tree and event history.
- Without `must_run` it reproduces each recorded plan exactly.
- With `must_run`:
  - `gate_plan.plan` on `9298f2d02d743685` (SEL-246) plans `tests/test_dispatch_serial_transcript.py`;
  - on `d4fd54dc97c92bc3` (SEL-236) it plans `tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py`;
  - on SEL-255's `86fc940f34a27e3a` it plans the transcript.

  All three have reason `must_run`.

**Main was red again on 2026-12-15, by the same class, and this branch mends it.**
- **The transcript.** SEL-255 (`fbc2afbf`) added a launch-prompt sentence without re-recording the fixture. Its
  budgeted stop gate left the transcript out (event line 25625). SEL-259 is blocked `regate_red` on it.
- **The source-reader check.** SEL-258's new test reads both passes as text and is undeclared. Its gate did not
  select the check at all, which is filing 7d2348b1's case, not this one.
- **On this branch:** the fixture is re-recorded (six lines, only that sentence), and SEL-258's test is declared in
  `coverage_map.source_readers`.

Returned to factory as FAC-464 (`17f0b07c`, `factory/cc_tasks/2026-12-15_FAC-464_filing_17c131ea_is_answered_whether_a_selected_test_that_checks_a_reco.md`),
filed with this branch's code. Filing 17c131ea closes when this task merges.

**Failure class:** test:seldon:tests/test_dispatch_serial_transcript.py | seen before: 3 (seldon:SEL-065, seldon:SEL-259) | cause: R57 keeps a selected file only by its history (failed within 12 h, unrun within 48 h), and the transcript and the source-reader check fail with a kind of change (an event field the fixture records, a test reading source as text) and pass in the daily scheduled run between such changes, so at SEL-236's and SEL-246's budgeted gates their newest failures were 84.6 h and 200.2 h old and their newest runs 2.3 h and 15.7 h old, and the shuffle left both out (record: seldon event store lines 24774 and 25151; docs/evidence/first_red_scheduled_run_under_the_budget/cause_out.txt) | change: removes the cause

Recall used: seldon:LESSON-004

## What changed

- **`seldon/core/gate_budget.py`**
  - `must_run` is loaded and validated (`_load_must_run`).
  - `_must_run` and `apply` mark `must_run` files.
  - `escapes` adds `candidates` and `attributed`.
  - `escape_counts` is new; `reading` carries `escapes`.
- **`seldon/commands/dispatch_gate.py`**
  - `budget_records` returns the escape rows, and its reading counts the escapes it just wrote.
  - `candidates_text` is new.
  - The red run's message, which is also the Issue description, ends with the candidates.
- **`seldon.yaml`**
  - `dispatch.gate.budget.must_run` declares the two files.
  - `coverage_map.source_readers` declares `tests/test_a_return_is_not_sequenced_after_a_dated_wait.py`.
- **`tests/fixtures/dispatch_serial_transcript.txt`**: re-recorded with `SELDON_RECORD_SERIAL_TRANSCRIPT=1`.
- **`tests/test_a_budgeted_gate_runs_the_checks_of_records_its_change_must_update.py`**: 19 tests, no Neo4j. They
  reuse `test_sel174`'s fixtures.
- **`docs/evidence/first_red_scheduled_run_under_the_budget/`**:
  - `cause.md`, `cause.py`, `cause_out.txt`;
  - `decision.md`;
  - `red.txt` (10 failed before the code);
  - `replay.py`, `replay.txt`.
- **Decision register**: amendments of AD-034-R56, R58, R59 and R39 as pending records
  (`docs/decisions/register/pending/00001` to `00004`, `--decided-by cc:c9e2d511`), numbered at merge.
  `seldon decision check`: clean.

**Outside the task's Touches:**
- `seldon/commands/dispatch_gate.py`: item 3's message is written there.
- `seldon.yaml`: the declaration is item 1's answer. This is seldon's own; no other project's was changed.
- the fixture and the `source_readers` line: they mend main's reds, which this branch's own gate would meet.
- the pending decision records.

`seldon/core/gate_plan.py` is unchanged: `apply` reads `p["changed"]`, which the plan already holds.

## Verification

- `/opt/anaconda3/bin/python -m pytest tests/test_sel174_the_merge_gate_runs_a_budgeted_share.py tests/test_a_budgeted_gate_runs_the_checks_of_records_its_change_must_update.py -q`:
  39 passed.
- Against Neo4j (`python -m dotenv -f .env run --`), these files: 146 passed, and 1 failed before the
  `source_readers` line. That was SEL-258's undeclared reader, red on main; after the line, 3 of 3 source-reader
  tests passed.
  - `tests/test_sel055_scheduled_gate.py`
  - `tests/test_sel062_part_b.py`
  - `tests/test_sel070_part_a.py`
  - `tests/test_review001_fixes.py`
  - `tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py`
  - the two above
- `tests/test_dispatch_serial_transcript.py`: 2 failed on main's tree, 2 passed after the re-record.
- Acceptance: `test -f docs/evidence/first_red_scheduled_run_under_the_budget/decision.md` passes.

## Not done

- No culprit-finding runs for N > 1 candidates (item 2), and no automatic repair or rollback (item 3).
- `seconds`, Wf and We are unchanged.
- Factory and every other project's `seldon.yaml` are untouched.
- Selecting the source-reader check when a test file changes is filing 7d2348b1 / SEL-259, which is blocked on the
  transcript red this branch mends. Once this merges, SEL-259 can be re-gated.

## For factory

0. Before acting on this, check that the code is merged:
   `grep -q "def escape_counts" ../seldon/seldon/core/gate_budget.py`. That checks a function name, never a commit sha,
   because the dispatcher rebases.
1. Filing 17c131ea item 1, changed. A budgeted gate now always runs a selected test that checks a record its change
   must update. This is declared per project as `dispatch.gate.budget.must_run`. seldon declares the serial
   transcript (whenever selected) and the source-reader check (when a test file changed). The filing's measure holds
   by replay on SEL-236's and SEL-246's change sets, and on SEL-255's of 2026-12-15.
2. Item 2, changed in part. R58 still records every candidate. Each record carries `candidates` (N for that file in
   that red run) and `attributed` (N = 1). R59's reading counts escapes by red run and file (`escapes.files`), not
   records. On 12-14 that is 2 escapes, not 14. Factory's register can count a red main once by
   `(scheduled_run, test)`.
3. Item 3, held as designed in who; changed in what seldon names. The `main_red` notification and Issue now end with
   `<file>: attributed to <task>` or `<file>: N candidates (<tasks>)`. Seldon files and launches no repair. The
   check-in factory's tick offers the red main to can name the change in the repair it files.
4. Main was red again on 2026-12-15 by the same class: SEL-255's transcript and SEL-258's undeclared reader. This
   change mends both. SEL-259 (`f50700e2`) is blocked `regate_red` on that red and can be re-gated once this merges.
