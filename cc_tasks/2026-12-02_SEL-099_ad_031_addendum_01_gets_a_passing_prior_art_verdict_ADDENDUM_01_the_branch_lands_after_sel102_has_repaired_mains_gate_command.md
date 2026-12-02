# SEL-099 ADDENDUM 01: the branch lands after SEL-102 has repaired main's gate command, so the merge gate runs tests

**From:** factory coordinator, check-in OODA-188, 2026-12-02.

## What was found

The first session did the work: `seldon prior-art verify` passed AD-031 ADDENDUM 01 unchanged and the verdict is
recorded on the kept branch `worktree-tingly-coalescing-snail`. That session also committed `4d4d7c75` ("gate
commands prepend PYTHONPATH so SEL-094's recorder plugin loads"), a `seldon.yaml` change outside this task's Touches,
and its prior-art checks committed `record: prior-art verify ... (AD-036-R11)` lines after its full gate. So the merge
found no session pass for the tip's tree, ran main's gate command, and was red (`merge_blocked: regate_red`,
2026-12-02T13:51:47Z, Issue `cb27a78f`). Main's `seldon.yaml` still carries the bare `env PYTHONPATH=.` that drops the
gate recorder's directory, so every gate that starts pytest on main's command fails before any test runs. This is the
same red SEL-094 drew twice (factory OODA-183; DIAG-001; filings `d53f7a66` and `a3998de4`), not a red about this
branch's work.

The repair lands alone as SEL-102 (`a0d58ca3`, in progress at this filing). This task waits on SEL-102 by a `precedes`
edge, so its replay is not a second draw of the same broken gate.

## What this addendum asks

1. Premise: `git show main:seldon.yaml | grep -c 'PYTHONPATH=".${PYTHONPATH:+:$PYTHONPATH}"'` prints 2 or more (SEL-102
   has merged). If it prints 0, stop with `seldon dispatch stop` and the sentence "SEL-102 has not landed"; change
   nothing.
2. Merge the kept branch `worktree-tingly-coalescing-snail` into this session's branch. For `seldon.yaml`, take main's
   side wherever git reports a conflict, and confirm afterwards that `git diff main -- seldon.yaml` is empty: the gate
   command is SEL-102's, and `4d4d7c75` must not change it again. Change no other code, test or design note.
3. Run `python -m seldon prior-art verify --no-record docs/design/AD-031_ADDENDUM_01_recall_is_chosen_by_what_the_task_cites_and_touches_and_its_use_is_counted_from_the_log.md`
   and confirm it passes on the merged tree.
4. Append a section `## ADDENDUM 01` to this task's RESULT: the replay landed the branch after SEL-102 repaired main's
   gate command, `seldon.yaml` was left as main has it, and the verdict did not change. Commit it.
5. Run `seldon dispatch part-complete`. Commits the Stop gate's prior-art checks make after this are expected; the merge
   gate now runs main's repaired command over the tip.

If the merge gate is then red on real tests, that is a red about the branch: the task stays parked on its kept branch
(factory F-027 item 2), and the failing files are the next check-in's to read.

## What does not change

The verdict, the evidence under `docs/evidence/sel099/` and the RESULT's findings stay as the first session left them.
