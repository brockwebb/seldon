# RESULT: SEL-101, the guard reads a bare cd after a line-level HOME change, the event store has one path accessor, and the registration commit and store notices say what is true

**Task:** `cc_tasks/2026-12-02_SEL-101_the_guard_reads_a_bare_cd_after_a_line_level_home_change_and_the_event_store_has_one_path_accessor.md`
(`2f4826a3`).
**Branch:** `worktree-pure-mixing-hinton`, base `12d850a4`. Not merged or completed here: the dispatcher merges on
green and completes.
**Addenda:** none exist (`*SEL-101*ADDENDUM*.md` matched nothing).
**Findings:** REVIEW-008 F-02 (`573dcd97`), F-08 (`d7fc8dd2`), F-09 (`0603fb29`), F-10 (`d03b5ee3`), F-11
(`0abfb1f0`), F-13 (`de85d42c`), F-14 (`5e3e4707`). Each is now `disposition: fixed` with its `VERIFIED_BY` tests;
F-08 and F-09 also carry `CHANGES seldon:AD-034-R44`. The `REMEDIATED_BY 2f4826a3` edges were already there from
REVIEW-008's `issues` run, so they were not passed again (SEL-085).

**Commits:**
- `8ec284e2`: the fixes, the tests (`tests/test_sel101_part_a.py`, new) and two edits to older tests that pinned the
  behaviour this task replaces (below), with the red-run and duplicate-edge evidence.
- Last commit: AD-034 ADDENDUM 24, the pending `AD-034-R44` amend record, the Issue-trace events and this RESULT.

