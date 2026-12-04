# RESULT: SEL-127, seldon's own supervisors run the release, a release-step failure never kills the pass, a pass-made own-code merge ends the pass, and releases are retained by count

**Task:** SEL-127. **Branch:** `worktree-fuzzy-chasing-donut`, based on main at `e29f3ec9`.
**Commits:** `3348595b` (Part A: the four fixes, their tests, `release.keep`, the red run), then this RESULT.
**Addenda:** none (`ls cc_tasks/ | grep SEL-127` lists the base task only).
**Findings remediated:** REVIEW-011 F-01, F-02, F-03 and F-06
(`docs/reviews/2026-12-03_REVIEW-011_review_1912_changed_lines_of_seldon_code_merged_since_aa3a642d/`). Their Issues
already link `REMEDIATED_BY` this task (`issues.jsonl` there).

Recall used: seldon:2026-12-03_SEL-114_a_dispatcher_process_runs_one_promoted_release_of_seldon_from_start_to_finish_and_a_finished_task_whose_supervisor_died_is_landed_by_the_next_pass_RESULT, seldon:AD-037-R27

- The SEL-114 RESULT decided where `N` lives. It explains why `SMOKE_TIMEOUT_S` was kept out of `seldon.yaml`: a
  `dispatch:` key the merging pass does not know stops that pass. That is why `release.keep` is a top-level block. It
  also supplied the measured release size (79 MB) and the 1.3 s rebuild.
- AD-037-R27 is the ruling amended below.
- QC-001, AD-028, AD-038-R16, squiddy R-275, AD-034-R39 and AD-038-R12 did not change the approach.

Spend: 246,820 tokens at the Part A boundary (`seldon dispatch part-complete --part A`, wall 4,326 s), against the 400k estimate.

## The red run

`docs/reviews/2026-12-03_REVIEW-011_review_1912_changed_lines_of_seldon_code_merged_since_aa3a642d/SEL-127_red_run_before_fix.txt`
was taken on unchanged code: 12 failed, 1 passed (the `-P` interpreter probe). Each failed for the finding's reason:

| finding | what the red run printed |
|---|---|
| F-01 | `the supervisor imported .../checkout/seldon/__init__.py, not the release at .../release` |
| F-03 | `subprocess.TimeoutExpired` (the import step); `yaml.parser.ParserError` (`_dispatches`); `OSError: [Errno 66] Directory not empty` and `PermissionError` (the rename); `OSError: [Errno 5]` out of `dispatch once` |
| F-02 | `the pass went on after its own-code merge: ['sweep', '_breaker_and_stale', '_reconcile', '_launch_worktree']` |
| F-06 | `module 'seldon.release' has no attribute 'prune'`, and every release kept |

Added after the red run: one test (the planted control for unreadable leases) and one assertion (the queued task
gets no `dispatch_launched`).

## Part A

### F-01: the release pins seldon's own supervisors

`seldon/commands/dispatch_worktree.py` `_launch_worktree` now starts the supervisor as
`[sys.executable, "-P", "-m", "seldon", "dispatch", "supervise", ...]`.

