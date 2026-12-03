# Review: the change_one.diff of the seldon worktree zany-swimming-gray

**Scope note.** The worktree is not the snapshot the diff ends at. HEAD is 16ad76fb. On disk, `seldon.yaml`, `seldon/core/event_ref.py`, `seldon/commands/events.py` and `seldon/core/dispatch.py` hash to different blobs than the diff's post-image (for example, the diff says `seldon.yaml` 55a5bd4d, the disk has fb8d546e). The disk version adds SEL-103's cut-over, and **`seldon.yaml:7` sets `event_store.placement: common_dir`**. So the common_dir code paths this diff adds are live in this repository, not dormant behind a default. Every citation below is against the file on disk.

**Suite and lint.** I did not run the suite, as the dispatcher instructed. `python -m pyflakes` over the changed modules reports 3 unused imports: `seldon/commands/cc.py:1044` and `seldon/commands/dispatch.py:3449` and `:3451`. All three carry `# noqa: F401`, so the ruff/noqa gate would pass them. I found no other lint output.

## Removed or changed guard lines, and what guards each now

| Removed or changed line (diff) | What it guarded | Where the snapshot guards it now |
|---|---|---|
| `env PYTHONPATH=.` in `gate_command` and slice `test_command` | The worktree's own code wins imports | `seldon.yaml:239`, `:349`: `.` is still first, and the runner's path follows it. Kept. |
| `resolve_after_refs(..., refuse_filings=True)` in `read_after` | An After ref may not name a filing | `seldon/commands/cc.py:464`. Kept. |
| Actor filter `{actor, GOVERNED_ACTOR}` in `_commit_registration_lines` | Registration commits only its own store lines | `seldon/commands/cc.py:768`, filtering by event id from `capture_appends`. Stronger. The sibling filter at `seldon/core/returns.py:635` is still by actor (L2-5). |
| `config.get("event_store", {}).get("path", …)` at nine readers | The store's path | `seldon/core/events.py` `store_relpath`, which validates the block. Kept. |
| c2: every predecessor must be satisfied (`dispatch.py` evaluate) | Finish-to-start order | `seldon/core/dispatch.py:3099` now drops `writes` predecessors. Mutual exclusion stands in for them at `dispatch.py:747`, but only against dispatcher claims and lane tasks (L1-3). |
| `parse_concurrency`: `"exclusive": True` default, and "a non-exclusive task must declare Touches" | Undeclared tasks run alone | `seldon/core/dispatch.py:580`, `:592`, now conditional on `optimistic`. That is gated by `seldon/core/optimistic.py:124`, which a baseline status can never print passes (L1-2). |
| `EV.store_lock(...)` around the merge round | No append lands between the journal commit and the fast-forward | `seldon/commands/dispatch_worktree.py:2124`: only `if in_tree`. Under common_dir the fast-forward does not touch the store. It still holds for branches created after the cut-over; see L1-4. |
| `KE.reconciled_ids(...)` dedupe in `_merge` | A merged branch never re-adds store lines main already holds | `dispatch_worktree.py:1982`: only `if in_tree`. Under common_dir nothing carries a kept branch's tracked-file lines. The cut-over's readiness check covers this only at cut-over time (`event_ref.py:380`). |
| `_store_code_changed_at` mtime test in `go.py` | `seldon go` warns when a lease holder runs stale store code | `seldon/commands/go.py:657`, comparing a digest recorded in the lease. Stronger. |
| `Path(tempfile.gettempdir())/HOLDER_DIR_NAME` | Where the lock holder records itself | `seldon/core/events.py:442`, `:451`: `/tmp`, per user, mode 0700, owner checked. Stronger. |
| `verify_missing` called with no bound | A missing verdict is produced at registration | `seldon/core/governing_commit.py:242`: bounded by a daemon thread that is abandoned, not stopped (L2-4). |
| `CREATE (a)-[r:…]->(b)` in `graph.create_link` | One edge per assertion | `seldon/core/graph.py:95`, `MERGE … ON CREATE SET`. A repeat assertion's properties are dropped from the projection. For `precedes`, `precedence.py:894` refuses a differing kind only when `kind is not None`. |
| `read_pairs` in `transition_warnings` | `task start` warns about predecessors that have not finished | `seldon/core/precedence.py:1096`, `read_waiting_pairs`. A `writes` partner that is in progress no longer warns. Nothing else guards this (L1-3). |
| `_ID_RE` (bare AD/DN ids) in `governing_notes` | Which notes govern a task | `seldon/core/prior_art.py`, the qualified regex: a `<repo>:` id resolves only in that repo. Narrower, as intended. |
| `touched.append("seldon_events.jsonl")` in `models.refresh` | The model lock commit carries the store | Kept for `working_tree` only. Correct under common_dir. |
| `verdict_work.plan`: `filed` keyed by note, every filing that has not ended is `running` | One verdict agent per note | `seldon/core/verdict_work.py`: a filing `proposed`/`blocked` for 24 h counts as ended and is no longer `running`. The stalled task can still launch beside the new filing; total filings stay bounded by `max_filings_per_note`. |

