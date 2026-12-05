# REVIEW-015: review 673 changed lines of seldon's code merged since 25072c8c, by a session that did not write it

**Status:** proposed
**Author:** scripts/coordinator_tick.py (FAC-63; F-048; factory DN-007), 2026-12-05T12:18:34Z, because 705 changed lines of code since the last review (review.min_changed_lines 400). Generated from factory's templates/review_task.md; no model wrote this file.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** none
**Governing:** factory's design note (`/Users/brock/GitHub/factory/docs/design/2026-11-27_DN-007_new_code_is_reviewed_by_a_session_that_did_not_write_it.md`) and F-048: merged code is reviewed by a session that did not write it, with the harness FAC-63 measured (20 of 20 planted defects found when the reviewer is given the diff); a finding is an Issue (F-010); only what can lose data, spend without bound or take the operator's authority is fixed here, each with a red test first. No new decision.
**Model:** primary
**Spend:** est. 900k tokens. Basis: 1 harness pass(es) of at most 3000 counted lines (one pass measured at about 230k tokens, FAC-63 Part A), the findings record, and test-first fixes of the three classes only.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** docs/reviews/2026-12-05_REVIEW-015_review_673_changed_lines_of_seldon_code_merged_since_25072c8c/
**Parts:** A 0.5, B 0.5.
**Premises:**
- premise: seldon's seldon sessions grant for this allowance week is not spent (FAC-30, F-045) | check: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/cost_manager.py status --project seldon --unit seldon_sessions --stop-only | at: launch
- premise: factory's review harness and findings checker are in its primary checkout | check: test -f /Users/brock/GitHub/factory/scripts/review_findings.py | at: launch

## What is reviewed

`main` from `25072c8c2fe416d416fd059dc020870fafab5c62` (exclusive) to `8e7c9f19df30a73cc75911d4a5419f3c8edfcbe3`: 673 added and deleted lines in 15 files, 9
commits, the oldest at 2026-12-05T00:20:07Z. Counted as code: `**/*.py`, `**/*.sh`, `**/*.yaml`, `**/*.yml`, `**/*.toml`, `**/*.js`, `**/*.ts`, `**/*.sql`, `**/*.plist`. Not counted: `tests/**`, `test/**`, `**/tests/**`, `docs/**`, `cc_tasks/**`, `handoffs/**`, `for_operator/**`, `reviews/**`, `experiments/**`, `corpus/**`, `graphs/**`, `site/**`, `view/**`, `register/**`, `**/register/**`, `seldon_events.jsonl`, `**/*.jsonl`, `**/*.md`, `**/*.lock`, `**/uv.lock`, `**/__pycache__/**`, `**/*.csv`, `**/*.parquet`. The governing notes
the reviewer is given:
  - `CLAUDE.md`

Before anything else, confirm `8e7c9f19df30a73cc75911d4a5419f3c8edfcbe3` is an ancestor of `main` in this checkout (`git merge-base --is-ancestor
8e7c9f19df30a73cc75911d4a5419f3c8edfcbe3 main`). If it is not, stop and say so in the RESULT.

## Part A: the harness on the diff, by a session that did not write it

1. Write the change outside the repository, so the reviewer reads it only as given: `git diff --no-renames 25072c8c2fe416d416fd059dc020870fafab5c62
   8e7c9f19df30a73cc75911d4a5419f3c8edfcbe3 -- <the counted files>` into a new directory under `/tmp` whose name says nothing about review or seeding.
   With more than 3000 counted lines, split the files into 1 groups of at most that many lines
   each, one diff per group.
