# RESULT: SEL-104, AD-036 ADDENDUM 23 states R38 per note family, with the stall interval and the registration verify bound

The code and the task's readings agree, with one narrowing. The task says "a filing naming any member counts for the
family". The code counts a filing that names the family head, or a member c14 names on a held row now
(`verdict_work.plan`, `names = {h["note"], *h["members"]}`). It does not count a filing for any file of the family.
A related narrowing comes from the same keying: a `prior_art_work_refused` or `prior_art_work_exhausted` event recorded
before SEL-100 for a member of a family of more than one carries the member's own sha256, which never equals
`family_sha256`. The addendum states what the code does and names both narrowings in its section 4 for a later task.
Nothing else disagreed.

**Task:** SEL-104 (`828b51ba`). **From:** factory OODA-196, F-028 item 1, on SEL-100's RESULT "Not done, and for
later". **Branch:** `worktree-foamy-dazzling-wigderson`; the addendum's commit is `6943dbfe`.

Recall used: seldon:2026-12-02_SEL-100_verdict_work_is_filed_once_per_note_family_counts_a_stalled_filing_and_records_the_filing_in_one_write_RESULT, seldon:AD-036-R38, seldon:AD-036-R40, seldon:2026-12-01_SEL-089_the_design_notes_with_no_passing_verdict_get_one_recorded_and_the_failing_ones_are_listed_RESULT

- SEL-100's RESULT is the behaviour recorded. Its prior-art list set the three query themes.
- AD-036-R38's register record gave the exact clauses amended.
- AD-036-R40 (ADDENDUM 22) gave the form: amendments are written unbolded and recorded as `decision amend` events.
- SEL-089's checkpoint gave the bound's basis. I recounted it rather than copying it.
- AD-036-R4, SEL-088's RESULT, REVIEW-008's RESULT and SEL-099's dead end did not change the approach.

Spend: 176,593 tokens by `seldon dispatch part-complete --part A` (wall 1,644 s), against the 0.55M estimate.

## Part A

- **Note:** `docs/design/AD-036_ADDENDUM_23_verdict_work_is_per_note_family_a_stalled_filing_counts_and_registrations_verify_is_bounded.md`.
  It follows ADDENDUM 21 and 22: `## 1. Evidence`, `## 2. Prior art` (`### Internal`, `### External`),
  `## 3. Decisions`, `## 4. What is left open`.
- **Amendments,** each with its code and tests:
  - 23.1 to R38: the note is the family, keyed by head and `family_sha256`.
  - 23.2 to R38: a filing `proposed`/`blocked` past `stalled_after_s` (86,400 s, no measured basis) counts as ended.
  - 23.3 to R38: the filing is recorded on its registration's `artifact_created` (`verdict_work_for`,
    `verdict_work_sha256`); the event is the audit line.
  - 23.4 to R38: the Governing line is `seldon:AD-036`, resolved only in the repository of that name.
  - 23.5 to R37: each family's registration verify is bounded by `registration_verify_timeout_s` (600 s); past it
    nothing is recorded and the hold stands.
- **Register:** five pending amend records, `docs/decisions/register/pending/00001` to `00005` (four
  `seldon:AD-036-R38`, one `seldon:AD-036-R37`), `decided_by: cc:828b51ba`. `seldon decision check`: `register: clean`.
- **Basis recounted** from `docs/evidence/sel089/verify_checkpoint.jsonl`: n 139, median 55.3 s, p95 211.1 s
  (exclusive quantile; 209.3 s inclusive), max 326.4 s, 0 over 600 s.
- **Verify:** recorded, PASS for the family (base plus 23 addenda), ledger event `bae84ac8`. The output is in
  `docs/evidence/sel104/verify.txt`. The addendum's 98 receipts all pass.

## Prior art

Each query was run one at a time. The receipts are in the addendum.

- **Internal, held and relied on:**
  - arnold's failure-mode taxonomy, "an anti-duplicate / idempotency gate at every write", for 23.3.
  - squiddy's one-call runner and ADDENDUM 21's bounded retry, for 23.2.
  - factory DN-013 and seldon AD-034-R50 (a point to stop of 2 × the longest recorded passing duration), for 23.5's
    departure and for the stall interval. DN-013 leaves a staleness bound undecided.
  - R40, for 23.1.
- **External, held:**
  - DSPy Assertions' bounded retry count R (shared library, arXiv 2312.13382).
  - RFC 9162's "transient failures ... MAY retry" (seldon-biblio, `doc_rfc9162_1#b316`), for 23.5.
- **From recall, not held; not relied on.** None of these is held in either graph; each is listed for a later fetch
  into seldon-biblio:
  - the transactional outbox (C. Richardson, "Transactional outbox"), and HTTP idempotency keys;
  - Python's `threading` documentation (a thread cannot be stopped; daemon threads are abandoned at exit);
  - Gray and Cheriton, "Leases" (1989).
- **Searches that found nothing:**
  - internal: "transactional outbox", "stalled task counts as ended";
  - library: the outbox, the thread timeout and the lease queries.

## Found, and for later

- **The registration bound is below DN-013's point to stop.** The configured 600 s is 53 s below the 652.8 s that
  DN-013/AD-034-R50's rule gives on the same 139 runs. None of the 139 fell between the two. A computed bound needs
  registration to record each verify's seconds, which it does not.
- **The family narrowings** in this RESULT's first lines: a filing for a member no longer held, and pre-SEL-100
  refused or exhausted events keyed by a member's sha.
- **A stalled filing is left `proposed` beside its successor.** Whether to withdraw it is not ruled.
- **A task naming k held families can wait k × 600 s at registration.**

## Checks

- `test -f docs/design/AD-036_ADDENDUM_23_...md`: pass.
- `test -f docs/evidence/sel104/verify.txt`: pass.
- `python -m seldon prior-art verify --no-record docs/design/AD-036_ADDENDUM_23_...md`: PASS, exit 0, run after the
  commit.
- Related tests, run because the change adds a family member and register records:
  `python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- env PYTHONPATH=. python -m pytest tests/ -q -p
  no:cacheprovider -n 6 -k "sel100 or sel095 or sel088 or sel084 or prior_art or decision or register"` gave 368
  passed, 3 skipped. No code changed, so the full suite was left to the dispatcher's gate.
- No code, test or earlier note was edited (R7). F-02 and F-08 were not touched.
