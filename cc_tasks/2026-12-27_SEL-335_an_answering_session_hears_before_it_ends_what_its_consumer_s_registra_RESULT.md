# RESULT: SEL-335, an answering session hears, before it ends, what its consumer's registration would refuse in its return

**Date:** 2026-12-27. **Outcome:** done, Part A.

The Stop gate now judges the whole return, not only the section it comes from. It writes the return out as the merged finish would
and puts it to the consumer's own registration checks, with the consumer's settings. A header the consumer would refuse holds the
session, which is told the header, the reason code and the consumer's words. `seldon cc return --dry-run` and the real run use the
same reading.

Recall used: seldon:2026-12-03_SEL-124_sel112s_sel113s_and_sel115s_returns_are_filed_and_an_answering_session_cannot_stop_without_its_for_consumer_section_RESULT, seldon:2026-12-23_SEL-284_filings_fae0daba_and_b7971d42_are_answered_an_answer_nobody_acts_on_starts_no_session_RESULT, seldon:AD-038-R12, seldon:LESSON-004

**Failure class:** kind:return_unfiled | seen before: 14 (seldon:SEL-106, seldon:SEL-112, seldon:SEL-113, seldon:SEL-115, squiddy:SQ-180, seldon:SEL-116, seldon:SEL-124, squiddy:SQ-190, ...) | cause: the Stop gate judges an answering session's section with `section_refusal` and `after_refusal` only, while the merged finish also puts every other header the section sets into the return and has the consumer's registration judge it, so a header the consumer refuses is first met after the session has ended (record: seldon seldon/core/returns.py `section_refusal`, `answering_section` and `write_return`; seldon seldon/commands/cc.py `registration_static_refusal`; squiddy seldon_events.jsonl lines 18690 and 18714; factory docs/evidence/diag048/answering_sessions.txt) | change: removes the cause | sfv: T5

## What judges the return now

| What judges the return | Missing section | Owned header, After, Edit needed, Nothing to build | Any other header the section sets (Touches, Exclusive, Spend, Network, Parts, Model) |
|---|---|---|---|
| The Stop gate | yes | yes | yes, by the consumer's static checks and configuration |
| `seldon cc return --dry-run` | yes | yes | yes, the same reading; it exits 1 and prints no return |
| The merged finish and `seldon cc return` | yes | yes | yes, the same reading, then registration itself |

The last column also covers `Framework layer served`, `Found in` and `Dispatch`.

## The replay

116 sections read, writing nothing in any repository:

| Section | Predicted | Actual |
|---|---|---|
| SQ-267 as first committed | refused, naming Touches and `concurrency_undeclared` | refused, naming both |
| SQ-267 as SQ-278 left it | passes | passes |
| The 65 returns the finish wrote since SEL-124 | all pass | 65 pass |
| The 49 returns the sessions filed (beyond the ask) | all pass | 49 pass |

No false refusal, so the hypothesis stands. Each section was judged with its consumer's settings as they are today, not as they were
on the day. Rows: `docs/evidence/return_judged_before_stop/replay.md`.

## What to know

- **A return the session has already filed is not judged again.** The finish would report that one and write no other.
- **A reading that cannot be made never holds a session.** That includes a filing with no task number, which gives the return no
  prefix. The gate records it `unrunnable`, and the finish still judges the return.
- **Some refusals are still met only at the finish,** because registration makes them outside its static checks: an acceptance
  criterion with no mark, a false premise, a `Plan`, `Lands` or `Replays` line whose work another task holds, a cross-project After.
  None has blocked a return since SEL-124. AD-036 ADDENDUM 35 section 4 lists them.
- **The gate shows this refusal whole.** It used to show the last 300 characters of a message, which would have cut the header off.
- **The amended ruling:** AD-036 ADDENDUM 35 (Amendment 35.1 of AD-036-R16), with its record in the decision register. Its one
  external source, two-phase commit, is cited from memory and marked as requiring verification: the graph search found nothing on it.

## Filing `e75d03c7`

- **Built:** all three asks of its ADDENDUM 01. The Stop gate judges the return as it would be written; the dry run refuses what the
  real run would; the number to watch is named below.
- **Still open:** the filing's own question, where a receiving repository says what its returns write. Nothing here touches it.
  Whoever answers the filing should read this RESULT first and not build the addendum's asks again.

## Tests

- `tests/test_an_answering_session_hears_what_its_consumer_would_refuse.py`: 6 tests. Before the change, ten header cases each passed the
  gate and the dry run and were refused at the finish (`red.txt` in the evidence folder).
- 796 tests in 49 files pass: the files that write or judge returns, the Stop gate, registration, the decision register, and the ones
  the gate plan named.
- The whole suite was not run; the merge gate selects for this change.

## For the next check-in

- **The hand-written line can go.** An answering task no longer needs "a Touches value is a list of paths and never a sentence", once
  the release that holds SEL-335 is `current` in the repository the task is filed in.
- **The number to watch:** finishes with outcome `return_unfiled` whose refusal names a header of the section. One in 115 since
  SEL-124; expected zero from that release on. factory's `docs/evidence/diag048/answering_sessions.py` prints it.

**Files outside Touches:** `seldon/core/dispatch.py` (a check that could not be made is now marked, so it is not mistaken for a fault
in the section), `tests/test_sel065_seven_filings.py` and `tests/test_an_answer_no_one_acts_on_starts_no_session.py` (each called or read
a function that moved), and the prior-art logs and ledger.
