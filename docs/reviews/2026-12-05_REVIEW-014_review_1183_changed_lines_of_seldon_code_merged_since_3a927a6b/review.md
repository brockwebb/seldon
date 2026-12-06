# REVIEW-014: 1183 changed lines of seldon's code merged since 3a927a6b

**Task:** `cc_tasks/2026-12-05_REVIEW-014_review_1183_changed_lines_of_seldon_code_merged_since_3a927a6b.md`. **Date:** 2026-12-05.
**Governing:** factory DN-007 and F-048 (merged code is reviewed by a session that did not write it), DN-016 (the work
bar), F-010 (a finding is an Issue). **Record:** in this directory:
- `findings.yaml`;
- the reviewer's report `reviewer_part1.md`, verbatim;
- the Issues' checkpoint `issues.jsonl`.

## What was covered

- **Range:** `main` from `3a927a6b` (exclusive) to `25072c8c`.
  - `25072c8c` is an ancestor of `main` (`git merge-base --is-ancestor`, exit 0).
- **Counted files:** 19 files, 1183 added and deleted lines, re-counted by script to match the task:
  - `seldon/commands/{cc,dispatch,dispatch_stations,dispatch_worktree,go}.py`
  - `seldon/core/{completion_gate,dispatch,edge_writes,filing,filing_look,governing_commit,numbering,optimistic,prior_art,returns,stations,sync,verdict_work}.py`
  - `seldon/mcp_server.py`
- **The change:** SEL-130 to SEL-135 and SEL-137:
  - c14 removed, notes listed not held, verdict work opt-in, the library look at registration (SEL-130, AD-036 ADDENDUM 25);
  - a default task name keeps its number (SEL-131);
  - a deferred full gate is not merge evidence (SEL-132);
  - a plan item is filed once (SEL-133);
  - the Stop gate judges dirt after its checks (SEL-134);
  - one landed predicate, a total egress reader, merge-time closing (SEL-135, the fix code read with it, DN-016);
  - a waiting premise releases its parallel slot, and the last-pass record carries an outcome (SEL-137).
- **How the review ran:** one group and one diff (`/tmp/r14prep/change_one.diff`), read by one fresh general-purpose
  subagent. Its prompt, in order:
  - the scope paragraph, naming `CLAUDE.md` as the governing note;
  - factory's `review_prompt_change.md`, with the diff path filled in;
  - `review_prompt_generic.md`, verbatim.

  The reviewer ran no subagents, did not run the suite, did not read `cc_tasks/`, `handoffs/` or `docs/evidence/`,
  used 224k tokens over 69 tool uses, and ran pyflakes over the changed modules (three messages, all on lines that
  already carry `noqa`). Its report is `reviewer_part1.md`.
- **What the reviewer read:** the disk at this worktree's base (`998e13e9`), later than the range's end. Between
  `25072c8c` and `998e13e9`, SEL-138 merged into `seldon/` (`work_refusal` in `filing.py`, `cc.py`); it is code for
  the next REVIEW and is not reviewed here. Every location in `findings.yaml` is a line at `998e13e9`, read live.

## How each finding was checked

I read the live line behind every finding.

- **F-01 (rejected):** the reviewer's "hold the task whose own registration committed a failing draft note" is a
  hold AD-036-R44 rules out by name ("never refused registration or launch"), the operator's ruling 2; R43 keeps
  the draft commit unchanged. A new hold is a new decision, which this task may not take. The Issue keeps the point.
- **F-02 (queued to SEL-148):** confirmed on reading. The holder query at `seldon/core/filing.py:312` has no
  `task_kind` filter, while `cc.py:1594-1597` skips the check for a filing because its headers are not read.
- **F-04:** confirmed by probe: `says_why('**Prior art:**\nnext')` and `says_why('**Prior artifacts:** x')` both
  return `True`.
- **F-11:** confirmed by grep: `network_read_failed` and `network_outside_header` are named only by their emitter,
  `controls.py`'s constants and `sync.py`'s audit list.
- **F-09:** declined as data loss. Removing a landed `parts_not_in_merge` tree with its untracked files named is
  the remedy REVIEW-012 F-01 asked for and SEL-135 tested; the branch is on main and a redrive starts a fresh tree.
- **F-03, F-08, F-13, F-14, F-17, F-19:** confirmed on reading the cited lines.
- **F-05, F-06, F-07, F-10, F-12, F-16, F-18:** plausible on the reviewer's reading; not re-run.
- **Duplicates:** none. The earlier records (`docs/reviews/*/findings.yaml`) were searched for each claim's place;
  REVIEW-012's egress finding was about the raise out of `_run`, which SEL-135 fixed, not about the failure row's
  missing reader (F-11).

## Classes and the work bar