The test runs a real parallel pass with `subprocess.Popen` patched for the supervisor alone and captures the argv.
It then runs that argv with `-c` in place of the module tail:
- `cwd` is a tree holding its own `seldon/` package (standing in for seldon's checkout);
- the environment is `supervisor_env(<release root>, os.environ)`.

`import seldon` now resolves under the release root. Before the fix it resolved to the cwd's package.

Not changed, but similar (outside the task's scope):
- `seldon verify --fix` starts six `python -m seldon ...` children without `-P` (`seldon/commands/verify.py:491`,
  `:500`, `:538`, `:663`, `:2159`, `:2173`). They are an operator's command, not a pinned process.
- The scaffold's commit-gate hooks run `"$py" -m seldon hooks ...` in the repository. The F-03 test fixture met this:
  a project holding a stand-in `seldon/` package fails its own `prepare-commit-msg` hook. In seldon's own checkout
  that is AD-037-R14's intent.

### F-03: a release-step failure is contained

- **The build** (`seldon/release.py` `build`). A refused `os.rename` is now handled.
  - When `<home>/<sha>` now holds a `RELEASE.json`, a concurrent build of the same commit won the race. That
    release is returned, and the temporary tree is removed.
  - Any other refusal is a `ReleaseError`.
- **The smoke** (`seldon/commands/release.py` `smoke`).
  - The import step's `TimeoutExpired` is a failure named `(import every module)`.
  - A registered repository whose `seldon.yaml` raises `OSError`, `UnicodeDecodeError` or `yaml.YAMLError` is a
    failure naming that repository and the error.
- **The bulkhead** (`_build_smoke_promote`). Any exception from the build, from reading the registered list, or from
  the smoke is a held candidate: `(build)`, `(registered repositories)` or `(smoke)`, with the exception's type and
  text. Each is recorded `release_held` and notified once, and `held_before` stops the next pass from retrying it.
  The broad catches record what they catch; none swallows it.
- **The pass** (`seldon/commands/dispatch.py` `dispatch_once`). `_release_step` now runs inside the `try` whose
  `finally` pushes and releases the pass lease. It is wrapped so that a failure outside the candidate (a git error
  reading the branch, an unreadable `current`, a store write) prints `release: step NOT done: <type>: <text>` and the
  pass goes on.
- **Tests:**
  - the smoke's import step times out → held, `_release_step` returns;
  - a registered `seldon.yaml` does not parse → held, naming it;
  - a concurrent build won the rename → its release is returned;
  - any other refused rename → held `(build)`;
  - `_release_step` raising `OSError` → `dispatch once` exits 0, `_pass` ran, and the lease is free.

### F-02: a pass-made own-code merge ends the pass

- **One signal: `seldon.commands.dispatch.OwnCodeMerged(task_id, moved)`.**
  - `dispatch_worktree._merge` takes `pass_made`. When it is set and `own_code_moved(project_dir, writes)` is
    non-empty, `_merge` raises the signal after `_finish_merged` returns, so after the finish's record-and-push.
  - The three merges the pass makes itself pass `pass_made=True`: `land_lost` (R30, from `_reap_stale` and
    `land_lost_pending`), `remerge_breaker_green` and `regate`.
  - A supervisor's merge does not set it, because the supervisor exits after its merge anyway.
- **Who catches it:**
  - `dispatch once` catches it and prints `pass ended after merging <id>: it changed what this pass runs (...); the
    sweep, the reconcile and any launch are the next pass's (AD-037-R29)`. Its `finally` then pushes and releases the
    lease.
  - `_breaker_and_stale` contains each step's failures, so it re-raises this one explicitly.
  - `seldon dispatch regate` (an operator's command that calls `land_lost` and `regate`) catches it and says the
    merge changed seldon's own code.
- **The in-place launch** (`_launch_inplace` → `finish_session` → `_merge`) is not flagged.
  - In the serial pass it is the last step.
  - In the parallel pass, `plan_launches` launches an exclusive task alone, so nothing follows it either.
  - Flagging it would raise through the in-place launch's own cleanup for no step saved.
- **The test.** A dead supervisor's green branch writes `seldon.yaml` (a comment line). A second task is queued.
  `source_checkout()` names the project.
  - The parallel pass lands the branch (`finished_by: pass`, `merged`).
  - It makes no call to `sweep`, `_breaker_and_stale`, `_reconcile`, `_cadence`, `_launch_worktree` or
    `_launch_inplace`, and writes no `dispatch_launched` for the second task.
  - It exits 0, with `main` equal to `origin/main`.

### F-06: releases are retained by count

- **`seldon/release.py`:**
  - `releases(home)` lists every release, newest build first. It skips the links, hidden entries (`.building-*`,
    a link being made) and directories without `RELEASE.json`.
  - `prune(home, keep, protect)` removes every release but `current`, `previous`, the protected shas and the newest
    `keep`. It returns `{removed, kept, failed}`. A release that cannot be removed is named in `failed` and the rest
    go on. A `keep` that is not an integer of at least 1 raises.
- **`seldon/commands/release.py` `retain`**, run by `_build_smoke_promote` after a promotion (so by the pass and by
  `seldon release promote` alike):
  - It reads `release.keep` from the checkout's `seldon.yaml` (`retention_keep`).
  - It reads the releases named by every live lease, the pass lease and each worktree lease, in each registered
    repository that dispatches (`leased_releases`, over `_leases`, the reader `release status` uses).
  - It prunes, and writes one `release_removed` record (`removed`, `kept`, `failed`, `keep`, `leased`) when
    anything was removed or failed to be.
  - When the count or any repository's leases cannot be read, it removes nothing and returns `{skipped: why}`.
  - The pass prints one line either way (`retention_line`).
- **Tests:**
  - the unit rule (keep 2, a lease on the oldest, `current` and `previous` mid-list, a `.building-*` directory
    untouched);
  - bad counts refused;
  - four real promotions with `keep: 1` and a live worktree lease on the first: only the second release is removed;
  - the planted control: a registered repository whose dispatch config does not load stops every removal;
  - no `release.keep`: nothing removed and the reason returned;
  - seldon's own `seldon.yaml` carries the count.

## AD-037-R27, amended (SEL-127)

R27 stands as written, with three additions:

1. **A failure of the step is the candidate's.** Every failure of a candidate's build, of reading the registered
   list and of its smoke is the candidate's: it is recorded `release_held` with what failed and notified once, and
   no later pass smokes it again. A failure of the release step outside the candidate is printed. Neither ends the
   pass. The step runs inside the pass lease's `try/finally`.
2. **Retention after each promotion.** After each promotion, the releases home keeps:
   - `current` and `previous`;
   - every release named by a live lease (the pass lease or a worktree lease) in any registered repository that
     dispatches;
   - the newest `release.keep` releases by build time.

   Every other release is removed, and one `release_removed` record says which. When the count or any repository's
   leases cannot be read, nothing is removed and the pass says why.
3. **Where `N` lives.** `N` is `release.keep`, a top-level block of seldon's own `seldon.yaml`, set to 5.
   - **Why not under `dispatch:`.** The release that is running when a key is merged reads this file. The
     `dispatch:` sub-blocks (`stations`, `ooda`, `gate`, `hive`, `verdict_work`, `gate_record`) refuse keys they do
     not know: that is the 11-29 "unknown key(s)" exit, and F-02's subject.
   - **Why the top level is safe.** No code validates `seldon.yaml`'s top-level keys. `load_project_config` checks
     `event_store:` alone, and a grep of `seldon/` finds no iteration over the file's top-level keys. So the running
     release reads past the new block.
   - **The measured basis (2026-12-04,** `du -sh ~/.seldon/releases/*/`**):**
     - 18 releases of 80 to 83 MB, 1.4 GB in all, built between 2026-12-03 01:13 and 12-04 00:29 (about 18 a day);
     - 57 GB free, 94% used;
     - 79 MB measured by SEL-114, 85 MB by SQ-167.
   - **Why 5.** It is Capistrano's `keep_releases` default (named, not fetched: the task's Network is `none`). It
     bounds the newest at about 415 MB, plus `current`/`previous`/leased when older. Today's 18 drop to at most 7 at
     the first promotion after this merges.
   - **Why a removed release costs little.** It rebuilds in 1.3 s (`seldon release build <sha>`), so depth beyond 5
     buys little.

This amends ADDENDUM 11 section 6 item 2 ("nothing is deleted until then"): the measurement is the one above.

## Checks

- `python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel127 or sel114"`:
  48 passed, 5,095 deselected, in 195 s.
- `tests/test_sel127_release_pass.py` alone: 14 passed.
- Full suite (`python -m pytest tests/ -q -p no:cacheprovider -n 6`, this worktree on `PYTHONPATH`, at `3348595b`):
  5,135 passed, 8 skipped, 0 failed, in 2,633 s; `EXIT=0`.

## Not done, and follow-ups

- **Not done, as the task says:** ADDENDUM 11 section 6 items 1, 3 and 4 were not started, and no other repository
  was touched. No release was removed by hand. The first promotion after this merges removes the old ones under the
  rule.
- **Writes outside the Touches line** (reported at the merge as undeclared):
  - `seldon.yaml`, for `release.keep`: the task asked for `N` in configuration and for the choice of its home.
  - The red run, filed under the REVIEW-011 directory, which the Touches line names.
- **Follow-up (not filed):** `seldon verify --fix`'s six `python -m seldon` children lack `-P` (listed under F-01).
  They are not pinned processes, so R26 does not reach them. They are listed here for the next review.
