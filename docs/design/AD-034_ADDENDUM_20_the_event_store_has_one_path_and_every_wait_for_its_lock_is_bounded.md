# AD-034 ADDENDUM 20: the event store has one path, and every wait for its lock is bounded

**Date:** 2026-12-01. **Status:** Accepted. Ruled and implemented by SEL-081
(`cc_tasks/2026-12-01_sel_081_the_store_lock_is_one_lock_with_a_bounded_wait_a_desktop_task.md`, task `7ddfd29e`),
from REVIEW-005's findings F-03, F-04 and F-05
(`docs/reviews/2026-11-30_REVIEW-005_review_561_changed_lines_of_seldon_code_merged_since_2869fb88/review.md`).
**Amends:** AD-034-R43 (ADDENDUM 19). R43 itself is unchanged. This addendum adds what R43 left open: which file the
lock is on, how long a waiter waits, and what may run inside the window. **New:** AD-034-R44.
**Code:** `seldon/core/events.py` (`event_store_refusal`, `lock_wait_s`, `_acquire`, `StoreLockTimeout`, the holder
record); `seldon/config.py` (`load_project_config` refuses the block); `seldon/commands/go.py`
(`_get_store_lock_notice`).
**Tests:** `tests/test_sel081_store_lock_and_reconcile.py`. All of them except the two controls are red on base
`d1f3518`: `docs/evidence/sel081/red_on_base_d1f3518.txt`.

## 1. Evidence

1. **Two names for one file (F-03, CONFIRMED).** The merge round locks `project_dir / event_store.path`
   (`dispatch_worktree.py`, via `dispatch._store_rel`). Every appender locks `events._events_path`, which is the
   hardcoded `EVENTS_FILENAME`. Readers of the store (`reconcile.governed_paths`, `cc`, `returns`, `prior_art`) read
   the key. The lock and the appends are one lock only while the key holds its default. Every seldon project on this
   machine holds the default: 22 of 22 `seldon.yaml` files read on 2026-12-01 have exactly
   `event_store: {path: seldon_events.jsonl}`.
2. **An unbounded, silent wait (F-04, PLAUSIBLE, shown red here).** `_open_locked` took `flock(LOCK_EX)`. A test
   holds the lock and starts an appending process. On base that process was still waiting when the test killed it at
   60 s. Nothing it printed named the holder or the wait.
3. **Processes on older code (F-05, note).** A process that imported seldon before the store's write path changed
   keeps the old code until it ends. The MCP server is not such a process: since MCP-001 (AD-038-R3) every tool runs
   in a fresh child on the checkout's code, so the server itself appends nothing. The processes that do append are
   the dispatcher's pass (the lease holder, which lives as long as the session it runs) and the supervisors it
   started.

## 2. Prior art

- **A bounded acquire, then fail naming the lock.** git bounds its reference lock this way with
  `core.filesRefLockTimeout`: it retries a lock it cannot take until a timeout, then fails and names the lock file.
  **From recall, not held; not relied on.** The library arm found no held copy of it (receipts below). R44 adopts
  the shape: `flock(LOCK_EX | LOCK_NB)` polled to a deadline. Nothing in R44 depends on git's particular values.
- **POSIX advisory locking.** As ADDENDUM 19 §2 already records, this is from recall and not held. The kernel drops a
  `flock` when its descriptor closes, so a holder that dies leaves no lock behind. That is why the holder record
  below says whether the recorded pid is still running.
- **W3C PROV-O delegation, for F-06** (the reconciler's record, which is not part of R44). This one is held:
  `doc_w3c_prov_o_1` in seldon-biblio, row "Delegation is the assignment of authority and responsibility to an agent
  (by itself or by another agent) to carry out a ...", receipt in
  `docs/evidence/sel081/receipts_library_prov_delegation.txt`. The agent that acted is the actor (`dispatcher`), and
  the agent it acted for is named beside it (`on_behalf_of: desktop`).
- **Receipts.** `docs/evidence/sel081/receipts_library_lock_timeout.txt` (both graphs: no row on lock timeouts);
  `docs/evidence/sel081/receipts_library_prov_delegation.txt`; `docs/evidence/sel081/receipts_internal_store_lock.txt`
  (the internal arm, every registered repository, which hit only the two decision registers, R43's own text).

### Internal

- AD-034-R43 (ADDENDUM 19). It is the lock this addendum bounds.
- **SEL-073's validation of the `reconcile:` block** (`reconcile.desktop_quiet_s`). An unknown key is refused rather
  than ignored, and so is a value that is not a finite number. `event_store:` gets the same treatment.
- AD-038-R22. An untracked file in the primary dirties the tree, and c7 then refuses every task. That is why the
  holder record lives in the system temp directory and not beside the store.

### Departed from

- **Threading a configured store path through every writer.** Rejected. Every `append_event(project_dir, ...)`
  caller and every reader would need the configuration, and that would be a second store design. REVIEW-005 F-12
  declined a store redesign as a new decision. Pinning the key costs no repository anything, because none sets
  another value.
- **A holder record beside the store.** Rejected. It would be untracked dirt in every consumer and in every test
  repository (AD-038-R22).

## 3. Rulings

- **AD-034-R44. The event store has one path, `seldon_events.jsonl`, and every wait for its lock is bounded: an `event_store.path` naming another file is refused at load, an append that is not granted the lock within `event_store.lock_wait_s` fails naming the holder, and no step inside the merge window may start a process that appends to the store.**
  Load refuses the key with `EventStoreConfigError`. It also refuses an unknown key in the block, and a
  `lock_wait_s` that is not a number above 0. A waiter polls a non-blocking `flock` every 0.05 s up to
  `event_store.lock_wait_s` (default 300 s), then raises `StoreLockTimeout` and writes nothing. The error names the
  store, the wait, and the holder: the merge round (`store_lock`) records its pid, argv and start time in
  `<tempdir>/seldon_store_locks/` and removes the record on release. The error says whether that pid is still
  running. An append holds the lock for one write and records nothing. The window runs from the journal commit to
  the fast-forward (R43). A process started inside it that appends would wait on the round, which waits on it. The
  bound turns that deadlock into this error. It does not make the step allowed. Today's window starts git and its
  hooks (`seldon hooks ...`), and those append nothing (REVIEW-005 F-04's check).

## 4. What this does not change

R43's lock, its re-check of a replaced file, its re-entrance in the holding process and its early release are
unchanged. The only change is that a wait which used to have no end now has one. A holder on older code is reported
by `seldon go` (`## Event store lock`) with the command that ends it:
`launchctl kickstart -k gui/$(id -u)/<dispatch.launchd_label>`. Running it stops the pass and the session it runs.
Otherwise the holder ends with its pass.