## Lens 1: Scope and invariants

**L1-1**
- **Severity:** major
- **Location:** `seldon/core/events.py:53`, `seldon/core/events.py:266`
- **Evidence:**
  ```
  path = common_dir_store(project_path)
  if not path.exists():
      event_ref.restore(project_path, path)   # returns False: no ref, no tracking ref
  return path
  ...
  append_text(_events_path(project_path), payload)   # O_CREAT: a new, history-less store
  ```
  Readers raise `StoreMissing` in this state (`events.py` `read_events_uncached`, `_scoped_read`, `event_count`). Writers do not.
- **Why it matters:** AD-040-R3 says a store is restored from its ref. A plain `git clone` of this repository does not fetch `refs/seldon/*`: the fetch refspec is local config, and `seldon.yaml:7` is already `common_dir`. In that clone, the first `seldon` write creates a one-line store. After that, readers succeed on the truncated history, the pass seals a new root commit, and `push` fails non-fast-forward every pass. `verify` then says "origin lacks" the ref, which is false. The real history is split off silently.
- **Fix:** In `append_events`, under `common_dir`, refuse with `_missing(...)` when the store and both refs are absent and HEAD's history ever tracked `event_store.path` (`git log -1 --format=%H -- seldon_events.jsonl` non-empty). Allow creation only in a repository whose history never had a store. Add a test: clone without `ensure_refspec`, call `append_event`, assert `StoreMissing`.

**L1-2**
- **Severity:** major
- **Location:** `seldon/core/optimistic.py:196`, `:220`, `:264`
- **Evidence:** A record stating `last 7 days: 0 finish(es), 0 blocked on overlapping writes (0 rebase_conflict, 0 regate_red on overlap). merge=union` produces `{'finishes': 0, 'share': None, 'problem': None}`. I probed this. It counts as an opt-in, and `state()` then prints "not above the baseline" forever, because `above` requires `base["share"] is not None`.
- **Why it matters:** R45's operator gate requires a baseline "as `seldon dispatch status` prints it". Status prints "no finish in the last 7 days" for zero (`reading_words`), never this form. So the gate accepts a baseline that measured nothing, and R45's return-to-declared rule can then never fire. The numbers are also never checked against the store's reading at the record's date.
- **Fix:** In `readings`, set `problem = READING_NO_BASELINE` when `baseline["finishes"] == 0`. Optionally add `READING_MISMATCH` when `reading(events, now=record date)` differs from the stated figures. Add the zero-finish case to the parametrize in `tests/test_sel098_optimistic_launch.py:78`.

**L1-3**
- **Severity:** minor
- **Location:** `seldon/core/dispatch.py:3099`, `:747`; `seldon/core/precedence.py:1096`
- **Evidence:** `in_flight = [r["task_id"] for r in running] + [h["task_id"] for h in lane_held]`. Here `running` means dispatcher claims. c2 no longer waits for a `writes` predecessor, and `transition_warnings` no longer reports it.
- **Why it matters:** "Never run at once" (AD-034-R48) holds only against dispatcher-claimed sessions. A `writes` partner `in_progress` in a Desktop or interactive session, or a blocked task with a kept branch under `declared`, is not excluded, and `task start` no longer warns about it.
- **Fix:** Build `in_flight` from graph state `in_progress` as well as claims. Have `transition_warnings` warn on any `writes` partner in `in_progress`.

**L1-4**
- **Severity:** note (plausible, not reproduced)
- **Location:** `seldon/core/events.py` `placement()`; `seldon/commands/dispatch_worktree.py:1982`, `:2124`
- **Evidence:** `placement(project_path)` reads `seldon.yaml` from the path given. A kept branch created before the cut-over carries `seldon.yaml` with no `placement` and a tracked `seldon_events.jsonl`.
- **Why it matters:** If such a branch is redriven, its session appends to the worktree's tracked file. The common_dir merge round neither carries nor dedupes those lines, so they could be lost. The cut-over refuses unreconciled kept trees only at cut-over time (`event_ref.py:380`).
- **Fix:** Resolve placement from the primary checkout's `seldon.yaml` (`cross_project._anchor`), not from the worktree's. Alternatively, refuse a redrive of any branch whose `seldon.yaml` placement differs from main's.

