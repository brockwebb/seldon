# REVIEW-031: review 971 changed lines of seldon's code merged since 0b969748, by a session that did not write it

**Status:** proposed
**Author:** scripts/coordinator_tick.py (FAC-63; F-048; factory DN-007), 2026-12-31T00:27:08Z, because 588 changed lines of code since the last review (review.min_changed_lines 400); with 443 lines of fixes (REVIEW-030, SEL-368, SEL-373, SEL-377, SEL-379), read with it (DN-016). Generated from factory's templates/review_task.md; no model wrote this file.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** none
**Governing:** factory's design note (`/Users/brock/GitHub/factory/docs/design/2026-11-27_DN-007_new_code_is_reviewed_by_a_session_that_did_not_write_it.md`) and F-048: merged code is reviewed by a session that did not write it, with the harness FAC-63 measured (20 of 20 planted defects found when the reviewer is given the diff); a finding is an Issue (F-010); only what can lose data, spend without bound or take the operator's authority is fixed here, each with a red test first. No new decision.
**Model:** primary
**Spend:** est. 450k tokens. Basis: the fixed part is the class `review`'s median actual over 111 dispatched tasks, rounded up to the next 50k and not below 100k, factory's lessons build of 2026-12-31T00:10:42Z, and each harness pass after the first adds 250k tokens; 1 harness pass(es) of at most 3000 counted lines (one pass measured at about 230k tokens, FAC-63 Part A), the findings record, and test-first fixes of the three classes only.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** docs/reviews/2026-12-31_REVIEW-031_review_971_changed_lines_of_seldon_code_merged_since_0b969748/
**Parts:** A 0.5, B 0.5.
**Premises:**
- premise: seldon's seldon sessions grant for this allowance week is not spent (FAC-30, F-045) | check: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/cost_manager.py status --project seldon --unit seldon_sessions --stop-only | at: launch
- premise: factory's review harness and findings checker are in its primary checkout | check: test -f /Users/brock/GitHub/factory/scripts/review_findings.py | at: launch

## What is reviewed

`main` from `0b969748f0e3fc9f5dbd020852b4c3850cb16645` (exclusive) to `f0f92bf2cbf4dde349e17da25a80e4a92679c550`: 971 added and deleted lines in 18 files, 16
commits, the oldest at 2026-12-30T16:20:17Z. Counted as code: `**/*.py`, `**/*.sh`, `**/*.yaml`, `**/*.yml`, `**/*.toml`, `**/*.js`, `**/*.ts`, `**/*.sql`, `**/*.plist`. Not counted: `tests/**`, `test/**`, `**/tests/**`, `docs/**`, `cc_tasks/**`, `handoffs/**`, `for_operator/**`, `reviews/**`, `experiments/**`, `corpus/**`, `graphs/**`, `site/**`, `view/**`, `register/**`, `**/register/**`, `seldon_events.jsonl`, `**/*.jsonl`, `**/*.md`, `**/*.lock`, `**/uv.lock`, `**/__pycache__/**`, `**/*.csv`, `**/*.parquet`. The governing notes
the reviewer is given:
  - `CLAUDE.md`

Before anything else, confirm `f0f92bf2cbf4dde349e17da25a80e4a92679c550` is an ancestor of `main` in this checkout (`git merge-base --is-ancestor
f0f92bf2cbf4dde349e17da25a80e4a92679c550 main`). If it is not, stop and say so in the RESULT.

## Part A: the harness on the diff, by a session that did not write it

1. Write the change outside the repository, so the reviewer reads it only as given: `git diff --no-renames 0b969748f0e3fc9f5dbd020852b4c3850cb16645
   f0f92bf2cbf4dde349e17da25a80e4a92679c550 -- <the counted files>` into a new directory under `/tmp` whose name says nothing about review or seeding.
   With more than 3000 counted lines, split the files into 1 groups of at most that many lines
   each, one diff per group. In the same new directory, beside the diff, make one empty folder per group: the
   `<WORK DIR>` of that group's reviewer, given by its full path in the prompt of step 2. Any other copy this
   task makes outside the worktree is named `REVIEW-031_...`; this one directory is not, because the code says review,
   so note its path. Before copying a tree, check free space (`df -k /System/Volumes/Data`): make no copy when less than
   twice the copy plus the kit's 15 GB floor is free, plus 8 to 10 GB when a hazbrief or squiddy gate runs on it
   (FAC-527).
