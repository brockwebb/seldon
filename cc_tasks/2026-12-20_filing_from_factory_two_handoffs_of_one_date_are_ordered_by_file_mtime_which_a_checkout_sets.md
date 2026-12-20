# Filing from factory: two handoffs of one date are ordered by file mtime, which a checkout sets, so a thread can open on the older one

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-20. **Author:** factory OODA-480 (the coordinator's check-in), from factory FAC-484's RESULT, "Seen in passing, not acted on".
Governing: seldon `seldon/commands/go.py` `_find_latest_handoff` and `_handoff_sort_key`; `seldon/core/handoff.py` (the ordered handoff list, `key`, lines 247 to 255 at seldon `65292a82`).

**Failure class:** handoff_order_by_mtime | seen before: first | cause: the handoff that opens a thread is chosen by the date in its name, then by `st_mtime`, and git does not keep mtime, so in a fresh checkout or worktree two handoffs of one date are ordered by when the checkout wrote them (record: factory `cc_tasks/2026-12-19_FAC-484_the_coordinator_thread_s_opening_is_its_last_handoff_and_what_changed_RESULT.md`, "Seen in passing, not acted on"; seldon `seldon/core/handoff.py` line 248) | change: none in seldon from factory | sfv: none

This reports what factory saw. It names no fix and does not design seldon's change.

## 1. What factory saw

- Factory holds two handoffs dated 2026-12-17 from one thread, FCT-28:
  `handoffs/2026-12-17_FCT-28_v7_35_is_live_and_the_fcsm_paper_draft_with_additions_waits_on_three_edits.md` (committed
  2026-12-17T10:09:17-05:00) and `handoffs/2026-12-17_FCT-28_v7_35_is_live_and_the_fcsm_paper_draft_v2_waits_on_his_review.md`
  (committed 10:11:05-05:00). The later one says the earlier one's three edits are done.
- FAC-484, measuring the brief in its dispatched worktree on 2026-12-19, found seldon opening on the earlier one,
  `..._with_additions_waits_on_three_edits.md`, because in that checkout it had the later mtime.
- In factory's primary checkout the mtimes happen to follow the commits (10:09:16 and 10:11:04), so there the right one
  opens. The order depends on which checkout reads it, not on the record.
- Today it is moot for factory, because a later handoff (2026-12-19, FCT-29) exists. It comes back whenever a thread
  writes two handoffs on one date and the brief is built from a checkout other than the one they were written in.

## 2. Why it matters

Factory FAC-485 counted 48 restated rules that were recorded but not delivered to the thread that broke them. A thread
opened on a superseded handoff gets exactly that: its record is there, but what is delivered is stale.

## 3. What factory asks for

Seldon decides how two handoffs of one date are ordered by something the record keeps. One choice is the commit time
of the commit that added each file, another a time written in the handoff itself. Or seldon records that the mtime
order is accepted, with the reason.

Nothing is needed from factory for it.
