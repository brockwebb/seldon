# SEL-218 Part A step 1: what a pinned consumer reads from seldon's primary checkout, and what seldon's pass writes

Read on 2026-12-10, with seldon at `55f7573d` (main) and factory pinned to release `5004e09da083`. Every claim names
how it was established. Nothing here was written in factory or squiddy.

## (a) What a consumer reads from seldon's primary checkout

### factory (pinned to a release since 2026-12-09T22:51:56Z)

| What | Read from | How established |
|---|---|---|
| seldon's code, for every `seldon` console-script process (factory's pass, its supervisors, its sessions' `seldon` calls) | `~/.seldon/releases/5004e09da083…/` (factory's own link `consumers/Users%brock%GitHub%factory`) | `seldon.release.resolve(env without SELDON_RELEASE, home, cwd=factory)` returned `root …/5004e09da083…, consumer /Users/brock/GitHub/factory`; the release's `RELEASE.json` is `{"sha": "5004e09da083…", "built_at": "2026-12-10T06:22:24Z", "source": "/Users/brock/GitHub/seldon"}` |
| seldon's code, for factory's own Python that does `import seldon` without the console script (factory's `scripts/*.py`) | seldon's PRIMARY checkout (the editable install) | `python -c "import seldon; print(seldon.__file__)"` in factory prints `/Users/brock/GitHub/seldon/seldon/__init__.py`; `seldon/release.py` header: only a process started through the console script is repinned |
| the model lock | `<source>/models/models.lock.yaml` (the primary) | `release.child_env`: `SELDON_MODELS_HOME = source_checkout(root) / "models"` |
| the decision register, the kit, the ontology log | the primary (`source_checkout`) | `seldon/release.py` header: "Data that belongs to the checkout … is read from the checkout the release was built from" |
| `seldon.yaml` (`release.rollout_at_utc`, `release.keep`, the registered repositories) | the primary | `release.trial_if_due(… seldon_checkout=REL.source_checkout())`, `rollout_times(checkout)`, `registered_repositories(checkout)` |
| the launchd wrapper | `/Users/brock/GitHub/seldon/scripts/jobs/seldon_dispatch.sh` (the primary) | factory's plist `com.brock.factory-dispatch.plist` `ProgramArguments` |
| seldon's task files and event store (filings, returns) | the primary and its store | `seldon cc return` and factory's tick read them; appends and commits, never code |

A trace of a factory pass with `--dry-run` was **not** run: `dispatch once --dry-run` still takes factory's pass lease
(`dispatch._dispatch_once` acquires it before testing `dry_run`), which is a write in factory and could refuse one of
factory's real fires. The table above is from the code and the resolved release instead.

### squiddy (no consumer link: runs `current`)

`~/.seldon/releases/consumers/` holds links for aacps-ai-policy, critical-thinking-ai, factory and hazbrief-mcp, and
none for squiddy (`ls`, 2026-12-10). squiddy's `seldon` processes run whatever `current` names when they start, and
its Python that imports seldon directly reads the primary. squiddy has no releases of its own, so a consumer of
squiddy (factory) reads squiddy's primary live whatever squiddy's lease says: nothing here narrows a hold on
squiddy's lease.

## (b) What seldon's pass writes, by stretch

| Stretch (in the order `dispatch._dispatch_once` runs them) | Lease phase | Writes under the primary checkout | Writes elsewhere | How established |
|---|---|---|---|---|
| release step: build, pin newcomers, smoke, promote, retain (`commands/release.promote_if_due`) | `pass` (now with stretch `release`) | nothing in the tree; event records (`release_built`, `_promoted`, `_held`, `_pinned`, `_removed`) | `~/.seldon/releases/<sha>`, `current`, `previous`, first `consumers/*` links; the smoke runs `seldon dispatch status` in each follower | `release.build` is `git clone --shared --no-checkout` of the checkout into a temporary directory, renamed under the releases home; `promote` is `os.replace` of a link there; `pin_newcomers` pins every gated repository BEFORE `current` moves |
| sweep, reconcile, cadence, OODA source, premise review, prior-art verify, launches, supervisor inspection | `pass` | task files and their commits; a cadence's `seldon.yaml` (`chore(cadence)` commit); OODA addenda (`ooda:` commit); prior-art log lines; shared append-only records; worktrees and branches under `.claude/worktrees`; event records | none | `D.commit_paths` callers: `dispatch.py` cadence (paths include `seldon.yaml`), `dispatch_ooda._land_addenda`, `prior_art.py`, `dispatch_worktree` shared-record commit |
| the scheduled run's gate (`dispatch_gate.run_scheduled`) | `gate` | nothing (it runs in `.seldon/gate_main`, a scratch checkout, gitignored) | none | `_gate_phase` around `GP.run` |
| the reach table's recording (`GR.record`, `table_from_checkpoint`) | was `pass`; now `gate`, call site `reach_record` | `.seldon/reach_record/<sha>/` only (checkpoint, unit logs, `progress.log`; gitignored runtime state no consumer reads) | none | `gate_reach.record` writes `out` (`progress.log`, `checkpoint.jsonl`); its units run in the scratch checkout `wt`; `primary=` is a root whose code reads are counted, not written |
| the table's copy and its commit (`record_reach` lines 147 to 152 at `f37d09c6`) | `pass` | `state/reach_table.json.gz` and one `record:` commit | none | `shutil.copyfile(built, dest)`, `D.commit_paths(project_dir, [table])` |
| a merge round, a regate, R30's landing | `merge` | the fast-forward of `main` (code), register numbering, journals | none | `dispatch_worktree._merge_phased`, `finish_session` |

## What follows

- The release step writes nothing a consumer reads in the primary. What it moves (`current`) is what a follower's
  next process runs; a pinned consumer's own link it does not move. So it holds a follower and not a pinned consumer.
- The recording writes nothing a consumer reads anywhere: it is the gate's case, and it takes the gate's phase.
- Every other stretch of `pass` commits tracked files a consumer can read (`seldon.yaml` among them), so it holds.
- Not in any phase: `seldon models refresh` commits `models/models.lock.yaml` daily (`models: lock rechecked …`) from
  outside the dispatcher, under no lease. A pinned consumer reads that file. It is outside this task (no consumer was
  refused or harmed by it on record) and is noted here only.

## The Library (Floyd and Jacobson 1994)

`python scripts/library.py find "Synchronization of Periodic Routing Messages"` and `… find "Floyd Jacobson periodic
timers synchronization"` in factory (read-only; the task's `have` is not a subcommand of this `library.py`, whose
commands are find, host, want, shelves): 0 works, 0 shelf copies, catalog of 13,037 works built
2026-12-10T08:32:37Z. The graph arm (`seldon prior-art search --graphs "synchronization of periodic timers random
jitter interval"`, receipts in AD-037 ADDENDUM 16 section 3) returns no text of it either. It is not held; it is
cited by metadata and marked "requires verification", and nothing in this task follows it.
