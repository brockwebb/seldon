24 findings (0 blocker, 6 major, 16 minor, 2 note): 0 fixed, 6 queued (to 2 follow-up tasks), 18 declined (16 wont_fix, 1 rejected, 1 duplicate).

# RESULT: REVIEW-009, a review of seldon's code merged from e32d3b5c to e06a596e by sessions that did not write it

Recall used: none. None of the eight hits changed the approach: the task set the method and the harness is factory's. The records of REVIEW-008 to REVIEW-001 (read for duplicates and for class precedent, not hits) set the format and the class rulings.

Spend: 442,432 tokens counted at Part A's `part_complete` (wall 949.7 s), against an estimate of 1.1M. The two reviewer subagents used 122,047 and 185,297 of them. Part B was the orphans read, the suite and this file. No addendum existed.

## Coverage

- `git merge-base --is-ancestor e06a596e main` held (exit 0).
- `git diff --no-renames e32d3b5c e06a596e`, over the counted globs less the exclusions, gives **3450 changed lines in 25 files**, matching the task's count.
- Over 3,000 lines, so two groups, written to `/tmp/chg_e32d_e06a/`:
  - group one, the scripts and configuration (8 files, 1,444 lines, `one.diff`);
  - group two, the `seldon/` package (17 files, 2,006 lines, `two.diff`).
- One fresh general-purpose subagent per group, prompt in the task's order (scope paragraph naming `CLAUDE.md` and `~/GitHub/CLAUDE.md`; `review_prompt_change.md` with the group's diff path; `review_prompt_generic.md` verbatim). Both finished before Part A was recorded. Their reports are verbatim in `docs/reviews/2026-12-02_REVIEW-009_review_3450_changed_lines_of_seldon_code_merged_since_e32d3b5c/reviewer_part{1,2}.md`.
- 34 lens findings merged into 24 rows; `review.md` gives the live reading behind each verdict.
  - **Confirmed by running them:** F-01 to F-03 (`evidential_check` returns True for `/tmp/evil/pytest tests/`, `pytest --collectonly`, `pytest -c fake.ini`, `env --unset pytest echo hi`, `env -iu pytest true`, `env -iC/tmp pytest`, `env PYTHONPATH=/x seldon gate run` and `python -m dotenv -f evil.env run pytest`; `pytest --collectonly` exits 0 on a planted red test), F-04 (`seldon gate run --base HEAD` is evidence), F-06 (a whole-directory pytest check is given `stop_s` 10.0 by 22 single-file passes) and F-07 (nine stops back a 1,800 s limit off to 921,600 s).
  - **Downgraded from major to minor:** part one's L1-1, L2-1, L4-1 and L5-1 (F-15, F-16, F-20, F-21). They are finished one-off evidence scripts, not imported by the package and not rerun, whose outputs are committed.
  - **Rejected:** F-13. No `seldon.yaml` under `~/GitHub/*/` declares the retired `evidential_checks`.
  - **Duplicate:** F-24 is REVIEW-008 F-15 (the unread `model_call_ceiling`, same reader).
- `review_findings.py check` reports "24 finding(s); 6 queued, 1 rejected, 1 duplicate, 16 wont_fix: OK".

## Fixes

None. No finding is in a class this task may fix (`data_loss`, `unbounded_spend` or `operator_authority`):

- The evidence-reader gaps (F-01 to F-05) are class `other`, as REVIEW-002 F-10, REVIEW-003 F-01 and REVIEW-004 F-01 ruled for the same reader. A branch that passes on them still merges only through the dispatcher's round.
- F-07 (the back-off has no ceiling) was weighed as `unbounded_spend` and declined. Each doubling needs a recorded stop at the previous limit, so the next stop is never more than the wall clock already spent stopping. The time is a held check, not paid calls. A task its Stop gate blocked is relaunched only by `seldon dispatch redrive`. A ceiling would be a new configured value with its own basis, which this task may not decide. Its Issue keeps it.

## Follow-up tasks

- `cc_tasks/2026-12-02_SEL-107_merge_evidence_refuses_a_program_named_by_path_pytests_collection_and_ini_options_and_env_forms_it_cannot_follow.md` (task a2d5c92a, commit 3c1c8e92): F-01 to F-05, test-first in the SEL-076 planted-red harness. F-05 asks it to decide whether evidence becomes an observed outcome (the SEL-094 recorder) rather than command text, as an AD-034-R26 amendment if adopted.
- `cc_tasks/2026-12-02_SEL-108_a_check_limit_category_keeps_a_commands_path_scope.md` (task 39ec6415, commit 3ebc859d): F-06, test-first.
- Each declares `**After:**` this task's stem and `**Found in:**` its first finding, `**Parts:** A 1`, and one `## Part A:` section. Both were confirmed with `part_criteria(text, "A")` (`section_found: True`, one check each) before `seldon cc file`.

## Orphans

`review_findings.py orphans` lists 6 of the 24: F-01 to F-06, each "fix task not completed (proposed); no VERIFIED_BY test". They clear when SEL-107 and SEL-108 fix them and run `issues`. The 18 declined findings carry their dispositions and are not orphans.

## Suite

Full suite at `-n 6` with `PYTHONPATH` set to this worktree, run after the Issues were created: **4756 passed, 8 skipped in 1398.95 s (23 min 18 s), EXIT 0**.

## Notes for the next REVIEW session

- The worktree guard refused a compound `for` loop assembling the prompts; I wrote the prompts straight into the Agent calls instead.
- A subagent's final report is the last assistant text in `~/.claude/projects/<worktree project>/<session>/subagents/agent-<id>.jsonl`. `/tmp/chg_e32d_e06a_extract.py` copied each report verbatim into the review directory.
