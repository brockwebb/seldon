# SEL-073: the guard reports its unreached spellings, the reconcile block is validated, and the README says what ships

**Status:** proposed
**Author:** REVIEW-003 (a dispatched session that did not write the reviewed code), 2026-11-29, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-11-29_REVIEW-003_review_879_changed_lines_of_seldon_code_merged_since_fe88fb5c
**Found in:** seldon:docs/reviews/2026-11-29_REVIEW-003_review_879_changed_lines_of_seldon_code_merged_since_fe88fb5c/review.md#F-03
**Governing:** AD-038-R44 as amended by ADDENDUM 17 (the guard's controls say what it does not reach), PL-018 (an OS-enforced read deny), AD-038-R50 (the reconciler's Desktop writes), the constitution's section 4 (fail loud).
**Prior art:** named per finding in the review record. Saltzer and Schroeder (1975), complete mediation: a denylist parser of shell cannot converge, so until PL-018 the controls report what it misses (F-03); SEL-065's `load_stations_config` validator (finite values, unknown keys refused) is the in-repo precedent for F-06.
**Spend:** est. 500k tokens.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/controls.py, seldon/core/reconcile.py, seldon/commands/dispatch.py, seldon.yaml, README.md, tests/
**Parts:** A 0.5, B 0.5.

REVIEW-003 found these in the code merged between fe88fb5c and 3b2d2be1 (`**Found in:**` names the first; this task remediates F-03, F-04, F-06, F-07, F-08, F-10, F-16, F-17 and F-18, each an Issue). None is of a class the review could fix itself. Each fix names its finding's Issue and carries a test that fails first.

## Part A: the guard (F-03, F-04, F-10)

- F-03: brace expansion, `$'...'` quoting, a nested `sh -c` and `$(...)` pass the guard (`seldon/core/controls.py:95`) and are not in `KNOWN_GAP_SPELLINGS`, so `try_limits` reports ok. Plant each and list it as a known gap; add no new parser spellings (PL-018 is the fix).
- F-04: `cd -P`, `cd --` and `pushd` (`controls.py:213`): skip cd's options before its target, treat `pushd` as `cd`, and plant both.
- F-10: `os.path.expandvars` (`controls.py:307`) expands with the hook's environment; treat a word holding `$` as the `shell_variable` known gap instead.

Acceptance:
- `check: python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel073 and part_a"` passes.

## Part B: the reconcile block and the docs (F-06, F-07, F-08, F-16, F-17, F-18)

- F-06: `desktop_quiet_s` (`seldon/core/reconcile.py:96`) accepts NaN and inf, and `reconcile:` accepts unknown keys; refuse both, as `load_stations_config` does.
- F-07: `classify` (`reconcile.py:299`) reads the quiet period for every class; read it only when `desktop_write` is requested, so a bad value cannot stop the merge round's event-store commits.
- F-08: `_unreconciled` (`seldon/commands/dispatch.py:421`) returns [] on `ReconcileConfigError`; c7 names the dirty paths and the configuration error.
- F-16: a task file the reconciler commits (`reconcile.py:484`) is not registered; report it (an event or a c7 row) or register it under the same lease.
- F-17: rewrite README's "Current State" (`README.md:113`) from what ships.
- F-18: add a commented `deletable:` example under `desktop_commit:` in `seldon.yaml`.

Acceptance:
- `check: python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel073 and part_b"` passes.

**This task may not:** grow the guard's parser beyond F-04's cd forms (PL-018 replaces it), or touch another repository.
