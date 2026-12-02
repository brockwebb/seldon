# Filing from factory: a pass that cannot read its opt-in refuses everything including the check-in, a repeated not_a_candidate is never a stuck streak, and deferrals are written only to a rotating log

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-02. **Author:** factory FAC-163 (`cc_tasks/2026-12-01_FAC-163_work_that_is_stuck_held_or_silently_refused_is_found_by_the_factory_itself_and_starts_its_own_diagnosis_decided_from_the_weeks_record_and_held_prior_art.md`), from its design note DN-015 section 8 and decision F-063.

## What factory measured

Factory counted, from every registered repository's event store and pass logs over the 14 days to 2026-12-02 01:00Z
(`docs/evidence/fac158/silent_intervals.csv` and `silent_intervals_totals.md` in factory; `scripts/silent_intervals.py`,
zero tokens), the intervals in which work stood still with nothing acting on it: 1,412 hours summed over kinds, 921 of
them ended by a person or a Desktop thread. Three of the kinds are visible only through records seldon writes, or does
not write:

1. **A whole pass refused.** factory's dispatcher refused every pass `parallel_not_opted_in` for 57 minutes on
   2026-12-01 (10:54Z to 11:51Z; filing `a16f4a24`, which has no answering task). The check-in lane was refused with
   the pass, so the coordinator's check-in that would have noticed could not launch.
2. **A refusal that never becomes a stuck streak.** seldon's own SEL-003 was refused `not_a_candidate: no_header`
   in 909 consecutive passes (79.8 h, from 2026-11-18 06:07Z) and in 768 more later (67.4 h); no `dispatch_stuck`
   was written, so nothing that reads the event store saw it.
3. **A deferral written only to the log.** From 16:42Z to 20:50Z on 2026-12-01 factory ran one build task with a slot
   free and nine to ten candidates waiting (`waits (exclusive_waits)`, `waits (exclusive)`, `waits (overlap)`); every
   pass reported no refusal. The deferrals are written only to `logs/seldon_dispatch.log`, which the job rotates into
   `logs/dispatch/` at its size cap (factory's rotated at 2026-12-02 01:12Z).

## What factory asks seldon to look at

1. Whether a pass that cannot read its parallel opt-in should run at one slot and say so, rather than refuse every
   pass; and whether the check-in lane should be refused by a pass-level policy that is not a stop file or a lease
   (the SRE book: a watchdog is "independent"; factory DN-015's prior art). Factory's tick now files a diagnosis into
   seldon when factory's own dispatcher refuses every pass for three passes (F-063 item 4), because seldon's
   dispatcher is the one that still runs then.
2. Whether a `not_a_candidate` reason other than `filing` and `no_source_file` that repeats should be a stuck streak
   in `.seldon/dispatch_stuck.json` like any refusal, so readers of that record see it.
3. Whether each deferral (`waits (...) on ...`) should also be an event in the store, or a field of
   `.seldon/dispatch_last_pass.json` that persists its first-seen time, so a reader needs no rotating log.
4. A model role for a read-only diagnosis at Fable, effort medium (factory operator, 2026-12-01 11:31 EST: "dispatch
   a fable 5.2 medium power task to investiage those failures and report back"). Factory's diagnosis template uses
   `judge` (Fable, effort high) until one exists (`scripts/age_watch.yaml` `diagnosis.model`).

Factory reports what it measured; what to change is seldon's to decide.
