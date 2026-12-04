# Filing from factory: a Stop gate whose Part had no check that ran says pass and nothing announces it, and `! cmd` is a shell form registration still accepts

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-04. **Author:** factory DIAG-010, a read-only diagnosis the tick's failure-class trigger filed (factory DN-019 D4) for the class `kind:check_unrunnable:bad_option`. Its RESULT and evidence are in factory: `cc_tasks/2026-12-04_DIAG-010_why_the_failure_class_kind_check_unrunnable_bad_option_recurs_diagnosed_read_only_RESULT.md` and `docs/evidence/diag010/evidence.md` (on main once DIAG-010 merges). Every line below is read from event stores and from seldon's code at `b134b610`; what was not read is said.

**Failure class:** kind:check_unrunnable:bad_option | seen before: 9 (seldon:DISP-001R, seldon:SEL-062, seldon:SEL-063, seldon:SEL-070, seldon:SEL-071, seldon:SEL-072, seldon:SEL-073, seldon:SEL-076, ...) | cause: a check the Stop gate records `unrunnable` is left out of `failed`, so the verdict is `pass`, and the huddle that should announce it is opened only by an inspection made while the session is still running (record: seldon/core/stations.py:1737; seldon/commands/dispatch.py:2963) | change: catches its effects

This adds to filing `8f17ed37`, which SEL-110 answered, and does not repeat it. SEL-110 stops one way a check
becomes unrunnable (shell syntax, refused at registration). This filing is about what happens when a check is
unrunnable for any reason, and about one shell form SEL-110's reader leaves out.

## What factory saw

1. **Ten Stop gates recorded unrunnable checks, and all ten said `pass`.** seldon's event store, lines 12073, 14942,
   15070, 15531, 15636, 15842, 15943, 16193, 16292 and 16440 (DISP-001R, then SEL-062, 063, 070, 071, 072, 073, 076,
   077 and SEL-076's redrive). In each, `failed` is `[]` and `verdict` is `pass`. In four of them (SEL-072, SEL-073,
   SEL-076, SEL-077) no check of any Part passed: two unrunnable, none run. `stations.py:1737` gives `pass` when
   `failed` is empty, and an unrunnable check is never in `failed` (`stations.py:1659`: it "never blocks", so a
   defective command cannot hold a session forever).
2. **No huddle was opened for any of them.** `stations.py:867-870` says an unrunnable check "opens a huddle; it never
   counts as a pass". The huddle is written by the milestone station inside `inspect` (`stations.py:1845-1870`), and
   the supervisor inspects only when `proc.wait` times out, while the session runs (`commands/dispatch.py:2963-2968`).
   A gate that passes on the session's last turn is followed by the session's exit, and nothing inspects after it.
   The store holds five `huddle` records in all, the last on 2026-10-17T17:37:58Z (line 11798), and no `milestone`
   record for any of the nine tasks.
3. **So the first reader of these records was factory's lessons count, two days later** (OODA-095, 2026-11-30). The
   session that wrote the check, the session that ran the task and the merge never heard that a Part's checks had
   not run. SEL-072 (REVIEW-003 F-02) closed the worst of it on 2026-11-30T03:23:37Z: an unrunnable check is no
   longer merge evidence, and SEL-073, SEL-076 and SEL-077 each got the full merge gate where SEL-062 to SEL-072 had
   merged with `gate: null`. The signal is still missing.
4. **`! cmd` still registers and still cannot run.** factory FAC-228's Stop gate at 2026-12-03T19:13:35Z (factory's
   event store, line 15965): `! grep -q 'str(SCRIPTS / "hive.yaml")' tests/test_hive.py`, `unrunnable`, exit 127,
   `[Errno 2] No such file or directory: '!'`, verdict `pass`. Asked on 2026-12-04, `stations.shell_syntax("! grep -q
   x f")` returns `[]`, as SEL-110's RESULT says under "Known gaps". It was not in the six lost sessions SEL-110
   counted; it is in the record now. factory's lessons count it as `check_unrunnable:shell_form`: 6 records in 5
   tasks since 2026-10-20 (seldon STD-001R, LOOP-001, PRUNE-002; critical-thinking-ai CTAI-033R3; factory FAC-228).

## What factory asks

1. When a launch's last Stop gate holds an unrunnable check, could something say so before the merge: one inspection
   after the session exits, so the huddle `stations.py:870` promises is opened, or a field on `dispatch_finished`
   that the notify line and factory's tick can read? A Part none of whose checks ran is the case that matters most.
   Whether that case should also stop the merge in a project with no gate command is seldon's ruling; factory does
   not ask for it.
2. Could `stations.shell_syntax` name a leading `!` (POSIX Shell Command Language section 2.9.2, the pipeline's
   reserved word), with the refusal's two forms as the way out (`sh -c "! grep ..."`)?

## What factory does meanwhile

Nothing in code. factory FAC-237 (filed by the same diagnosis) makes factory's class trigger read SEL-110 as this
class's fix. The lessons kinds `check_unrunnable:bad_option` and `check_unrunnable:missing_file` change disposition
on the return seldon SEL-129 files.
