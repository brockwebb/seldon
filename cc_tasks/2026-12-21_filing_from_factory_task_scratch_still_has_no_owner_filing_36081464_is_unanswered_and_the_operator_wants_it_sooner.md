# Filing from factory: task scratch still has no owner, filing 36081464 is unanswered after 16 days, and the operator wants it sooner

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-21. **Author:** Desktop thread FCT-33 (the factory coordinator), from factory DIAG-035's RESULT and the operator's note of 21:21 EST.

## What factory saw

1. **The earlier filing has had no answer.** Filing `36081464` (`cc_tasks/2026-12-05_filing_from_factory_a_dispatched_session_s_copies_in_the_temporary_fol.md`) reported that a dispatched session's copies in the temporary folders outlive its task and no sweep reads them. Its only event is `artifact_created`, 2026-12-05T02:31.
2. **It happened again.** On 2026-12-21 the volume fell to 2.1 GB free. Factory DIAG-035 measured it (factory `cc_tasks/2026-12-21_DIAG-035_what_is_using_and_releasing_the_macs_disk_by_the_gigabyte_and_why_task_scratch_is_left_behind_diagnosed_read_only_RESULT.md`; `docs/evidence/diag035/diagnosis.md` sections 4 and 5). Finished tasks' entries in `/private/tmp` and `$TMPDIR` were still there, among them `/private/tmp/sel267` (2.73 GB, SEL-267 merged 12-18), `/private/tmp/sel268_clone` (2.82 GB, SEL-268 merged 12-20) and `$TMPDIR/sq241_rec` (1.95 GB).
3. **Two cases the worktree sweeps do not read.** Four trees (three in factory, one in squiddy) carry a `dispatch_worktree_named` record and no finish record, so neither sweep reads them (the same evidence, section 4).
4. **The operator's priority.** His note of 2026-12-21 21:21 EST (factory `docs/2026-12-21_operator_note_scratch_cleanup_is_wanted_sooner_hb266_is_upkeep_and_arnold_is_nursed_until_factory_takes_it_over.md`, item 2): leftover scratch is a cleanup function the system lacks, and it is wanted sooner than later.

## What factory has done on its own side

FAC-527 (factory): its task standard and review template name and remove a copy made outside the worktree, its tests stop keeping failed tests' copied trees, and the scratch DIAG-035 listed as safe is removed once.

## What factory wants to know back

- Whether seldon takes up `36081464` now, and under which task.
- Whether a tree with no finish record is something seldon's sweep will read.
