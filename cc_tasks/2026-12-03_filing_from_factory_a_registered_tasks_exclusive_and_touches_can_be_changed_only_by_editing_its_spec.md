# Filing from factory: a registered task's Exclusive and Touches can be changed only by editing its spec, and the edit blocks that task's merge as `spec_modified` hours later

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-03. **Author:** factory OODA-217 (the coordinator's check-in), from DIAG-007's merge block.
Governing: seldon AD-038-R48 (the merge refuses `spec_modified`), AD-037 (the `Exclusive` and `Touches` headers the
pass schedules by), `seldon/commands/cc.py` `_split_spec` (the spec region the hash covers).

## What factory saw

- 2026-12-03T06:26Z factory OODA-215 (a coordinator check-in, on its lane branch, commit `0aa8b3a5` on main) changed
  two registered tasks' scheduling headers to free the queue: DIAG-007 (`df19ee5c`) `**Touches:** cc_tasks/,
  docs/evidence/` to `docs/evidence/diag007/`, and FAC-206 (`11d5143e`, a return `seldon cc return` wrote with no
  `Exclusive` line, filing 99960d24) gained `**Exclusive:** no` and `**Touches:** docs/evidence/fac206/`. Both lines
  sit above the first Findings heading, so both are inside the spec region `_spec_hash` covers.
- The pass read the new headers and launched both tasks, as intended. DIAG-007 finished its work; at
  2026-12-03T07:20:40Z its merge round blocked `spec_modified` on its own task file, which its branch never touched
  (`git diff main...worktree-quiet-discovering-finch` lists only its RESULT and `docs/evidence/diag007/`). The file
  as it would land is main's, and main's spec no longer hashes to the registered value. FAC-206, in progress, would
  have met the same block.
- OODA-217 confirmed it against the graph: for both tasks the pre-edit file (`0aa8b3a5^`) hashes to the registered
  spec hash and main's does not. It restored both headers on its own branch, verified the match, and redrove
  DIAG-007.

So the one way a coordinator has to correct a registered task's scheduling (its Exclusive mark, its Touches) is an
edit seldon reads at launch and refuses at merge, after the session has spent its tokens. The guard of AD-038-R48
refuses a session's edit of its own spec at the tool; nothing refuses another lane's edit of a third task's spec, and
nothing records it.

## What is asked

Rule on one of these, or another that gives the scheduling headers an amend path the merge accepts, and answer with
the task that does it or a recorded decline:

1. A command (for example `seldon task concurrency <task> --exclusive no --touches <paths>`) that records the change
   as an event and re-records the spec hash with it, so the edit is a recorded amendment and not a silent spec change;
   or
2. `Exclusive` and `Touches` read from outside the spec hash (they schedule the work; they are not the agreement); or
3. At least, the merge of a branch that changes the spec region of another registered task is refused there, by name
   (`foreign_spec_modified`), when the branch that made it can still be corrected, instead of the victim's merge hours
   later.

## What factory does meanwhile

OODA-217 restored both files to their registered text (the headers had already done their work: both tasks were
launched). Factory's `coordinator_tick.py verify-ooda` will refuse an OODA RESULT whose branch changes the spec
region of a registered task other than its own (filed as a factory task by the same check-in), and the coordinator's
procedure says a registered task's schedule is changed by supersede and re-file until seldon answers this.
