22 findings (0 blocker, 6 major, 10 minor, 6 note): 0 fixed, 21 queued (to 2 follow-up tasks), 1 declined (wont_fix).

# RESULT: REVIEW-002, a review of seldon's code merged from 078b80d0 to fe88fb5c by a session that did not write it

Recall used: none. None of the eight hits changed the approach. The task fixed the method, the harness is factory's, and REVIEW-001's RESULT (not a recall hit) was the precedent this run followed.

## Coverage

- `git merge-base --is-ancestor fe88fb5c main` held.
- `git diff --no-renames 078b80d0 fe88fb5c`, over the task's counted globs and exclusions, came to **2,864 changed lines in 42 files**, the task's own count.
- That is under the 3,000-line limit, so the diff went out as one group: `/tmp/qz_delta_b/part1.diff`.
- One fresh general-purpose subagent ran with the task's prompt: the scope paragraph, then `review_prompt_change.md` with the diff path, then `review_prompt_generic.md` verbatim. It finished all eight lenses and the removed-guard table, using 238k tokens and 50 tool calls in 9 min 10 s. Its report is kept verbatim in `docs/reviews/2026-11-29_REVIEW-002_review_2864_changed_lines_of_seldon_code_merged_since_078b80d0/reviewer_part1.md`.
- The worktree stood at main `b7d85ee`, three SEL-068 commits past `fe88fb5c` (`dispatch.py`, `dispatch_worktree.py`, `stations.py`). Every location in the record is that snapshot's line, re-read there.
- The reviewer's 26 lens findings merged into 22: three groups of duplicates were combined, and each merged row names all its sources.
  - 18 are CONFIRMED by reading or running. Two were checked by running:
    - **F-04:** a probe of `controls.refusal`. `grep -r` and `find` from a parent, and a shell glob over the secrets directory, are not refused.
    - **F-03:** a trace of the c13 release, then a station (a) refusal, then a new Issue each pass.
  - 3 are PLAUSIBLE.
  - 1 is CONFIRMED and declined.
  - None was rejected.
- `review.md` holds the coverage, the merges and the class grounding. `findings.yaml` is the record. `review_findings.py check`: "22 finding(s); 21 queued, 1 wont_fix: OK".

## Fixes

None. No finding is of a class this task may fix. Each call was made on the grounding and is recorded in `review.md`:
- **F-01: Desktop deletions committed with no judge.** The tool commits a deletion the working tree already holds, and git keeps the bytes, so nothing is lost. It is an Auditability defect whose fix is a declared deletable-paths decision.
- **F-03: an Issue filed every pass.** The graph and event store grow without bound, but no tokens or money are spent, because a refused task launches nothing.
- **F-04: residual guard spellings.** REVIEW-001 F-06 already classed these `other`: R44 claims only "ordinary reach", and the real fix is PL-018's OS-enforced deny, which is a new decision.
- **F-07 and F-08: R41 edges.** These take no authority from the operator. F-07 over-holds a task, and `--ungated` remains. F-08's `by: merge` is passed only by the dispatcher (`dispatch_worktree.py:1862`).
- **F-10: vacuous stop-gate checks.** Classed `other`, as its predecessor REVIEW-001 F-08 was.

## Follow-up tasks (2, both `After` this task, each with `**Found in:**` its first finding)

- **`cc_tasks/2026-11-29_SEL-070_launch_premise_waits_lane_slots_desktop_deletions_and_the_guards_residual_spellings_hold_what_their_rulings_say.md`** (task 1b747ec7) takes F-01 to F-11:
  - F-01: Desktop deletions of governed records;
  - F-02: a launch-premise wait with no timeout;
  - F-03: an unrunnable launch premise filing an Issue every pass;
  - F-04: the guard's residual spellings and tautological controls;
  - F-05: lane `slots > 1` never acting;
  - F-06: the scheduled gate refusing silently on an unmarked checkout;
  - F-07: R41 holding a person's block;
  - F-08: the merge completion recording no evidence;
  - F-09: branch-store andons;
  - F-10: the evidential-check default;
  - F-11: the tests that would catch these.
