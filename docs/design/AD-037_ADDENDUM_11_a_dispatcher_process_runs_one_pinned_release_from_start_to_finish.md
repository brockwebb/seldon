# AD-037 ADDENDUM 11: a dispatcher process runs one pinned release of seldon from start to finish

**Date:** 2026-12-03. **Status:** Accepted. Implemented by SEL-114
(`cc_tasks/2026-12-03_SEL-114_a_dispatcher_process_runs_one_promoted_release_of_seldon_from_start_to_finish_and_a_finished_task_whose_supervisor_died_is_landed_by_the_next_pass.md`).
It answers factory's filing `1d8927b5`
(`cc_tasks/2026-12-02_filing_from_factory_a_running_supervisor_imports_seldons_live_checkout_and_a_merge_to_seldon_main_kills_it_at_its_own_merge.md`).
**Builds what AD-037-R18 recorded as not built** (ADDENDUM 05 section 2: "Making it an isolation (installing a pinned
copy per launch) is not built"). **Reads, does not amend:** AD-037-R14 (a check runs the tree's own code), AD-038-R3
(an MCP tool runs HEAD in a fresh process; unchanged here), AD-034-R5, R6 and ADDENDUM 03 (merge on green, block and
keep, regate in place). Five new rulings, AD-037-R26 to R30.
**Code:** `seldon/release.py` (`build`, `current`, `promote`, `rollback`, `resolve`, `child_env`, `repin`,
`running`, `source_checkout`, `hook_argv`, `session_env`); `seldon/cli.py` (`LazyGroup.main` calls `repin`);
`seldon/commands/release.py` (`promote_if_due`, `smoke`, `registered_repositories`, `seldon release ...`);
`seldon/commands/dispatch.py` (`_release_step`, `_promote_release`, `_session_env`, `_release_fields`, the hook
lines of `_session_settings`); `seldon/commands/dispatch_worktree.py` (`supervisor_env`, `own_code_moved`,
`sweep_after_merge`, the lease's `release`); `seldon/models.py`, `seldon/core/qc.py`, `seldon/core/adopt.py`,
`seldon/commands/ontology.py` (the checkout's data).
**Tests:** `tests/test_sel114_release_pin.py`, `tests/test_sel114_promotion.py`, `tests/test_sel114_supervisor_lost.py`.
**Evidence:** `docs/evidence/sel114/` (the red runs, `checkout_readers.md`, `status_probe.txt`,
`promotion_probe.txt`, the tools that made them).

## 1. Why: the count

Every consumer process imported seldon from the checkout seldon's own dispatcher merges into. The standing dispatcher
is `/opt/anaconda3/bin/seldon dispatch once`, an editable install of `/Users/brock/GitHub/seldon`; a supervisor is
`python -m seldon dispatch supervise` with `PYTHONPATH` at the launching pass's package root, which fixes the path and
not the files under it; a hook is a new process from the live tree at each call. The package holds 727 function-level
imports of `seldon`, so a long process imports much of its code long after it starts.

Counted from the record (the task's figures, checked where named), 2026-11-27 to 2026-12-02, 21 results changed
because that checkout moved:

| case | count | what happened |
|---|---|---|
| squiddy kit runs (SQ-167) | 16 runs, 14.55 h | a run's environment trace saw seldon's files change; fixed for the kit pass alone (DN-066 R-348) |
| seldon's own pass after its own merge | 2 (11-29, 11-30) | the merged `seldon.yaml` read with the code the pass started with: "unknown key(s)", exit 1 (`logs/dispatch/seldon_dispatch.20261201T161054Z.log` lines 14232 and 14486, read for this addendum) |
| factory refused every pass | 1, 57 minutes (filing `a16f4a24`) | a merge changed how the opt-in record is read; nothing stood between "merged" and "run by every consumer" |
| factory supervisors dead at their own merge | 2 (OODA-200, FAC-189, 12-02) | `ImportError: cannot import name 'store_relpath'`: the old `events` in memory, the new `reconcile` imported after SEL-101's merge |

180 of 729 dispatched runs since 11-20 spanned a commit under `seldon/` (the task's count).

The reproduction (`tests/test_sel114_release_pin.py`, red run in `docs/evidence/sel114/red_run_before_fix.txt`) is
the 12-02 death in miniature: a child holding `events`, a commit that adds a name to `events` and makes `reconcile`
import it, and the child's first import of `reconcile` afterwards. Started on the moving checkout it dies with
`cannot import name`; started on a release it runs the commit it started with.

## 2. Options, and why this one

**Chosen: immutable releases and one pointer.** A release is a `git clone --shared` of seldon's checkout at one
commit, under `$SELDON_RELEASES_HOME` (default `~/.seldon/releases/<sha>`), compiled, made read-only, renamed into
place, never edited. `current` is a symbolic link to one release, moved by `os.replace` after a candidate has been
built and smoked, keeping `previous` for a rollback. A process reads `current` once, as its first act, and runs that
release until it exits; its children are given the same release by name. Measured on this branch: a build takes 1.3 s
and 79 MB (`docs/evidence/sel114/promotion_probe.txt`; SQ-167 measured 1.3 s and 85 MB for the same clone).

Rejected, with the reason:

- **Import everything at process start.** It would have saved the two supervisors. It does nothing for a child started
  after the merge (a hook, a check, a supervisor launched late in a long pass), for the 11-29 case, or for the 57
  minutes; and SEL-079 made the CLI lazy on purpose.
- **Catch the ImportError and retry or reload.** A guard on one symptom; `importlib.reload` does not rebind names taken
  with `from ... import` (the reason `mcp_server.py` gives).
- **Hold seldon's merges while any consumer has a task between launch and merge.** SQ-069 measured that kind of lease
  at 106.4 and 533.1 minutes of waiting; factory alone runs 60 to 77 tasks a day, so seldon would seldom merge.
- **A clone per pass at seldon's HEAD** (SQ-069's form for every pass). It isolates a running process but promotes
  nothing, so the 57-minute kind stays; six repositories at a pass every 300 s is about 1,700 clones a day unless
  cached by commit, and a cache by commit is the releases directory.
- **A wheel in a virtualenv per consumer.** Standard where machines differ. Here it adds six environments to keep in
  step and a build, and `seldon/models.py`, `seldon/core/qc.py` (`SELDON_ROOT`) and `seldon/core/adopt.py` read files of
  the checkout that a wheel does not carry.

Why a clone and not an export without `.git`: `launcher_fingerprint` (`dispatcher_code`) and `mcp_call.code_line` ask
git for the commit of the running code, and they keep working unchanged in a clone.

## 3. Prior art

### Internal (first)

- **squiddy SQ-069** (proposed 2026-10-23, never registered): `git clone --shared` of seldon at HEAD per dispatched
  squiddy session, first on `PYTHONPATH`, the commit recorded. Adopted as the release's form; departed from in when the
  clone is made (once per commit, promoted, not once per launch).
- **squiddy DN-066 R-348** (SQ-167): a kit pass imports seldon from a clone at the commit it started with, asserted
  before use (`_assert_imports_environment`). Adopted: `repin()`'s exec'd process asserts `seldon.__file__` is under
  its release and exits 2 naming both paths otherwise.
- AD-037-R18 (ADDENDUM 05): a launch records the producer revision it read; the isolation was named and not built.
  This addendum builds it for seldon, and the launch record now names its `release`.
- AD-038-R3: the MCP server's tools run in a fresh process at HEAD. Unchanged (the task excludes the MCP server);
  moving the MCP child to the promoted release is follow-up 1.

### Standard practice (named, not fetched: the task's Network line is `none`)

- **Immutable versioned releases with a `current` link switched atomically, build then promote**: the deploy layout of
  Capistrano and similar tools (a `releases/` directory, a `current` symbolic link, a rollback to the previous release),
  and the general practice of an atomic `rename(2)` to switch a pointer. Adopted as the whole shape.
- **Promotion after a smoke test** (a canary or smoke stage before a release reaches every consumer): adopted as the
  candidate's smoke in every registered repository.
- **A process keeps the version it started with** (the readers-see-a-snapshot rule ADDENDUM 05 named as snapshot
  isolation, Berenson et al. 1995; there departed from for the read itself, here adopted).

## 4. Rulings

- **AD-037-R26. A seldon process started through the `seldon` console script reads `current` once, as its first act, and runs that release until it exits; a child it starts runs its release by name; `python -m seldon` is never repinned.**
  `seldon.cli.LazyGroup.main`, called with no arguments (the console script; click's runner passes them), calls
  `seldon.release.repin()` before any subcommand's module is imported: with `SELDON_RELEASE` naming a release that
  exists, or else with `current`, it `execve`s the same interpreter as `-P -m seldon` with the same arguments,
  `PYTHONPATH` led by the release root, `SELDON_RELEASE=<sha>` and `SELDON_RELEASE_PINNED=1`; the exec'd process exits 2
  unless `seldon` is imported from that root. A pinned process is not touched. With no release (none promoted, or
  `SELDON_RELEASE=live`) the live checkout runs as before, prints `release: unpinned (<why>)`, and a pass writes one
  `release_unpinned` record per condition. A pass hands its release to the supervisor (its environment, the worktree
  lease's `release`, `dispatch_launched`'s `release`), to each hook (`env PYTHONPATH=<release root> ... -P -m seldon`)
  and to the session (`SELDON_RELEASE`, and never `PYTHONPATH`, so a seldon worktree's tests and checks import the
  worktree, AD-037-R14). No code path reads `current` after `repin()` but the release commands; a process moves to a
  new release only by ending.
- **AD-037-R27. `current` moves only after a candidate has been built and has passed a smoke run in every registered repository that dispatches; a held candidate leaves `current` where it was.**
  Seldon's own pass, under its pass lease and before it launches anything, compares the configured branch's newest
  commit touching `seldon/` or `pyproject.toml` with `current`. When they differ it builds the candidate
  (`release_built`), imports every module of the package in one process under it, and runs `dispatch status` in every
  repository of the one registered list (`seldon.yaml` `prior_art.internal_roots_from`) whose `seldon.yaml` has a
  `dispatch:` block; every one must exit 0. Then `release_promoted` (`from`, `to`), or `release_held` (the repository
  that failed and the last line it printed) with one notification, and the candidate is not smoked again by a pass.
  `seldon release status | build | promote <sha> | rollback` are the operator's view and hand; run as
  `python -m seldon release ...` from the checkout they work when a release is broken.
- **AD-037-R28. Data that belongs to seldon's checkout is read from the checkout, never from a release.**
  A release is code. The model lock (`models.models_home`), the register the parallel opt-ins are read from
  (`qc.SELDON_ROOT`), the kit (`adopt._kit_dir`) and the ontology event log (`ontology._seldon_repo_dir`) read
  `seldon.release.source_checkout()`, the `source` recorded in the release's `RELEASE.json`; `repin()` exports
  `SELDON_MODELS_HOME` from it. Every other site that derives a path from the package's location means the package's
  own files and reads the release (`docs/evidence/sel114/checkout_readers.md`, all 42).
- **AD-037-R29. When a merge that seldon's own pass made changed `seldon/`, `pyproject.toml` or `seldon.yaml` in seldon's own checkout, the pass records, pushes and ends; the sweep is the next pass's.**
  The next pass starts on the merged code, or on the release that includes it. A consumer's merge of its own
  `seldon.yaml` still sweeps: that file is read by the release the consumer runs, which the merge does not change.
- **AD-037-R30. A worktree task whose supervisor is gone is landed by the next pass when its session exited 0, its RESULT is committed on its branch and its Stop gate passed; the pass hands the kept branch to the merge round under its own pass lease, and blocks the task as before when any one of those is missing.**
  Read from the record, never from the lease alone: the branch from the task's `dispatch_worktree_named` record (both
  deaths of 2026-12-02 printed `worktree None`), the exit from the session's log, the Stop gate from its `stop_gate`
  record (`allowed`) and the Parts from `part_complete`. One `supervisor_lost` record carries the last line of the
  supervisor's log; the finish is the merge round's, unchanged in its rule for evidence (a full-tier `gate_run` pass for
  the exact tree is used, otherwise the gate runs), and `dispatch_finished` carries `finished_by: pass`. No new session
  and no tokens. A holder that is alive is left alone. `seldon dispatch regate <task>` accepts, under the same
  conditions, a task already blocked `released_unfinished` or `holder_gone`.

## 5. The switch-over

No operator step, no plist or wrapper edit, no `launchctl` and no change in any consumer repository: every consumer
enters through the same console script. Before any release is promoted, `repin()` finds none and every process runs
the live checkout as before, saying so. The first seldon pass after this addendum's merge builds, smokes and promotes
the first release (R27). Each consumer's next fire (within its poll interval, 300 s) starts on it. Passes and
supervisors already running finish on what they started with. The merge that lands this addendum is itself a move of
the live checkout under processes not yet pinned; the RESULT says how the coordinator lets factory's live supervisors
finish first.

## 6. Not in this addendum (follow-ups, in order)

1. The MCP child runs the promoted release instead of HEAD, with `code:` naming it (amends AD-038-R3).
2. Release retention: keep `current`, `previous` and every release a live lease names; measure the disk (79 MB each on
   this branch) before choosing a count. Nothing is deleted until then.
3. The console script becomes a stub that does not import the live package at all, removing the milliseconds in which
   a starting process reads `seldon/__init__.py`, `seldon/cli.py` and `seldon/release.py` from the moving checkout
   (needs one reinstall by the operator).
4. A return to squiddy: its kit pass can pin to the promoted release's commit and drop its own clone, if squiddy rules so.