2. For each group, run one fresh general-purpose subagent (the Agent tool; it is metered under this task and starts
   with no context). Its prompt is, in this order:
   - one paragraph: the directory under review is this worktree; read nothing outside it except `~/GitHub/CLAUDE.md`
     and the diff's path; do not run the suite (this session runs it); no subagents, run the lenses in turn; cite
     every finding as `path:line`; do not read `cc_tasks/`, `handoffs/` or `docs/evidence/` (the authors' own account);
   - `/Users/brock/GitHub/factory/scripts/review_prompt_change.md` with `<DIFF PATH>` replaced by the group's diff path;
   - `/Users/brock/GitHub/factory/scripts/review_prompt_generic.md`, verbatim.
   Name the governing notes above in the first paragraph. Wait for every subagent; a run that ends with one in flight
   produced nothing.
3. Read the live line behind every finding. CONFIRMED where the claim holds on reading or running it; PLAUSIBLE where
   it rests on the reviewer's reading; a finding shown wrong is declined `rejected` with the evidence. Merge duplicates,
   naming every source. A finding an earlier REVIEW of this repository already recorded (the same claim at the same
   place, in any `docs/reviews/*/findings.yaml`) is not reported again: it is `duplicate`, naming the earlier one
   (factory DN-016 D2).
4. Write `docs/reviews/2026-12-05_REVIEW-015_review_673_changed_lines_of_seldon_code_merged_since_25072c8c/review.md` (what was covered, and where the findings table goes) and `docs/reviews/2026-12-05_REVIEW-015_review_673_changed_lines_of_seldon_code_merged_since_25072c8c/findings.yaml`. The table is not
   written by hand: put the two lines `<!-- findings-table:begin -->` and `<!-- findings-table:end -->` where it goes,
   and `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py table --write --record docs/reviews/2026-12-05_REVIEW-015_review_673_changed_lines_of_seldon_code_merged_since_25072c8c/findings.yaml` (which `issues` also runs after
   every run, so a follow-up's dispositions reach it) renders it there from the record (FAC-131):
   ```yaml
   review: {repo: seldon, task: <this task's file stem>, review_file: docs/reviews/2026-12-05_REVIEW-015_review_673_changed_lines_of_seldon_code_merged_since_25072c8c/review.md}
   findings:
     - {id: F-01, severity: blocker|major|minor|note, verdict: CONFIRMED|PLAUSIBLE, location: "path:line",
        summary: "...", sources: [...], class: data_loss|unbounded_spend|operator_authority|other,
        disposition: fixed|queued|rejected|duplicate|wont_fix, task: <fixing task's file stem>,
        test: "tests/<file>.py::<test>", evidence: "why not fixed, and where that is recorded"}
   ```
5. Make each finding an Issue: `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2026-12-05_REVIEW-015_review_673_changed_lines_of_seldon_code_merged_since_25072c8c/findings.yaml` (one
   `seldon issue create --type review_finding --found-in seldon:docs/reviews/2026-12-05_REVIEW-015_review_673_changed_lines_of_seldon_code_merged_since_25072c8c/review.md#<id>` per finding, checkpointed; a
   rerun skips what is done). Then `seldon dispatch part-complete --part A`.

Acceptance:
- `check: test -f docs/reviews/2026-12-05_REVIEW-015_review_673_changed_lines_of_seldon_code_merged_since_25072c8c/findings.yaml` passes.

## Part B: fix only what can lose data, spend without bound or take the operator's authority

1. For each finding of class `data_loss`, `unbounded_spend` or `operator_authority`: write the test that fails on
   this code first and run it red; then fix it; then run it green. Its disposition is `fixed`, its task this one, its
   test that node.
2. Which other findings become work (factory DN-016 D2; a reviewer always finds something, so the stop is this rule,
   not the reviewer's silence): a finding of severity `blocker` or `major`, or one a failing test shows (write the test
   and run it red; name it in the finding's `test`). Each such finding is `queued` to at most two follow-up tasks
   filed with `seldon cc file` (each with `**After:** REVIEW-015` and `**Found in:**` its finding), and each follow-up
   fixes its findings test-first. Every other finding (a `minor` or `note` no failing test shows) is recorded, not
   worked: `wont_fix`, with the evidence `recorded below the work bar (DN-016): <why it is not shown by a test>`; its
   Issue keeps it for a later reader. Any finding may also be declined `rejected` or `duplicate` with its evidence.
   No third task: group findings, or decline them with reasons. A follow-up's own code does not start another REVIEW
   (the tick counts it as fix code, DN-016 D1); it is read with the next first-time code. Each follow-up task declares
   `**Parts:** A <weight>` and carries one `## Part A: <title>` heading (the colon after the name is required) with its
   `Acceptance:` list under it, and is confirmed with `seldon.core.stations.part_criteria(text, "A")`
   (`section_found: True`, its checks listed) before `seldon cc file`. Each follow-up carries `**Exclusive:** no` and a
   `**Touches:**` naming the files its findings name, its one new test file and `docs/reviews/2026-12-05_REVIEW-015_review_673_changed_lines_of_seldon_code_merged_since_25072c8c/`, never a
   whole shared directory (FAC-200; DN-012); its RESULT and the union ledgers need no entry. Check each with
   `/opt/anaconda3/bin/python scripts/touches_lint.py <file>` before `seldon cc file` (FAC-213). A follow-up without that section is refused at
   registration (`parts_section_missing`, seldon SEL-065) or fails the Stop gate (REVIEW-002-F1; FAC-127). A
   follow-up's `check:` lines only read: a command that writes a tracked file is never a check, because the Stop gate
   runs the checks after the session's last commit and the line it writes leaves the merge refused
   `uncommitted_changes` (squiddy's `kitpass record-pass`, which appends to `kit/ledger/passes.jsonl`;
   REVIEW-006-F1; FAC-182). The check uses the project's read-only reading instead (squiddy: `kitpass status
   --checkout .`); where a project requires the writing command (squiddy DN-062 R-267), it is a numbered step of the
   follow-up's session, which commits its output before the RESULT. Each follow-up also carries one header line that
   code reads (factory DN-019 D3; FAC-216): run `/opt/anaconda3/bin/python
   /Users/brock/GitHub/factory/scripts/failure_classes.py lookup <a path or test file the finding names> --repo <the
   repository the follow-up is filed in>` (a path is answered only for that repository; FAC-272) and copy its key and
   count into the line, flush left in the follow-up's header, in this form; a candidate group offers no key, so then
   look up the failure's own reason code or failing test file, or write `first`, as the lookup's own message says:

       **Failure class:** <key from the lookup> | seen before: first | cause: <the cause> (record: <path:line or event id>) | change: removes the cause | sfv: <T1..T5 code, or none (reason), or unclassed>

   `seen before` is `first` or the lookup's count with its ids; `cause` is `not established` when no record shows it;
   `change` is `removes the cause` or `catches its effects`. The optional last field is the State Fidelity Validity
   code from the paper's definitions as read in factory's `docs/evidence/fac247/sfv_taxonomy_as_read.md`, by the
   mechanism that started the failure (the paper's coding rule, 04:27), `none (<reason>)` when it fits none, and
   `unclassed` when the record does not show the mechanism (FAC-250). A repeat, or a cause not established, gets a read-only
   diagnosis the tick files by code (DN-019 D4); nothing is refused for a missing line.
3. Re-run `/Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2026-12-05_REVIEW-015_review_673_changed_lines_of_seldon_code_merged_since_25072c8c/findings.yaml` so each Issue carries its disposition, then run the suite.
4. Write `cc_tasks/2026-12-05_REVIEW-015_review_673_changed_lines_of_seldon_code_merged_since_25072c8c_RESULT.md`. Its first line: how many findings, by severity; how many fixed, queued, declined.
   Then the coverage, each fix with its test, the follow-up tasks, and what `/Users/brock/GitHub/factory/scripts/review_findings.py orphans --record
   docs/reviews/2026-12-05_REVIEW-015_review_673_changed_lines_of_seldon_code_merged_since_25072c8c/findings.yaml` lists (the fixed findings clear when this task completes; the queued ones when their tasks do). Then
   `seldon dispatch part-complete --part B`.

**This task may not:** change code outside the three classes, file more than two tasks, send anything off this
machine, or touch another repository (a defect another repository owns is a follow-up filed there, counted in the two).

Acceptance:
- `check: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py check --record docs/reviews/2026-12-05_REVIEW-015_review_673_changed_lines_of_seldon_code_merged_since_25072c8c/findings.yaml` passes.
- `check: test -f cc_tasks/2026-12-05_REVIEW-015_review_673_changed_lines_of_seldon_code_merged_since_25072c8c_RESULT.md` passes.
