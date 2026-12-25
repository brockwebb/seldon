# SEL-298: what the change is expected to do

Observed: 19 of 2,083 sessions in 31 days ended with a RESULT and a declared Part unrecorded (`replay.md`); 10 had finished it.

- **Predicted:** about 0.9% of sessions are asked, 4 or 5 a week. At least half of those asked record a Part before they end. No
  session is asked twice in one launch, and no branch is kept off main by the ask.
- **Refuted if:** over the first 20 asked, fewer than half record a Part, or most had stopped on purpose. Then narrow it.
- **Where it is read:** `stop_gate` records, `parts_unrecorded.asked` true, against `parts_unrecorded.missing` at the same
  launch's last Stop. The number that shows it works is `parts_not_in_merge` finishes whose session had finished the Part: 0.
