# REVIEW-011: 1912 changed lines of seldon's code merged since aa3a642d

**Task:** `cc_tasks/2026-12-03_REVIEW-011_review_1912_changed_lines_of_seldon_code_merged_since_aa3a642d.md`. **Date:** 2026-12-03.
**Governing:** factory DN-007 and F-048 (merged code is reviewed by a session that did not write it), DN-016 (the work
bar), F-010 (a finding is an Issue). **Record:** `findings.yaml` (this directory), the reviewer's report
`reviewer_part1.md` (verbatim), the Issues' checkpoint `issues.jsonl`.

## What was covered

- Range: `main` from `aa3a642d` (exclusive) to `6eb24625`. `6eb24625` is an ancestor of `main`
  (`git merge-base --is-ancestor`, exit 0).
- Counted files: 17 files and 1912 added and deleted lines, re-counted by script to match the task. They are:
  - `models/models.lock.yaml`, `seldon.yaml`
  - `seldon/cli.py`, `seldon/commands/{dispatch,dispatch_worktree,events,ontology,release,verify}.py`
  - `seldon/core/{adopt,check_limits,dispatch,event_ref,events,qc}.py`, `seldon/models.py`, `seldon/release.py`
- The change: SEL-103 (the event store's cut-over to the common directory), SEL-107 and SEL-108 (the merge-evidence
  and check-limit fixes for REVIEW-009), SEL-114 (release pinning and promotion, and landing a task whose supervisor
  died), and REVIEW-010's F-01 and F-02 fixes.
- One group and one diff (`/tmp/wk1203b/change_one.diff`, 2410 lines). One fresh general-purpose subagent ran it, with
  this prompt in order:
  - the scope paragraph, naming `CLAUDE.md` as the governing note;
  - factory's `review_prompt_change.md`, with the diff path filled in;
  - `review_prompt_generic.md`, verbatim.

  It ran no subagents and did not run the suite. It did not read `cc_tasks/`, `handoffs/` or `docs/evidence/`. It used
  187k tokens over 47 tool uses. Its report is `reviewer_part1.md`. Lint (pyflakes on the changed modules): no new
  hits.
- The reviewer read the disk at this worktree's base (`8335ab3e`), which is later than the range's end. Between
  `6eb24625` and `8335ab3e`, SEL-111, 112, 113, 115, 116, 119 and 120 merged about 1,060 more changed lines into
  `seldon/` (`dispatch.py`, `dispatch_worktree.py` and `controls.py` among them).
  - They are first-time code for the next REVIEW and are not reviewed here.
  - Every location in `findings.yaml` is a line at `8335ab3e`, read live, and each finding still holds there.

## How each finding was checked

I read the live line behind every finding.

- **F-01:** confirmed by probe. A package in the cwd beats `PYTHONPATH` under `python -m`; with `-P` it does not.
- **F-04 and F-05:** confirmed by probe: `evidential_check` with seldon.yaml's templates returns True for each line
  quoted.
- **F-06:** confirmed by measurement: 10 releases and 892 MB under `~/.seldon/releases`, and 48 GB free.
- **The others:** confirmed on reading, or PLAUSIBLE where they depend on the reviewer's reading.

Severities that differ from the reviewer's:
- **F-05** is raised to major. It has REVIEW-009 F-04's consequence (rated major there).
- **F-06** is raised to major on the measurement.
- **F-07** and **F-08** are lowered to minor, with the reasons in their evidence.

No finding repeats an earlier REVIEW's claim at the same place: I searched every `docs/reviews/*/findings.yaml`.
No finding is of class data_loss, unbounded_spend or operator_authority:
- The evidence-reader gaps (F-04, F-05) are class other, per the REVIEW-002 to REVIEW-004 precedent.
- Release disk growth (F-06) is not paid spend, per the REVIEW-009 precedent.
- F-14 stamps a record that no code reads to grant anything.

So nothing is fixed here.

The six major findings go to two follow-up tasks:
- **SEL-127** takes F-01, F-02, F-03 and F-06: the release, the pass and retention.
- **SEL-128** takes F-04 and F-05: the evidence reader.

The ten minor and note findings are `wont_fix`, recorded below the work bar.

## Findings