## Lens 2: Correctness

**L2-1**
- **Severity:** major
- **Location:** `seldon/commands/verify.py:1970`; `seldon/commands/dispatch.py:655`, `:662`
- **Evidence:** `origin_findings` docstring: "the store has lines the ref lacks is not a finding". `_seal_store` catches `SealRefused`, prints, and returns `{"reason": "seal_refused"}`.
- **Why it matters:** Under common_dir, the append-only proof moved from git's HEAD blob to the seal. A truncated or rewritten store, which is exactly what that proof exists to catch, now produces one stderr line per pass while dispatch continues. Nothing in `seldon verify` fails it.
- **Fix:** In `check_event_log`, under common_dir, fail when the store does not begin with the ref's blob: `git_blob_id(data[:size]) != blob`, as `seal()` checks. Make `_record_own_lines` hold the pass (a c7-class refusal) on `seal_refused` for the not-an-append reason, keeping retry for a lost compare-and-swap.

**L2-2**
- **Severity:** minor
- **Location:** `seldon/commands/cc.py:1615`; `seldon/core/dispatch.py` `parse_after`
- **Evidence:** `after_kinds = {pred: kind for pred, kind in after_edges_declared if kind}`. "Two kinds for one ref" is checked per stem string. A stem and an id prefix naming the same task are not compared.
- **Why it matters:** `X (reads), 1a2b3c4d (writes)`, both naming one task, passes the parse. `write_after_edges` then calls `add_chain` twice. The second call raises "already recorded as …" after `create_artifact` has run, leaving a registered task with a half-written After.
- **Fix:** After `resolve_after_refs`, refuse a resolved id that appears twice with different kinds, before anything is created.

**L2-3**
- **Severity:** minor
- **Location:** `seldon/core/precedence.py:902`
- **Evidence:** `cycle = cycle_if_added(working, before, after)`, where `working` includes `writes` edges.
- **Why it matters:** A `writes` edge orders neither task (AD-034-R48). Yet A→B (writes) plus B→A (order) is refused as a cycle.
- **Fix:** Run cycle detection over non-`writes` pairs only.

**L2-4**
- **Severity:** minor
- **Location:** `seldon/core/governing_commit.py:242`, `:260`
- **Evidence:** `t = threading.Thread(target=run, name="registration-verify", daemon=True)`. Past the bound, the thread runs on. At CLI or MCP-child exit it is killed with no `library.close()`.
- **Why it matters:** Inside a dispatcher pass, an abandoned verify keeps running alongside later registrations and commits. Its query-log appends land in the tree after the registration commit. A daemon kill skips cleanup of a rebuilt release's temporary index.
- **Fix:** Run the bounded verify in a subprocess (`python -m seldon prior-art verify`) and kill it at the bound. That is a real timeout, with no orphaned writer.

**L2-5**
- **Severity:** minor
- **Location:** `seldon/core/returns.py:635`
- **Evidence:** `elif {str(e.get("actor")) for e in appended["events"]} - {actor}:`
- **Why it matters:** This is the same defect REVIEW-008 F-11 fixed in `cc.py`: a concurrent process with the same actor has its lines committed as the return's own.
- **Fix:** Wrap `_complete_at_filing`'s writes in `events.capture_appends()` and filter by event id, as `cc.py:768` does.

## Lens 3: Security and egress

**L3-1**
- **Severity:** major
- **Location:** `seldon/core/controls.py:423`, `:432`
- **Evidence:** I ran `simple_commands` against `/w`:
  ```
  HOME=/tmp/p; cd && cat x/y           -> ['/Users/brock', '/private/tmp/p']
  HOME+=/GitHub; cd && cat x/y         -> ['/Users/brock']
  printf -v HOME /tmp/p; cd && cat x/y -> ['/Users/brock']
  read HOME <<< /tmp/p; cd && cat x/y  -> ['/Users/brock']
  ```
