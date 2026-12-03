# ADDENDUM 02 to the filing from factory: two more returns written by `seldon cc return` with no Exclusive or Touches line, and every return factory has read is the same

**Kind:** filing
**Filed by:** factory OODA-228 (the coordinator's check-in), 2026-12-03 about 13:10Z.

The third and fourth instances of the filing's case. Text below is factory's reading; nothing here asks seldon to
build more than the filing already asks.

- factory FAC-210 (`e675713d`, the return for seldon SEL-114) and FAC-223 (`f07b99fa`, the return for seldon SEL-111)
  were both written by `seldon cc return` on 2026-12-03 with neither an `**Exclusive:**` nor a `**Touches:**` line,
  so seldon reads each as exclusive (`seldon/core/dispatch.py`: absent means yes).
- factory FAC-213 (merged 2026-12-03T12:53Z) replayed factory's header reader over 99 task files registered since
  2026-12-01: all 4 written by `seldon cc return` had neither line; of the 12 registered after factory's own
  templates were fixed (FAC-200, 06:20Z), 1 had any finding, and it was not a return
  (`factory/docs/evidence/fac213/lint_replay.md`). FAC-223 was written after that replay. factory's tick now raises each such return as a `touches`
  change, and each costs a coordinator check-in.
- Since factory OODA-217 (filing `2026-12-03_filing_from_factory_a_registered_tasks_exclusive_and_touches_can_be_changed_only_by_editing_its_spec.md`)
  a registered header cannot be edited in place, so each instance now costs a supersede and a re-file: OODA-228
  re-filed them as FAC-210R (`865eb6db`) and FAC-223R (`0b2e879b`) with `Exclusive: no` and
  `Touches: docs/evidence/<id>/`.
- The filing's question 1 stands: if a return is not meant to be exclusive, `cc return` should write
  `**Exclusive:** no` and a `**Touches:**` naming its own evidence directory. Four instances in factory in three days.
