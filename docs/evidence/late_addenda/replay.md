# SEL-287: the finish rule replayed over the record

2026-12-24, read only. `replay.py` calls the rule itself (`seldon.core.dispatch.addenda_not_given`) on each of the 360 finishes
of a task that has an addendum, in nine repositories, with main as it stood at that finish. `replay.txt` is its
output and `named.csv` its rows. It took 72 s on its first run and 167 s on its last, with the machine at five times its
usual load. Both runs named the same addenda.

## The answer

Of the 20 late addenda in factory's `docs/evidence/fac546/opened.csv`, the rule names **11 at the task's last finish**. It
names no addendum there that is not among the 20. None that reached its session is named.

| FAC-546's 20 | Count | Named | Why |
|---|--:|---|---|
| Filed while the session ran, never opened | 11 | yes, all | ai-readiness-kg's `fcsm_concern_edges` A3, CTAI-043R, FAC-19 (two), FAC-278, HB-115, HB-195, HB-212, SEL-158 (two), SQ-212 |
| Written by the session itself | 2 | no | SEL-067 and SQ-200: the merge's own writes hold them |
| Read by its session | 1 | no | FAC-482: filed after the launch's list was made and before the worktree was cut, so the tree held it |
| Filed after the last finish | 6 | no | FAC-427, ICSP-019, DESK-002, DISP-001, SEL-076, SEL-223: not on main when the finish was written |

FAC-546 counts five filed after the finish and one, DESK-002's, with no finish on record. DESK-002 has one (2026-10-16T21:02:49Z),
but that record is so old that it does not name its task file. The addendum was filed three and a half hours later.

## The six filed after the last finish

What Part A's reply would have told each filer, by the task's state when it was filed, and what became of the task:

| Addendum | State when filed | The reply now | Then |
|---|---|---|---|
| FAC-427 A1 | merged three minutes earlier | no session is due; file a new task | FAC-428 carried it |
| ICSP-019 A2 | blocked (`session_stopped`) | the next launch reads it, if there is one | still blocked in the store read |
| DESK-002 A1 | blocked | the same | superseded, no launch |
| DISP-001 A1 | blocked (`session_failed`) | the same | superseded, no launch |
| SEL-076 A2 | blocked (`merge_blocked`) | the same | superseded, no launch; SEL-091 carried it |
| SEL-223 A1 | blocked (`merge_blocked`) | the same | redriven, blocked again before a launch, superseded |

Nothing else is needed for these: each filer would have been told. AD-038 ADDENDUM 32 section 4 records that decision.

## Named at an earlier finish and not at the last

DIAG-008 A1 and SEL-283 A1. Each was filed while a session ran that ended `merge_blocked`, and the relaunch read it. The next
finish names nothing. A reader should take the newest finish of a task.

## What the replay supplies that the old records do not hold

`merge.addenda_written` is new. For old finishes it is read from `merge.undeclared_writes`, which held both of the
sessions' own addenda.

## A resumed session

All 10 launches that resumed a kept tree were read. None listed an addendum that the kept tree did not hold, so AD-038-R61 closes a gap
that has not yet cost anything.
