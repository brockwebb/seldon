# RESULT: SEL-081, one store lock with a bounded wait, the reconciler's own record, and the smaller REVIEW-005 findings

**Task:** `cc_tasks/2026-12-01_sel_081_the_store_lock_is_one_lock_with_a_bounded_wait_a_desktop_task.md` (`7ddfd29e`).
**Branch:** `worktree-floating-percolating-lobster`, base `d1f3518`. Not merged or completed here: the dispatcher merges
on green and completes.
**Addenda:** none exist (`2026-12-01_sel_081_*ADDENDUM*.md` matched nothing).
**Findings:** REVIEW-005 F-03 to F-09, seven Issues. Each is now disposition `fixed`, with `REMEDIATED_BY` this task
and its test as `VERIFIED_BY`. F-03, F-04 and F-05 also carry `CHANGES seldon:AD-034-R43`. The event store is
committed with this RESULT.

| Finding | Issue | Fix |
|---|---|---|
| F-03 | `40e4d874-fb04-4a60-ba71-043203ad68e5` | `event_store.path` other than `seldon_events.jsonl` refused at load |
| F-04 | `b15c0484-7718-45f2-ac03-1b9e69f3a47d` | bounded lock wait, `StoreLockTimeout` names the holder |
| F-05 | `17ef680f-bcfa-4d83-a352-9f9def84830d` | `seldon go` notice with the command that ends the holder |
| F-06 | `700caca3-a398-4d70-8169-15fb3f11c202` | actor `dispatcher`, `on_behalf_of: desktop` |
| F-07 | `80898845-4362-44ae-93bf-bfefde79215d` | the store is committed again in the same reconcile |
| F-08 | `5ff4c1e4-e6f1-4dd5-84c6-c161127ac590` | README names pyflakes |
| F-09 | `c437c223-a9a6-468d-9fa9-e0d9284816c7` | every pyflakes message gated and cleared |

**Decisions:** AD-034-R44, accepted, in AD-034 ADDENDUM 20
(`docs/design/AD-034_ADDENDUM_20_the_event_store_has_one_path_and_every_wait_for_its_lock_is_bounded.md`). Its
record is `docs/decisions/register/pending/00001_08e5d22f162f7da1_seldon-ad-034-r44_accept.yaml` and the merge
numbers it. `seldon issue update --changes seldon:AD-034-R44` was refused because a pending record is not projected
yet ("names no decision records"). F-03 to F-05 therefore link `CHANGES` to AD-034-R43, the ruling whose scope R44
completes. Linking them to R44 too is one command once the merge has numbered it (see "For the operator"). R43's text
is unchanged.

Recall used: seldon:2026-11-30_SEL-077_the_supervisors_inspection_record_premise_timeouts_and_the_smaller_review_004_findings_RESULT

The SEL-077 RESULT gave the form of the Issue trace used above: disposition `fixed`, `REMEDIATED_BY` the full task
UUID, `VERIFIED_BY` a test node. AD-034-R43, AD-038-R20 and the SEL-073, SEL-078 and REVIEW-004/005 records were read
because the task cites them. They gave this task its context but did not change the approach.

**Spend:** this session only; no model or network calls from code. The session's tokens are recorded by
`seldon dispatch part-complete --part A`.

## What changed

- **F-03, one path.** `seldon.core.events.event_store_refusal` refuses an `event_store.path` other than
  `EVENTS_FILENAME`, an unknown key, and a `lock_wait_s` that is not a positive finite number.
  `seldon.config.load_project_config` raises it as `EventStoreConfigError`. All 22 `seldon.yaml` files on this
  machine hold exactly `{path: seldon_events.jsonl}` (read 2026-12-01), so no repository is refused. The other option
  was to thread a configured path through every writer. That would be a second store design, which REVIEW-005 F-12
  declined.
- **F-04, a bounded wait.** `_open_locked` now polls `flock(LOCK_EX | LOCK_NB)` every 0.05 s up to
  `event_store.lock_wait_s` (default 300 s). This is git's `core.filesRefLockTimeout` shape. The deadline spans the
  inode re-check. At the deadline the call raises `StoreLockTimeout` and writes nothing. The configuration is read
  only on contention, so an uncontended append costs what it did. The merge round (`store_lock`) records its pid,
  argv and start in `<tempdir>/seldon_store_locks/<hash>.json` and removes the record on release. The error names
  that holder and says whether its pid is running. The record is not beside the store, because an untracked file
  there would dirty every tree (AD-038-R22). AD-034-R44 records that no step inside the window may start an
  appending process.
