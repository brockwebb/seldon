# AD-036 ADDENDUM 35: a return is judged as its consumer will register it, before the session ends

**Date:** 2026-12-27. **Status:** Accepted. Written by SEL-335
(`cc_tasks/2026-12-27_SEL-335_an_answering_session_hears_before_it_ends_what_its_consumer_s_registra.md`), from factory DIAG-048.
**Amends:** AD-036-R16 (Amendment 35.1): what the Stop gate judges of a return. No new ruling.
**Reads, does not amend:** AD-036-R65 (the section's After), AD-038-R12 (registration's static checks), AD-036 ADDENDUM 25.
**Code:** `seldon/core/returns.py` (`judge_return`, `consumer_refusal`, `answering_section`, `write_return`);
`seldon/commands/cc.py` (`registration_static_failures`); `seldon/core/dispatch.py` (`static_checks` marks a check it could
not make); `seldon/core/stations.py` (`answers_section_reading`, `stop_gate`).
**Tests:** `tests/test_an_answering_session_hears_what_its_consumer_would_refuse.py`.
**Evidence:** `docs/evidence/return_judged_before_stop/` (`red.txt`, `replay.md`, `replay.py`).

## 1. What was wrong

ADDENDUM 25 has the Stop gate judge the `## For <consumer>` section as the merged finish will. It judged the section and not the
return. Every header the section sets goes into the return, and the consumer's registration judges it there, after the session
has ended.

squiddy SQ-267 set a Touches header whose value was a sentence. Its Stop gate passed, and 46 seconds later the finish was refused
`concurrency_undeclared`. A second task was filed to change one line, and the first stayed blocked for 23.3 hours. It is one
finish of 115 since SEL-124. `seldon cc return --dry-run` printed the same return and refused nothing.

## 2. Prior art

### Internal

- SEL-124 (ADDENDUM 25) and SEL-284 (AD-036-R65): the finish's judgment of the section, and of its After, made before the session
  ends. *Followed*, for the headers they did not reach.
- SEL-011 (AD-038-R12): one function holds the static checks, so registration and the dispatcher cannot drift. *Followed*: the
  Stop gate asks that function too, and no check has a second copy.
- saved receipt: 9d1e304d77981444

### External

The task's Network line is `none`; nothing was fetched.

- The prepare phase of two-phase commit (Gray and Reuter, *Transaction Processing*, 1993): a participant refuses before the
  coordinator commits, not after. *Followed in part*: the consumer is asked first, but it promises nothing, so what it accepts can
  still be refused later (section 4). From memory; no held copy, so this requires verification.
- saved receipt: f77c28be059e3e63

  That search returned rows that match its words. By the lines it printed, none is about two-phase commit.

## 3. The ruling, as amended

<a id="AD-036-R16-SEL-335"></a>Amendment 35.1, of AD-036-R16: The Stop gate judges the return and not only the section. It renders the return as the finish would write it and asks the consumer's static registration checks about that text, with the consumer's own configuration. A return they refuse holds the session as a missing section does, and the refusal names the header, the reason code and the consumer's words. `seldon cc return`, its `--dry-run` and the merged finish use the same reading. The reading writes nothing in the consumer and takes no number there. When it cannot be made it is recorded `unrunnable` and never holds the session; the finish still judges the return.

## 4. What follows from it

- **A return the session has already filed is not judged again.** The finish reports that one and writes no other.
- **What is still met only at the finish.** Registration also refuses on things outside its static checks: an unmarked acceptance
  criterion, a false premise, a `Plan`, `Lands` or `Replays` line whose work another task holds, a cross-project After, a number
  taken in between. No return has been refused on one of these since SEL-124.
- **`unrunnable` covers** a consumer whose checkout, graph, `dispatch:` block, token band, Parts baseline or model lock cannot be
  read, and a filing with no task number, which gives no prefix for the return.
- **No header is dropped or rewritten,** and nothing a consumer refuses is loosened. The session corrects its own line.
- **The gate's message carries this refusal whole.** Other rows still show the last 300 characters of a command's output.

## 5. What to watch

Finishes with outcome `return_unfiled` whose refusal names a header of the section. One in 115 since SEL-124; wanted zero once the
release that holds this is `current` in the answering repositories. It is read from each store's `dispatch_finished` events
(`return.refusal`); factory's `docs/evidence/diag048/answering_sessions.py` prints it.
