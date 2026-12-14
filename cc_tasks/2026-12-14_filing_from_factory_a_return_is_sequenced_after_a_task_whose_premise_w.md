# Filing from factory: a return is sequenced after a task whose premise waits for a date, so the return waits until that date

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-14. **Author:** factory DIAG-028 (the read-only diagnosis factory's age watch filed for the kind `waiting_queue@factory`), its RESULT, condition 1, and `docs/evidence/diag028/README.md` section 5 in factory.
Governing: seldon AD-036-R12 and R16 (a return is sequenced after the consumer's latest open task); SEL-052 (`latest_open` passes over a filing and a FUTURE task, because a return written `After:` one "waited with nothing saying it would"); SEL-137 (a waiting premise gives its slot to the next task; work not due until a date may be filed early).

**Failure class:** predecessor_unfinished | seen before: first | cause: `seldon/core/returns.py` `write_return` takes the return's `After` from `latest_open`, the consumer's most recently registered open task with a file that is not a filing and not a FUTURE task; a task whose own `at: launch` premise waits for a later date is open and has a file, so when it is the newest one the return is put behind it and cannot launch before that date (record: seldon/core/returns.py lines 544 to 559 and line 872 at c5a7cd98; factory's event store lines 27965, 27966, 27977 and 27978; factory .seldon/dispatch_last_pass.json of 2026-12-14T03:03:56Z) | change: removes the cause | sfv: none (a deterministic rule in seldon's code; no state of the pipeline was lost, invented or superseded)

This reports what factory saw. It names no fix and does not design seldon's change.

## 1. What the factory saw

- Factory holds three tasks filed early as dated waits, each with an `at: launch` premise that tests the date:
  FAC-349 (`46d7bbec`, 2026-12-16), FAC-414 (`f3ecb556`, 2026-12-16) and FAC-415 (`0dd2723a`, 2026-12-20).
- At 2026-12-13T19:51:48Z `seldon cc return` for SEL-247 wrote factory FAC-433 (`d8964dc7`) with `After:
  2026-12-13_FAC-415_...` and a `precedes` link from FAC-415. At that moment FAC-415 was the newest open task with
  a file in factory: every task registered after it had finished or was running.
- At 19:58:07Z `seldon cc return` for icsp_notebook ICSP-001 wrote factory FAC-434 (`fd70f06e`) with `After:
  2026-12-13_FAC-433_...`.
- Factory's last pass record (2026-12-14T03:03:56Z) lists both as `predecessor_unfinished: c2`: "waits on 0dd2723a
  FAC-415 (proposed)" and "waits on d8964dc7 FAC-433 (proposed)". FAC-415 cannot launch before 2026-12-20, so
  neither return can.
- Nothing said so for seven hours. The pass log prints no line for either on a pass that launches nothing: every
  such pass printed only the three `waiting <id8>: premise_waiting` lines and "nothing launched: every eligible
  task has a false premise". No `dispatch_refused` event was written for either. Factory's age watch raised the
  three dated waits as an idle slot after 2.33 h and named neither return; a diagnosis found them in the record's
  `lines`.
- FAC-433 is the return that carries SEL-247's answer on FAC-349's date. Until this is answered, each return filed
  into factory while a dated wait (or a return already behind one) is its newest open task joins the same chain,
  to 2026-12-20.

## 2. What factory does meanwhile

Factory FAC-446 removes the link from FAC-415 to FAC-433 with `seldon task unprecede`, and makes factory's tick
raise a task registered behind a dated wait at first sight. Neither changes what `seldon cc return` writes.

## 3. What factory would want answered

Whether a task whose `at: launch` premise waits for a later date is a task a return may be sequenced after, given
SEL-052's reason for passing over a filing and a FUTURE task, and SEL-137's statement that such a wait holds no
other task. And whether a pass that launches nothing should print the tasks it holds behind a predecessor, as its
record does.
