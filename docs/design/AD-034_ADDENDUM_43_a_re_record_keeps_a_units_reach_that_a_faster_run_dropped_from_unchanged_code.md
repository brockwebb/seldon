# AD-034 ADDENDUM 43: a re-record keeps a unit's reach that a faster run dropped from unchanged code

**Date:** 2026-12-20. **Status:** Accepted. Decided in the task that builds it, SEL-268
(`cc_tasks/2026-12-20_SEL-268_filing_499060fd_is_answered_a_re_record_keeps_the_reach_a_faster_run_dropped_from_unchanged_code.md`,
task `cdf93031`, filed by factory OODA-480). Its Part A step 2 asks for this addendum. The operator may override it
afterwards.
**Answers:** squiddy filing `499060fd`
(`cc_tasks/2026-12-19_filing_from_squiddy_a_re_record_replaces_a_unit_s_rows_whole_so_reach.md`, squiddy SQ-235).
**Amends:** AD-034-R38 as amended by ADDENDUM 33 (amendment 33.1: what the scheduled run does after its gate passes).
**Reads, does not amend:** ADDENDUM 32 amendment 32.3 (when a plan cannot trust the table and goes full), SEL-267 (the
recorder runs under the declared interpreter).
**Numbering:** ADDENDUM 42 (SEL-233) is the last on main; 43 was free when this task started, as the task named it.
**Code:** `seldon/core/gate_reach.py` (`carry_forward`, `table_from_checkpoint(previous=, tree=)`, `write_table`'s
`carry`, `Table.carry` and `Table.carried_pairs`, the by-hand `--previous`/`--no-carry`),
`seldon/commands/dispatch_gate.py` (`record_reach` passes the checkout's table as the previous one).
**Tests:** `tests/test_sel268_a_re_record_keeps_reach_a_faster_run_dropped.py`.
**Evidence:** `docs/evidence/sel268/` (`README.md`: observation, cause, prior art, hypothesis, the replay over
squiddy's record; `red.txt`; `same_rows.md`; `tools/`).

## 1. Why

A re-record built each test file's row from that recording alone. Squiddy's four units `test_sq010_disk_budget`,
`test_sq015_completion_is_a_verifying_trace`, `test_sq092_lock` and `test_sq141_one_order_per_merge` reach
`squiddy/kitpass.py::_group_rss` and `::count_outcomes` only from `run_once`'s heartbeat thread, which first fires after
60 s. On SQ-230's slower host they took 148.6, 76.6, 36.9 and 99.6 s and reached both functions. On SQ-235's they took
60.3, 34.6, 19.2 and 32.0 s and reached neither, although `kitpass.py` had not changed (squiddy
`docs/evidence/sq235/recorded_vs_committed.md`). So the table held the reach of the fastest recent recording. That is
under-selection: a fault on the heartbeat path that only those units show would be missed by every plan until a slower
recording put the rows back. Over-selection costs time; under-selection lets a fault onto main.

## 2. Prior art

- Gligoric, *Regression Test Selection: Theory and Practice*, PhD thesis, UIUC 2015 (held: factory
  `corpus/inbox/gligoric2015phd.pdf`), section 3 "Flaky Tests" (p. 61): "Even if a test has the same outcome, it can have
  different dependencies in different runs. Ekstazi collects dependencies for a single run and guarantees that the test
  will be selected if any of its dependencies from that run changes. However, if a dependency changes for another run
  that was not observed, the test will not be selected. Considering only one run is the common approach in RTS [138]
  because collecting dependencies for all runs (e.g., using software model checking) would be costly." This is the
  case exactly. The cost the thesis names is the cost of running more times. The scheduled run already runs every
  test file again on each recording, so the dependencies of earlier runs are on the record at no extra run cost.
- The same thesis unions dependencies where one test is run more than once with nothing changed between the runs:
  Ekstazi "unions the dependencies for those invocations" of one test method run consecutively, and of a
  parameterized test's inputs (p. 61). Its study of manual RTS merges "consecutive test sessions which had no
  intervening changes" as "a union of the tests" (p. 24). The rule below applies that union across recordings,
  per (file, function) pair, and only while the pair's file and the test file have the same bytes.
- Ekstazi's rule for a changed dependency (thesis chapter 3; `docs/design/2026-12-06_SEL-169_how_the_field_selects_tests_for_a_code_change_and_what_seldons_suite_measured.md`
  sections 5 and 7): when a file a test depends on changes, the test is selected and run again, and its dependencies
  are replaced by that run's. The rule below drops a carried pair exactly then: its file changed, or the test changed.
- "Flaky coverage" (Hilton, Bell and Marinov, ASE 2018; Shi, Bell and Marinov, ISSTA 2019) is the name the filing gives
  this class. Neither paper is held. Factory's Library door was asked for both on 2026-12-20 (`library.py want`,
  answer: NOT IN THE CATALOG for each). As the task directs, the decision rests on the thesis and the filing's
  evidence, and the two titles are cited as the filing's, **requires verification**.

