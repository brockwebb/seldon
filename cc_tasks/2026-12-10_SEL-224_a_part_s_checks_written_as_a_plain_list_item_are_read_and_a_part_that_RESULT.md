# RESULT: SEL-224, a Part's checks written as a plain list item are read, and a Part that declares no check opens no check_unrunnable huddle

**Done.** Two changes, test-first:

- `stations.bare_marked_lines` now also reads a column-0 list item that opens with the mark under no
  `Acceptance:` label (``- `check: CMD` passes.``, SEL-215's form).
- `dispatch._announce_unrunnable` opens the `check_unrunnable` huddle only for a declared check that did not run.

Every Part reader goes through `part_criteria`, so the Stop gate, the regate, the finish's `checks_run` and the
registration readers (SEL-065, SEL-110) all see the new form.

Recall used: seldon:2026-11-27_SEL-058_three_open_filings_from_hazbrief_and_factory_are_answered_RESULT, seldon:2026-12-06_SEL-167_filing_61723744_is_answered_an_unrunnable_check_is_announced_at_the_finish_and_a_leading_bang_is_refused_RESULT, seldon:AD-037-R22

- SEL-058's RESULT showed that one change to `part_criteria` reaches the Stop gate, `checks_run` and the regate. So
  the fix went into that reader and not into each caller.
- SEL-167's RESULT line 46 named the cause directly: a Part "that has no checks at all" counts as not run.

## Part A

1. **Observed** (`docs/evidence/part_checks_read/observed.md`). The task file's readings hold on main at `651060d3`:
   - The four huddles at store lines 23334 (SEL-164), 23488 (SEL-170), 23498 (SEL-215) and 23658 (SEL-210) each have
     `checks_unrunnable: []` and `parts_with_no_check_run: ["A"]`.
   - Each of their Stop gates (lines 23326, 23480, 23490, 23650) recorded Part A with `checks: []`.
   - SEL-216's finish huddle (line 23752) carries one real unrunnable row. It is unchanged.
2. **Red first.** The new test file had 15 tests, and 8 failed on main's code: the 6 reader tests for the new form,
   plus the two tests for a Part with no check, which opened a huddle. The other 7 guard behaviour that must not
   change (premise line, fenced block, nested example, labelled list plus bare line, SEL-216's case, a declared check
   with no pass or fail).
3. **Green.**
   - **Reader.** `_LIST_MARK_RE` matches `^(-|*|N.|N\)) +`?(check|judgment):` at column 0 only. An indented item quotes
     or explains: this task's own step 2 quotes the form inside a nested list, and that line is not a check. A premise
     line opens with `premise:`, so it is not read. Fenced lines are skipped, as before. Each command is still read
     once.
   - **Finish.** `_unrunnable_reading` adds `parts_declared_no_check_run`, the Parts that declared checks and recorded
     no pass or fail. `_announce_unrunnable` opens the huddle when `checks_unrunnable` or that list is non-empty.
   - **Records.** `dispatch_finished` still carries `parts_with_no_check_run` exactly as before (it is built from
     named keys, so the new key is not added to it). The huddle payload and text are SEL-167's.
   - **Tests run.** The new file, `test_sel058_hazbrief_filings.py`, `test_sel065_seven_filings.py` and
     `test_sel167_unrunnable_announced_and_bang_refused.py`, under `python -m dotenv -f .env run`: 83 passed, none
     skipped.
4. **Open scan** (`docs/evidence/part_checks_read/open_scan.md`, produced by `open_scan.py` beside it, read only).
   - It covered 22 projects and 1,456 open task files. "Open" there is an over-count.
   - **4 Parts change from no checks to some**, in 4 files: SEL-214, SEL-217, SEL-218 (all three expected), and the
     unnumbered draft of SEL-214.
   - **1 file would meet a different registration refusal if it were registered again.** It is an October slosh-pipe
     file in a closed worktree copy, with prose `- check:` items outside every Part. SEL-110 would refuse it as
     `check_needs_shell`. It is already registered and will not be checked again.

**Decision on the task's two lines about registration, logged here.** Step 2 says `unowned_checks` and
`parts_section_refusal` "see the new form the same way". The Do-not says "do not refuse anything at registration that
is not refused today". Read word for word, the two lines conflict: any check the new reader reads also reaches the
existing registration rules. I read the Do-not as SEL-058's choice, which the Prior art line names: read the form and
add no rule that refuses it.

- No refusal was added.
- The existing SEL-065 and SEL-110 rules apply to the newly read checks as they apply to a bare line. A list check
  inside a found Part counts as owned. One outside every found Part counts as unowned.
- The scan above measures the effect: one already-registered dead copy.

**Not done:** AD-037-R22's text describes "a marked line standing on its own". This change reads one more form under
that decision. The decision record is not amended. That is for the next decision pass to do, or to override.

**Failure class:** kind:huddle:check_unrunnable | seen before: 9 (seldon:QC-002, seldon:SEL-006, seldon:DESK-003, critical-thinking-ai:CTAI-033R2, seldon:SEL-164, seldon:SEL-170, seldon:SEL-215, seldon:SEL-210, seldon:SEL-216) | cause: four of 2026-12-10's five instances ran no failed check. SEL-164, SEL-210 and SEL-170 have a Part A that declares no check, and SEL-167's finish counted that Part as not run and opened a huddle. SEL-215's two checks were column-0 list items with no label, which `part_criteria` did not read (record: seldon .git/seldon/events.jsonl lines 23334, 23488, 23498, 23658 and their Stop gates 23326, 23480, 23490, 23650; docs/evidence/part_checks_read/observed.md) | change: removes the cause (the reader reads the list form; the huddle opens only for a declared check that did not run) | sfv: none (a reader that missed a list form and an announcement that counted a Part with nothing to run; no pipeline state was lost, invented or superseded)

**Number to watch afterwards:** `check_unrunnable` huddles per day whose `checks_unrunnable` is empty. Expected 0. A
non-empty `parts_with_no_check_run` with an empty `checks_unrunnable` now opens a huddle only for a Part whose declared
checks recorded neither pass nor fail.

## For factory

Under `kind:huddle:check_unrunnable`, seldon's finish now opens a huddle only when a declared check could not run.
The huddle opens when `checks_unrunnable` is non-empty, or when a Part declared checks and none of them recorded pass
or fail.

- A Part with no check at all no longer opens one. The returns `seldon cc return` writes are in that group, since
  their Part A carries no check by design (AD-034-R26). The Part's name is still on `dispatch_finished` as
  `parts_with_no_check_run`.
- So factory's register counts only real recurrences under this key, and SEL-213's hold on it reads them. The hold,
  its configuration and its count are unchanged.
- Unlabelled list-item checks (``- `check: CMD` ``) under a Part heading are now read and run by the Stop gate.
  OODA-372's by-hand addenda on SEL-214, SEL-217 and SEL-218 are no longer needed for those checks to run.

## Checks

- `python -m pytest tests/test_a_parts_plain_list_checks_are_read_and_a_part_with_none_opens_no_huddle.py -q`: passes
  (15 passed).
- `test -s docs/evidence/part_checks_read/open_scan.md`: passes.