- **Why it matters:** The new HOME tracking misses `HOME+=`, `printf -v HOME` and `read HOME`. `HOME+=/GitHub; cd && cat <sibling>/<file>` reaches a guarded sibling while the guard reads `~/<sibling>`. None of these spellings is in `PLANTED_SPELLINGS` or `KNOWN_GAP_SPELLINGS`, so `limits_tried` reports ok over a gap.
- **Fix:** Treat any simple command that names `HOME` as a write target (`NAME+=`, `printf -v`, `read`, `mapfile`, `getopts`) as moving the line's HOME to unknown, so later commands are read against every directory seen (`heres = list(seen)`). Add the three spellings as planted controls.

**L3-2**
- **Severity:** note
- **Location:** `scripts/sel101/duplicate_edges.py:14`
- **Evidence:** `user = os.environ.get("NEO4J_USER") or os.environ.get("NEO4J_USERNAME") or "neo4j"`
- **Why it matters:** A silent default credential, against `~/GitHub/CLAUDE.md` §4.
- **Fix:** Require the variable and fail naming it.

## Lens 4: Tests

**L4-1**
- **Severity:** major
- **Location:** `tests/test_sel096_event_ref.py:230`
- **Evidence:** The clone test calls `ER.ensure_refspec(clone)` by hand before reading. No test appends in a clone without the refspec. `test_a_seal_writes_the_store_to_the_ref_by_plumbing_alone` (`:92`) encodes "a write creates a missing store" as correct.
- **Why it matters:** The suite proves the restore path only when the operator already ran the step that L1-1 is about.
- **Fix:** Add `test_an_append_in_a_clone_without_the_ref_refuses` and a verify test for a store rewritten after a seal (L2-1).

**L4-2**
- **Severity:** minor
- **Location:** `tests/test_sel098_optimistic_launch.py:78`; `tests/test_sel096_withdrawn_lines.py:157`
- **Evidence:** No zero-finish baseline case. No test that an `events_discarded` with `withdrawn_in_store: true` from a non-dispatcher actor, or naming lines of another session, is rejected. No planted control for `HOME+=`.
- **Fix:** Add the three cases with L1-2, L5-1 and L3-1.

## Lens 5: Provenance and evidence

**L5-1**
- **Severity:** major
- **Location:** `seldon/core/sync.py:120`, `:134`
- **Evidence:**
  ```
  if p.get(WITHDRAWN_IN_STORE_KEY):
      out.update(x for x in (p.get("event_ids") or []) if x)
  ```
- **Why it matters:** Any process that can append to the store (an agent session through `append_event`) can make full and incremental replay drop arbitrary lines. Nothing checks the record's actor, its `child_session_id`, or that the named lines carry that session id. Under the tracked placement, no record could hide a line from replay.
- **Fix:** Have `withdrawn_ids` accept a record only when its actor is the reconcile actor and every named id belongs to a line whose `session_id` equals the payload's `child_session_id`. Report other such records as a `seldon verify` failure.

**L5-2**
- **Severity:** note
- **Location:** `seldon/core/event_ref.py:47`
- **Evidence:** Seal commits carry `seldon <seldon@localhost>`, and the message names no pass, session or host.
- **Why it matters:** `git log refs/seldon/events` cannot say which pass or machine sealed which lines. AD-040-R1's "one writer machine" is unverifiable after the fact.
- **Fix:** Put `holder_id()` and the session id in the seal message.

## Lens 6: Adopter readiness

**L6-1**
- **Severity:** major
- **Location:** `README.md`, `CLAUDE.md` (no mention of `refs/seldon` or `common_dir`); `seldon.yaml:7`
- **Evidence:** `grep -n "refs/seldon\|common_dir\|cut-over" README.md CLAUDE.md` returns nothing.
- **Why it matters:** A new user who clones seldon gets a `common_dir` repository, with no instruction to run `git config --add remote.origin.fetch '+refs/seldon/*:refs/remotes/origin/seldon/*' && git fetch`. Their first command then forks the event history (L1-1).
- **Fix:** Add a "Cloning" step to README naming that refspec, and have `seldon go` print it when the tracking ref is absent.

## Lens 7: Brittleness

**L7-1**
- **Severity:** minor
- **Location:** `store_in_tree` branches at about 15 sites (`dispatch.py`, `dispatch_worktree.py:1982`, `:2124`, `reconcile.py`, `returns.py`, `hooks.py`, `models.py`, `cc.py`, `verify.py`)
- **Evidence:** `if not store_in_tree(...): return {...store_not_in_tree}` repeated at each commit, lock and merge point.
- **Why it matters:** Two placements are live at once. Each new caller must remember the branch, and returns.py's actor filter (L2-5) and L1-4 show callers diverging. The root cause is a storage strategy expressed as conditionals.
- **Fix:** Use a `Store` strategy object, with `commit_lines()` / `lock_for_merge()` / `carry()`, one per placement, chosen once in `events.store_for(project)`.

