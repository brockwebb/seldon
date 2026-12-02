# AD-040 ADDENDUM 01: what SEL-096 built, the seal, the placement switch and the withdrawn lines

**Date:** 2026-12-02. **Status:** Accepted. Written by SEL-096
(`cc_tasks/2026-12-01_SEL-096_the_event_store_can_live_in_the_common_directory_and_be_sealed_to_its_own_ref_behind_a_switch.md`),
the first build step of AD-040 section 7. **Extends:** AD-040-R1 to R4 (how each is built) and AD-034-R44 (one store
path, read per placement). No new ruling; section 3 records two places where the build departs from the decided text,
each with its ground. **Nothing moves in any repository:** every repository, seldon included, keeps the default
placement until its own cut-over (AD-040-R5).
**Code:** `seldon/core/events.py` (the switch and the one path function), `seldon/core/event_ref.py` (seal, push,
restore, refspec, the verify findings), `seldon/core/sync.py` (replay's withdrawn lines),
`seldon/commands/dispatch.py` and `seldon/commands/dispatch_worktree.py` (the pass seals and pushes; the merge round and
the kept-events reconcile skip the store), and the callers that read the store's path.
**Tests:** `tests/test_sel096_event_ref.py`, `tests/test_sel096_store_placement.py`, `tests/test_sel096_withdrawn_lines.py`.
**Evidence:** `docs/evidence/sel096/`.

## 1. The switch

`event_store.placement` takes `working_tree` (the default: today's `<project>/seldon_events.jsonl`) or `common_dir`
(`<git common dir>/seldon/events.jsonl`). `events._events_path` (public name `events.store_path`) is the one place the
store's path is computed; it reads the placement from the seldon.yaml at the project's top level, cached by its mtime.
A linked worktree's `git rev-parse --git-common-dir` is the primary's, so a session in a worktree appends to the same
file as the primary (`tests/test_sel096_event_ref.py`, the first test). Appends keep `events.store_lock` and its bound
(AD-034-R43, R44). Two more keys are read from the same block: `seal_attempts` (default 3) and `remote` (default
`origin`). `event_store.path` stays pinned to `seldon_events.jsonl`: under `common_dir` it names the tracked placement
a repository returns to, so R44's single-path rule reads "one path per placement", as the task file states.

Every caller that joined the project directory with `seldon_events.jsonl` now asks `store_path` (the readers of
`docs/evidence/sel091/data.md` 2.1: projects, models, recall, recall audit, the prior-art lease probe, `events`
migrate-legacy-ids, `verify`'s event-log and replay checks). Every path of data.md 2.2 that exists because the store is
a tracked file asks `events.store_in_tree` and is skipped under `common_dir`, not deleted:

| path | under `common_dir` |
|---|---|
| the merge round's store lock from journal commit to fast-forward (AD-034-R43) | not taken |
| the round's dedupe of reconciled lines (R27, SEL-046) | nothing to dedupe (no reconciled ids) |
| the union validity check | the store is in no branch's writes, so it is never checked |
| the reconcile's `event_store` class (AD-038-R1) | no path (`reconcile.governed_paths` gives None) |
| `_record_own_lines`, every point the pass committed the store | seals instead (`_seal_store`) |
| registration (`cc._commit_registration_lines`), returns (`returns.py`), Desktop and MCP commits (`commit_journal_append`), the cadence commit, the models lock commit | commit no store line (`store_not_in_tree`) |
| `seldon hooks install`'s union declaration | the store is not declared `merge=union` |
| the kept-events reconcile (AD-038-R25) | nothing to carry; a withdrawn task's lines are withdrawn in place (section 4) |

## 2. The seal and its transport

`event_ref.seal` writes the store's bytes with `git hash-object -w`, a one-file tree with `git mktree` (the entry is
named `seldon_events.jsonl`, so a reversal commits the blob under the tracked name), a commit with `git commit-tree -p
<current>`, and moves the ref with `git update-ref refs/seldon/events <new> <current>` (the all-zero value when the ref
does not exist). The append-only proof is made without reading the blob: the file's first `<size of the ref's blob>`
bytes must hash, as git hashes a blob (`blob <size>\0<bytes>`), to the ref's blob id. The snapshot is read under the
store's lock, so it holds no half-written append. A lost compare-and-swap is retried from a fresh read of the ref,
`seal_attempts` times, then refused naming the attempts. The seal's commits carry the identity `seldon
<seldon@localhost>`: the machine wrote them.

The pass seals at each point it committed the store (`_record_own_lines` and the full reconcile) and pushes the ref by
name, not forced, whenever it pushes main and whenever the ref differs from origin's copy as last seen (a seal moves no
branch, so `_push_unless_tried` pushes the ref even when HEAD has not moved). A pushed ref is recorded at
`refs/remotes/<remote>/seldon/events`. A missing store file is restored from the local ref, else from that
remote-tracking copy (which also recreates the local ref); with neither, a reader that needs the store raises
`StoreMissing` naming the repository.

## 3. Where the build departs from AD-040's text, and why

1. **R3 says `seldon init` and `seldon project new` declare "the fetch and push refspec". Only the fetch refspec is
   declared** (`+refs/seldon/*:refs/remotes/<remote>/seldon/*`, by `project_new.refspec_step`, which `seldon init`
   also runs). A configured `remote.<name>.push` replaces `push.default` for every plain `git push`: git-push(1) pushes
   the configured refspecs "when the command line does not specify what to push", so declaring `refs/seldon/*` there
   would stop a plain `git push` from pushing the current branch in every repository that ran `seldon init`. The pass
   pushes the ref by name instead (`event_ref.push`), which is what R2 asks of it. The fetch side writes to a
   remote-tracking name, not to `refs/seldon/events` itself, so a fetch can never rewind a seal not yet pushed.
2. **R3's verify check reads origin's ref as the last fetch or push left it** (`refs/remotes/<remote>/seldon/events`),
   not by asking origin. `seldon verify` makes no network call anywhere else, and AD-034's "an offline machine is an
   ordinary state" holds for it too. The check lives inside the existing "Event log" check, beside the store's
   readability, so verify's check count is unchanged. It fails: no ref yet, no such remote, origin lacks the ref,
   origin's ref behind the local seal, ahead of it (a second sealer), or diverged.

## 4. The withdrawn lines (AD-040-R4)

`events_discarded` is reused, not a new type. Its payload already names the discarded ids, every compensation and
what was carried; the build adds `withdrawn_in_store: true` (the lines are still in the store), `placement` and
`child_session_id`. Replay (`sync.withdrawn_ids`, used by `full_replay` and `incremental_sync`) skips the effects of
the lines named by a record that carries the flag; a record without it (the tracked placement's, whose lines never
reached main's store) makes replay skip nothing, so a tracked store replays exactly as before. `events_discarded`
joins replay's audit-only types: it projects nothing itself.

At a kept finish under `common_dir`, a task that is not withdrawn, superseded or rejected needs nothing (its lines are
in the store). A terminal task's lines are the store's lines carrying the session's `child_session_id` that act on an
artifact; lines on an artifact the session created are carried, as under SEL-034. AD-038-R25's live compensation runs
unchanged, against the log's state without the withdrawn lines (`dispatch_worktree._compensate_discard`, shared by
both placements). No evidence file is written: the lines are in the store, named by id.

`tests/test_sel096_withdrawn_lines.py` proves the property the task file states (replay of the store with the
withdrawn lines and their record equals replay without the lines), and its control shows the skip is what makes it
hold: a session's removal of a link main's log held, which R25 leaves to the operator, is replayed when the skip is
off, and the two rebuilds then differ.

## 5. The seal's cost (AD-040 section 8)

`docs/evidence/sel096/seal_cost.py`, SEL-079's `commit_cost.py` shape, 20 rounds, each round a hooked record commit, an
in-process seal and a cold-process seal at the same load (load1 9.6 to 10.0):

| store at start | hooked commit (SEL-079's timing) | `git add` + hooked commit | seal, in-process | seal, cold process |
|---|---|---|---|---|
| empty | 0.392 s | 0.412 s | 0.131 s | 0.215 s |
| 23.4 MB (a copy of seldon's store, 2026-12-02) | 0.425 s | 0.688 s | 0.507 s | 0.580 s |

Medians. Every seal is below SEL-079's 1.4 to 1.7 s, the bound section 8 names; at the same load the seal costs less
than the commit it replaces, counting the commit's `git add` (where git hashes and writes the same blob). The seal
grows with the store, since it hashes and writes the whole file, as each record commit's `git add` does. Outputs:
`seal_cost_empty_store.txt`, `seal_cost_23mb_store.txt`.
