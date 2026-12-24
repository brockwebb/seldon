# SEL-295 ADDENDUM 01: the class names both kinds of thread, and a count is corrected

**Date:** 2026-12-24. **Authored by:** Desktop thread FCT-38 (the factory coordinator), the author of SEL-295. It changes no check, no header and no Part.

1. **Part A step 2 is too narrow.** It takes a task he asked for to be one whose `**Authored by:**` line names a Desktop thread. FAC-586 is one he asked for (his word of 2026-12-23 21:40 EST) and its line reads "a Claude app thread". Read the last 14 days' task files for every form the line takes, name in configuration the forms that are a thread he speaks in, and keep the rule that a check-in, a review, a diagnosis or the tick is never one. Report how many of his tasks the pattern would have missed.
2. **The count in "Why, in plain words" is wrong.** FAC-595 was filed at 12:59 UTC. By 16:11 UTC factory had launched or finished FAC-585, FAC-586, REVIEW-018 and DIAG-039 ahead of it, with three check-ins beside them, and seven tasks the factory filed for itself still stood ahead: FAC-587, 588, 589, 590, 591, 592 and 594. Use this reading, checked against the event store, and not "nine".
3. FCT-38 put FAC-595 before those seven by hand, with `precedes` edges, on 2026-12-24. Leave those edges out of the replay's "today" order or say that they are in it.