**L7-2**
- **Severity:** minor
- **Location:** `seldon/core/controls.py` (HOME, cd, pushd and stack spellings now number 21 planted and 8 known gaps)
- **Evidence:** Each review adds shell spellings, and L3-1 found three more.
- **Why it matters:** A denylist parser of shell cannot be complete. The root cause is mediation at the command-text layer.
- **Fix:** Complete mediation at the OS layer (PL-018): sandbox-exec/Seatbelt profile or per-session filesystem ACLs on guarded directories. Keep the parser as a fast pre-filter only.

**L7-3**
- **Severity:** note
- **Location:** `seldon/core/events.py:53`
- **Evidence:** Path resolution calls `event_ref.restore`, which writes the store and runs `update-ref`.
- **Why it matters:** Read-only commands (`verify`, `go`, recall audit) mutate repository state as a side effect of asking for a path.
- **Fix:** Move restore into an explicit step (the pass, `seldon events restore`). Have `_events_path` be pure.

## Lens 8: Configuration keys

Every key in `seldon.yaml` (205, by a grep heuristic) has a reader in `seldon/`, apart from two repository-name data keys. Within the diff, `event_store.placement`, `seal_attempts` and `remote`, `dispatch.concurrency`, `kept_hold_s`, `kept_hold_poll_s` and `verdict_work.stalled_after_s` / `registration_verify_timeout_s` are each validated and read. One note: `optimistic.load_settings` keys the opt-in by `Path(project_dir).resolve().name` (`optimistic.py:122`, `:252`), while `governing_notes` uses `returns.producer_name`. In a linked worktree the two disagree, so `dispatch.concurrency: optimistic` would refuse there. Use `producer_name` in both.

## Synthesis

**Executive summary**
1. The diff moves the event store into git's common directory, and this repository is already cut over (`seldon.yaml:7`).
2. The append-only proof now lives only in the seal. A seal refusal is a stderr line and `verify` never checks it (L2-1).
3. Readers refuse a missing store, but writers silently create a new, history-less one. A clone without the refspec forks the log (L1-1), and neither README nor CLAUDE.md tells adopters to fetch the ref (L6-1).
4. Replay now skips lines named by any `withdrawn_in_store` record, with no authority check (L5-1).
5. The R45 opt-in gate accepts a zero-finish baseline that status never prints, which disables its own return rule (L1-2).
6. The guard's new HOME tracking misses `HOME+=`, `printf -v` and `read`, and reports none of them as gaps (L3-1).
7. `writes` edges drop finish-to-start, but exclusion only sees dispatcher claims (L1-3).
8. The registration-commit actor filter was correctly replaced by event ids; its sibling in `returns.py` was not (L2-5).
9. Spend is bounded: the kept hold (1800 s), seal retries (≥1, validated) and verdict filings (`max_filings_per_note`). The registration verify is abandoned, not killed (L2-4).
10. No lens found a path that bypasses an operator gate outright, apart from the weak R45 baseline check.

**Fix first**
1. L1-1 with L6-1: refuse a writer on a missing store in a repository whose history had one, and document the refspec.
2. L2-1: verify and the pass must fail a store that is not an append of `refs/seldon/events`.
3. L5-1: authenticate `withdrawn_in_store` records before replay honours them.

**What the suite should add**
- An append in a clone without the refspec (refuses).
- A store truncated after a seal (verify fails, the pass holds).
- A forged `events_discarded` record (replay ignores it, verify flags it).
- A zero-finish R45 baseline (refused).
- `HOME+=` / `printf -v HOME` / `read HOME` as planted controls.
- A `writes` partner `in_progress` outside dispatcher claims (deferred).
- After refs resolving to one task with two kinds (refused before create).

**Verdict.** Under the default `working_tree` placement the diff does what its notes claim. The registration commit, the lock-holder path, the stale-code notice and the `precedes` kinds are each tighter than before, and every removed guard I traced has a successor or an explicit placement branch. Under `common_dir`, which this repository now runs, AD-040's central promise is not yet enforced: the store's history stays append-only and restorable from its ref. The proof runs only inside the seal and is never surfaced by verify, a writer can start a new history where a reader would refuse, and a single unauthenticated record can hide lines from replay. Those three should be closed before another repository cuts over.
