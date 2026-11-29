# REVIEW-002: seldon's code merged from 078b80d0 to fe88fb5c, reviewed by a session that did not write it

**Task:** `cc_tasks/2026-11-29_REVIEW-002_review_2864_changed_lines_of_seldon_code_merged_since_078b80d0.md`. **Record:** `findings.yaml` beside this file. **Reviewer's report, verbatim:** `reviewer_part1.md`.

## What was covered

- `git merge-base --is-ancestor fe88fb5c main` held.
- `git diff --no-renames 078b80d0 fe88fb5c` over the task's counted globs and exclusions: **2,864 changed lines in 42 files**, the task's own count. Every counted file is under `seldon/`, `scripts/` or is `seldon.yaml`, `pyproject.toml` or `models/models.lock.yaml`.
- 2,864 is under the 3,000-line group limit, so one group: `/tmp/qz_delta_b/part1.diff` (4,524 lines with context).
- One fresh general-purpose subagent got the task's prompt: the scope paragraph (this worktree only, plus `~/GitHub/CLAUDE.md` and the diff; no suite; no subagents; `path:line` citations; no `cc_tasks/`, `handoffs/` or `docs/evidence/`; governing note `CLAUDE.md`), then factory's `review_prompt_change.md` with the diff path, then `review_prompt_generic.md` verbatim. It finished all eight lenses and the removed-guard table (238k tokens, 50 tool calls, 9 min 10 s) and returned 26 lens findings.
- The worktree was at main `b7d85ee`, three commits past `fe88fb5c`. Those commits (SEL-068) change `seldon/commands/dispatch.py`, `seldon/commands/dispatch_worktree.py` and `seldon/core/stations.py`. The reviewer read the worktree at `b7d85ee`, and every location in the record is that snapshot's line, re-read there.

## Verification

Each finding's live line was read. Some were also run:
- **F-04:** `controls.refusal` was run on four Bash spellings against a stand-in root. `cat …/va*/token`, `grep -r … <parent>` and `find <parent> … -exec cat` were all not refused, while the canonical `cat` was refused.
- **F-03:** the chain was traced:
  - `review_premises` puts an unrunnable `at: launch` premise in `false` (`stations.py:1589-1600`);
  - `dispatch.py:2783-2784` files an Issue with no dedup;
  - `premise_holds` releases the task whenever `is_wait_premise` matches the statement (`dispatch_stations.py:184-189`), whatever the outcome.
- **F-08:** the only caller passing `by: merge` is the dispatcher (`dispatch_worktree.py:1862`), so this is not an authority bypass.

The 26 lens findings merged into 22:
- L3-1, L4-2 and L7-1 became F-04;
- L2-1 and L8-1 became F-05;
- L3-2 and L5-1 became F-15.

18 are CONFIRMED and 3 are PLAUSIBLE (the structural test gap, the branch-store andon and the pre-existing scan anchor), all queued. F-22 is CONFIRMED and declined `wont_fix`. None was rejected.

## Class: why nothing here is fixed by this task

The task fixes only findings that can lose data, spend without bound, or take the operator's authority. Each candidate was weighed against those three classes, and none fits.

- **F-01 (Desktop deletions) is `other`.** The tool commits a deletion the working tree already holds, and git keeps the bytes in history, so the tool destroys nothing. The gap is that governed records leave with no judge. That is an Auditability defect, and its fix is a declared deletable-paths decision.
- **F-03 (an Issue every pass) is `other`.** It grows the graph and the event store without bound, but it spends no tokens or money. A refused task launches no session.
- **F-04 (guard spellings) is `other`.** REVIEW-001 F-06 already decided this: R44 claims only "ordinary reach", and the non-band-aid fix is an OS-enforced deny (PL-018), which is a new decision.
- **F-07 and F-08 (R41 edges) do not take the operator's authority.** F-07 over-holds a task, and the operator keeps `--ungated`. F-08's `by: merge` is passed only by the dispatcher.
- **F-10 (vacuous stop-gate checks) is `other`,** as REVIEW-001 F-08, its predecessor, was.

## Dispositions

- F-01 to F-11 are queued to SEL-070 (task 1b747ec7): the dispatcher's stations and lane, Desktop deletions, the guard, and the merge's record.
- F-12 to F-21 are queued to SEL-071 (task 5e3e07ec): renames, name resolution, evidence receipts, and configuration that names one machine.
- F-22 is `wont_fix`. The top-level `review:` key is factory DN-007's contract; its coordinator generated this task from it. `seldon.yaml:436-437` already says on its face that seldon reads none of those keys. Renaming the key changes another repository's contract.

