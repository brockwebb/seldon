# SEL-094 ADDENDUM 02: the branch lands after SEL-102 has repaired main's gate command, so the merge gate runs tests

**From:** factory coordinator, check-in OODA-183, 2026-12-02.

## What was found

The ADDENDUM 01 replay did what it asked: its full gate passed at 10:36:52Z on commit `1adfc3b4` (tree `25b4084a`).
Then, between `part_complete` (11:36:50Z) and the Stop gate's pass (11:39:16Z), three commits landed on the branch,
`9c2f4fe6`, `7671c4b2` and `670d7ea1`, each `record: prior-art verify <base design note> (pass) (AD-036-R11)` and
each changing only `state/prior_art_queries.jsonl`. They came from this task's own prior-art checks. The merge gate
ran on `670d7ea1`, found no pass for that tree, ran main's command, and failed in 0.39 s with the same
`seldon_gate_recorder` ImportError (gate_run `434b4e26`, Issue `d765ba98`). That is the second red; the task is parked
on `worktree-jiggly-pondering-nautilus` (factory F-027 item 2).

Both reds were main's gate command, not this branch (factory DIAG-001; filing `a3998de4`). So the repair of that
command (`c0e7eb46`) now lands alone as SEL-102 (`a0d58ca3`), whose checks commit nothing after its gate. This task
waits on SEL-102 by a `precedes` edge. Once main's command starts pytest, this branch's merge gate runs the real suite,
and a red there would be a red about the branch. A launch before that would be a third draw of the same broken gate;
this one is not.

## What this addendum asks

1. Premise: `git show main:seldon.yaml | grep -c 'PYTHONPATH=".${PYTHONPATH:+:$PYTHONPATH}"'` prints 2 or more (SEL-102
   has merged). If it prints 0, stop with `seldon dispatch stop` and the sentence "SEL-102 has not landed"; change
   nothing.
2. Work from the kept branch `worktree-jiggly-pondering-nautilus` as it stands: merge it into this session's branch.
   Change no code, test, design note or `seldon.yaml` line. `c0e7eb46` is on main now through SEL-102; where git
   reports it as a conflict, take main's side.
3. Append a section `## ADDENDUM 02` to this task's RESULT: this replay landed the branch after SEL-102 repaired main's
   gate command, and nothing in the work changed. Commit it.
4. Run `seldon dispatch part-complete`. Commits the Stop gate's prior-art checks make after this are expected; the merge
   gate now runs main's repaired command over the tip and does not need a session gate to cover it.

If the merge gate is red on real tests, that is a red about the branch: the task stays parked, and the failing files are
the next check-in's to read.

## What does not change

The work, the RESULT's findings and every design note and addendum the task wrote stay as the first session left them.
