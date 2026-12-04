17 findings (4 major, 7 minor, 6 note); 0 fixed, 3 queued (SEL-145, SEL-146), 14 declined (1 rejected, 2 duplicate, 11 wont_fix).

# RESULT: REVIEW-013, 1039 changed lines of seldon's code merged since 246767c8

**Task:** `cc_tasks/2026-12-04_REVIEW-013_review_1039_changed_lines_of_seldon_code_merged_since_246767c8.md` (no addenda). **Date:** 2026-12-04.
**Record:** `docs/reviews/2026-12-04_REVIEW-013_review_1039_changed_lines_of_seldon_code_merged_since_246767c8/`, which holds:
- `review.md`, with the findings table rendered from the record;
- `findings.yaml`;
- `reviewer_part1.md`, the reviewer's report verbatim;
- `issues.jsonl`.

Recall used: none

## Coverage

- **Range:** `246767c8..3a927a6b`. `3a927a6b` is an ancestor of `main` (exit 0).
- **Counted:** 16 files and 1039 lines, re-counted by script to match the task's number.
- **The change:** SEL-110, SEL-118 and SEL-123 to SEL-128.
- **How it ran:** one group and one diff, written to `/tmp/kestrel_0412/`.
  - One fresh general-purpose subagent reviewed it with the three-part prompt: the scope paragraph, the change
    prompt and the generic prompt.
  - It ran no subagents and did not run the suite. It did not read `cc_tasks/`, `handoffs/` or `docs/evidence/`.
  - It used 179k tokens over 44 tool uses.
- **What the reviewer read:** the disk at `e5939b28`, later than the range end, so every location is a line there.
  - SEL-130 to SEL-135 merged into `seldon/` after the range end. They are not reviewed here.
- **Checking:** I read the live line behind every finding.
  - F-02 and F-03 are confirmed by probe: `parts_registration_refusal` and `shell_syntax`.
  - F-01 is confirmed on reading `dispatch_regate`'s control flow.
  - F-05's effect is disproved on this machine: `env -i pytest` exits 127.
  - F-17 is rejected because it is AD-036-R41's fail-closed rule.
- **Found by this session while checking:** F-01, from the reviewer's L4-1 on untested `OwnCodeMerged` routes, and F-06,
  a citation of AD-037-R26 for SEL-110's rule, which the register records under AD-037-R24.
- **Duplicates:** I searched every `docs/reviews/*/findings.yaml`.
  - F-15 is REVIEW-011 F-07 (`-P` against `requires-python >=3.10`).
  - F-16 is REVIEW-009 F-05 (merge evidence parsed from command text).

## Fixes (Part B step 1)

None. No finding is of class `data_loss`, `unbounded_spend` or `operator_authority`:
- **F-01:** the crash comes after a merge that is already recorded and pushed. The store lines that `_record_and_push`
  skips are committed by the next pass (`_record_own_lines`), so nothing is lost.
- **F-05 and F-16:** these are gaps in the merge-evidence reader, which is class `other` (REVIEW-002 to REVIEW-004
  precedent).
- **F-07:** the case where a release is pruned under a running supervisor needs a dispatching checkout outside the
  portfolio list. None exists: factory's `seldon.yaml` lines 161 to 170 list all of them.

## Follow-up tasks (two, each `**After:**` this task, test-first)

- **SEL-145:** `cc_tasks/2026-12-04_SEL-145_dispatch_regate_reports_a_merge_that_changed_seldons_own_code_and_every_own_code_merge_route_is_tested.md`,
  task `a5e1a91c`, registered and committed by `seldon cc file`.
  - It takes **F-01** (major). In `dispatch regate`, the handler for `OwnCodeMerged` falls through to `(rec,) = out`,
    where `out` was never assigned, so the command raises `UnboundLocalError` after a merge that succeeded.
  - It also tests the remerge and regate routes, and derives `OwnCodeMerged` from `BaseException`.
- **SEL-146:** `cc_tasks/2026-12-04_SEL-146_a_check_that_needs_a_shell_is_refused_in_every_project_and_the_reader_names_tilde_comment_and_assignment.md`,
  task `9376c2ee`. It takes:
  - **F-02** (major): `check_needs_shell` reaches checks only in a project that names `qc.parts_baseline`, and factory
    names none;
  - **F-03** (minor, shown by probe): `shell_syntax` misses a tilde, a comment and a leading assignment.
  - Its steps also correct F-06's citation.

Both follow-ups were checked before filing:
- `part_criteria(text, "A")` returns `section_found: True`, with one read-only check each;
- factory's `touches_lint.py` returns OK for both;
- each carries a `**Failure class:**` line from `failure_classes.py lookup`.

## Orphans (`review_findings.py orphans`)

3 of 17 findings are orphans: F-01, F-02 and F-03. Each reads "fix task not completed (proposed); no VERIFIED_BY
test", and each clears when SEL-145 or SEL-146 completes. No fixed finding is listed.

## Suite

`python -m dotenv -f .env run -- python -m pytest tests/ -q -n 6 -p no:cacheprovider` with `PYTHONPATH` set to this
worktree, run on this branch: the review record and the two filed task files on top of `e5939b28`, with no code
change. Result: **5259 passed, 8 skipped in 2007.38s (33 min), EXIT=0**.

`review_findings.py check` returns OK: 17 findings; 3 queued, 1 rejected, 2 duplicate, 11 wont_fix.

## Notes for the next REVIEW

- Factory's `review_findings.py` still reads `<repo>/seldon_events.jsonl` (`task_id`, line 302). I ran `issues`
  with the temporary link REVIEW-010 recorded, `seldon_events.jsonl` pointing at `.git/seldon/events.jsonl`. I removed
  it after the run and did not commit it.
- `seldon cc file` again printed the stale `store_not_in_tree` warning, which is harmless after the cut-over.
- `failure_classes.py lookup` returned classes unrelated to either finding. I copied the key and count the tool gave,
  and stated the cause from the code record.

## Spend

330,091 tokens metered at Part A's boundary (`part_complete`), against an estimate of 950k. Part B's figure is on
its own `part_complete` record.
