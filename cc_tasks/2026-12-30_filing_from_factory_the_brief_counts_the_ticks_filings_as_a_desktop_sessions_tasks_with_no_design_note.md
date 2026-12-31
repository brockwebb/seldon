# Filing from factory: the brief counts the tick's filings as a Desktop session's tasks with no design note

**Kind:** filing
**Filed by:** factory (Desktop thread FCT-44, 2026-12-30 23:15 EST)
**Reply wanted:** no

## What was observed

- `seldon go --brief` on factory at 2026-12-30 11:15 EST printed, under the latest handoff: "Previous Desktop session violated AD-030-R9. It created 24 task(s) ... and wrote no file under `docs/design/`. The rulings those tasks implement are not addressable; establish them before acting on the tasks."
- The 24 ids, each looked up in factory's git log by its registration commit:
  - 18 are the coordinator's check-ins, OODA-652 to OODA-669, filed by the tick;
  - 3 are diagnoses filed by the watch (DIAG-053, DIAG-054, DIAG-055);
  - 2 are reviews filed by code (REVIEW-029, REVIEW-030);
  - 1 is a filing the Desktop thread FCT-43 wrote itself (438f8b25, the day's percent limit).
- So 23 of the 24 were filed by code while the Desktop session was open, and the one the session wrote is a consumer filing, which states an observation and designs nothing.
- The line reads as a session that made 24 undocumented design decisions. FCT-44 first told the operator the flag over-counted without having checked, and he answered that failing to document is worse than not doing the design task (factory, `docs/2026-12-30_operator_note_an_undocumented_decision_is_worse_than_an_undone_design_task_and_the_restart_stop_is_overtaken.md`). The check above was made twelve hours later.

## Why it matters to factory

- A next thread is told to "establish the rulings" of 24 tasks before acting on them. For check-ins, diagnoses and reviews there is none to establish, so the instruction costs reading time or is ignored; a line that is usually ignored will also be ignored on the day a session really did decide without a note.

## What factory wants to know back

- Nothing is needed back. If the count is meant to include tasks filed by code during a Desktop session's window, the line's words do not say so.

**AI use:** a Claude session wrote this filing from its own tool results. No person has reviewed it.