## Findings

| Id | Severity | Verdict | Class | Location | Finding | Disposition |
|----|----|----|----|----|----|----|
| F-01 | major | CONFIRMED | other | `seldon/core/desktop_commit.py:521` | commit_governed now commits the deletion of any tracked file under the Desktop roots (a gated AD note, a registered task file, a RESULT) with no judge; the addendum, register, ledger and secret checks run over present paths only, and the pre-commit hook reads --diff-filter=ACM | queued: 2026-11-29_SEL-070_launch_premise_waits_lane_slots_desktop_deletions_and_the_guards_residual_spellings_hold_what_their_rulings_say |
| F-02 | major | CONFIRMED | other | `seldon/core/stations.py:1590` | an at: launch premise whose check ran and failed waits with no timeout, Issue, streak or alarm; the Airflow reschedule-mode prior art it cites fails at a timeout | queued: 2026-11-29_SEL-070_launch_premise_waits_lane_slots_desktop_deletions_and_the_guards_residual_spellings_hold_what_their_rulings_say |
| F-03 | major | CONFIRMED | other | `seldon/core/stations.py:1636` | is_wait_premise compares only the statement, so c13 releases an at: launch premise refused as unrunnable; station (a) refuses it again and _file_premise_issue (no dedup, seldon/commands/dispatch.py:2784) files a new factual_error Issue every pass | queued: 2026-11-29_SEL-070_launch_premise_waits_lane_slots_desktop_deletions_and_the_guards_residual_spellings_hold_what_their_rulings_say |
| F-04 | major | CONFIRMED | other | `seldon/core/controls.py:204` | the session guard still passes grep -r and find rooted at a parent and a shell glob over the secrets directory (probe: all three not refused), and PLANTED_SPELLINGS tries only the spellings the guard was patched for, so limits_tried reports ok over a known gap; the root cause is a userspace denylist in place of complete mediation (PL-018) | queued: 2026-11-29_SEL-070_launch_premise_waits_lane_slots_desktop_deletions_and_the_guards_residual_spellings_hold_what_their_rulings_say |
| F-05 | major | CONFIRMED | other | `seldon/core/dispatch.py:678` | every lane task holds the same lane_decl and a lane candidate is overlap-checked against it, so two lane tasks always overlap and dispatch.coordination_lane.slots above 1 never acts | queued: 2026-11-29_SEL-070_launch_premise_waits_lane_slots_desktop_deletions_and_the_guards_residual_spellings_hold_what_their_rulings_say |
| F-06 | minor | CONFIRMED | other | `seldon/commands/dispatch_gate.py:200` | a leftover scheduled checkout with no ownership marker makes _clear raise GateConfigError, which maybe_run reports on stderr only, every pass; no event or stuck streak records it | queued: 2026-11-29_SEL-070_launch_premise_waits_lane_slots_desktop_deletions_and_the_guards_residual_spellings_hold_what_their_rulings_say |
| F-07 | minor | CONFIRMED | other | `seldon/core/completion_gate.py:58` | blocked_since_launch holds a task a person blocked that was never launched (launched_at -1), so R41 asks a full gate or --ungated for a block the dispatcher did not make | queued: 2026-11-29_SEL-070_launch_premise_waits_lane_slots_desktop_deletions_and_the_guards_residual_spellings_hold_what_their_rulings_say |
| F-08 | note | CONFIRMED | other | `seldon/core/completion_gate.py:164` | the dispatcher's by: merge completion records no completion_gate on the task and does not refuse evidence None; the chain from task to gate runs only through the finish event | queued: 2026-11-29_SEL-070_launch_premise_waits_lane_slots_desktop_deletions_and_the_guards_residual_spellings_hold_what_their_rulings_say |
| F-09 | note | PLAUSIBLE | other | `seldon/commands/dispatch_worktree.py:964` | launch_andon_stops trusts andon events read from the branch's own committed store, a second trust root for events (bounded to self-denial) | queued: 2026-11-29_SEL-070_launch_premise_waits_lane_slots_desktop_deletions_and_the_guards_residual_spellings_hold_what_their_rulings_say |
| F-10 | minor | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:1000` | evidential_check treats every passing stop-gate check as merge evidence except a presence test of the task's own RESULT; true, echo or ls of the RESULT count | queued: 2026-11-29_SEL-070_launch_premise_waits_lane_slots_desktop_deletions_and_the_guards_residual_spellings_hold_what_their_rulings_say |
| F-11 | major | PLAUSIBLE | other | `tests/` | no test covers lane slots above 1, an unrunnable launch premise across passes, rereferenced with a stem-prefix sibling, hive words that are not paths, or a refused Desktop deletion of a task file or AD note; F-01, F-03, F-05 and F-12 are invisible to the suite | queued: 2026-11-29_SEL-070_launch_premise_waits_lane_slots_desktop_deletions_and_the_guards_residual_spellings_hold_what_their_rulings_say |
| F-12 | minor | CONFIRMED | other | `seldon/core/ooda.py:495` | rereferenced replaces the old stem as a plain substring, so it also rewrites references to a sibling whose stem starts with it | queued: 2026-11-29_SEL-071_renames_name_resolution_evidence_receipts_and_configuration_that_names_one_machine_the_smaller_review_002_findings |
| F-13 | minor | CONFIRMED | other | `seldon/core/hive.py:78` | resolve_command resolves every word holding / against the base, so a URL or a key=a/b argument is rewritten as a path | queued: 2026-11-29_SEL-071_renames_name_resolution_evidence_receipts_and_configuration_that_names_one_machine_the_smaller_review_002_findings |
| F-14 | minor | CONFIRMED | other | `seldon/core/graph.py:409` | find_any_artifact_by_name now excludes superseded and withdrawn artifacts for every caller; paper sync, seldon paper and issue lookup were not given include_superseded and now report not found for a retired artifact | queued: 2026-11-29_SEL-071_renames_name_resolution_evidence_receipts_and_configuration_that_names_one_machine_the_smaller_review_002_findings |
| F-15 | minor | CONFIRMED | other | `seldon/commands/result.py:422` | result verify --evidence accepts an absolute or ../ path and stores only the path, with no content hash, so the receipt can name a file outside the repository or one edited since | queued: 2026-11-29_SEL-071_renames_name_resolution_evidence_receipts_and_configuration_that_names_one_machine_the_smaller_review_002_findings |
| F-16 | minor | CONFIRMED | other | `seldon/core/events.py:205` | the pass-scope cache copies payloads one level deep; nested lists are shared with the cache, so a caller's mutation changes later reads in the pass | queued: 2026-11-29_SEL-071_renames_name_resolution_evidence_receipts_and_configuration_that_names_one_machine_the_smaller_review_002_findings |
| F-17 | minor | CONFIRMED | other | `seldon.yaml:428` | the project premise and reference_class.command (seldon.yaml:629, seldon/core/reference_class.py:7) name /opt/anaconda3 and /Users/brock paths, added by the same delta that removed one machine's paths from dispatch.hive | queued: 2026-11-29_SEL-071_renames_name_resolution_evidence_receipts_and_configuration_that_names_one_machine_the_smaller_review_002_findings |
| F-18 | minor | CONFIRMED | other | `README.md:34` | the README says the Neo4j tests fail when .env is sourced, CLAUDE.md says they are silently skipped, and neither lists the tests that need sibling checkouts | queued: 2026-11-29_SEL-071_renames_name_resolution_evidence_receipts_and_configuration_that_names_one_machine_the_smaller_review_002_findings |
| F-19 | note | CONFIRMED | other | `pyproject.toml:27` | the comment says the floors are the measured 3.8 and 3.16; the floors are pytest-xdist>=3.0 and pytest-randomly>=3.12 | queued: 2026-11-29_SEL-071_renames_name_resolution_evidence_receipts_and_configuration_that_names_one_machine_the_smaller_review_002_findings |
| F-20 | note | CONFIRMED | other | `seldon/commands/dispatch.py:239` | evaluate_queue takes a view parameter it deletes, while its docstring says a trace reader sees it | queued: 2026-11-29_SEL-071_renames_name_resolution_evidence_receipts_and_configuration_that_names_one_machine_the_smaller_review_002_findings |
| F-21 | note | PLAUSIBLE | other | `seldon.yaml:464` | desktop_commit.scan.command is resolved against the working directory, not WT.anchor as reference_class and hive now are, so in a worktree it names a path that does not exist (pre-existing) | queued: 2026-11-29_SEL-071_renames_name_resolution_evidence_receipts_and_configuration_that_names_one_machine_the_smaller_review_002_findings |
| F-22 | note | CONFIRMED | other | `seldon.yaml:438` | the top-level review: key is factory's review seat while seldon go reads review.document_type from the same key, so review.enabled: true reads as if seldon's audit were on | wont_fix: The key is factory DN-007's declared contract (factory's coordinator reads seldon.yaml's review: block to file REVIEW tasks; this task was generated from it), and seldon.yaml:436-437 already says on its face that seldon reads none of these five keys and that seldon go's audit section prints Not configured. Renaming it changes factory's contract, which this task may not touch. Recorded in review.md. |
