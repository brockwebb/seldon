# SEL-101: the guard reads a bare cd after a line-level HOME change, the event store has one path accessor, and the registration commit and store notices say what is true

**Status:** proposed
**Author:** REVIEW-008 (a dispatched session that did not write the reviewed code), 2026-12-02, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-02_REVIEW-008_review_2164_changed_lines_of_seldon_code_merged_since_4d5691aa
**Found in:** seldon:docs/reviews/2026-12-02_REVIEW-008_review_2164_changed_lines_of_seldon_code_merged_since_4d5691aa/review.md#F-02
**Governing:** AD-038 (R44 as amended: the guard is a denylist of spellings; R45 as amended: planted spellings and `KNOWN_GAP_SPELLINGS`), AD-034 (R43, R44: the event store's one path and its bounded lock), AD-001 (the log before the graph), SEL-087, SEL-081, SEL-085.
**Prior art:** the bash manual (`cd` with no operand changes to `$HOME`, the variable's value in the shell at that point); Saltzer and Schroeder 1975 (complete mediation; PL-018's OS-enforced deny is the root fix); idempotent upsert (`MERGE`) for projected relations.
**Spend:** est. 450k tokens.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/controls.py, seldon/core/events.py, seldon/config.py, seldon/core/graph.py, seldon/core/reconcile.py, seldon/commands/cc.py, seldon/commands/go.py, seldon/core/returns.py, seldon/core/dispatch.py, seldon/commands/dispatch.py, seldon/core/prior_art.py, seldon/core/hooks.py, tests/
**Parts:** A 1.

REVIEW-008's findings on the guard (SEL-087), the event store (SEL-081), the registration commit and the link projection, each an Issue with `found_in seldon:docs/reviews/2026-12-02_REVIEW-008_review_2164_changed_lines_of_seldon_code_merged_since_4d5691aa/review.md#<id>`. Read `review.md` there for the live reading behind each.

- **F-02** (major): `simple_commands` follows a bare `cd` to `~` read with the hook's own `HOME`; a `HOME=` assignment is honoured only on the `cd` command itself (`controls.py:361-362`). Run on this snapshot: `HOME=/tmp/p; cd && cat g/x` and `export HOME=/tmp/p && cd && cat g/x` read `cat g/x` in `/Users/brock`, not `/tmp/p`. Neither spelling is planted nor in `KNOWN_GAP_SPELLINGS`.
- **F-08** (minor): `event_store: null` passes `event_store_refusal` (`events.py:158`, `block is None` returns None), and every reader's `config.get("event_store", {}).get("path", ...)` then raises `AttributeError` (reproduced). Nine readers still carry the literal default (`hooks.py`, `dispatch.py`, `returns.py`, `prior_art.py`, `reconcile.py`, `cc.py` twice, `commands/dispatch.py` twice).
- **F-09** (minor, plausible): the store lock's holder record is under `tempfile.gettempdir()` (`events.py:203-207`), which differs between a launchd agent with no `TMPDIR` (`/tmp`) and an interactive shell (`/var/folders/.../T`), so a waiter can report "no holder recorded" while the merge round holds the lock.
- **F-10** (note): `seldon go`'s store-lock notice prints `launchctl kickstart -k gui/$(id -u)/<label>` (`go.py:680`), which ends a running pass and its session, in a briefing every agent reads.
- **F-11** (minor, plausible): the reconciler now registers Desktop task files as actor `dispatcher` (`reconcile.py:558`), so `_commit_registration_lines`' foreign-line filter (`cc.py:741-743`) accepts a concurrent dispatcher process's lines as the registration's own and commits them under "written by its registration".
- **F-13** (minor): `graph.create_link` projects every `link_created` with `CREATE` (`graph.py:86`), so a repeated assertion duplicates the edge on every path but `plan_trace_writes`, which checks first (SEL-085); a replay or two concurrent `issue update` runs still duplicate.
- **F-14** (minor): the store-lock notice compares the lease's `acquired_at` with the `st_mtime` of the store modules imported by the process running `seldon go` (`go.py:638-646`); a checkout touching the files, or `go` run from a worktree, gives a false notice.

## Part A: the guard, the store accessor, and the notices

Write each red test first and run it red on this code; then fix; then run it green.

1. F-02: plant `HOME=<dir>; cd && cat <guarded>` and `export HOME=<dir> && cd && cat <guarded>`. Either follow them (a `HOME` assigned or exported earlier on the line is what a later bare `cd` reads) or make a bare `cd` after any earlier `HOME` change read as unknown, or list the spelling in `KNOWN_GAP_SPELLINGS` with its reason, so `limits_tried` never reports `ok` over it. State which in the RESULT.
2. F-08: one accessor for the store's path, used by every reader, and `event_store: null` refused at load with a message naming the key.
3. F-09: the holder record at a path that does not depend on `TMPDIR` (a per-user path, or configured), with a test that writes it under one `TMPDIR` and reads it under another.
4. F-10: the notice says what the command ends and that it is the operator's step, not an agent's remedy.
5. F-11: the registration commit accepts only the lines its own registration wrote (by event id or session), not every line of its actor.
6. F-13: project `link_created` idempotently on `(from, rel, to)` if AD-001's replay semantics allow it, with a replay test of two identical `link_created` events yielding one edge; if it needs a new decision, record that in the RESULT and leave the code.
7. F-14: compare a digest of the store's write-path code recorded in the lease at acquire time, not file mtimes.

**This task may not:** widen the guard to any other spelling class, or change where the event store lives.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel101 or sel087 or sel081 or sel085"` passes.
