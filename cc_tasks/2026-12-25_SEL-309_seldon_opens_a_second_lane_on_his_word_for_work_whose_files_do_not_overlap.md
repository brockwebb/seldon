# SEL-309: seldon opens a second lane, on his word, for work whose files do not overlap

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-25. **Authored by:** Desktop thread FCT-40, on the operator's words of 2026-12-24 18:55 EST (about three workers; a task with no dependency uses the other stream) and 2026-12-25 14:03 EST (run side by side what can be): factory `docs/2026-12-24_operator_note_more_than_one_worker_the_research_is_extracted_and_seldon_is_not_a_bottleneck.md` item 1 and `docs/2026-12-25_operator_note_maximum_pace_until_the_reset_and_a_restart_after_it.md` item 5.
**Governing:** seldon AD-037-R9 as amended by AD-037 ADDENDUM 10 (the opt-in record, its baseline, two as the first step).
**Prior art:** internal: factory FAC-616 and critical-thinking-ai CTAI-179 (the same opt-in on 2026-12-25, their form and their dated reading); seldon SEL-181 and SEL-265 (seldon's opt-in of 2026-12-08 and its return to one on 2026-12-18, with the measure that sent it back). External: none, a setting the dispatcher has.
**Failure class:** none (a setting he asked for)
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 300,000 tokens. A reading, not a stop. Basis: FAC-616, filed at 300,000 for the same change.
**Parts:** A 1.0.
**Network:** none
**Exclusive:** no
**Touches:** seldon.yaml, docs/decisions/, docs/evidence/second_lane/, tests/test_a_second_lane_is_open.py

Glob and read every sibling ADDENDUM of this file's own stem first. A file outside Touches that the work needs is named in the RESULT.

## Why, in plain words

Seldon runs one task at a time. On 2026-12-25 a code review held its only lane for two hours while a fix that protects every project, and a one-step release move, waited behind it. Seldon went back to one lane on 2026-12-18 because too many merges were blocked at two; most of those blocks came from whole-suite gates, which SEL-293 and SEL-294 have since ended. Say in the RESULT whether the record supports that reading.

## Part A

1. **The baseline.** Save `seldon dispatch status` for this repository whole in `docs/evidence/second_lane/`. Copy its `last 7 days: ...` line word for word into the decision, because seldon reads the opt-in from that line.
2. **The decision.** A new accepted record anchored at AD-037-R9 with this repository in its scope, stated by him and recorded by this task. It carries the baseline, `max_parallel: 2`, and the rule in step 4. Follow FAC-616's and CTAI-179's form.
3. **The setting.** `dispatch.max_parallel: 2` in `seldon.yaml`, its comment rewritten to say why and by which record. Change every other place in this repository that states the count, and name them in the RESULT.
4. **What may run beside what.** Start as SEL-181 did: the second slot takes work that changes no code under `seldon/` (a diagnosis, a review's reading, a release move, a record). Two tasks that both change code under `seldon/` still run one after the other. Say in the record how the dispatcher holds that, by Touches or by SEL-181's rule, whichever is in the code today.
5. **File one task held by a date premise for 2027-01-01:** read the same line after seven days and put it beside the baseline. A merge-blocked share above the baseline's is reported to him and filed; the count does not go back to one without his word.
6. RESULT in the short form: what runs beside what from now on, the baseline, and what would show it is not working.

Acceptance:
- `check: grep -q "max_parallel: 2" seldon.yaml` passes.
- `check: test -d docs/evidence/second_lane` passes.

## What not to do

- Do not write three: the dispatcher would run one.
- Do not run the whole suite, and do not change another repository's setting.
