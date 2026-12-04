13 findings (4 major, 8 minor, 1 note); 0 fixed, 4 queued (SEL-135, SEL-136), 9 declined (2 rejected, 7 wont_fix).

# RESULT: REVIEW-012, 1389 changed lines of seldon's code merged since 6eb24625

**Task:** `cc_tasks/2026-12-04_REVIEW-012_review_1389_changed_lines_of_seldon_code_merged_since_6eb24625.md` (no addenda). **Date:** 2026-12-04.
**Record:** `docs/reviews/2026-12-04_REVIEW-012_review_1389_changed_lines_of_seldon_code_merged_since_6eb24625/`, which holds:
- `review.md`, with the findings table rendered from the record;
- `findings.yaml`;
- `reviewer_part1.md`, the reviewer's report verbatim;
- `issues.jsonl`.

Recall used: none

## Coverage

- **Range:** `6eb24625..246767c8`. `246767c8` is an ancestor of `main` (exit 0).
- **Counted:** 12 files, 1389 lines, re-counted by script to the task's number.
- **The change:** SEL-111 to SEL-116, SEL-119 and SEL-120.
- **How it ran:** one group and one diff, written to `/tmp/kestrel_1204/`.
  - One fresh general-purpose subagent reviewed it with the three-part prompt: the scope paragraph, the change
    prompt and the generic prompt.
  - It ran no subagents and did not run the suite. It did not read `cc_tasks/`, `handoffs/` or `docs/evidence/`.
  - It used 179k tokens over 43 tool uses.
- **What the reviewer read:** the disk at `d14d5c7f`, later than the range end, so every location is a line there.
  - SEL-110, SEL-118 and SEL-123 to SEL-128 merged into `seldon/` after the range end. They are not reviewed here.
- **Checking:** I read the live line behind every finding.
  - F-04 and F-10 are confirmed by probe.
  - F-05 is rejected because it is the text of AD-037-R9 as amended (register record 00506).
  - F-08 is rejected because the reviewer's fix would probe this process's own group, which is always alive.
- **Duplicates:** no finding repeats an earlier REVIEW. I searched every `docs/reviews/*/findings.yaml`.

## Fixes (Part B step 1)

None. No finding is of class `data_loss`, `unbounded_spend` or `operator_authority`:
- **F-06:** `git branch -d` deletes only a branch whose commits another ref still holds, so no commit is lost.
- **F-04:** this is a gate bypass, which is class `other` (REVIEW-003 and REVIEW-005 precedent).
- **F-02 and F-03:** these lose a finish's record. The work itself is committed on its branch, and AD-037-R30 lands a
  dead supervisor's green work.

## Follow-up tasks (two, each `**After:**` this task, test-first)

- **SEL-135:** `cc_tasks/2026-12-04_SEL-135_a_landed_merges_worktree_is_swept_and_a_failure_after_the_session_does_not_lose_its_finish.md`.
  Task `0a2aea49`, registered and committed by `seldon cc file`. It takes three findings:
  - **F-01:** the sweep never reaches a `parts_not_in_merge` or `return_unfiled` tree, because "landed" is defined
    in four places.
  - **F-02:** `_read_egress` can raise out of `_run` after the session ends.
  - **F-03:** a non-`ReturnError` raised by `close_at_merge` blocks a merged task `return_unfiled`.
- **SEL-136:** `cc_tasks/2026-12-04_SEL-136_the_network_header_holds_the_mcp_resource_tools.md`, task `f3515640`.
  It takes **F-04:** `ReadMcpResourceTool` and `ListMcpResourcesTool` pass a `none` header.

Both follow-ups were checked before filing:
- `part_criteria(text, "A")` returns `section_found: True`, with one read-only check each;
- `touches_lint` returns OK for both;
- each carries a `**Failure class:**` line from `failure_classes.py lookup`.

## Orphans (`review_findings.py orphans`)

4 of 13 findings are orphans: F-01, F-02, F-03 and F-04. Each reads "fix task not completed (proposed); no
VERIFIED_BY test", and each clears when SEL-135 or SEL-136 completes. No fixed finding is listed.

## Suite

`python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -n 6 -p no:cacheprovider` on this branch (the review record and the two filed task files on top of `d14d5c7f`, no code change): **5186 passed, 8 skipped in 1990.73s (33 min), EXIT=0**.

The Stop gate's first scoped `seldon gate run` failed one test,
`tests/test_friction001_registration_premises.py::test_an_outage_is_one_refusal_and_one_notification_not_a_traceback`,
with a Neo4j `ClientError` (1 failed, 665 passed). The same test passed:
- in the full suite above;
- alone, with its file: 6 passed;
- in a re-run of the scoped gate: 666 tests, pass in 216 s, record `499fabf0`.

This branch changes no code, so I read it as a transient database error under load, not a defect.

## Notes for the next REVIEW

- Factory's `review_findings.py` still reads `<repo>/seldon_events.jsonl` (`task_id`, line 302). `issues` ran with
  the temporary link REVIEW-010 recorded: `seldon_events.jsonl` pointing at `.git/seldon/events.jsonl`, removed after
  the run and never committed.
- `touches_lint.py` refuses a draft outside a git repository. I copied each draft into the worktree root for the lint
  and removed the copies; `cc file` itself still needs the draft outside `cc_tasks/`.

## Spend

324,967 tokens metered at Part B's boundary (`part_complete`; 317,809 at Part A's), against an estimate of 950k.
