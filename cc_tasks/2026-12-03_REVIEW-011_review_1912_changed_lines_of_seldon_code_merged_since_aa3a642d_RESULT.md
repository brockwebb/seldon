16 findings (6 major, 9 minor, 1 note); 0 fixed, 6 queued (SEL-127, SEL-128), 10 declined (10 wont_fix).

# RESULT: REVIEW-011, 1912 changed lines of seldon's code merged since aa3a642d

**Date:** 2026-12-03. **Branch:** `worktree-clever-snuggling-pike`. **Record:**
`docs/reviews/2026-12-03_REVIEW-011_review_1912_changed_lines_of_seldon_code_merged_since_aa3a642d/` (`review.md`,
`findings.yaml`, `issues.jsonl`, `reviewer_part1.md`).

Recall used: seldon:2026-12-03_REVIEW-010_review_2572_changed_lines_of_seldon_code_merged_since_e06a596e_RESULT

That RESULT gave three things this run reused:
- the order cc file, then issues, then check;
- the temporary store symlink for factory's `issues`;
- the precedents for class (evidence-reader gaps are `other`) and for wont_fix wording.

## Coverage

- `6eb24625` is an ancestor of `main` (`git merge-base --is-ancestor`, exit 0).
- Counted files: 17 files and 1912 lines, re-counted by script to match the task. One group; the diff is
  `/tmp/wk1203b/change_one.diff`.
- One fresh general-purpose subagent ran the harness. Its prompt was the scope paragraph, then factory's
  `review_prompt_change.md` and `review_prompt_generic.md`, verbatim. It ran no subagents and no suite, and did not
  read `cc_tasks/`, `handoffs/` or `docs/evidence/`. It used 187k tokens over 47 tool uses. Its report is
  `reviewer_part1.md`, verbatim.
- The reviewer read the disk at `8335ab3e`. SEL-111 to SEL-120, about 1,060 more lines, had merged after the range
  end, so `review.md` says so. Every location in `findings.yaml` is a line at `8335ab3e`, read live.
- I read the live line behind every finding:
  - **F-01:** confirmed by probe. `python -m` takes a package from the cwd ahead of `PYTHONPATH`; with `-P` it does
    not.
  - **F-04 and F-05:** confirmed by probe: `evidential_check` with seldon.yaml's templates returns True for
    `env BASH_ENV=... bash -c 'pytest ...'`, `env HOME=... pytest`, and `seldon gate run --task <other>`.
  - **F-06:** measured: `~/.seldon/releases` holds 10 releases and 892 MB, less than a day after SEL-114. The disk
    is 95% used, with 48 GB free.
  - **The others:** confirmed on reading, or PLAUSIBLE where they depend on the reviewer's reading.
- Severities I changed from the reviewer's:
  - F-05 up to major: it is REVIEW-009 F-04's consequence.
  - F-06 up to major: on the measurement.
  - F-07 and F-08 down to minor. The reasons are in `findings.yaml`.
- No finding repeats an earlier REVIEW's claim at the same place. I searched every `docs/reviews/*/findings.yaml`.

## Fixes

None. No finding is of class `data_loss`, `unbounded_spend` or `operator_authority`:
- The evidence-reader gaps are class `other`, as in REVIEW-002 to REVIEW-004 and REVIEW-010.
- Disk growth is not paid spend (REVIEW-009 precedent).
- F-14's stamp is read by no code to grant anything.

So this task changed no code.

## Follow-up tasks

Each is `**After:**` this task, has `**Found in:**` its first finding, and has Part A confirmed by `part_criteria`.
The header takes one reference; the other findings are named in the body, and each finding's `task:` links it.

- **SEL-127** (task 42f48786), F-01, F-02, F-03 and F-06:
  `cc_tasks/2026-12-03_SEL-127_seldons_own_supervisors_run_the_release_a_release_step_failure_never_kills_the_pass_and_releases_are_retained_by_count.md`.
  - F-01: seldon's own supervisors import the live checkout. The fix adds `-P`.
  - F-02: R29's "the pass ends" does not hold after merges the pass makes itself.
  - F-03: a non-`ReleaseError` failure in the release step kills every pass, outside the lease's `finally`.
  - F-06: release retention by count.
- **SEL-128** (task 30d8ff2e), F-04 and F-05:
  `cc_tasks/2026-12-03_SEL-128_merge_evidence_refuses_bash_env_home_and_a_gate_run_for_another_task.md`.
  - F-04: an allow-list of launcher variables in place of the deny-prefix list (`BASH_ENV`, `HOME`).
  - F-05: `--task` is refused for `seldon gate run`.

## Declined

F-07 to F-16 are `wont_fix`. Each is recorded below the work bar (DN-016), with its reason in `findings.yaml`. Notable:
- **F-07** (the reviewer's major): `-P` contradicts `requires-python >=3.10`. The hook argv used `-P` before this
  range, and every interpreter here is 3.12.
- **F-08** (the reviewer's major): replace argv reading with runner attestation. That is a new decision, which this
  task may not make. Its instances are F-04 and F-05.

## Factory defect met again

`review_findings.py task_id` still reads `<repo>/seldon_events.jsonl`. That is Hive note 5 from REVIEW-010, unfixed
in factory as of this session.
- As REVIEW-010 did, I made `seldon_events.jsonl` a temporary symlink to `/Users/brock/GitHub/seldon/.git/seldon/events.jsonl`
  for each `issues` run and removed it straight after. Nothing was committed with it.
- All 16 Issues exist. The second `issues` run reported "16 already done", with the table current.
- No slot was left to file this in factory, and it is already reported there.

## Orphans (`review_findings.py orphans`)

6 of 16 are orphans, all with the fix task `proposed` and no VERIFIED_BY yet:
- F-01, F-02, F-03 and F-06 clear when SEL-127 completes.
- F-04 and F-05 clear when SEL-128 completes.

## Checks

- `review_findings.py check --record .../findings.yaml`: 16 findings; 6 queued, 10 wont_fix: **OK**.
- Full suite (`python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -n 6 -p no:cacheprovider`):
  **5035 passed, 8 skipped in 2217 s (36 min 57 s), EXIT=0**.

## Spend

The part-complete readings were 347,615 tokens at Part A (including the reviewer's 187k) and 357,266 at Part B,
against an estimate of 950k.
Wall clock was about 1 h 20 min, including the 37-minute suite.
