# RESULT: SEL-268, filing 499060fd is answered: a re-record keeps the reach a faster run dropped from code that did not change

**What this changes.** When R38's scheduled run re-records a reach table, it now compares each test file's new row
with the row in the table it replaces. A (file, function) pair the new row lacks is kept if three things hold:

- the old table was made by the same recorder version;
- the test file has the same bytes at both commits;
- so does the pair's file.

A kept pair stays in the row's `reach`, so plans select by it. It is also named in the row's `carried`, and counted
in three places: the table's `carry` block, the `gate_reach_recorded` event (`carried_pairs`), and the record commit's
subject when the count is not zero. A pair is dropped at the first re-record after its file or the test changes. Every
pair is dropped when the recorder changes. The table can only widen, never narrow. A row nothing was carried into is
written exactly as before.

**Failure class:** flaky_coverage_reach_dropped | seen before: first | cause: `seldon/core/gate_reach.py` builds each recording's table from that recording alone, so a unit whose nested run ends before a 60-second heartbeat loses `squiddy/kitpass.py::_group_rss` and `::count_outcomes` from its row although no file it reached changed (record: squiddy `docs/evidence/sq235/recorded_vs_committed.md`; seldon `cc_tasks/2026-12-19_filing_from_squiddy_a_re_record_replaces_a_unit_s_rows_whole_so_reach.md` "What squiddy found") | change: removes the cause | sfv: none (a missing case in deterministic code)

Recall used: seldon:2026-12-18_SEL-267_filing_38940c97_is_answered_the_recorder_runs_under_the_projects_declared_interpreter_and_fails_without_coverage_RESULT, seldon:2026-12-06_SEL-175_r38s_scheduled_run_on_main_re_records_the_reach_table_so_the_merge_gates_selection_stays_current_RESULT

- SEL-267 gave three things this task reuses:
  - the before/after recipe: clone to `/tmp`, run the recorder by hand with `--only`, compare;
  - the `## For squiddy` plus `--dry-run` route for the return;
  - the hook change that made the recorder version differ. That is why the recorder check matters here.
- SEL-175 gave the scaffold and the scheduled-run fixtures, which the new test imports.

Document line: none, the rule is recorded in AD-034 ADDENDUM 43 and its register amendment of AD-034-R38. No CLAUDE.md
or README line describes the re-record's row construction.

## What changed (Part A)

- `seldon/core/gate_reach.py`:
  - New `carry_forward(previous, rows, *, tree, commit, version)`. It returns `(carried, carry)`. Git blobs are read
    once per commit (`git ls-tree -r -z`), and a file git does not track is never taken as unchanged. Reasons:
    `CARRY_RECORDER_CHANGED`, `CARRY_COMMIT_UNREADABLE`.
  - `table_from_checkpoint(..., previous=None, tree=None)` merges the carried pairs into `reach`, writes `carried` per
    row and `carry` on the table. A previous table given without a tree raises `RecordError`.
  - `write_table(..., carry=None)`. `carried` is written only when non-empty, so rows nothing was carried into keep
    their bytes.
  - `Table.carry` and `Table.carried_pairs`.
  - By-hand CLI: the previous table defaults to the checkout's committed table, as in the scheduled run.
    `--previous <path>` names another; `--no-carry` turns carrying off.
- `seldon/commands/dispatch_gate.py` `record_reach` passes the checkout's readable table as `previous` (an unreadable
  one carries nothing). The outcome and event carry `carried_pairs`, plus `carry_reason` when a previous table was
  there but nothing could be compared. The commit subject names a non-zero count. When nothing is carried it is
  unchanged, and SEL-175's exact-subject test still passes.
- `tests/test_sel268_a_re_record_keeps_reach_a_faster_run_dropped.py`, 5 cases. The recorder runs for real on SEL-175's
  scaffold, plus `pkg/clock.py`, whose `beat` runs only when `SEL268_BEAT=1`, standing in for the heartbeat. The
  cases:
  - through `run_scheduled`, a second recording on unchanged code keeps `beat`, names it in `carried`, and counts it
    in the event and the commit subject;
  - the pair's file changed: dropped;
  - the test file changed: dropped;
  - another recorder version: nothing carried, with reason `recorder_changed`;
  - nothing dropped: rows equal a table built without the previous one.
  - Red before the change: `docs/evidence/sel268/red.txt`. The scheduled-run case failed with
    `KeyError: ('pkg/clock.py', 'beat')`, which is the fault. The other 4 failed on the missing `previous` parameter.
