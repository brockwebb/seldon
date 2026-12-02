# AD-034 ADDENDUM 24: the store lock's holder record is in a per-user directory, and the store notice compares a code digest the lease recorded

**Date:** 2026-12-02. **Status:** Accepted. Decided by SEL-101
(`cc_tasks/2026-12-02_SEL-101_the_guard_reads_a_bare_cd_after_a_line_level_home_change_and_the_event_store_has_one_path_accessor.md`,
task `2f4826a3`), from REVIEW-008 F-08, F-09, F-10 and F-14
(`docs/reviews/2026-12-02_REVIEW-008_review_2164_changed_lines_of_seldon_code_merged_since_4d5691aa/review.md`).
**Amends:** AD-034-R44 (ADDENDUM 20 section 3: where the holder record is) and ADDENDUM 20 section 4 (what `seldon
go`'s notice compares, and how it states its remedy). **Reads, does not amend:** AD-034-R43 (the lock itself).
**Code:** `seldon/core/events.py` (`holder_dir`, `HOLDER_ROOT`, `store_relpath`, `store_code`, `event_store_refusal`),
`seldon/core/dispatch.py` (`Lease._take`), `seldon/commands/go.py` (`_get_store_lock_notice`).
**Tests:** `tests/test_sel101_part_a.py`, `tests/test_sel081_store_lock_and_reconcile.py`.

## 1. Why

- **F-09.** R44's text put the holder record in `<tempdir>/seldon_store_locks/`, and the code read `<tempdir>` from
  `tempfile.gettempdir()`, which follows `TMPDIR`. A launchd agent started with no `TMPDIR` writes under `/tmp`; an
  interactive shell on macOS has `TMPDIR=/var/folders/.../T/`. A waiter in a shell that timed out on the merge round's
  lock would then report "no holder is recorded" while the round held it.
- **F-14.** ADDENDUM 20 section 4's notice compared the lease's `acquired_at` with the `st_mtime` of the store modules
  the process running `seldon go` imported. A checkout that touches those files without changing them, or `go` run
  from a worktree (which imports another copy), gave a false notice.
- **F-10.** The notice printed `launchctl kickstart -k gui/$(id -u)/<label>` as "the command that ends it", in a
  briefing every agent reads. That command ends the running pass, the session it supervises and that session's work.
- **F-08.** `event_store: null` passed the load check (an absent block and a null one were both `None`), and nine
  readers' `config.get("event_store", {}).get("path", ...)` then raised `AttributeError` away from the file.

## 2. Prior art

- The Filesystem Hierarchy Standard 3.0, section 3.18 (`/tmp`: "Temporary files"): a fixed path every process of the
  machine has whatever its environment, unlike `TMPDIR`, which POSIX (XBD 8.3) leaves to each process's environment.
  A per-user directory under it, created mode 0700 and refused when another user owns it, is the usual guard against
  a shared `/tmp` (CWE-377, insecure temporary file).
- Content addressing for "is this the same code": `controls.enforcing_code_digest` (SEL-062, AD-038-R45) already
  fingerprints the guard's code by a sha256 of its bytes, not by mtimes, for the same reason (git's own index treats
  mtimes as a hint and the content hash as the answer).

## 3. Rulings

- AD-034-R44 is amended (record `seldon:AD-034-R44`, an amend event). Its sentence "the merge round (`store_lock`)
  records its pid, argv and start time in `<tempdir>/seldon_store_locks/`" now reads: the merge round records them in
  `/tmp/seldon_store_locks-<uid>/` (`events.holder_dir`), a directory private to the user, whatever the process's
  `TMPDIR`. Also under R44: `event_store:` given as null (the key with nothing under it) is refused at load naming the
  key, and every reader takes the store's path from one accessor (`events.store_relpath`).
- ADDENDUM 20 section 4's notice now reads: the pass lease records `store_code` (a sha256 of the store write-path
  modules' bytes and the files it read) when it is acquired; `seldon go` digests the same files on disk and notes a
  live holder whose digest differs, or that recorded none (a holder from before this addendum). The notice says the
  holder ends with its pass, and that `launchctl kickstart -k` is the operator's step, not an agent's, and ends the
  pass, the dispatched session it supervises and that session's in-flight work.

## 4. What this does not change

R43's lock, R44's bounded wait, the pinned store path and the merge window's rule are unchanged. Nothing of the
store moves (SEL-101: "This task may not ... change where the event store lives").
