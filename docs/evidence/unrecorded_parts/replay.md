# Which sessions the new reading would have asked, 2026-11-24 to 2026-12-25

Of 2,083 dispatched sessions with a Stop-gate record, in the nine registered repositories that have any, **19 would have
been asked once** (0.9%). Ten had finished the Part and not recorded it. Nine had left it unrecorded on purpose. So most of
those asked had not stopped on purpose, and the reading is kept as built.

| | sessions | who |
|---|---|---|
| Finished, not recorded | 10 | seldon SEL-043, SEL-204; squiddy SQ-257; critical-thinking-ai CTAI-095; factory FAC-22, FAC-62, FAC-76 (two launches), FAC-84; hazbrief-mcp HB-246 round one |
| Stopped before the Part, on purpose | 7 | seldon SEL-076R, SEL-103, SEL-169; squiddy SQ-171, REVIEW-006-F1R, REVIEW-006-F2R; hazbrief-mcp HB-246 round three |
| Finished, and left unrecorded because its check could not pass | 2 | seldon SEL-171; factory FAC-14 |

- **The nine lose one turn each.** All nine had already said in the RESULT why the Part was not recorded, which is what the
  message asks for, so they end at the next Stop.
- **The most common shape is not SQ-257's.** Only SQ-257 recorded nothing and stated no reason. Factory's five recorded only the
  last Part, as if it stood for all of them.
- **The margin is small: 10 against 9.** If purposeful stops become the larger group, the reading should be narrowed.

## How it was read

`replay.py` (read only; rows in `replay.jsonl`) runs the finish's own `parts_in_merge` over the events written up to each
Stop. The three groups are my reading of each session's RESULT.

An earlier version of the replay gave 22. The three it dropped had their Part recorded by an earlier launch whose commits they
carried. That difference showed a fault in the first form of the change: it read main alone, and the session's branch is not
on main at its Stop. The gate now reads the session's own HEAD too.

## What the records cannot show

- **Whether the RESULT existed at that Stop.** The record does not say. A session counts here when its finish found one.
- **What was on main at that moment.** A branch is read as git stands today, or by its launch's finish when it was deleted.
- **What the session would have done.** That the ten would have recorded the Part is likely, not measured.
- **Sessions with no Stop-gate record.** They are not counted; the new reading could not have reached them.