Followed: the thesis's union over runs of an unchanged test, and its rule that a changed dependency resets a test's
dependencies. Departed from: "considering only one run". The record shows the single-run table under-selecting on
squiddy, and the extra runs are already being made.

## 3. Ruling

<a id="AD-034-R38-SEL-268"></a>Amendment 43.1, of AD-034-R38 (what the scheduled run's re-record writes for a test file
that reached less than the table it replaces said): when a re-record builds the reach table, and the table on the
checkout it records in is readable, each test file's new row also keeps a (file, function) pair of that file's previous
row that the new row lacks, if (a) the previous table was made by the same recorder version
(`gate_reach.recorder_version`), (b) the test file has the same git blob at the recorded commit as at the previous
table's commit, and (c) so does the pair's file. A file git does not track at either commit is never taken as
unchanged. A kept pair is in the row's `reach`, so the planner selects by it. It is also named in the row's `carried`.
The table's `carry` block (`from`, `pairs`, `units`, `reason`) counts the pairs and test files carried. The
`gate_reach_recorded` record carries `carried_pairs`, and `carry_reason` when a previous table was there but nothing
could be compared (`recorder_changed`, `previous_commit_unreadable`). The record commit's subject names the count when
it is not zero. A pair is dropped at the first re-record after its file or the test file changes, and every pair is
dropped when the recorder version changes. A row nothing was carried into is written with the bytes it had before
this amendment (no `carried` key).

So the table keeps every pair a test file was observed to execute on the same bytes of that file and of the test. It
widens selection and never narrows it, the direction amendment 32.3 takes for a table that cannot be trusted. It
gives back exactly the reach a faster host's run dropped.

## 4. What it does not do

- It does not restore a pair that the previous table already lacks. For squiddy today: its committed table (recorded on
  `bc2d726d` by recorder `43dbc503340d`) holds both heartbeat functions for `test_sq141_one_order_per_merge` but not for
  the other three units (`docs/evidence/sel268/README.md` section 5). Those three come back at the first recording in
  which their heartbeat fires, and stay while `kitpass.py` and the test are unchanged.
- It does not carry across a recorder change. That keeps the rule that a changed instrument reuses no old row (the
  checkpoint's unit key, SEL-175), so a fixed recorder can clear what a faulty one recorded. Its cost is one re-record
  per recorder change that carries nothing, which is how every re-record behaved before this amendment. Seldon's own
  committed table is recorder `edc2b555eda8`, made before SEL-267 changed the hook, so seldon's next re-record carries
  nothing (`recorder_changed`) and the one after it carries.
- It does not compare a pair's callers. A carried pair whose caller in another file changed so that the function is no
  longer called stays until that function's own file changes. That over-selects, which is the safe direction.
- It does not change `reads` or `lists`, any project's gate configuration, threshold or timer, the planner, or the
  table's format word (`carried` and `carry` are new optional keys; `Table` ignored unknown keys before).
