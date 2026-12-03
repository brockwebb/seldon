# SEL-117: SEL-106's RESULT gets its `## For factory` section, its return is filed, and SEL-106 is completed

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-03. **Authored by:** factory OODA-210 (the coordinator's check-in), on SEL-106's block `return_unfiled (merged)` at 2026-12-03T03:21:58Z.
**Governing:** AD-036-R16 and R17 (an answer files its own return; the return closes the answered filing); SEL-052 (`HEADER_NOTHING`, "Nothing to build": the return is still written and registered, then walked to `completed` at filing); SEL-083 (`held_remedy` for `return_unfiled`: "its merge stands; file its return with `seldon cc return`, then `seldon cc complete`"); `docs/conventions/dispatched_session_protocol.md` "The return".
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.15M tokens. Basis: SEL-106 itself, the same size of edit (two comment lines) plus reading, cost 57,244 tokens; this is one RESULT section and two commands.
**Parts:** A 1.
**Network:** none
**Exclusive:** no
**Touches:** cc_tasks/2026-12-02_SEL-106_two_comments_in_dispatch_py_name_where_squiddys_disk_floor_lives_instead_of_a_stale_25_gb_RESULT.md
**Premises:**
- premise: SEL-106's RESULT is on main | check: test -f cc_tasks/2026-12-02_SEL-106_two_comments_in_dispatch_py_name_where_squiddys_disk_floor_lives_instead_of_a_stale_25_gb_RESULT.md

Glob and read every sibling `*SEL-117*ADDENDUM*.md`.

## Why

SEL-106 (task `b39a338d`) answered factory's filing `7f2f7fb3` and merged (commit `b73a5b42`): two comments in
`seldon/core/dispatch.py` now name `squiddy/disk.yaml` `floor_gb_default` (squiddy R-163) instead of a stale 25 GB.
Its RESULT has no `## For factory` section, so the dispatcher's merged finish could not write the return
(`seldon/core/returns.py`: "has no `## For factory` section with a body") and blocked the task `return_unfiled`.
The merge stands. Nothing is to be launched again: `held_remedy` says a redrive would launch merged work.

The cause sits with factory: OODA-199 wrote SEL-106's task file with an `**Answers:**` header and did not ask for the
section. That is recorded in factory OODA-210's RESULT for its own fix; it is not this task's work.

## Part A: the section, the return, the completion

1. Read SEL-106's task file and RESULT, `seldon/core/returns.py` (`consumer_section`, `HEADER_NOTHING`, the writer
   that raises `ReturnError`) and SEL-052's RESULT for the "Nothing to build" form.
2. Add to SEL-106's RESULT a section headed `## For factory`, with a body. Factory has nothing to build: the change
   is two comments in seldon, no behaviour moved, and nothing reads squiddy's floor at run time (SEL-106 RESULT,
   Part A). Say that with a `**Nothing to build:**` header and its reason, in the form `returns.py` reads. Do not
   change any other line of the RESULT. Commit it on this branch.
3. From this worktree, run `seldon cc return cc_tasks/2026-12-02_SEL-106_two_comments_in_dispatch_py_name_where_squiddys_disk_floor_lives_instead_of_a_stale_25_gb.md`.
   It writes the return into factory's `cc_tasks/`, registers it there (which commits it) and, for "Nothing to build",
   walks it to `completed`. Record its output in this task's RESULT.
4. Then run `seldon cc complete` on SEL-106's task file (not this task's), as `held_remedy` says. If it refuses
   because main's copy of the RESULT does not have the section until this branch merges, record the refusal verbatim
   in the RESULT and stop there: the next check-in completes SEL-106 after the merge. Do not redrive SEL-106 and do
   not edit `dispatch.py`.
5. Write `cc_tasks/2026-12-03_SEL-117_sel106s_result_gets_its_for_factory_section_its_return_is_filed_and_sel106_is_completed_RESULT.md`.

**Not to do:** no code change; no redrive of `b39a338d`; no edit to factory's files by hand (the return is
`seldon cc return`'s to write); no other RESULT touched.

Acceptance:
- `check: grep -q "^## For factory" cc_tasks/2026-12-02_SEL-106_two_comments_in_dispatch_py_name_where_squiddys_disk_floor_lives_instead_of_a_stale_25_gb_RESULT.md` passes.
- `check: grep -rqs "^\*\*Returns:\*\* seldon:b39a338d-09eb-4ed5-bcca-e7bd4a64b357" /Users/brock/GitHub/factory/cc_tasks` passes.
- `check: test -f cc_tasks/2026-12-03_SEL-117_sel106s_result_gets_its_for_factory_section_its_return_is_filed_and_sel106_is_completed_RESULT.md` passes.