- **F-05, the statement and where it is read.** Since MCP-001 (AD-038-R3) the MCP server runs every tool in a fresh
  child on the checkout's code, so it never appends in process. The processes the note is about are the dispatcher's
  pass (the lease holder) and the supervisors it started. `seldon go` now prints `## Event store lock` only while a
  live lease holder acquired its lease before `seldon/core/events.py` or `kept_events.py` last changed on disk. The
  notice gives `launchctl kickstart -k gui/$(id -u)/<dispatch.launchd_label>` and says that this stops the pass and
  its session. `assemble_go_context_as_dict` has a `store_lock` key, and `tests/test_go.py`'s key contract now
  includes it.
- **F-06.** `reconcile._register_committed` registers as `dispatcher` with `on_behalf_of: desktop`, following W3C
  PROV-O delegation, which is held in seldon-biblio as `doc_w3c_prov_o_1` (receipt in
  `docs/evidence/sel081/receipts_library_prov_delegation.txt`). The property goes through
  `desktop_commit.register_committed_tasks` and `cc.register_task_file(on_behalf_of=...)` into the
  `artifact_created` payload and onto the node. `seldon/domain/research.yaml` declares it.
- **F-07.** After `desktop_write` commits anything, `reconcile()` reconciles the `event_store` class again in the
  same call. The cause is now known: registration's own commit of its lines (`cc._commit_registration_lines`) skips
  them when another writer's line is among them. The model lock's `lock_refresh_deferred` (actor `seldon-models`) is
  such a line, as main's reconcile commits `28a95a3` and `d1f3518` show.
- **F-08.** The README's `dev` extras paragraph names pyflakes. A test checks that it names every `dev` requirement
  in `pyproject.toml`.
- **F-09.** `test_sel081_no_pyflakes_message_in_the_package` fails on any pyflakes message under `seldon/`. Like
  flake8, it excuses a line marked `# noqa: <code>` for that message's code. Three lines are excused: the
  re-export in `cc.py` and the two command-registering imports in `dispatch.py`. 39 messages were cleared:
  - unused imports;
  - 17 f-strings without placeholders;
  - an unused local in `governed.py`;
  - an undefined `Optional` in `mcp_server.py:1380`. It was harmless only because annotations are lazy there.

  Line length is not gated, because the project declares no limit. The two lines F-09 named (`lane.py:182` and
  `reference_class.py:66`) were wrapped. SEL-077's F811 test is unchanged.

## Verification

- **Red first.** The new test file was run against base `d1f3518`, a `git archive` copy with only the test file
  added: 16 failed and 2 passed (`docs/evidence/sel081/red_on_base_d1f3518.txt`). The two that passed are controls:
  "a holder that releases before the deadline lets the append write" and the default-path lock equality. Each red is
  for the stated reason:
  - F-04: the appender was still waiting at the test's 60 s guard.
  - F-07: the store was left ` M seldon_events.jsonl`.
  - F-06: the actor was `desktop`.
  - F-09: 42 pyflakes messages.
- **Green on the branch.** `tests/test_sel081_store_lock_and_reconcile.py`: 18 passed. Every test file near the
  change (25 files, including `test_sel078_store_lock.py`, `test_sel073_part_b.py`, `test_dispatch_launch.py`,
  `test_dispatch_parallel.py` and `test_go.py`): 602 passed at `-n 6`.
- **Acceptance check**, run exactly as the task wrote it (`-k "sel081"`): 18 passed, 4,280 deselected.
- **Full suite** (the gate's command, `-n 6`, on `c00205e`): 4,290 passed and 8 skipped in 24 min 22 s, green on the
  first run.
- `seldon decision check`: `register: clean`.

## For the operator

Nothing is required. Once the merge has numbered AD-034-R44 you may add its `CHANGES` link. Run this in the seldon
primary checkout, in a shell, one line per Issue:

```
seldon issue update 40e4d874-fb04-4a60-ba71-043203ad68e5 --changes seldon:AD-034-R44
seldon issue update b15c0484-7718-45f2-ac03-1b9e69f3a47d --changes seldon:AD-034-R44
```

## Commits

- `52eaa7e`: the fixes, the tests and the red evidence.
- `89ddef7`, `3e0d751`, `f95ea61`, `8c84c65`: the prior-art searches' own log commits (AD-036-R11).
- `c00205e`: AD-034 ADDENDUM 20, the AD-034-R44 record and the receipts.
- This RESULT's commit: the RESULT and the event store lines of the seven Issue updates.