No finding is of class `data_loss`, `unbounded_spend` or `operator_authority`, so Part B fixes nothing here. The
one major finding that stands (F-02) is queued to one follow-up, SEL-148. Every other finding is a minor or note
no failing test shows, recorded below the work bar (DN-016) as `wont_fix`; its Issue keeps it.

## Findings

<!-- findings-table:begin -->
| Id | Severity | Verdict | Class | Location | Finding | Disposition |
|----|----|----|----|----|----|----|
| F-01 | major | CONFIRMED | other | `seldon/core/dispatch.py:3316` | Since SEL-130 nothing holds a task whose governing note lacks a passing verdict, including the task whose own registration committed that note as a failing draft, so a design and its implementation can both reach main with no look passing. The reviewer asks for a narrow hold on that one case. | rejected: The behaviour is the accepted rule, not a defect. AD-036-R44 (docs/design/AD-036_ADDENDUM_25_the_gate_acts_where_a_note_is_written.md:92) reads "A task is never refused registration or launch because a note on its Governing line ... lacks a passing verdict", the operator's ruling 2; R43 (:88) keeps registration's draft commit "unchanged". A hold for the draft-committing task is a new decision against that ruling, which a review task may not take; the reviewer's point is kept on the Issue for the operator. |
| F-02 | major | CONFIRMED | other | `seldon/core/filing.py:312` | plan_item_refusal's holder query (MATCH ResearchTask WHERE source_file <> $own AND state not free) does not exclude filings (task_kind filing, filing.py:187), while registration skips the check for a filing because its headers are not read (cc.py:1594-1597, AD-036-R17). A filing whose header block quotes a `**Plan:**` line therefore holds that plan item, and the task filed to answer it is refused plan_item_taken. No test covers a filing as a holder. | fixed by SEL-148: the holder query excludes `task_kind: filing`; tests `tests/test_sel148_filing_is_no_plan_holder.py::test_an_open_filing_quoting_a_plan_item_does_not_hold_it`, `::test_an_open_task_quoting_the_same_line_still_holds_it` |
| F-03 | minor | CONFIRMED | other | `seldon/commands/cc.py:1817` | Registration calls filing_look.look and filing_look.record unguarded, after the artifact exists and before _commit_registration_lines. graphs_to_search calls prior_art.library_plan, which raises PriorArtError when two searched graphs share a directory name (prior_art.py:547), and record's append_event can time out on the store lock; either leaves a registered node with uncommitted event lines, against R47's "refuses nothing". | wont_fix: recorded below the work bar (DN-016): minor, and no failing test shows it; the raise needs a project with two same-named searched graphs, which library_plan already refuses by name elsewhere. Recall's call beside it (cc.py:1807) has the same unguarded shape and predates this range. |
| F-04 | minor | CONFIRMED | other | `seldon/core/filing_look.py:53` | _WHY_RE ends in `\s*\S`, so an empty `**Prior art:**` line followed by any next line counts as saying why, and `**Prior artifacts:**` matches too (probe 2026-12-05, says_why returned True for both); the R47 listing can be cleared without a reason. | wont_fix: recorded below the work bar (DN-016): minor; the listing refuses nothing (R47), so a vacuous line hides one backlog entry and no failing test was written. |
| F-05 | minor | PLAUSIBLE | other | `seldon/core/filing_look.py:249` | The look's hits print only after the task file is committed and registered, and unanswered() reads the `**Prior art:**` line only from the base file, so a filer who may not edit the spec region (AD-038-R48) can leave the backlog list only by closing the task; an addendum's line is never read. | wont_fix: recorded below the work bar (DN-016): minor; rests on the reader's reading of who may edit a registered spec, and no failing test shows it. |
| F-06 | minor | PLAUSIBLE | other | `seldon/core/prior_art.py:2600` | unverified_notes and gate_status disagree on which notes are unverified: the reviewer reports gate_status 0 failures and unverified_notes 12 families on this repository, 8 of them grandfathered bases listed through addenda the R4 baseline never named. | wont_fix: recorded below the work bar (DN-016): minor; the counts are the reviewer's probe, not re-run here (a family verify takes minutes), and the listing holds nothing (R45). |
| F-07 | minor | PLAUSIBLE | other | `seldon/core/dispatch.py:2388` | SEL-137's _record_outcome is written by passes that do not hold the lease (lease_held at seldon/commands/dispatch.py:1064, stopped, refused) with an unlocked read-modify-write and a fixed `.tmp` path, so a concurrent `dispatch once` can drop the holder's fields or make one os.replace fail. | wont_fix: recorded below the work bar (DN-016): minor; the last-pass record is a display overwritten each pass (_record_outcome's own handling of an unreadable one), and no failing test shows the race. |
| F-08 | minor | CONFIRMED | other | `seldon/commands/dispatch.py:2081` | Both passes print "nothing launched: every ... has a false premise" when the recorded outcome is premise_waiting (dispatch.py:2081, dispatch_worktree.py:373), so the log contradicts the record. | wont_fix: recorded below the work bar (DN-016): minor, a log wording; the record carries the right outcome. |
| F-09 | note | PLAUSIBLE | other | `seldon/commands/dispatch_worktree.py:3484` | The merged sweep now removes a parts_not_in_merge tree, discarding its untracked files (named in discarded_untracked), where sweep_stale_kept keeps a redriven task's tree that holds untracked files. | wont_fix: recorded below the work bar (DN-016): the removal of a landed tree with its untracked files named is the remedy REVIEW-012 F-01 asked for and SEL-135 tested (tests/test_sel135_landed_sweep_and_finish_path.py::test_a_merge_whose_completion_waits_loses_its_tree_and_keeps_its_branch); the branch is on main and a redrive starts a fresh tree, so this is not classed data_loss. |
| F-10 | note | PLAUSIBLE | other | `seldon/core/filing_look.py:282` | The look's worker searches every graph Libraries(s) opens while the parent counts dropped graphs over the served subset, and reads rows[0]["receipt"]["row_id"] unguarded (prior_art.py:955-956 filters rows without one), so one row without a receipt ends the worker and loses the graphs after it. | wont_fix: recorded below the work bar (DN-016): note; the worker's failure is rendered as "the look failed" and refuses nothing. |
| F-11 | minor | CONFIRMED | other | `seldon/commands/dispatch.py:3122` | _read_egress now catches any Exception into a network_read_failed row, and nothing in seldon/ reads that event or network_outside_header (only sync.py's audit list names them), so a broken egress reader is silent in every status view. | wont_fix: recorded below the work bar (DN-016): minor; the egress reading is an audit after the fact, not a hold (controls.py:115), and the widened catch is SEL-135's fix for REVIEW-012's raise-out-of-_run finding. |
| F-12 | note | PLAUSIBLE | other | `seldon/core/filing.py:321` | plan_item_refusal opens Path(project_dir) / source_file without checking the path stays inside the project, so an absolute or `..` source_file reads up to plan_header_chars of an outside file; only the item key is echoed. | wont_fix: recorded below the work bar (DN-016): note; source_file is written by registration itself, not an outside input. |
| F-13 | minor | CONFIRMED | other | `seldon/commands/dispatch_stations.py:465` | The Stop gate's plan writes the literal "deferred": "merge_round" (dispatch_stations.py:465, :467) beside DEFERRED_TO_MERGE_ROUND = "merge_round" (dispatch_worktree.py:1763), and the SEL-132 tests build the record by hand, so producer and consumer are never tested together; a change to one copy makes deferred_full_tier fail open. | wont_fix: recorded below the work bar (DN-016): minor; both copies agree today and no failing test shows a drift. |
| F-14 | minor | CONFIRMED | other | `seldon/commands/go.py:696` | _OPEN_TASK_STATES is a fourth hand-kept copy of the open task states (returns.py:62, prune.py:72, session.py:27), the pattern SEL-135 removed for the landed outcomes. | wont_fix: recorded below the work bar (DN-016): minor; the four copies agree today and no failing test shows a drift. |
| F-15 | note | CONFIRMED | other | `seldon/commands/dispatch.py:1064` | Sixteen hand-placed _record_outcome calls, one per exit of _pass and pass_parallel; an early return without one leaves the previous pass's outcome standing as this pass's. | wont_fix: recorded below the work bar (DN-016): note; a structural suggestion with no defect shown. |
| F-16 | note | PLAUSIBLE | other | `seldon/core/dispatch.py:3316` | governing_unverified still runs the family gate for every task on every pass although it now feeds only the status view. | wont_fix: recorded below the work bar (DN-016): note; a cost, bounded by the queue, with nothing refused. |
| F-17 | minor | CONFIRMED | other | `seldon/core/filing_look.py:197` | The filing_look_listed payload drops the release and sha256 the worker prints per graph, so a listed hit cannot be traced to the release that served it, unlike AD-036-R1 receipts. | wont_fix: recorded below the work bar (DN-016): minor; the listing is advisory and is not a receipt. |
| F-18 | note | PLAUSIBLE | other | `seldon/core/filing_look.py:63` | The look is on by default (absent means on) with a 60 s bound, and also runs for registrations the dispatcher makes (reconcile, cadence instances) under its lease and filing lock; seldon.yaml documents no filing_look block. | wont_fix: recorded below the work bar (DN-016): note; the default and bound are AD-036-R47's, and the cost is bounded. |
| F-19 | note | CONFIRMED | other | `seldon.yaml:157` | Comments still describe the removed hold: seldon.yaml:157 says notes need a passing verdict "to govern a registered task"; dispatch.py:1226 says verdict work is on by default; dispatch.py:3330 and governing_commit.py:274 name c14, which no longer exists. | wont_fix: recorded below the work bar (DN-016): note; stale comments, no behaviour. |
<!-- findings-table:end -->
