# SEL-127: seldon's own supervisors run the release, a release-step failure never kills the pass, a pass-made own-code merge ends the pass, and releases are retained by count

**Status:** proposed
**Author:** REVIEW-011 (a dispatched session that did not write the reviewed code), 2026-12-03, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-03_REVIEW-011_review_1912_changed_lines_of_seldon_code_merged_since_aa3a642d
**Found in:** seldon:docs/reviews/2026-12-03_REVIEW-011_review_1912_changed_lines_of_seldon_code_merged_since_aa3a642d/review.md#F-01
**Governing:** AD-037 ADDENDUM 11 (R26 a process runs one release, R27 build-smoke-promote, R29 the pass ends after an own-code merge, section 6 item 2 release retention), SEL-114.
**Prior art:** the Python command-line reference (`-m` puts the current directory first on `sys.path`, ahead of `PYTHONPATH`; `-P`, Python 3.11, removes it; `release.repin` and `smoke` already pass it); Capistrano's `releases/` directory with `keep_releases` (keep the newest N, never `current`); Nygard, *Release It!* (2007), bulkheads: a failure in one step of a loop is contained to that step.
**Spend:** est. 400k tokens.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/commands/dispatch_worktree.py, seldon/commands/dispatch.py, seldon/commands/release.py, seldon/release.py, tests/test_sel127_release_pass.py, docs/reviews/2026-12-03_REVIEW-011_review_1912_changed_lines_of_seldon_code_merged_since_aa3a642d/
**Parts:** A 1.

REVIEW-011 found, each CONFIRMED on 2026-12-03:

- **F-01 (major).** `seldon/commands/dispatch_worktree.py:927` starts the supervisor as `[sys.executable, "-m", "seldon", ...]` with `cwd=project_dir`. Without `-P`, `-m` puts the current directory ahead of `PYTHONPATH` (probe: a `pkgx/` in the cwd wins over the `PYTHONPATH` copy; with `-P` the `PYTHONPATH` copy wins). In seldon's own project the cwd is the seldon checkout, so the supervisor imports the live checkout while its environment says `SELDON_RELEASE=<sha>` and `SELDON_RELEASE_PINNED=1`, and a merge during the session reaches it (R26). `tests/test_sel114_release_pin.py:350` checks the env dict only.
- **F-02 (major).** R29 says a pass that merged a change to `seldon/`, `pyproject.toml` or `seldon.yaml` in seldon's checkout records, pushes and ends. `sweep_after_merge` (`dispatch_worktree.py:2743`) skips only its own sweep. Merges the pass makes itself (`_reap_stale` → `land_lost`, R30; `_breaker_and_stale` → `land_lost_pending` and the breaker re-merge) are followed in the same pass by `sweep()` (`dispatch_worktree.py:292`), the reconcile, the cadence and launches, all on the code the pass started with.
- **F-03 (major).** `_release_step` runs before the `try/finally` that releases the pass lease and pushes (`seldon/commands/dispatch.py:1069`). `_promote_release` catches only `ReleaseError`. The smoke's import step (`seldon/commands/release.py:102`) has no `except subprocess.TimeoutExpired`. `_dispatches` (`:72`) lets `yaml.YAMLError` and `OSError` out. A concurrent build's rename (`seldon/release.py:174`) can raise `OSError`. Any of these ends the pass before `_pass`. The candidate is never recorded `held`, so every following pass fails the same way.
- **F-06 (major).** `build` (`seldon/release.py:142`) adds a release per package commit and nothing removes one. Measured 2026-12-03: `~/.seldon/releases` held 10 releases and 892 MB less than a day after SEL-114 merged, on a disk with 48 GB free (95% used). ADDENDUM 11 section 6 item 2 deferred retention "until the disk is measured". This is the measurement.

## Part A: the release pins seldon's own supervisors, failures stay in the release step, the pass ends after its own merge, and old releases are removed

1. Write the red tests first in `tests/test_sel127_release_pass.py` and run them red on this code:
   - (F-01) The supervisor argv the launch builds, run with `cwd` set to a tree holding its own `seldon/` package and the env `supervisor_env` gives for a release root, imports `seldon` from the release root. Capture the argv by patching `subprocess.Popen` in the launch, then run it with `-c` in place of the module tail.
   - (F-03) `_release_step` in seldon's own checkout returns normally (and the candidate is recorded `release_held`) when the smoke's import step times out, and when a registered repository's `seldon.yaml` does not parse.
   - (F-02) A pass whose merge round lands a branch that writes `seldon.yaml` in seldon's own checkout makes no later sweep, reconcile or launch in that pass.
   - (F-06) Promotion keeps `current`, `previous`, every release a live lease names, and the newest N; it removes the rest.
2. Fix:
   - (F-01) Add `-P` to the supervisor argv.
   - (F-03) Turn every failure inside the smoke and build into a held candidate (`failed(...)` / `_hold`). Move `_release_step` inside the lease's `try/finally`.
   - (F-02) Have a pass-made merge whose `own_code_moved` is non-empty end the pass after record-and-push. One signal, raised from `_finish_merged`'s callers and caught in the pass, not one check per site.
   - (F-06) Remove old releases after a promotion, under the rule above.
   - N is configuration. Choose its home knowing that the running release's config loader reads the checkout's `seldon.yaml`, so a new key in it reaches older running code (the 11-29 "unknown key(s)" failure, F-02's own subject). Record the choice and its measured basis (79 to 90 MB per release) as an amendment to AD-037-R27 in the RESULT.
3. Run the tests green, then the full suite.

**This task may not:** start ADDENDUM 11 section 6's items 1, 3 or 4, or touch another repository.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel127 or sel114"` passes.