<!-- findings-table:begin -->
| Id | Severity | Verdict | Class | Location | Finding | Disposition |
|----|----|----|----|----|----|----|
| F-01 | major | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:927` | The supervisor is started as `python -m seldon` without -P and with cwd=project_dir; -m puts the cwd ahead of PYTHONPATH (probe 2026-12-03: a cwd package wins without -P, the PYTHONPATH copy wins with it), so in seldon's own checkout the supervisor imports the live checkout while its env names SELDON_RELEASE and SELDON_RELEASE_PINNED (AD-037-R26 does not hold there); the SEL-114 test asserts the env dict only | queued: 2026-12-03_SEL-127_seldons_own_supervisors_run_the_release_a_release_step_failure_never_kills_the_pass_and_releases_are_retained_by_count |
| F-02 | major | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:2743` | AD-037-R29 (a pass that merged a change to seldon/, pyproject.toml or seldon.yaml in seldon's checkout records, pushes and ends) is enforced only by sweep_after_merge skipping its own sweep; after a pass-made merge (_reap_stale -> land_lost, R30; _breaker_and_stale -> land_lost_pending and the breaker re-merge) the same pass runs sweep() (dispatch_worktree.py:292), the reconcile, the cadence and launches on the code it started with | queued: 2026-12-03_SEL-127_seldons_own_supervisors_run_the_release_a_release_step_failure_never_kills_the_pass_and_releases_are_retained_by_count |
| F-03 | major | CONFIRMED | other | `seldon/commands/dispatch.py:1069` | _release_step runs before the try/finally that releases the pass lease and pushes, and _promote_release catches only ReleaseError; the smoke's import step (commands/release.py:102) has no except TimeoutExpired, _dispatches (:72) lets yaml.YAMLError/OSError out, and a concurrent build's rename (release.py:174) can raise OSError, so one such fault ends seldon's pass before _pass, the candidate is never recorded held, and every later pass repeats it | queued: 2026-12-03_SEL-127_seldons_own_supervisors_run_the_release_a_release_step_failure_never_kills_the_pass_and_releases_are_retained_by_count |
| F-04 | major | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:1325` | The launcher-variable deny-list (PYTEST_, PYTHON, LD_, DYLD_, PATH) misses variables that change which code runs: evidential_check reads `env BASH_ENV=/tmp/evil.sh bash -c 'pytest tests/'`, `env HOME=/tmp/evil pytest tests/` and `env HOME=/tmp/evil python -m pytest tests/` as merge evidence (probe 2026-12-03, seldon.yaml's templates); BASH_ENV runs a file before the -c string, HOME moves the user site whose usercustomize runs first; the same names pass through a dotenv run file | queued: 2026-12-03_SEL-128_merge_evidence_refuses_bash_env_home_and_a_gate_run_for_another_task |
| F-05 | major | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:1362` | _TEMPLATE_NEVER refuses `seldon gate run --base` only; `seldon gate run --task <another stem>` reads as merge evidence (probe 2026-12-03) and --task selects the task text gate_plan.plan reads (commands/gate.py:47-60), so a session whose task asks for the full tier gets a scoped plan counted as evidence - REVIEW-009 F-04's consequence by another option (rated major here for that reason; the reviewer said minor) | queued: 2026-12-03_SEL-128_merge_evidence_refuses_bash_env_home_and_a_gate_run_for_another_task |
| F-06 | major | CONFIRMED | other | `seldon/release.py:142` | build adds a full-tree release per package commit and no code removes one; measured 2026-12-03, ~/.seldon/releases held 10 releases, 892 MB, less than a day after SEL-114 merged, on a disk with 48 GB free (95% used); AD-037 ADDENDUM 11 section 6 item 2 deferred retention until the disk was measured (rated major on the measurement; the reviewer said minor) | queued: 2026-12-03_SEL-127_seldons_own_supervisors_run_the_release_a_release_step_failure_never_kills_the_pass_and_releases_are_retained_by_count |
| F-07 | minor | CONFIRMED | other | `seldon/release.py:368` | repin execs `python -P -m seldon`, and hooks and the smoke use -P, which exists from Python 3.11, while pyproject.toml:8 declares requires-python >=3.10 (the reviewer said major) | wont_fix: recorded below the work bar (DN-016) - no failing test shows it: every interpreter on this machine is 3.12 (/opt/anaconda3/bin/python 3.12.4), and -P was already in the hook argv before this range (the diff's removed `sys.executable -P -m seldon` line), so the range did not introduce the contradiction; the Issue keeps the floor for the next packaging change |
| F-08 | minor | PLAUSIBLE | other | `seldon/commands/dispatch_worktree.py:1526` | The evidence reader infers "the tree's tests ran" by statically reading the argv a session wrote, and each review adds deny rules (SEL-072, SEL-076, SEL-107; F-04 and F-05 next); the root-cause pattern is attestation (count only a receipt the runner produced: gate_run or the pytest recorder plugin) (the reviewer said major) | wont_fix: recorded below the work bar (DN-016) - a design direction, not a defect a test shows; replacing the argv reading is a new decision, which this task may not make; its concrete instances F-04 and F-05 are queued to SEL-128, which names this finding as out of its scope |
| F-09 | minor | CONFIRMED | other | `seldon/commands/dispatch.py:1112` | R26's "a pass that runs the live checkout says so" is read from UNPINNED_ENV, set only by repin(), which returns at once for `python -m seldon`; a pass started that way runs the live checkout and writes no release_unpinned | wont_fix: recorded below the work bar (DN-016) - no failing test shows it; `python -m seldon` runs the code on its own path by AD-037-R14, and the record is a standing-condition notice, not a gate |
| F-10 | minor | PLAUSIBLE | other | `seldon/commands/dispatch_worktree.py:587` | _last_launch_offset finds the launch by rfind(b" \| dispatch \| ") over the whole log, so a session output holding that substring moves the offset into the session's output, and lost_landing's model receipt and classifier readings start late | wont_fix: recorded below the work bar (DN-016) - no failing test shows it; it needs a session's output to carry the header's exact substring, and a late offset makes the receipt reading fail (no landing), the safe side |
| F-11 | minor | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:664` | lost_landing's "a Part was declared" accepts any part_complete for the task, from any launch, where R30 and its docstring say this launch | wont_fix: recorded below the work bar (DN-016) - no failing test shows it; the landing still needs this launch's exit 0, committed RESULT and passed Stop gate (is_green), so a stale declaration alone lands nothing |
| F-12 | minor | CONFIRMED | other | `seldon/core/event_ref.py:578` | The cut-over runs `git rm --cached` and `git add` without checking their return codes, so a failure leaves a half-cut tree with no diagnostic | wont_fix: recorded below the work bar (DN-016) - no data is at risk: the store's bytes are fsynced and replaced into the common directory before the unlink, and the tracked file stays in HEAD's history; seldon's cut-over has run (d98960d6), and the commit step would show a missing removal |
| F-13 | note | PLAUSIBLE | other | `seldon/commands/dispatch_worktree.py:1394` | _dotenv_file_clean accepts an absolute -f outside the tree and reads the file at finish or merge time, not when the check ran, so the file judged can differ from the file loaded | wont_fix: recorded below the work bar (DN-016) - no failing test shows it; it needs the file to change between the check and the finish; SEL-128 edits the same reader |
| F-14 | minor | CONFIRMED | other | `seldon/commands/release.py:308` | `seldon release promote` and `rollback` record their events as actor human, authority accepted, whoever ran them; a dispatched session's promotion is recorded as the operator's | wont_fix: recorded below the work bar (DN-016) - a misattribution, not a grant: no code reads release_promoted or release_rolled_back (grep of seldon/ 2026-12-03), so the stamp gives no session any authority; resolve_cli_actor is the fix when one is next touched |
| F-15 | minor | CONFIRMED | other | `README.md` | The README does not say that `seldon` on PATH now runs the promoted release, not the checkout, nor name SELDON_RELEASE=live, `seldon release status` or `rollback` | wont_fix: recorded below the work bar (DN-016) - documentation, no test shows it; repin prints the release it runs or `release: unpinned (...)` on stderr, and AD-037 ADDENDUM 11 is the governing text |
| F-16 | minor | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:623` | lost_landing re-implements finish_session's acceptance conditions (model receipt, hard and andon stops, classifier breaker, state), two copies of one predicate that can drift | wont_fix: recorded below the work bar (DN-016) - a refactor no failing test shows; both copies call the same helpers (_model_receipt, launch_hard_stops, launch_andon_stops, _classifier_reading) |
<!-- findings-table:end -->