2. For each group, run one fresh general-purpose subagent (the Agent tool; it is metered under this task and starts
   with no context). Its prompt is, in this order:
   - one paragraph: the directory under review is this worktree; read nothing outside it except `~/GitHub/CLAUDE.md`
     and the diff's path; run no tests (this session runs those its fixes touch), but run the changed code: for each
     changed module, import it alone in a fresh process and call its changed functions on a small case you make up,
     and say in the review what you ran and what came back. A case that works shows only that case. Put every command
     that runs code behind /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_run.py --work
     <WORK DIR> -- (it has an empty environment and no network, and can write only in <WORK DIR>, which is yours for
     scripts and small test data). Use no database, no network and no dispatcher command. If something cannot be run
     this way, say so and review it by reading; no subagents, run the lenses in turn; cite every finding
     as `path:line`; do not read `cc_tasks/`, `handoffs/` or `docs/evidence/` (the authors' own account);
   - `/Users/brock/GitHub/factory/scripts/review_prompt_change.md` with `<DIFF PATH>` replaced by the group's diff path;
   - `/Users/brock/GitHub/factory/scripts/review_prompt_generic.md`, verbatim.
   Name the governing notes above in the first paragraph. Wait for every subagent; a run that ends with one in flight
   produced nothing.
3. Read the live line behind every finding. CONFIRMED where the claim holds on reading or running it; PLAUSIBLE where
   it rests on the reviewer's reading; a finding shown wrong is declined `rejected` with the evidence. Merge duplicates,
   naming every source. A finding an earlier REVIEW of this repository already recorded (the same claim at the same
   place, in any `docs/reviews/*/findings.yaml`) is not reported again: it is `duplicate`, naming the earlier one
   (factory DN-016 D2).
4. Write `docs/reviews/2026-12-31_REVIEW-031_review_971_changed_lines_of_seldon_code_merged_since_0b969748/review.md` (what was covered, and where the findings table goes) and `docs/reviews/2026-12-31_REVIEW-031_review_971_changed_lines_of_seldon_code_merged_since_0b969748/findings.yaml`. The table is not
   written by hand: put the two lines `<!-- findings-table:begin -->` and `<!-- findings-table:end -->` where it goes,
   and `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py table --write --record docs/reviews/2026-12-31_REVIEW-031_review_971_changed_lines_of_seldon_code_merged_since_0b969748/findings.yaml` (which `issues` also runs after
   every run, so a follow-up's dispositions reach it) renders it there from the record (FAC-131):
   ```yaml
   review: {repo: seldon, task: <this task's file stem>, review_file: docs/reviews/2026-12-31_REVIEW-031_review_971_changed_lines_of_seldon_code_merged_since_0b969748/review.md}
   findings:
     - {id: F-01, severity: blocker|major|minor|note, verdict: CONFIRMED|PLAUSIBLE, location: "path:line",
        summary: "...", sources: [...], class: data_loss|unbounded_spend|operator_authority|other,
        disposition: fixed|queued|rejected|duplicate|wont_fix, task: <fixing task's file stem>,
        test: "tests/<file>.py::<test>", evidence: "why not fixed, and where that is recorded"}
   ```
5. Make each finding an Issue: `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2026-12-31_REVIEW-031_review_971_changed_lines_of_seldon_code_merged_since_0b969748/findings.yaml` (one
   `seldon issue create --type review_finding --found-in seldon:docs/reviews/2026-12-31_REVIEW-031_review_971_changed_lines_of_seldon_code_merged_since_0b969748/review.md#<id>` per finding, checkpointed; a
   rerun skips what is done). Then `seldon dispatch part-complete --part A`.

Acceptance:
- `check: test -f docs/reviews/2026-12-31_REVIEW-031_review_971_changed_lines_of_seldon_code_merged_since_0b969748/findings.yaml` passes.

## Part B: fix only what can lose data, spend without bound or take the operator's authority

1. For each finding of class `data_loss`, `unbounded_spend` or `operator_authority`: write the test that fails on
   this code first and run it red; then fix it; then run it green. Its disposition is `fixed`, its task this one, its
   test that node.
2. Which other findings become work (factory DN-016 D2; a reviewer always finds something, so the stop is this rule,
   not the reviewer's silence): a finding of severity `blocker` or `major`, or one a failing test shows (write the test
   and run it red; name it in the finding's `test`). Each such finding is `queued` to at most two follow-up tasks
   filed with `seldon cc file` (each with `**After:** REVIEW-031` and `**Found in:**` its finding), and each follow-up
   fixes its findings test-first. Every other finding (a `minor` or `note` no failing test shows) is recorded, not
   worked: `wont_fix`, with the evidence `recorded below the work bar (DN-016): <why it is not shown by a test>`; its
   Issue keeps it for a later reader. Any finding may also be declined `rejected` or `duplicate` with its evidence.
   No third task: group findings, or decline them with reasons. A follow-up's own code does not start another REVIEW
   (the tick counts it as fix code, DN-016 D1); it is read with the next first-time code. Each follow-up task declares
   `**Parts:** A <weight>` and carries one `## Part A: <title>` heading (the colon after the name is required) with its
   `Acceptance:` list under it, and is confirmed with `seldon.core.stations.part_criteria(text, "A")`
   (`section_found: True`, its checks listed) before `seldon cc file`. Each follow-up carries `**Exclusive:** no` and a
   `**Touches:**` naming the files its findings name, its one new test file and `docs/reviews/2026-12-31_REVIEW-031_review_971_changed_lines_of_seldon_code_merged_since_0b969748/`, never a
   whole shared directory (FAC-200; DN-012); its RESULT and the union ledgers need no entry. Check each with
   `/opt/anaconda3/bin/python scripts/touches_lint.py <file>` before `seldon cc file` (FAC-213); a draft for another
   repository with `--repo <that repository>`, where it lies, never copied into that checkout (FAC-473). A follow-up filed in
   factory says its RESULT carries `Document line: <document>, <where>: <the line>` for the line of
   `docs/architecture.md` or `docs/se/*.md` it adds or changes, or `Document line: none, <reason>` (FAC-291), without
   naming a system document in its Touches for that alone (DIAG-007). A follow-up without that section is refused at
   registration (`parts_section_missing`, seldon SEL-065) or fails the Stop gate (REVIEW-002-F1; FAC-127). A
   follow-up's `check:` lines only read: a command that writes a tracked file is never a check, because the Stop gate
   runs the checks after the session's last commit and the line it writes leaves the merge refused
   `uncommitted_changes` (REVIEW-006-F1; FAC-182). A squiddy task's checks name the test files its change touches, and
   none names `kitpass`: the kit pass is main's daily run, and no step of the task asks for one (squiddy R-471;
   FAC-635). Each follow-up also carries one header line that
   code reads (factory DN-019 D3; FAC-216): run `/opt/anaconda3/bin/python
   /Users/brock/GitHub/factory/scripts/failure_classes.py lookup <a path or test file the finding names> --repo <the
   repository the follow-up is filed in>` (a path is answered only for that repository; FAC-272) and copy its key and
   count into the line, flush left in the follow-up's header, in this form; a candidate group offers no key, so then
   look up the failure's own reason code or failing test file, or, when no class holds it, write that reason code or
   test file as the key with `seen before: first`, or `none (<what was looked up>)` as the key when it has neither, as
   the lookup's own message says (a key of `none` or `first` names no class; FAC-390). The line belongs to a fix of a
   failure: a task that fixes none (a document fold, a take-in of another repository's fix, a record of dispositions)
   carries no line:

       **Failure class:** <key from the lookup> | seen before: <first, or the lookup's count with its ids> | cause: <the cause> (record: <path:line or event id>) | change: removes the cause | sfv: <T1..T5 code, or none (reason), or unclassed>

   `seen before` is `first` or the lookup's count with its ids; `cause` is `not established` when no record shows it;
   `change` is `removes the cause` or `catches its effects`. The optional last field is the State Fidelity Validity
   code from the paper's definitions as read in factory's `docs/evidence/fac247/sfv_taxonomy_as_read.md`, by the
   mechanism that started the failure (the paper's coding rule, 04:27), `none (<reason>)` when it fits none, and
   `unclassed` when the record does not show the mechanism (FAC-250). A repeat, or a cause not established, gets a read-only
   diagnosis the tick files by code (DN-019 D4); nothing is refused for a missing line.
   Only a failure-class key from the lookup, never a `paths:` candidate group, with the lookup's count of the class's
   failures in `seen before` and `change: removes the cause`, launches the fix ahead of other work (seldon SEL-162).
3. Re-run `/Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2026-12-31_REVIEW-031_review_971_changed_lines_of_seldon_code_merged_since_0b969748/findings.yaml` so each Issue carries its disposition. Then run
   the test files this session's fixes touch, with any the repository's `CLAUDE.md` names for such a change, or
   `seldon gate run` for the same set, and nothing wider: the merge gate runs what the change reaches and
   main's daily run covers the rest. A review that fixes nothing runs none (FAC-634).
4. Remove what this task made outside the worktree, by exact path and never by a wildcard: the diff directory of Part A
   step 1, each `<WORK DIR>` in it with it, and every `REVIEW-031_...` copy. Nothing else removes them
   (FAC-527; DIAG-035).
5. Write `cc_tasks/2026-12-31_REVIEW-031_review_971_changed_lines_of_seldon_code_merged_since_0b969748_RESULT.md`. Its first line: how many findings, by severity; how many fixed, queued, declined.
   Then the coverage, each fix with its test, the follow-up tasks, and what `/Users/brock/GitHub/factory/scripts/review_findings.py orphans --record
   docs/reviews/2026-12-31_REVIEW-031_review_971_changed_lines_of_seldon_code_merged_since_0b969748/findings.yaml` lists (the fixed findings clear when this task completes; the queued ones when their tasks do). Then
   `seldon dispatch part-complete --part B`.

**This task may not:** change code outside the three classes, file more than two tasks, send anything off this
machine, or touch another repository (a defect another repository owns is a follow-up filed there, counted in the two).

Acceptance:
- `check: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py check --record docs/reviews/2026-12-31_REVIEW-031_review_971_changed_lines_of_seldon_code_merged_since_0b969748/findings.yaml` passes.
- `check: test -f cc_tasks/2026-12-31_REVIEW-031_review_971_changed_lines_of_seldon_code_merged_since_0b969748_RESULT.md` passes.