- `docs/design/AD-034_ADDENDUM_43_a_re_record_keeps_a_units_reach_that_a_faster_run_dropped_from_unchanged_code.md`
  (43 was free) and its register record, `docs/decisions/register/pending/00001_55e161294dd74e09_seldon-ad-034-r38_amend.yaml`
  (Amendment 43.1 of AD-034-R38, decided by `cc:cdf93031`).
- `docs/evidence/sel268/`: `README.md` (observation, cause, what was read, hypotheses with refutation conditions, the
  replay over squiddy's record, monitoring), `red.txt`, `same_rows.md`, `tools/`.

## Prior art

- Gligoric's thesis (held: factory `corpus/inbox/gligoric2015phd.pdf`), p. 61 "Flaky Tests". Ekstazi records one run's
  dependencies and misses a dependency of a run it did not observe. "Considering only one run is the common approach in
  RTS because collecting dependencies for all runs ... would be costly."
  - Followed: the thesis's own union of dependencies over runs of an unchanged test (p. 61 for parameterized and
    repeated tests, p. 24 for merged sessions), and Ekstazi's reset of a test's dependencies when one of them changes.
  - Departed from: "only one run". The scheduled run already pays for the extra runs, and the record shows a single
    run under-selecting.
- Hilton, Bell and Marinov (ASE 2018) and Shi, Bell and Marinov (ISSTA 2019). Factory's Library door answered `NOT IN
  THE CATALOG` for each on 2026-12-20, so neither was read. As the task directs, the decision rests on the thesis and
  the filing's evidence, and both titles are marked **requires verification**.

## Verification

- `python -m pytest tests/test_sel268_a_re_record_keeps_reach_a_faster_run_dropped.py
  tests/test_sel175_the_scheduled_run_re_records_the_reach_table.py
  tests/test_sel267_the_recorder_runs_under_the_declared_interpreter.py` (with `.env`): **29 passed** in 256 s.
- Acceptance: `test -f docs/evidence/sel268/same_rows.md` and `test -f docs/evidence/sel268/red.txt` both pass.
- `same_rows.md`: 12 of seldon's test files, recorded twice on a clone (6297d7b5, then a document-only commit) by
  recorder 43dbc503340d. **12 of 12 rows equal**, 0 carried. The table built by main's code and the one built by this
  branch with no previous table are byte-identical. Predicted before the run.
- Replay over squiddy's record (`README.md` section 5): SQ-230's table as `previous`, SQ-235's as the new rows. The blob
  rule carries **exactly the 8 pairs** (`kitpass.py::{_group_rss, count_outcomes}` for the 4 named units) and nothing
  else, as predicted. The 7 `render_held` gains carry nothing.
- The full suite is the merge gate's. `seldon/core/gate_reach.py` is in seldon's `coverage_map.forced`, so this branch
  plans full.

## Deviations, stated

- **The rule as built would not have carried squiddy's exact pair of tables.** SQ-230's table is recorder
  `edc2b555eda8`. SQ-235's is `43dbc503340d`, because SEL-267 changed the hook in between. The rule carries only
  within one recorder version. That keeps SEL-175's rule that a changed instrument reuses no old row, so a fixed
  recorder can clear a faulty one's rows. The cost is one re-record per recorder change that carries nothing, which is
  how every re-record behaved before this change. Squiddy's committed table is now `43dbc503340d`, so its next
  re-record carries. Seldon's is still `edc2b555eda8`, so seldon's next re-record carries nothing (`recorder_changed`)
  and the one after it carries.
- **The 3 squiddy units already missing the pair are not restored by this change.** The rule keeps what the previous
  table holds. Squiddy's current table (bc2d726d) holds both functions for `test_sq141_one_order_per_merge`,
  `test_sq010_kit_pass` and `test_sq140_side_by_side`, but not for `test_sq010_disk_budget`,
  `test_sq015_completion_is_a_verifying_trace` or `test_sq092_lock`. Those come back at the first recording in which
  their heartbeat fires, and then stay. Squiddy's committed table was not edited: it is squiddy's record, and the task
  rules out touching units or timers.
- **A second instance of the class was seen.** `test_sq167_kit_pass_pins_its_environment` and
  `test_sq177_record_pass_covered` reached `_group_rss` in SQ-235's table but not in squiddy's newest. That is the same
  class and is answered by the same rule.
- **The return is not filed from this session.** Step 5 says to file it with `seldon cc return`. Following the SEL-232,
  SEL-233 and SEL-267 precedent, `## For squiddy` is below, it was checked with `seldon cc return --to squiddy
  --dry-run`, and the dispatcher's `file_return_at_merge` files it at the merge. Filing from this session would
  register a task in squiddy's repository from a dispatched worktree.
- **Touches** named `seldon/core/gate_reach.py` and `seldon/commands/dispatch_gate.py`. The register's pending record
  under `docs/decisions/register/pending/` is outside Touches. The commit gate requires it in the same commit as the
  addendum's ruling.
- **ADDENDUM 01: a test outside Touches was changed.** `tests/test_a_reach_re_record_does_not_hold_a_consumer.py`
  (SEL-218) stubs `table_from_checkpoint` with a `_Table` that `record_reach` now reads `carried_pairs` and `carry`
  from. Its stub gained `carry = None` and `carried_pairs = 0`. A stub of an interface this task changed is part of
  the change (ADDENDUM 01 step 3; Touches cannot change after registration, AD-038-R48). No other test stubs it.

## ADDENDUM 01

The first session's merge stopped `regate_red` (classed `branch`): the SEL-218 consumer test's `_Table` stub lacked
the two fields `record_reach` now reads, so the recording failed with `AttributeError: '_Table' object has no
attribute 'carried_pairs'`. This session cherry-picked the kept commit `ef36ac64` (as `2b467e53`), gave the stub the
real Table's interface (`carry = None`, `carried_pairs = 0`) rather than making `record_reach` read with `getattr`
defaults, and checked with `grep -rln "table_from_checkpoint" tests/` that it is the only stub (the other three files
call the real function). The two addendum test files pass, 7 passed in 118.89 s
(`docs/evidence/sel268/green_after_addendum_01.txt`). The work was not redone and the return was not re-filed: the
RESULT's `## For squiddy` is still filed by the dispatcher at the merge.

