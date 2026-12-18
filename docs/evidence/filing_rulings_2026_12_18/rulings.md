# SEL-263 rulings on two waiting filings from factory (2026-12-18)

**Task:** SEL-263 (`fc9aa1fa`). **Read on:** main at `0c3805b9`. **Form:** SEL-199's
(`docs/evidence/filing_rulings_2026_12_09/rulings.md`).

**How each was searched.** Each id8 and each filing's stem was searched across `cc_tasks/` and `docs/`. No task file
other than SEL-263 names either id8. The register was searched for any record after 00554 that names
`SEL-181-OPT-IN` or `max_parallel`. None does, so the return rule had not been ruled on.

## Summary

| # | id8 | Ruling | Points to |
|---|---|---|---|
| 1 | `6dc2072b` | fix | SEL-264 (`faa22b0d`) |
| 2 | `b612fe82` | the return rule applies as written: seldon goes back to `max_parallel: 1` | SEL-265 (`2463a808`) |

## Filing 1 `6dc2072b`: a branch that deletes a test file other tests read or import plans no tests

**Read.**
- `seldon/core/gate_plan.py` `plan()`, lines 1119 to 1132 on `0c3805b9`. A changed path that matches `test_globs`
  sets `hit = True`. Then, only `if (tree / p).is_file()`, it is selected and SEL-259's `GR.source_readers_of(p,
  cmap)` is asked. A deleted test path does neither. The comment there says R31's rule: "one it deleted needs nothing
  run". The filing's mechanism holds on main as it is now.
- `seldon/core/gate_reach.py` `source_readers_of` (line 581) needs only the path and the declaration. It works the
  same for a path that no longer exists.
- `seldon/core/gate_reach.py` line 798: the recorder's coverage configuration omits `<test root>/<unit_glob>`, the
  test files themselves. So the reach table has no row for one test file importing another, and no table reading can
  supply the importer case.
- `gate_budget._must_run` (SEL-260) keeps only files the selection already holds, as the filing says. It cannot carry
  a file the plan never selected.
- Factory's mitigation is real but partial. A deleted file that is a `source_readers` key forces an edit of
  `seldon.yaml`'s gate block, and that edit makes the plan full (`gate_config_changed`, line 1084). The glob case and
  the import case remain.

**Ruling: fix.** Task: **SEL-264** (`faa22b0d`), 0.6M, filed with the filing's failure-class line, a red test first,
and `**Answers:** seldon:6dc2072b`. Answers to the filing's two questions:
1. *Should a deleted test file select the `source_readers` entries whose globs named it?* Yes. The readers are known
   from the declaration alone, as SEL-259 reads them for an added file. A declared read set re-runs its reader when an
   input it names is removed (Bazel's `data`; Ekstazi, ISSTA 2015).
2. *Should a test that imports the deleted module be reached some other way?* Yes, by a static read of the test files'
   import statements (`ast`). This is class-level static dependency selection, which Legunsen et al. (FSE 2016) found
   safe in nearly every case they measured. The table cannot see this dependency, because it omits test files. A
   deletion that nothing reads or imports stays inert (`declared_none`), so this does not make every deletion a full
   gate.

**What would reopen it:** a scoped gate on a branch that deletes a test file, which passes, followed by a red on main
whose failed file reads that file by a declared glob or imports it.

## Filing 2 `b612fe82`: seldon's seven-day reading at two lanes has 12 merge-blocked finishes of 92

**The rule.** Register record 00554 `seldon:SEL-181-OPT-IN` (AD-037-R9 as amended by ADDENDUM 10): "After 7 days at
two the same reading is recorded beside the baseline; a merge-blocked share of finishes above 8 of 107 (0.0748)
returns seldon to max_parallel: 1." The same record also says: "two tasks that change code are never run at once,
kept apart by Exclusive, Touches and the writes edge".

**Read.** These come from seldon's event store (`<primary>/.git/seldon/events.jsonl`). The window is factory's:
2026-12-09T05:01:38Z to 2026-12-16T05:01:38Z.
- `blocks.txt` (tool `tools/blocks.py`) reproduces the filing's counts from `dispatch_finished`: **80 merged and 12
  merge-blocked, 0.130**. That is above 0.0748, so the condition is met.
- `sensors_2026-12-09T0501Z_to_2026-12-16T0501Z.txt` holds SEL-179's own pre-registered sensors
  (`docs/evidence/sel179/sensors.py`, unchanged), run over the same window. **Sensor (a): 52 overlapping launch
  pairs, 26 of them both code-changing.** The record's own separation term did not hold. SEL-181's RESULT had warned
  of this: the dispatcher does not keep the second slot for tasks that change no code.
- The cause of each block. Each was read from its `merge` fields, its gate's `gate_run` and log, and SEL-214's replay
  of the 2026-12-09 reds, in which each red file was run alone on the tip and on the base, twice
  (`docs/evidence/red_run_alone/replay_table.md`).

| # | finish (Z) | task | reason | cause | second lane's part |
|---|---|---|---|---|---|
| 1 | 12-09 08:10 | DIAG-004 | regate_red | full gate (stale reach table); `test_sel098_kept_hold` failed. SEL-214 replay: flake, both tries | another lane was running; load not shown |
| 2 | 12-09 08:51 | SEL-155 | regate_red | full gate; `test_sel098_optimistic_launch` failed. Replay: flake | the same |
| 3 | 12-09 10:59 | SEL-162 | regate_red | full gate; `test_dispatch_parallel` failed. Replay: flake | the same |
| 4 | 12-09 11:58 | SEL-166 | regate_red | full gate; `test_sel175_...` wall ceiling failed. Replay: flake | the same |
| 5 | 12-09 13:51 | DIAG-008 | regate_red | full gate; two `test_sel054` tests failed. Replay: flake | sensor (b): "attributable to load: True" |
| 6 | 12-09 15:20 | SEL-168R | regate_red | the branch's own red (replay: `branch`, both tries) | none |
| 7 | 12-09 17:45 | SEL-204 | regate_red | the branch's own red (replay: `branch`, both tries) | none |
| 8 | 12-10 10:33 | SEL-223 | register_invalid | the release the merge ran on had no `kind: lesson` (SEL-229's RESULT, release `43d08994`) | none |
| 9 | 12-13 02:59 | SEL-229 | register_invalid | the same release skew | none |
| 10 | 12-14 03:43 | SEL-251 | regate_red | main's red: its two files failed alone on main's base too (scheduled run `0afc27a4`) | none shown |
| 11 | 12-15 13:04 | SEL-259 | regate_red | main's red: `test_dispatch_serial_transcript` failed alone on the base | none: no other task was running |
| 12 | 12-15 16:03 | SEL-259 | rebase_conflict (`seldon.yaml`) | SEL-260 mended main's red (`6f88f815`, 15:26Z) while SEL-259 was kept on block 11 | none: one lane would have done the same |

So **none of the 12 is shown to be the second lane's work**:
- 5 are flakes in hour-long whole-suite gates on 2026-12-09. Those gates were whole because the reach table was stale
  (DIAG-006 ADDENDUM 01; fixed by SEL-208 and SEL-209R2 that evening). A second suite running beside them may have
  added load. DIAG-006 tested that (H5) and the gate records do not support it, though SEL-154 showed it for one test.
- 7 have causes unrelated to concurrency.

Leaving all 5 flakes out, the share is still 7 of 87 (0.080), which is above 0.0748. The rule's measure is therefore
not measuring the second lane here. Its wait benefit is real: the median fell from 7.5 h to 2.1 h. The tail grew: p80
went from 10.7 h to 20.7 h, and launches over 24 h from 3 to 12.

**Ruling: the rule applies as written.** Seldon returns to `max_parallel: 1` by SEL-265 (`2463a808`, `**Exclusive:**
yes`, `seldon.yaml`). The rule is not amended or declined, for three reasons:
1. It is a pre-registered stopping rule. SEL-179 and SEL-181 fixed it before any reading so that the machine could
   not re-read its own result. Changing a pre-registered rule after its condition is met is the deviation that
   pre-registration exists to stop (Nosek et al., PNAS 2018). Under the operating doctrine, gates bind the machine,
   not the operator.
2. The record's other term, that no two code-changing tasks run at once, also did not hold (26 pairs). So the regime
   the reading measured is not the one the record opted into, and the rule's premise is broken either way.
3. The measure is coarse: it counts blocks of every cause. That argues for a better measure in a **new** opt-in, not
   for keeping this one.

**For a new opt-in (not filed; it is the operator's or a later task's).** A new record with:
- a new baseline taken on the scoped-gate regime;
- a second slot the dispatcher itself keeps for tasks whose Touches name only `docs/evidence/**` or `docs/design/**`
  (SEL-181's RESULT, "a follow-up: the dispatcher reserves the second slot by Touches");
- a return rule on blocks attributable to the other lane (sensor (c): main moved under the task by the other lane's
  merge), not on all blocks.

**Operator's override.** The wait median fell to about a third, and the operator may value that above the rule. If
so, withdraw SEL-265 before it launches. Run this in any shell in the seldon primary checkout:
`seldon task withdraw 2463a808 --reason "operator keeps two lanes: <reason>"`

**What would reopen it:** a register record that re-opts seldon in. It would not reopen by re-reading this window.
