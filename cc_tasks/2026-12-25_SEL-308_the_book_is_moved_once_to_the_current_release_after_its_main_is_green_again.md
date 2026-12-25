# SEL-308: the book is moved once to the current release, after its main is green again

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-25. **Authored by:** SEL-305, whose trial of the book failed on the book's own main.
**After:** critical-thinking-ai:d16804a8
**Governing:** AD-037-R34 (a consumer moves to a release only by its own trial) as amended by AD-034-R72 (SEL-294).
**Prior art:** internal: SEL-305 ran this same trial for factory and for the book, with `docs/evidence/release_move/run.sh`. Nothing is designed here.
**Failure class:** none (no class holds a release trial that never starts) | seen before: 1 (SEL-305) | cause: the book is pinned to `0c288196`, whose two-lane pass never starts a release trial, and the one SEL-305 ran by hand failed on three tests the book's own main was red on (record: seldon:docs/evidence/release_move/README.md) | change: removes the cause | sfv: unclassed
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: releases).
**Model:** primary
**Spend:** est. 0.1M tokens. A reading, not a stop. Basis: an assumption, one trial run by a script that exists.
**Parts:** A 1.0.
**Network:** none
**Exclusive:** no
**Touches:** docs/evidence/release_move/
**Premises:**
- premise: the script SEL-305 ran is on main | check: test -s docs/evidence/release_move/run.sh | at: launch

Glob and read every sibling ADDENDUM of this file's own stem first.

## Why, in plain words

Factory moved on 2026-12-25. The book did not: its own main had three failing tests, which CTAI-193 repairs. The copy of seldon the book runs cannot start the try by itself with two lanes open, so somebody has to start it once more.

## Part A: the one trial

1. Read `docs/evidence/release_move/README.md`. If the book's link is already on a release that holds `f2ded638`, write that down and stop: it moves itself from there.
2. The trial runs once for each stated time (00:00, 06:00, 12:00 and 18:00 UTC). If the present one already has a `release_trial` record in the book's store, wait for the next only if it is under an hour away; otherwise say so in the RESULT.
3. Run `bash docs/evidence/release_move/run.sh /Users/brock/GitHub/critical-thinking-ai`, detached, and poll it to its `EXIT=` line. A pass moves the link. Do not move a link by hand, and do not skip the tests.
4. If it fails, write down which test files failed, and file one task in the repository that owns the fault.
5. Read one later pass of the book's log: the release it ran under, and what `main's run` line it printed. Add both to the README.

Acceptance:
- `check: grep -q SEL-308 docs/evidence/release_move/README.md` passes.
