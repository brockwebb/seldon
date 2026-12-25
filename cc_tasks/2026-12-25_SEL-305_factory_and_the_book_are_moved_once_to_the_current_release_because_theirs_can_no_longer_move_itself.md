# SEL-305: factory and the book are moved once to the current release, because theirs can no longer move itself

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-25. **Authored by:** Desktop thread FCT-40, from seldon's code at `0c288196`, the two event stores and the dispatch logs.
**Governing:** AD-037-R34 (a consumer moves to a release only by its own trial) as amended by AD-034-R72 (SEL-294).
**Prior art:** internal: SEL-294 already removed the cause in the code. Nothing is designed here.
**Failure class:** none (no class holds a release trial that never starts) | seen before: first | cause: at `0c288196` the release trial is called only by the one-lane pass, and factory and critical-thinking-ai went to two lanes on 2026-12-25, so neither has asked for a trial since (record: seldon `0c288196:seldon/commands/dispatch.py:2685`, and no call in `dispatch_worktree.py` `pass_parallel`) | change: removes the cause | sfv: unclassed
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: releases).
**Model:** primary
**Spend:** est. 0.2M tokens. A reading, not a stop. Basis: an assumption, two trials run by existing code and one page of evidence.
**Parts:** A 1.0.
**Network:** none
**Exclusive:** no
**Touches:** docs/evidence/release_move/
**Premises:**
- premise: the session guard of SEL-302 is on main, so one move carries it | check: grep -q pkill seldon/core/controls.py | at: launch

Glob and read every sibling ADDENDUM of this file's own stem first. Follow the fixing-a-fault skill.

## Why, in plain words

Factory and the book run an older copy of seldon, from 2026-12-24 09:01 EST. A project moves to a newer copy by trying it on its own tests first. In that older copy, only the one-lane pass starts the try.
Both projects went to two lanes in the night, so the try never starts, and the newer copy that repairs this cannot reach them. Their last tries were at 00:43 and 00:54 UTC on 2026-12-25. The 06:00 and 12:00 UTC times
passed with none. Until they move, every seldon fix since then, the one that limits `pkill` among them, does nothing for the two projects that run the most sessions.

## Part A: move them once, by the trial

1. Confirm the cause: read `_pass` and `pass_parallel` at `0c288196`, and the two stores for `release_trial` events since 2026-12-25T01:00Z. If a trial has run since this was written, say so and do only what is left.
2. For each of the two, from the current release and with that release's own code, run the trial it owes (`seldon.commands.release.trial_if_due`, as `dispatch_main_run` calls it). A pass moves the link.
   Do not move a link by hand, and do not skip the tests. Run one after the other.
3. If one fails, leave that project where it is, write down which test files failed, and file one task in the repository that owns the fault.
4. Read one later pass of each project's log: which release it ran under, and that it asks for main's run and the trial with two lanes open. Write it to `docs/evidence/release_move/README.md`.
5. Name in the RESULT every other registered project whose pinned release has the same gap and more than one lane.

Acceptance:
- `check: test -s docs/evidence/release_move/README.md` passes.
