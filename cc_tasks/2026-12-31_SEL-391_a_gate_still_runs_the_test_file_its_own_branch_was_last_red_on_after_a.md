# SEL-391: a gate still runs the test file its own branch was last red on, after another branch's gate has passed

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-31. **Authored by:** factory OODA-682 (the coordinator's check-in; F-044, DN-003), from SEL-387R's four Stop rounds in seldon's event store and seldon's code on main `cc81110e`.
**Governing:** AD-034-R31 as amended by Amendment 62.3 (the last gate's failed files are candidates of every plan); AD-034-R56 as amended by Amendment 62.1 (they come first inside the budget); AD-034-R26 (nothing merges without a gate that passed on the tip it merges); the tdd and fixing-a-fault skills.
**Prior art:** internal: ADDENDUM 12 (R31 and its sources), ADDENDUM 62 with the Elbaum, Rothermel and Penix 2014 passages it quotes. R31's reason stands; this task corrects whose last gate it reads. No search beyond the held record was made for this file.
**Failure class:** none (no class holds last_failed_files) | seen before: first | cause: `gate_plan.last_failed_files` reads the newest gate of any change in the project, so with two lanes another branch's pass empties it, and the red file of this branch is no longer a candidate when nothing else selects it (record: seldon/core/gate_plan.py `last_failed_files`; gate_run events 0f391e78, 966b15f0 and the pass of task ad837e9b between them at 2026-12-31T01:48:05Z) | change: removes the cause | sfv: none (a deterministic rule in code)
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: seldon's own gate).
**Model:** primary
**Spend:** est. 250k tokens. A reading, not a stop. Basis: judgment: one reader, its tests, a replay and an amendment; SEL-390, a change of the same size in the same file, was filed at 300k.
**Parts:** A 1.0
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/gate_plan.py, seldon/core/gate_budget.py, tests/test_a_gate_runs_the_file_its_own_branch_was_last_red_on.py, tests/test_sel041_gate_plan.py, tests/test_sel174_the_merge_gate_runs_a_budgeted_share.py, docs/design/AD-034_ADDENDUM_72_a_branchs_own_red_stays_a_candidate_until_that_branch_has_passed_it.md, docs/decisions/register/pending/, docs/evidence/own_red_stays_a_candidate/
**Premises:**
- premise: the last failed files are read from one place | check: grep -q "def last_failed_files" seldon/core/gate_plan.py

Glob and read every sibling ADDENDUM of this file's own stem first.

## Why, in plain words

SEL-387R's Stop gate was red three times on `tests/test_moving.py`. The fourth round passed, and it had not run that file. The branch had not been repaired: its commit `94bcdd50` does not contain SEL-388's fix (`60d0be2e`). What had changed is that SEL-388's own gate passed in the other lane, and "the last gate" was then that one.

| Time (UTC, 12-31) | Whose gate | Outcome | `tests/test_moving.py` |
|---|---|---|---|
| 01:39:11 | SEL-387R, Stop round 3 | fail | ran, failed; selected as `last_failed` |
| 01:48:05 | SEL-388, Stop | pass | ran, passed |
| 01:50:46 | SEL-387R, Stop round 4 | pass | not a candidate, not run |
| 02:02:11 | SEL-387R, merge gate, on main with the repair | pass | ran, passed; selected as `main_red` |

**No harm came of it here.** The fault was main's, its closure put the file into the merge gate, and main held the repair by then.

**What could go wrong, read from the code and not seen:** when the red is the branch's own there is no closure on main. If the reach table does not connect the file to the change, both the Stop gate and the merge gate can then pass without running it, and main turns red at the next whole run.

`failed_within_wf` does not cover this. It marks files that are already candidates; it does not make one.

A throwaway script over seldon's store found 59 gates that followed a red gate of the same task and branch. In three, the gate passed without running a file its predecessor failed on: this one, one on 2026-12-07 whose file is a tool under `docs/evidence/`, and SEL-251's merge gate of 2026-12-14T04:35Z, after a full pass on main had answered both files. So it is rare: one true case. Make the count again.

## Part A: a branch's own red stays a candidate

The hypothesis: a file that failed in an earlier gate of this branch, and that no later gate of this branch has run and passed, is a candidate of the branch's next plan, whatever gates of other branches did between.

1. Read `last_failed_files`, both its callers, `gate_budget.apply` and `history`, then ADDENDA 12, 13 and 62. If one of them gives a reason this must not be done, stop, write the reason in the RESULT and change nothing.
2. Write the tests first, in `tests/test_a_gate_runs_the_file_its_own_branch_was_last_red_on.py`, and see the first fail: (a) this branch red on a file, another branch's gate passes, this branch's next plan holds the file; (b) this branch has since run and passed the file: not added; (c) this branch has since passed a gate that did not run it: still added; (d) a red of another branch, followed by a pass of a third: as today; (e) the file no longer exists in the tree: not added; (f) the branch was rebased between the two gates: still added.
3. Make the change. The files keep the place Amendment 62.1 gives a last failure: first inside the budget, and named in `owed` when left out. Do not make them run whatever they cost, and do not remove what R31 reads today.
4. Say how a branch is identified across a relaunch and a kept branch (task id, branch name, or both), and why.
5. Replay it over the stores of seldon, factory, squiddy, arnold and critical-thinking-ai, read-only: how many plans gain a file, how many test-seconds, and whether any gate that passed would have run a file it was still red on. Write the table and the tool under `docs/evidence/own_red_stays_a_candidate/`.
6. Record it as an amendment of AD-034-R31 in ADDENDUM 72, with its register record and the prior-art verdict, in the form of ADDENDUM 62. If 72 is taken when you write it, use the next free number and say so. State the prediction, where to read it, and what would refute it.
7. Run the acceptance commands and the tests your change reaches. Do not run the whole suite.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_a_gate_runs_the_file_its_own_branch_was_last_red_on.py tests/test_sel041_gate_plan.py tests/test_sel174_the_merge_gate_runs_a_budgeted_share.py -q -p no:cacheprovider` passes.
- `check: test -s docs/evidence/own_red_stays_a_candidate/replay.md` passes.

**AI use:** a Claude session wrote this task. No person has reviewed it.