## Monitoring

The one number is `carried_pairs` on each `gate_reach_recorded` event, per project (and `carry.pairs` in the committed
table).
- seldon: next re-record predicted 0 with `carry_reason: recorder_changed`; afterwards 0 or a few.
- squiddy: `carry_reason` absent. Above 0 whenever a fast host's run drops a heartbeat pair from the 3 units that hold
  it.
A carried count that keeps growing while code is unchanged is a finding to report. No hold or alert is added.

## For squiddy

Filing `499060fd` (a re-record replaces a unit's rows whole, so reach that depends on a test's timing is dropped by a
faster run) is closed at the seldon commit that merges SEL-268 (AD-034 ADDENDUM 43, Amendment 43.1 of AD-034-R38).

What seldon now does:

1. **A re-record keeps a pair a faster run dropped from unchanged code.** When the scheduled run (or `python -m
   seldon.core.gate_reach record --table ...` by hand) builds a table, a (file, function) pair in a unit's previous row
   that the new row lacks is kept if three things hold: the previous table was made by the same recorder version, the
   unit's test file is byte-identical at both commits, and so is the pair's file. It is dropped at the first re-record
   after either file changes, and every pair is dropped when the recorder changes.
2. **The loss stays visible.** Each kept pair is named in the row's `carried`. The table's `carry` block and the
   `gate_reach_recorded` event's `carried_pairs` count them. The record commit's subject names the count when it is
   not zero.

What this means for squiddy's table today. Your committed table (`260751e5`, recorded on `bc2d726d` by recorder
`43dbc503340d`, the current one) holds `kitpass.py::_group_rss` and `::count_outcomes` for
`test_sq141_one_order_per_merge`, `test_sq010_kit_pass` and `test_sq140_side_by_side`. From the next scheduled
re-record, those 3 units keep both functions while `squiddy/kitpass.py` and their test files are unchanged, however
fast the host. `test_sq010_disk_budget`, `test_sq015_completion_is_a_verifying_trace` and `test_sq092_lock` already
lack them in that table. They regain them at the first recording in which their heartbeat fires, and keep them from
then on. Replayed over SQ-230's and SQ-235's tables, the rule's file test carries exactly your 8 lost pairs and nothing
else (seldon `docs/evidence/sel268/README.md` section 5). Those two tables straddle seldon's SEL-267 recorder change,
which is why that exact pair would carry nothing.

What squiddy does next:

1. Nothing to change: no setting, unit or timer.
2. On the next table the scheduled run commits, confirm both of these:
   - its `gate_reach_recorded` event has no `carry_reason`;
   - if `kitpass.py` is unchanged since `bc2d726d`, every unit that reaches `kitpass.py::_group_rss` and
     `::count_outcomes` in the current table still reaches them, with `carried` naming any pair that run did not
     execute.

   Any of those 3 units losing a pair while `kitpass.py` and its test file are unchanged is a finding: report it to
   seldon.

## Spend

One session. Test runs: the red file run 3 times (about 60 s each), the new file plus its neighbours once (256 s).
Two sample recordings (11 s each), one replay over squiddy's tables (seconds). No paid calls besides this session.
