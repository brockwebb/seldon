# SEL-077: the supervisor's inspection record, premise timeouts and the smaller REVIEW-004 findings

**Status:** proposed
**Author:** REVIEW-004 (a dispatched session that did not write the reviewed code), 2026-11-30, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-11-30_REVIEW-004_review_884_changed_lines_of_seldon_code_merged_since_3b2d2be1
**Found in:** seldon:docs/reviews/2026-11-30_REVIEW-004_review_884_changed_lines_of_seldon_code_merged_since_3b2d2be1/review.md#F-04
**Governing:** AD-037-R9 (the supervisor inspects its session), AD-038-R27 as amended by ADDENDUM 21 (premise timeouts), SEL-071 (REVIEW-002 F-13, command word resolution).
**Prior art:** named per finding in the review record. Kubernetes probe `failureThreshold` counts each probe's consecutive failures on its own (F-05, F-06).
**Spend:** est. 500k tokens.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/commands/dispatch_worktree.py, seldon/commands/dispatch.py, seldon/core/stations.py, seldon/core/lane.py, seldon/core/dispatch.py, seldon/core/hive.py, seldon/core/reference_class.py, seldon/core/desktop_commit.py, seldon/commands/paper.py, seldon/paper/sync.py, tests/
**Parts:** A 0.5, B 0.5.

REVIEW-004 found these in the code merged between 3b2d2be1 and 2869fb88. This task remediates F-04, F-05, F-06, F-07, F-08 and F-10, each an Issue. None is of a class the review could fix itself. Each fix names its finding's Issue and carries a test that fails first.

## Part A: the supervisor and the premises (F-04, F-05, F-06)

- F-04: `recorded_inspector` (`seldon/commands/dispatch_worktree.py:93`) records `supervisor_inspected` after the first call, even when `inspect_in_flight` returned `{"skipped": "another inspector holds the stations lock"}` (`seldon/commands/dispatch_stations.py:79`) and inspected nothing; `seldon dispatch status` then shows an inspection that never ran. Record on the first call that was not skipped.
- F-05: `premise_timeout_streaks` (`seldon/core/stations.py:1708`) ends every premise's streak on any `premise_false` refusal for the task, so premise B's timeout count restarts whenever an unrelated premise A is refused false. Reset only the keys that refusal names, or record in AD-038 why the whole episode ends.
- F-06: `review_project_premises` (`seldon/core/lane.py:189`) reads a timed-out project premise as false at once, while task premises wait `premise_timeouts_before_unrunnable` passes (`seldon/commands/dispatch.py:2855`). Use one premise-outcome rule for both paths, or record why they differ.

Acceptance:
- `check: python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel077 and part_a"` passes.

## Part B: timestamps, command words, paper sync (F-07, F-08, F-10)

- F-07: `seldon/core/dispatch.py` defines `_parse_ts` twice (`:2041`, `:2605`; pyflakes F811), the defect class REVIEW-003 F-21 fixed in `stations.py`. `stations._parse_ts` (`seldon/core/stations.py:979`) does not make a naive timestamp UTC, so `now - written` (`:1469`) raises TypeError on one. Keep one shared parser that returns UTC, and add pyflakes F811 to a test.
- F-08: `_is_relative_path_word` (`seldon/core/hive.py:60`) now resolves an argument only when it starts with `./` or `../`. A consumer's `{python} scripts/hive.py` is no longer joined to the checkout, and nothing warns. At config load (`load_hive`, `lane.load_premises`, `reference_class.settings`, `desktop_commit.settings`), warn about a bare relative argument that names an existing file under the checkout.
- F-10: `sync_section` computes `refs_retired` for a REGISTERED section (`seldon/paper/sync.py:584`), but `paper sync` prints it only for UPDATED sections (`seldon/commands/paper.py:243`), and never computes it for UNCHANGED ones. Report retired references for every status.

Acceptance:
- `check: python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel077 and part_b"` passes.

**This task may not:** touch another repository.
