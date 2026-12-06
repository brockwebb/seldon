# SEL-167: filing 61723744 is answered: a Stop gate's unrunnable checks are announced at the finish, and a check with a leading `!` is refused at registration

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-06. **Authored by:** SEL-152 (seldon's rulings on ten waiting filings), ruling on filing `61723744`.
**Answers:** seldon:2026-12-04_filing_from_factory_a_stop_gate_whose_part_had_no_check_that_ran_says_pass_and_nothing_announces_it_and_a_leading_bang_still_registers
**Filing answered:** `61723744`, `cc_tasks/2026-12-04_filing_from_factory_a_stop_gate_whose_part_had_no_check_that_ran_says_pass_and_nothing_announces_it_and_a_leading_bang_still_registers.md`.
**Governing:** AD-034-R26 (an absent check denies; `ungated`); SEL-072 (an unrunnable check is not merge evidence); SEL-110 and SEL-146 (AD-037-R24: a check that needs a shell is refused at registration in every project). The ruling is in `docs/evidence/filing_rulings_2026_12_05/rulings.md`, filing 8. The filing leaves one question to seldon: should a Part none of whose checks ran also stop the merge in a project with no gate command? It is answered no new stop. A project with a gate has the gate as evidence, and one without already blocks such a finish `ungated` under R26.
**Prior art:** POSIX Shell Command Language (IEEE Std 1003.1) section 2.9.2, Pipelines: `!` is a reserved word that negates the pipeline's exit status, so it has that meaning only to a shell. `stations.shell_syntax` (SEL-110) is the existing reader to extend. `stations.py`'s own huddle rule for an unrunnable check (line 969) is the promised signal this task makes reachable after exit.
**Failure class:** kind:check_unrunnable:bad_option | seen before: 9 (seldon:DISP-001R, seldon:SEL-062, seldon:SEL-063, seldon:SEL-070, seldon:SEL-071, seldon:SEL-072, seldon:SEL-073, seldon:SEL-076, seldon:SEL-077) | cause: an unrunnable check is left out of `failed`, so the verdict is `pass`, and its huddle opens only from an inspection made while the session runs, so a gate on the last turn is announced to no one (record: seldon/core/stations.py:2193; seldon/commands/dispatch.py:2303) | change: catches its effects
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.35M tokens. Basis: fourteen SEL RESULTs of 2026-12-04 and 05 record 75k to 306k actual; the build reference class has median 226k and 80th percentile 351k. This is two small changes, a finish field with its huddle and one token kind in the shell reader, plus a scan of open tasks for the new refusal.
**Parts:** A 1.
**Network:** none
**Exclusive:** no
**Touches:** seldon/commands/dispatch.py, seldon/core/stations.py, tests/test_sel167_unrunnable_announced_and_bang_refused.py

## Why

Ten Stop gates recorded unrunnable checks and said `pass`. In four of them no check of any Part ran, and no huddle
opened for any of them. The first reader was factory's lessons count, two days later. A leading `!` (`! grep -q ...`)
still registers and then runs as a program named `!`, exit 127. On this tree, `stations.shell_syntax("! grep -q x f")`
returns `[]`.

## Part A: the finish says it, and registration refuses the bang

1. Write the test first (`tests/test_sel167_unrunnable_announced_and_bang_refused.py`) and see it fail.
   - A launch whose last `stop_gate` holds one unrunnable check, and one in which no Part's check ran, each finish with
     `dispatch_finished` carrying `checks_unrunnable` (`[{part, command, exit, reason}]`) and
     `parts_with_no_check_run`.
   - In each of those launches one `check_unrunnable` huddle opens after the session has exited, and the notify line
     names the count.
   - A launch whose checks all ran carries empty fields and opens no huddle.
   - `stations.shell_syntax` returns a `bang` word for `! grep -q x f` and for `  ! test -f a`. It returns none for
     `grep -q '!' f` or `test ! -f a`, where `!` is an argument.
   - Registration refuses a task with a `check: ! grep ...` line in a project of each kind SEL-146 covers. The refusal
     names the line and both ways out: `sh -c "! ..."`, or an inverted test.
2. In the finish (`seldon/commands/dispatch.py`, beside `_gate_reading`), read the last gate's unrunnable rows, add
   the two fields, and open the huddle through the same `huddle` path the milestone station uses, once per launch. Do
   not change the verdict, and do not add a merge stop (the ruling above).
3. In `stations.shell_syntax`, name a `!` that is the first word of a command (at the start, or after `;`, `&&`,
   `||`, `|` or `(`) as kind `bang`, in the reader's existing token scan.
4. Scan every open task in every registered repository with the new reader, read-only, through the same function
   SEL-146 used for its count. Record in the RESULT how many would now be refused, by id. Refuse or edit nothing
   already registered.

Acceptance:
- `check: pytest tests/test_sel167_unrunnable_announced_and_bang_refused.py -q` passes.
- `check: grep -q parts_with_no_check_run seldon/commands/dispatch.py` passes.

## What NOT to do

- Do not make an unrunnable check fail the Stop gate. It never blocks, for the reason `stations.stop_gate` gives.
- Edit no registered task file. A task the scan finds is reported, not changed.
- Write no `for_operator` item.
