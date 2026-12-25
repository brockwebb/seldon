# SEL-295 Part A: 14 days replayed with work he asked for ahead of the rest

Read on 2026-12-24 with `replay.py` (output: `replay.out.txt`, rows: `replay_rows.json`). The prediction was written
first (`prediction.md`). Window: 2026-12-11 to 2026-12-24, UTC. Hours from filing to first launch.

| repository | whose | launched | median, today to new | 80th percentile | longest |
|---|---|---|---|---|---|
| factory | he asked | 49 | 0.5 to 0.3 | 3.2 to 2.0 | 11.3 to 5.0 |
| | the rest | 190 | 1.6 to 1.7 | 12.8 to 13.1 | 166.7 to 166.9 |
| critical-thinking-ai | he asked | 23 | 0.3 to 0.3 | 2.9 to 2.1 | 6.6 to 6.0 |
| | the rest | 40 | 1.5 to 1.5 | 4.8 to 5.5 | 386.1 to 386.1 |
| seldon | he asked | 3 | 0.1 to 0.1 | 1.0 to 1.0 | 1.6 to 1.6 |
| | the rest | 71 | 0.6 to 0.6 | 2.8 to 2.8 | 63.8 to 63.8 |
| squiddy | he asked | 8 | 0.1 to 0.1 | 0.1 to 0.1 | 7.8 to 7.8 |
| | the rest | 50 | 1.2 to 1.2 | 5.9 to 5.9 | 363.2 to 363.2 |

**The prediction held.** Factory's 80th percentile for his tasks falls by 38% (predicted: at least a third). Other work's
grows by 2% in factory and 15% in critical-thinking-ai (predicted: under a quarter; the task stops at a half).
FAC-595 would have waited 1.2 h, not 4.2 h.

## How it was done

- The launches that happened are the slots. Only which waiting task takes each slot changes.
- Check-ins (the coordination lane) and tasks never launched in the window are left out. The output counts the second.
- A task is taken as held until the last slot that went to work behind it in today's order, because something held it
  then. So today's order replays to exactly what happened, which the script asserts.
- The new order has the recurring-fault class in all four repositories; today's has it in seldon and factory.

## Limits

- A slot keeps its time, though a different task would have run for a different time.
- A hold shows only where later work took a slot. A task held at other times is replayed as ready.
- **FCT-38's edges are in today's order.** They put FAC-595 ahead of seven tasks by hand, so its 4.2 h is already the
  shorter wait.

## The author line, every form

`Author:` and `Authored by:` are both in use. These forms open the line when a thread he speaks in wrote the task:
"Desktop thread FCT-n", "a Claude app thread", and "factory coordinator, Desktop thread FCT-n". A fourth, "the factory
coordinator (Desktop thread FCT-n", was in use before the window. All four are the default. Everything else names a check-in, a review, a
diagnosis, a return, a dispatched session or the tick.

`Authored by: Desktop thread` alone would have missed 26 files filed in the window: 21 tasks and 5 filings (a filing is
never launched). They are listed at the end of `replay.out.txt`.

## The count in the task's "Why"

Read from factory's event store, as the task's ADDENDUM 01 item 2 asks. FAC-595 was filed at 12:59:47 UTC. By 16:11:03
FAC-585 had finished, FAC-586 and REVIEW-018 had launched and finished, and DIAG-039 had launched, with OODA-565, 566
and 567 beside them. Seven tasks filed before it were still waiting: FAC-587, 588, 589, 590, 591, 592 and 594. ADDENDUM
01's reading is right. FAC-595 launched at 17:10:24.
