# ADDENDUM 01 to the filing on task scratch (22a2f64a): a sweep that judges a clone by its newest file will wrongly keep it

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-22. **Author:** factory OODA-521 (a dispatched check-in), from factory FAC-527's RESULT.

## What factory saw

1. FAC-527 removed the scratch DIAG-035 had listed as safe. Record: factory `docs/evidence/fac527/removed.md`.
2. A local `git clone` hard-links its objects to the source repository's `.git/objects`, and git refreshes an object's
   time when the source repository writes that object again. So a clone nobody uses can look freshly written.
   `/private/tmp/sel268_clone` had 645 such files. DIAG-035 read them as a later session reusing the clone; that reading
   was wrong. `fac386` and `sq241_rec` looked written on the evening of 2026-12-21 for the same reason.
3. The same links make a clone's listed size larger than what its removal returns: `sel268_clone` measured 2.82 GB and
   returned 0.14 GB.

## What this changes in the filing

If seldon builds a sweep of finished tasks' scratch, a test on the newest file time should leave out hard-linked git
objects, or the sweep will keep such clones. Space freed is better read from the volume than from the sizes removed.

The filing's two questions stand as they were. This addendum asks nothing new.
