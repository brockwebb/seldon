# AD-034 ADDENDUM 45: a covered main is a passing scheduled run

**Date:** 2026-12-22. **Status:** Accepted. Decided in the task that builds it, SEL-275
(`cc_tasks/2026-12-23_SEL-275_filing_a857a9dd_is_answered_a_scheduled_gate_whose_record_command_says.md`, filed by
factory OODA-535). Its Part A steps 4 and 5 ask for this addendum. The operator may override it afterwards.
**Answers:** factory filing `a857a9dd`
(`cc_tasks/2026-12-20_filing_from_factory_a_scheduled_full_gate_whose_record_command_answers_covered_is_read_as_no_line.md`,
factory OODA-494).
**Amends:** AD-034-R38 (Amendment 45.1) and AD-034-R39 (Amendment 45.2), where the declared pass record is the
scheduled run (`dispatch.gate_record.at: scheduled`, SEL-266). No new ruling.
**Reads, does not amend:** AD-034-R16 (which line covers a tip's tree); AD-034-R57 as amended by ADDENDUM 44 (a gate
counts only what ran); squiddy DN-057 ADDENDUM 01 R-352 (its record command writes nothing on a covered commit).
**Numbering:** the task named 44, which SEL-274 took. 45 is the next free number.
**Code:** `seldon/core/gate_record_rule.py` (`scheduled_reading`, `COVERED`, `COVERED_BY_RECORD`),
`seldon/commands/dispatch_gate.py` (`run_record`).
**Tests:** `tests/test_a_covered_main_is_a_passing_scheduled_run.py`.
**Evidence:** `docs/evidence/covered_main_scheduled_run/` (`reading.md`, `red.txt`, `green.txt`, `replay.md`).

## 1. Why

Squiddy's main was called red twice while it was green (gate_runs `6f4adc6c` and `4ce479a0`). Its record command found
that an identical tree had already passed, exited 0 and wrote nothing. The scheduled run looked only for a new line, so
it recorded `fail`, `no_line`. Each false red closed squiddy's merges and skipped the reach table's re-record. The merge
round already answers this question from the ledger (`gate_record.coverage`). The scheduled run did not ask it.

## 2. Prior art

### External

- **Verifying traces** (Mokhov, Mitchell and Peyton Jones, "Build Systems à la Carte", ICFP 2018, section 4.2.2; held:
  factory `corpus/inbox/mokhov2018buildsystems.pdf`): "record the values/hashes of dependencies used last time, and if
  something has changed, the key is dirty and must be rebuilt – in essence a trace which we can use to verify existing
  values." *Followed:* the ledger line is the trace, the tree over `tree_paths` is the hash, and an unchanged tree keeps
  its result.
- **The limit of that** (the same paper, section 6.3): sandboxing techniques are not "likely to capture all dependencies
  right down to the CPU model and microcode version", and a task with untracked dependencies "can be marked as volatile
  [...] at the cost of minimality". The machine is this record's untracked dependency. Section 4 says what bounds it.
- saved receipt: 616d779dff84cb89

  That search of the two graphs returned rows that match its words and are not about build traces. The paper was named
  by the task and read from factory's copy.

### Internal

- AD-034 ADDENDUM 08 (R16 and R17) and `gate_record_rule.coverage_decision`: the newest line whose commit has the tip's
  tree decides. *Followed:* reused unchanged, so a merge and the schedule give one answer from one ledger.
- ADDENDUM 44, amendment 44.3: a gate counts as having run its files only when they ran. *Followed* in section 4.
- saved receipt: b1a6514a17893b7b

## 3. The rulings, as amended

<a id="AD-034-R38-SEL-275"></a>Amendment 45.1, of AD-034-R38: Where the scheduled run is the declared pass record, a record command that passed and appended no line at all is read from the ledger on main's head, by the rule a merge reads a tip by (AD-034-R16). When the newest line for that tree is a pass, the run passes: its record's `gate_record.reading` is `covered` and `gate_record.coverage.recorded` names the commit that was judged. It then does what any passing scheduled run does, the reach table's re-record included, and it moves the schedule's clock. It is not a run of any test file (AD-034-R57), so its step's kind is `gate_record_covered`. The command's exit status and its printed words never make a pass.

<a id="AD-034-R39-SEL-275"></a>Amendment 45.2, of AD-034-R39: A covered scheduled run lifts a closure as any passing scheduled run does. When the newest line for main's tree is a fail the run is red (`recorded_fail`), and when no line covers the tree it is red (`no_line`), whatever the command's exit status.

## 4. The clock, and what bounds a pass's age

**A covered run resets the daily clock.** The schedule asks whether main passes, and the ledger answered. If the clock
stayed where it was, the run would be due again on every idle pass and get the same answer each time, because the
command will not run a covered tree again.

**Seldon puts no time limit on the covering pass.** Only a change under `tree_paths` makes the command run the suite
again. While nothing there changes, a pass of any age stands. Seldon could not enforce a limit: it has no way to ask the
command for a fresh run, and calling an old pass red would bring back the fault this fixes. If a limit is wanted, it
belongs in the project's record command.

Three things keep the age in view or limit its effect:

- **Each covered record names the judged commit**, so the age can be read. In the two recorded cases the pass was at most
  4 h 46 min and 1 h 24 min old.
- **The budget is not fooled.** A covered run does not count as the test files having run. Once `execution_window_s` has
  passed since they last did (two days in squiddy), a budgeted merge gate runs every file its change selects.
- **The reach table's re-record runs every test file on today's machine**, whenever main has changed since the table was
  recorded. It names files whose tests fail (`failing_tests`). It does not turn main red.

What stays uncovered is a machine change that breaks a test while the project's own files stand still. Nothing in the
schedule would show it until the next change.

**A closure opened by a real failure is safe from an old pass.** The failing run wrote a line for that tree, and the
newest line decides. A closure opened by a stall or by a run that could not judge has no such line. There, a covered run
lifts it on the older pass of the same tree.

## 5. What to watch

Scheduled `gate_run` records with `gate_record.reading` `no_line` and `gate_record.gate.outcome` `pass`. There were 2 in
the 5 scheduled runs before this change. One after it means a command passed on a tree its own ledger does not hold.