- **`cc_tasks/2026-11-29_SEL-071_renames_name_resolution_evidence_receipts_and_configuration_that_names_one_machine_the_smaller_review_002_findings.md`** (task 5e3e07ec) takes F-12 to F-21:
  - F-12: substring stem renames;
  - F-13: hive rewriting non-path words;
  - F-14: retired artifacts hidden from paper and issue lookup;
  - F-15: evidence path outside the repo, with no hash;
  - F-16: a shallow cache copy;
  - F-17: new machine paths in the premise and `reference_class`;
  - F-18: README and CLAUDE.md disagreeing;
  - F-19: pyproject floors that disagree with their comment;
  - F-20: the dead `view` parameter;
  - F-21: the scan command not anchored at the primary.

## Declined

- **F-22 (note), `wont_fix`.** The top-level `review:` key in `seldon.yaml` is factory DN-007's contract: factory's coordinator generated this task from it. `seldon.yaml:436-437` already says on its face that seldon reads none of those keys. Renaming it would change another repository's contract, which this task may not touch.

## Issues and orphans

`review_findings.py issues` created 22 `review_finding` Issues, with 0 failed. The checkpoint is `issues.jsonl` beside the record. Each queued Issue carries `REMEDIATED_BY` its follow-up. The Part B re-run reported "0 created, 0 failed, 22 already done of 22".

`review_findings.py orphans` lists **21 of 22**: F-01 to F-21, each "fix task not completed (proposed); no VERIFIED_BY test". They clear when SEL-070 and SEL-071 complete with their tests. F-22 is not an orphan.

## Suite

The project's gate command (`python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -n 6`) ran on this branch after the Part A commit. Result: **1 failed, 3,924 passed, 8 skipped in 4,370.93 s**.

The one failure is `tests/test_dispatch_parallel.py::test_union_merge_of_two_event_appends_is_valid`: task `a` ended `blocked`, not `completed`. Run alone it failed once and then passed once (61 s). This is the flake REVIEW-001 and SEL-068 recorded, including on main. This task changed no code: only the review record, two task files, its RESULT and the event store. Nothing on the test's path changed.

## Stop gate

The stop gate's scoped Part gate (`documents, event_store, task_records`) ran in round 1. Result: 1 failed, 685 passed, 1 skipped in 1,235 s. The one failure was the same test, `test_union_merge_of_two_event_appends_is_valid`.

This task may not fix that test. It may change code only for the three fixable classes, and this test falls outside them. Its flakiness is already recorded on main (SEL-068), and it passed once when run alone on this branch.

Round 2 failed the same way, on the same test: 1 failed, 679 passed, 1 skipped in 1,309 s. Under the gate's load this test fails on every run, so this session cannot turn the gate green; fixing it belongs to SEL-068's flake, not to this review. Rounds 3 and 4 failed the same way: 1 failed, 679 passed, 1 skipped. The failure message from the suite run names the cause: `MERGE BLOCKED 71eab441 (main_kept_moving)`. That is a timing race between the test's two stub sessions merging into the test's own temporary repository, the shape SEL-049 recorded for this test (main kept moving). It reads nothing this branch changed. The branch is left for the gate to run again: a green run merges it. If a later round repeats this output, the gate releases the session as `no_progress` and does not merge the branch. In that case the operator's recipe, run in the primary checkout's shell, is:
1. Rerun the gate.
2. Once it passes, let the dispatcher redrive the merge.

## Departures from the letter

- **The follow-ups were filed before the Issues were created**, so each Issue was created once with its final disposition. This is REVIEW-001's recorded reason: the checker's key hashes the whole row, so a later re-disposition would make a second Issue for the same finding. The Part B re-run of `issues` therefore had nothing to do.
- **Part B ran no red-then-green cycle**, because no finding is of a fixable class.
- **Spend:** the Part A boundary recorded 361,904 tokens against the 0.5 share of a 1.4M estimate. The reviewer took 238k of that. At the Part B boundary the total was 372,402 tokens against the 1.4M estimate (wall 5,892 s, most of it the 73-minute suite).
