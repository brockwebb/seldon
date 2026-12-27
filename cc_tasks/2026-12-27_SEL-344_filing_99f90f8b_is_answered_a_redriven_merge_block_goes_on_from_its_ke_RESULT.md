# RESULT: SEL-344, a redriven merge block goes on from its kept branch

**Date:** 2026-12-27. **Outcome:** done, Part A. **Answers:** seldon:99f90f8b

A task whose merge was blocked no longer starts over when it is redriven. If nothing new was asked and a new gate can answer the block, the
next pass merges the kept branch and no session starts. Otherwise the session goes on in the kept tree, told why the merge was blocked.

**One finding to know about:** all 24 relaunches had an addendum, so none of them would have skipped its session. The sessions are saved only when
the check-in stops writing an addendum that asks for nothing but the landing. The section for factory says so.

Recall used: seldon:AD-038-R2, seldon:AD-034-R10, seldon:AD-034-R42, seldon:2026-12-23_SEL-287_filing_0a2d2765_is_answered_a_late_addendum_is_said_to_be_late_and_a_finish_names_what_its_session_was_not_given_RESULT, seldon:2026-11-16_SEL-040_a_session_lost_to_the_network_is_resumed_not_blocked_an_addendum_files_in_one_call_and_a_premise_can_wait_for_launch_RESULT, seldon:LESSON-004

**Failure class:** none (kind:merge_blocked:regate_red counts the red gates, not the fresh relaunch after one) | seen before: first | cause: `resume_plan` returned a plan only when the newest finish was `interrupted`, so a redriven merge block launched with no worktree named (record: docs/evidence/redrive_goes_on_from_the_kept_branch/prediction.md) | change: removes the cause | sfv: unclassed

## The rule

| When a merge block is redriven | What happens |
|---|---|
| No unread addendum, and a new gate can answer the block | The task stays `blocked`; the next pass rebases, gates and merges the kept branch |
| An unread addendum, a conflict, a red of the branch's own, or a reason not on the list | A session goes on in the kept tree |
| The kept tree is gone, or is not on its branch | A new tree, and the launch record's `not_resumed` says why |

- **A new gate can answer:** a red classed `main`, `unshared`, `flake` or `unclassed`; `ungated` once the project declares a gate; and rounds
  that ended because main or the primary moved, or the gate lacked a tool.
- **Unread** means an addendum on main that the last session was not given (SEL-287's reading). It is read again just before the merge.
- **A person can name the route:** `seldon dispatch redrive <task> --regate` for a cause fixed elsewhere, refused while an addendum is
  unread; `--fresh` for a new tree.
- **What a merge needs is unchanged.** After a red, the branch merges only on a gate that round ran. Red again blocks as before.

It is recorded as AD-034 ADDENDUM 64, which amends AD-034-R23 and AD-038-R2. The task named R21 for the relaunch; the ruling that says it is R23.

## Predicted and actual

The replay asked the new code about copies of the records. It ran no gate.

| | Predicted | Actual |
|---|---|---|
| As filed: merged with no session / in the kept tree / in a new tree | 0 / 24 / 0 | 0 / 24 / 0 |
| Had no addendum been written: merge path / session | 13 / 11 | 13 / 11 |
| Of those 13, apply to main and needed no change | 3 to 5 | 4 |

- The 24 relaunches spent 1,911,723 tokens. The four that only landed finished work spent 307,844. Two more, 134,385, were blocked by the
  gate's own interpreter, which `--regate` now answers.
- What a session saves by starting in its kept tree is not measured.

## What a resumed tree means for the parts that read a finish

- **Parts:** those recorded before count at the merge, since the branch is the same. The session is asked to record them again so their checks run.
- **Stop gate:** reads the new launch only, as before.
- **Tokens:** the finished session's are not carried toward the cap. They were not before either.
- **Sweep:** never takes a `blocked` task's tree. A redriven task's goes only when its branch holds nothing main lacks.
- **A finish the pass makes** repeats the session's `spend`, as R42's re-gate already does. Count tokens by launch, not by finish.

## The reading that shows the fix held

Relaunches of a merge block that start in a new tree while the kept one is on disk: 24 of 24 before, expected 0 after the release, `--fresh`
aside. `docs/evidence/redrive_goes_on_from_the_kept_branch/tools/count.py` prints it.

## For factory

**Title:** a merge block is redriven without an addendum unless the session has something to do
**Edit needed:** the check-in's text on merge blocks asks for an addendum every time, and the tick does not know a redriven task that stays `blocked`
**Touches:** docs/coordinator/sections_3_to_5.md, templates/ooda_task.md, scripts/coordinator_tick.py, tests/

The filing's three asks: (1) a redrive with nothing new to do re-gates and merges the kept branch, no session; (2) with an addendum the session goes on in
the kept tree; (3) the rule is read from the block's reason, and `--regate` or `--fresh` overrides it (AD-034 ADDENDUM 64).

Do this once the release that holds SEL-344 is `current` in the repositories the check-in redrives:

1. In `docs/coordinator/sections_3_to_5.md`, the line "Finished work on a kept branch lands by replay: ... an addendum plus
   `seldon_dispatch_redrive` for a merge block" should say: for a merge block, `seldon_dispatch_redrive` alone. Write an addendum only when the
   session must change something: a fix, a conflict to settle, a line the branch lacks. Never write one that only says to bring the commits over;
   it starts a session that has nothing to do.
2. Such an addendum no longer needs steps for finding or cherry-picking the kept commits. The session starts on them. For a conflict, say
   `git rebase main` and how to settle it.
3. When the red was the branch's by class but its cause was fixed elsewhere, use `seldon dispatch redrive <task> --regate`. The MCP tool has no flag.
4. In `scripts/coordinator_tick.py`, `merge_block_words` says "replay it" for a reason other than a red gate or `ungated`. That should become
   "redrive it", with an addendum only for a conflict that needs one said. `templates/ooda_task.md` should agree.
5. A redrive that starts no session leaves the task `blocked` until the next pass. Its `dispatch_redrive` has `route: merge`. The tick and the
   age watch should read that as acted on until a `dispatch_finished` follows it, and not raise the block again.

What stands: F-027 item 2 (red twice is a park), and naming what changed since the red before redriving one.

## Tests

- `tests/test_a_redriven_merge_block_goes_on_from_its_kept_branch.py`: 32 cases, 12 of them through the dispatcher. The 27 written
  first all failed before the change (`red.txt`); five were added while building.
- The files that touch redrives, resumes, passes and merges: 789 passed, 1 failed. The failure was this change's doing.
  `test_the_holders_redrive_goes_first_among_launches` redrove a red block with nothing new to do and expected a launch; there is none now. Its
  task now has an addendum, so it still checks launch order, and it passes.
- The whole suite was not run; the merge gate selects the rest.

**Files outside Touches:** `tests/test_sel098_kept_hold.py` (above), `seldon/mcp_server.py` (the redrive tool's reply), `docs/conventions/dispatched_session_protocol.md` (the rule, in
plain words), and `state/` prior-art records the searches wrote.