Recall used: seldon:2026-12-01_SEL-087_the_session_guard_follows_a_bare_cd_and_a_wrapped_cd_or_lists_them_as_known_gaps_RESULT
(its rule of reporting a related spelling as a known gap rather than widening the parser, and its control-of-control
run from a sibling of the guarded directory, are what F-02 does here). The other hits (SEL-085 and SEL-062 RESULTs,
SEL-074's kept tree, AD-038-R44, AD-029, AD-038-R1, arnold ADR-010) did not change the approach; SEL-085's facts came
from its test file.

## Red first

`docs/evidence/sel101/red_run_before_fix.txt`: `tests/test_sel101_part_a.py` on the unchanged code, 34 failed and 6
passed. The 6 are controls that already held: the two "a HOME change the line may not make" lines (the old code read
the hook's home, which is one of the homes the new code reads), the three lines whose HOME change points away from
the guarded directory's parent (not refused before or after), and the dead-holder notice (silent before and after). The behavioural reds include every F-02 spelling (12), `unset HOME; cd; ...`, and the replay of two
identical `link_created` lines (`assert 2 == 1`).

## Part A, item by item

| Item | Finding | What was done | Where |
|---|---|---|---|
| 1 | F-02 | **Followed.** A bare `cd` reads the HOME the line has set before it, not the hook's. `_line_home_change` reads a command of assignments alone (`HOME=dir`, `FOO=1 HOME=dir`), a `HOME=` operand of `export`/`declare`/`typeset`/`local`/`readonly` (also after `builtin`/`command`), and `unset HOME` (bash then refuses `cd`, "HOME not set", and the line stays). The parser does not follow a conditional (`false && HOME=x`) or a subshell (`(HOME=x)`), so a bare `cd` is read in **every** HOME the line may hold by then, the one it began with among them: it can only add refusals, never miss the real one. Two plants: `home_assigned_cd` (`HOME=<parent>; cd && cat <name>/planted-control`) and `home_exported_cd` (`export HOME=<parent> && cd && ...`). | `seldon/core/controls.py` |
| 1 | F-02, same root | **Known gap** `home_reassigned_tilde`: after `HOME=dir;` bash expands a later `~` or `$HOME` word to `dir` ("Tilde Expansion"), while `_expand` reads both as the hook's home. Following it would widen the guard to another spelling class, which this task may not do, so it is planted in `KNOWN_GAP_SPELLINGS` and `limits_tried` reports it as `known_gap`, never `ok`. | same |
| 2 | F-08 | `events.store_relpath(config)` is the one accessor: it validates the block (`event_store_refusal`) and returns the path. Every reader uses it: `hooks.py`, `core/dispatch.py`, `returns.py`, `reconcile.py`, `commands/cc.py` (twice), `commands/dispatch.py` (`_store_rel`, which its four callers and `dispatch_worktree.py` go through) and `models.py`. `event_store:` with nothing under it (YAML null) is refused at load: "seldon.yaml \`event_store:\` is null (the key with nothing under it); give it a mapping ... or remove the key". No repository on this machine has a null block (all 22 `seldon.yaml` files read). `prior_art.py`, which the review listed, reads no store path today. | `seldon/core/events.py` and the readers |
| 3 | F-09 | The holder record is under `/tmp/seldon_store_locks-<uid>/` (`events.holder_dir`, root `HOLDER_ROOT`), created 0700 and refused when it is not a directory this user owns, whatever `TMPDIR` says. Python's `os.confstr` has no name for Darwin's per-user temp directory on this machine (checked), and a configured key would have to be read the same way by every process, so a fixed per-user path was chosen. | `seldon/core/events.py` |
| 4 | F-10 | The notice now says the holder ends with its pass ("nothing needs doing for that"), that `launchctl kickstart -k` is "the operator's step, not an agent's: a dispatched or interactive agent reading this must not run it", and that it "ends the running pass, the dispatched session it supervises and that session's in-flight work". | `seldon/commands/go.py` |
| 5 | F-11 | `register_task_file` runs its body inside `events.capture_appends()`, which collects the event ids this context appends (a `ContextVar`, so another thread or process is never counted). `_commit_registration_lines` commits only when every appended line's event id is in that set; otherwise it returns `foreign_lines` with the foreign lines' event types. The actor filter is gone. Lines the registration writes in its own process (the model lock's refresh among them) are now its own and go in its commit. | `seldon/core/events.py`, `seldon/commands/cc.py`, `seldon/mcp_server.py` |
| 6 | F-13 | **Projected idempotently; no new decision needed.** `graph.create_link` is `MERGE (a)-[r:REL]->(b) ON CREATE SET r = $props`. AD-001 says the graph is a projection rebuilt from the log; it says nothing of an edge's multiplicity, and the projection already treated the relation as a set (`remove_link` deletes every copy). The live graph's repeated pairs (`scripts/sel101/duplicate_edges.py`, `docs/evidence/sel101/duplicate_edges_2026-12-02.txt`) were 78 `REMEDIATED_BY` pairs, none with properties, and no other type, so no relation means anything by its multiplicity. The first assertion's properties stay. Replay test: two identical `link_created` give one edge, and `link_removed` then `link_created` gives one again. Concurrency: `MERGE` between two bound nodes is the operation Neo4j itself serialises; I did not measure two concurrent `issue update` runs here. | `seldon/core/graph.py` |
| 7 | F-14 | `Lease._take` records `store_code` (`events.store_code()`: a sha256 over the store write-path modules' bytes and the absolute files it read). `seldon go` digests the **same files** on disk and notes a live holder whose digest differs, or that recorded none (a holder from before SEL-101). No mtimes. `STORE_WRITE_PATH_MODULES` moved from `go.py` to `events.py`. The per-worktree supervisor lease is not read by `go` and is unchanged. | `seldon/core/events.py`, `seldon/core/dispatch.py`, `seldon/commands/go.py` |

### Older tests changed, and why

- `tests/test_sel081_store_lock_and_reconcile.py::test_sel081_go_is_silent_for_a_current_or_dead_holder`: "current"
  was a lease whose `acquired_at` was in the future (the mtime rule F-14 replaces). It now writes the current
  `store_code`. The `_lease` helper takes an optional `store_code`.
- `tests/test_sel085_trace_links_idempotent.py::test_sel085_dedupe_links_collapses_a_repeated_edge_and_a_replay_agrees`
  made its duplicate with two `link_created` events, which F-13 now projects as one edge. The duplicate
  `dedupe-links` repairs is one an older `CREATE` projection left, so it is planted that way (one raw `CREATE`). The
  replay at the end still agrees (one edge).

## Rulings

- **AD-034-R44 amended** (pending record `docs/decisions/register/pending/00001_28aa1ea57c3aef33_seldon-ad-034-r44_amend.yaml`,
  numbered at merge), written in **AD-034 ADDENDUM 24**
  (`docs/design/AD-034_ADDENDUM_24_the_store_locks_holder_record_is_per_user_and_the_store_notice_compares_a_recorded_code_digest.md`):
  the holder record's directory (F-09), the null block refused, and the one accessor (F-08). The addendum also restates
  ADDENDUM 20 section 4's notice (F-10, F-14). No bold ruling label was added; the AD-034 base is in the prior-art
  baseline and addenda are exempt at commit, as ADDENDUM 20 to 23 were.
- AD-038-R44/R45 are not amended: R44 as amended already says the guard reads a Bash command's words as its `cd`s move
  them, and R45 as amended says each planted spelling is tried and a known gap is reported. This task adds two plants
  and one known gap under those rules.

## Acceptance

`check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel101 or
sel087 or sel081 or sel085"`: 109 passed, 4,655 deselected, 83 s (at `8ec284e2`).

## Full suite

`-n 6`, detached (`start_new_session` launcher), 2026-12-02.

- First run, at `8ec284e2`: 4,754 passed, 8 skipped, **2 failed**, 24 min 35 s, `EXIT=1`. Both failures were tests
  pinned to what this task changed: `tests/test_verify_reltype_case.py::TestFindNoncanonicalRelTypes::test_lowercase_type_is_reported_with_count`
  made its two offending edges as two identical `create_link` calls on one pair, which F-13 now projects as one (it
  now uses two pairs), and `tests/test_sel100_verdict_work_per_family.py::test_sel100_registration_passes_its_configured_bound_to_the_verify`
  read `register_task_file`'s source, whose body F-11 moved into `_register_task_file` (it now reads that).
- Second run, at `d4a6074f` (those two edits committed): **4,756 passed, 8 skipped, 0 failed**, 28 min 5 s, `EXIT=0`.

`seldon verify` on the branch: the decision register verifies with the one pending amend; prior art passes. Its two
✗ rows name files this task did not touch (`File hashes`: three design docs outside this diff) and the worktree's
missing, gitignored governed catalog (`Governed docs`).

## Limits stated, not fixed

- `home_reassigned_tilde` (above) is a known gap, reported, not parsed. PL-018's OS-enforced deny remains the
  root-cause fix for every spelling class.
- A HOME set by `read HOME`, `printf -v HOME`, `eval`, `source` or a function is not followed; those are the
  `nested_shell`/`shell_variable` classes already listed.
- F-14's digest is read at acquire, seconds after the pass imported the modules; a change inside that window is not
  seen (stated in `events.store_code`).

## Spend

One session; est. 450k tokens in the task file. `seldon dispatch part-complete --part A` measured 513,499 tokens and
10,328 s wall at its run, 14 percent over the estimate. Most of the wall clock was two full suites (25 and 28 min) on a
loaded machine.
