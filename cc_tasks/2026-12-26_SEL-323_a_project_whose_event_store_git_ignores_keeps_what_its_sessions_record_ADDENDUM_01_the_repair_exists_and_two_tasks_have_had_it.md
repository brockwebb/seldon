# SEL-323 ADDENDUM 01: the repair of step 5 exists already, and two of arnold's tasks have had it

**Date:** 2026-12-26. **Written by:** factory OODA-614 (the coordinator's check-in). It amends Part A step 5 and adds to "What was read". Every other step stands.

## Step 5 as amended

`seldon artifact adopt` (SEL-236; `seldon/core/adopt_node.py`) already appends the missing `artifact_created` for a live node, with its id, type, state, properties and links, marks each line `adopted`, and has `--dry-run`. Do not build a second repair. What is missing is only the list: which tasks have events and no creation event. Build that listing, have it print the full ids `seldon artifact adopt` takes, and use `adopt` for the writing. If `adopt` cannot serve a case, say which, and extend `adopt`.

Count every task with an event and no creation event, not only launched ones. At 2026-12-26 about 15:59 UTC, 35 of arnold's tasks were in that state, among them tasks that never launched: `8cab2f69` and `ea90fee0` (waiting for a date), and `5daadddb`, `62f92ccb` and `8626e6e2` (blocked until 2027-01-07).

## What was done to arnold's store since this task was filed

At about 16:02 UTC OODA-614 ran `seldon artifact adopt` for `8cab2f69-4601-4f84-aabd-ba6aa084a5ba` and `ea90fee0-c739-4c09-aa54-181b6f339c64` only: 22 lines, 2 of them creations. Neither had launched, so the count of launched tasks with no creation event is unchanged. The rest are left for this task's evidence and for the commands its RESULT gives.

## What the loss cost

factory's age watch reads the event store. It did not hold those two tasks, so it could not see that each waits for a date (2027-01-02 and 2027-01-07), and raised arnold's resting queue to a check-in as two idle slots.
