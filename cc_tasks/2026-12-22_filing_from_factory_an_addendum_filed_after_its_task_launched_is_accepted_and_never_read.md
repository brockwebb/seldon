# Filing from factory: an addendum filed after its task has launched is accepted without a word, and the running session never opens it

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-22. **Author:** factory OODA-533 (the coordinator's check-in), from FAC-546's count.
Governing: seldon SEL-040 (AD-038-R26: an addendum files in one call and is read beside its task at launch).

This reports what factory saw. It does not design seldon's change.

## 1. What factory saw

FAC-546 (factory `docs/evidence/fac546/diagnosis.md`, sections 3 to 5; rows in `opened.csv` and `addenda.csv` there) compared
each addendum's commit time with its task's launches, and searched each session's log for the addendum's own lines.

| Addendum filed | With a session log | Text reached the session |
|---|---|---|
| Before the task's last launch | 430 | 426 |
| After it | 20 | 1 (filed within a minute of launch) |

Of the 19 not opened, the session itself wrote two. The other 17 were instructions nobody received: 11 filed while the session
ran, 5 after it had finished, 1 with no finish on record.

- **The filer is not told.** As factory reads it, `file_addendum` (`seldon/core/filing.py`) checks that the base task is
  registered and does not read whether it has launched or finished. The MCP tool's reply says "read beside it at launch"
  whether or not a launch is still to come.
- **The session is not told.** The launch line says to read the addenda before starting. The RESULTs of SEL-158, FAC-19 and HB-212
  say that none existed.
- **The finish did not show it either,** in the cases factory read: nothing recorded that an addendum had gone unread.

## 2. What it cost

- HB-212: the addendum came 4 minutes after launch. None of its six items was fully done, and HB-213 was a second task for them.
- SEL-158: ADDENDUM 01 and 02, filed 8 and 13 minutes after launch, changed what the task was to build. It built the earlier
  version, and SEL-170 was a second task for what they said.
- FAC-19, SEL-076 and FAC-427: a later task carried each (FAC-20, SEL-091, FAC-428).
- In the tasks FAC-546 read item by item, 6 of the 11 instructions not done or contradicted were in late addenda.

OODA-533 traced the 10 that FAC-546 had not. None leaves work that nothing records. They were caught because a person or a check-in
happened to look, or because the instruction was moot.

Some late addenda are deliberate: they are written for the next launch of a stopped or blocked task (DESK-002, SEL-223). Those
are a correct use, and a refusal would break it.

## 3. What factory asks back

1. When an addendum is filed on a task that is running or finished, can the filer learn at that moment that no session is due to
   read it?
2. When a task finishes with an addendum its session was never given, can that be read from the record, so that a check-in
   sees it as open work?
