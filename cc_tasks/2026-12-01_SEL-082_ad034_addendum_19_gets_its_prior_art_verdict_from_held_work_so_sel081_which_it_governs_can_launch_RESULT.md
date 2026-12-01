SEL-081 (`7ddfd29e`) can launch once this branch is on main. Held work supported 0 of ADDENDUM 19's 3 external items. All 3 are now marked "from recall, not held; not relied on", and `seldon prior-art verify` passes on the addendum's new bytes (sha256 `2b2254436474`). Nothing held contradicts AD-034-R43.

# RESULT: SEL-082, AD-034 ADDENDUM 19 gets its prior-art verdict from held work

Recall used: none. The eight hits were read. None changed the approach, which the task set step by step. AD-036-R1 was the rule to meet. The task file named it, and its form was taken from ADDENDUM 15's library receipts.

Spend: 113,441 tokens at Part A's `part_complete` (estimate 0.55M). Wall time 821 s. One Part. No addendum to this task existed. Network: none, and nothing was fetched.

## What verify refused before (step 1)

`docs/evidence/sel082/verify_before.txt`, exit 2, FAIL on sha256 `062ee3a4216b`:

- `id_not_returned` on the internal receipt for "flock" (line 62). The hits it cited (`00212…:10`, `00213…:17`, `00303…:30`) are no longer returned. Today's search returns those register files at line 1.
- `self_citation` on the "ff_refused" receipt (line 63). It cited only ADDENDUM 09 and 11, which belong to the same note family. That is not a failure by itself, but it is evidence of nothing.
- Verify does not check the "cited from memory" sentence. The c14 refusal on SEL-081 came from the FAIL above. Marking the external items was still this task's own step 4.

## External items cited from memory (step 2), and what held work says (step 4)

| # | Item as cited | Held support | Marked |
|---|---|---|---|
| 1 | E. W. Dijkstra, "Solution of a problem in concurrent programming control", CACM 8(9), 1965 | none. The library holds only reference-list lines for Dijkstra 1959 and 1976. | from recall, not held; not relied on |
| 2 | POSIX advisory file locking: `flock(2)` (BSD, Linux) and `fcntl(2)` record locks, IEEE Std 1003.1 | none. IEEE Std 1003.1 appears only as RFC 9162's citation for seconds since the epoch. | from recall, not held; not relied on |
| 3 | Re-checking the lock after the file is replaced: `fstat` of the locked descriptor against `stat` of the path, retry on a mismatch | none | from recall, not held; not relied on |

To fetch into seldon-biblio later:
1. Dijkstra, "Solution of a problem in concurrent programming control", Communications of the ACM 8(9):569, 1965.
2. IEEE Std 1003.1 (POSIX.1), `fcntl()` (record locking) and the Linux/BSD `flock(2)` manual page.
3. A source for the lock-then-compare-inode pattern on a path that can be replaced. No title is known from a held source, so the search term is "flock stat fstat inode compare lock file replaced".

## Searches (step 3)

- **Library arm.** Ten queries, one at a time, each over both graphs (seldon-biblio `seldon_biblio_graph_20261111_sel037`, shared library `library_graph_20261110_sq133r_b.r1`). That gives 20 receipts, all in the note.
  - Queries: mutual exclusion critical section (twice), advisory file locking flock, lock released when the holding process dies, check-then-act race condition, lock file replaced while a waiter blocks stat inode, concurrent writers append-only log lock, plus one title query per external item.
  - Neither graph holds an operating-systems or concurrency source.
  - Top passages for every query are in `docs/evidence/sel082/receipts_library.txt`.
- **Internal arm.** Eight queries, run with `--note` set to ADDENDUM 19 across the 11 registered repositories: flock, ff_refused, store_lock, advisory file lock, fast-forward refused local changes would be overwritten, check-then-act race, file replaced while waiting for the lock, and mutual exclusion.
  - The note carries the 17 receipts that returned hits. For the two queries nothing answered, it carries seldon's empty receipt.
  - Every receipt, including the ones that returned none, is in `docs/evidence/sel082/receipts_internal.txt`.
  - **Found:** AD-034-R8 and R9 (seldon's flock discipline; R9 also asserts "the kernel drops at death" without a held source), R19 and R20 (ADDENDUM 09), ADDENDUM 11 evidence 3, and hazbrief-mcp's `ff_refused` blocks (DN-027, HB-155). Two further notes only cite external sources: AD-038 ADDENDUM 08 §2 names `flock(2)`, and ai-readiness-kg DN-006 cites Burrows' Chubby paper. Neither is a held copy.
  - **Not found:** any prior work on re-checking a replaced lock file other than R43's own code (`seldon/core/events.py`), and anything on check-then-act races.

## What changed (step 5)

- Section 2 of `docs/design/AD-034_ADDENDUM_19_…md`:
  - a new lead paragraph;
  - each External item gets the marker, with its sentences kept;
  - the library receipts and a "Nothing held" finding;
  - the Internal subsection keeps its three bullets and adds R9, R20, the hazbrief record, the two citation-only notes, a "nothing internal" line and 17 fresh receipts, which replace the two stale ones.
- "Departed from", section 1, section 3 (R43's ruling) and section 4 are unchanged.
- No code and no tests were touched. SEL-081's file was not edited.

## Verify (step 6)

- `docs/evidence/sel082/verify.txt`: exit 0, **PASS** on sha256 `2b2254436474`.
- All 37 of ADDENDUM 19's receipts pass: 20 library and 17 internal.
- The verdict is ledger event `c8fd7392`. Verify committed it itself as `945356b` (`governed/ledger/events.jsonl` with `state/prior_art_queries.jsonl`).
- The addendum and the evidence follow as `44db1c5`. The commit gate accepted that order.

## SEL-081's launch (step 7)

- Run in this worktree, `seldon.core.dispatch.governing_unverified` on SEL-081's task file returns `[]`.
- Run against the primary checkout, it still returns the `062ee3a4216b` refusal, because main has the old bytes.
- c14 clears when the dispatcher merges this branch. AD-038-R20/R50 and SEL-077, the task's other Governing entries, were not in the stuck record.

Acceptance: `test -f docs/evidence/sel082/verify.txt` passes, and `grep -q PASS docs/evidence/sel082/verify.txt` passes. The Part A station ran both in this worktree and recorded `part_complete` with exit 0.
