# RESULT: SEL-100, verdict work is filed once per note family, counts a stalled filing, and records the filing in one write

Each of REVIEW-008's six findings on verdict work has a fix and a test that was red first: F-01, F-03, F-04, F-05,
F-06 and F-07. Two held members of one family now get one filing. The filed task's Governing line no longer resolves in
a consumer. A stalled filing now counts against the budget, so the escalation rings. The filing is recorded in the
write that registers it. Registration's verify is bounded. No verdict was waived, c14's rule is unchanged, and nothing
is filed for a note c14 does not hold.

**Task:** SEL-100. **From:** REVIEW-008 (`docs/reviews/2026-12-02_REVIEW-008_.../review.md`, F-01, F-03 to F-07).
**Builds:** AD-036-R38 (verdict work), AD-036-R40 (family verdict), AD-036-R37 (verify at registration).
**Branch:** `worktree-foamy-dreaming-knuth` (commit `f0fb72b6` for the code and tests, then this RESULT's commit).

Recall used: seldon:2026-12-01_SEL-095_c14_judges_a_governing_addendum_by_its_familys_verdict_base_note_and_sibling_addenda_together_RESULT, seldon:2026-12-01_SEL-089_the_design_notes_with_no_passing_verdict_get_one_recorded_and_the_failing_ones_are_listed_RESULT, seldon:AD-036-R38

- SEL-095's RESULT defines the family as the base read with every member, counted only for every member's current
  bytes. That set the F-01 key: the family's head plus a digest of every member's path and sha256, not the base's
  sha256 alone.
- SEL-089's checkpoint (`docs/evidence/sel089/verify_checkpoint.jsonl`) and `scripts/sel089/verify_all.yaml` gave the
  measured basis for the registration verify bound (F-07).
- AD-036-R38 is the ruling being fixed.
- SEL-088's and SEL-084's RESULTs, AD-036-R37, AD-038-R16 and AD-021 were read and did not change the approach.

Spend: 183,087 tokens by `seldon dispatch part-complete --part A` (wall 2,169 s), against the 400k estimate.

## Prior art

- **Transactional outbox / idempotency key (F-05).** A side effect and the record that it happened are written in one
  write, so a crash between them cannot cause a retry. Here the filing is recorded as `verdict_work_for` and
  `verdict_work_sha256` on the filed task's own `artifact_created`, which is the line that creates the task. `plan`
  reads those back from the graph beside the `prior_art_work_filed` events. The event remains the audit line, but the
  bound no longer depends on it.
- **Bounded retry count (F-04).** DSPy Assertions' bounded retry, which AD-036-R38 already cites. A filed task that
  never runs now spends one try of the budget, as an ended one does.
- **Timeouts on a thread (F-07).** Python cannot stop a thread (`threading` docs). `concurrent.futures` workers are
  joined at interpreter exit, so a CLI `seldon cc register` would still wait for the verify. The verify therefore runs
  in a daemon `threading.Thread`, joined with the bound, and its result is discarded if it is late.

## Part A

### F-01: one filing per family

`held_notes` now returns one entry per family:
`{note: <family head>, members: [the notes c14 named], files: [head, every addendum and erratum], sha256, state,
problems, tasks}`.

- The family head is `judge_path`'s `family`, or the note itself.
- `sha256` is `family_sha256`. For a family of one it is the note's own sha256, which keeps every pre-SEL-100 filing's
  key valid. Otherwise it is the sha256 of every member's path and sha256, so a change to any member counts as new
  bytes. This is the set `judge_family` reads.
- `plan` matches a filing to a family if it names the head or any held member. Events written before this change name
  the member.
- The rendered task's `**Touches:**` names every file of the family, and its text names the members through which
  the family is held.
- A member whose base does not resolve is judged as itself (`base_of`), so it stays a family of one.

Tests:
- `test_sel100_two_held_members_of_one_family_are_one_held_entry`
- `test_sel100_the_family_key_changes_when_any_member_changes`
- `test_sel100_a_filing_recorded_for_a_member_counts_for_its_family`
- `test_sel100_the_rendered_family_task_touches_every_file_of_the_family`

### F-03: the Governing line

**Chosen:** the qualified form the task proposed. The filed task's Governing line is now `seldon:AD-036`
(`VW.GOVERNING_REF`). `prior_art.governing_notes` resolves an id qualified `<repository>:` only when this repository's
primary checkout has that name (`returns.producer_name`, so a worktree resolves as its primary does). An unqualified
id resolves as before.

No Governing line in `cc_tasks/` carries a qualified id today (grep on 2026-12-02), so no existing task changes.

`test_sel100_a_consumers_own_ad036_does_not_hold_the_verdict_task` renders the task into a scratch consumer that has its
own `docs/design/AD-036_its_own_note.md` and no verdict. It asserts `registration_holds` is empty, and that the same
text with a bare `AD-036` is held, which is the premise. `test_sel100_seldon_still_resolves_its_own_qualified_ad036`
asserts that seldon still resolves its own `seldon:AD-036` and does not resolve `factory:AD-036`.

### F-04: a stalled filing counts

- **New key:** `dispatch.verdict_work.stalled_after_s`, default 86,400 s. `load_settings` validates it as a positive
  number of seconds, and `load_dispatch_config` refuses a bad value.
- **Rule:** a filed task still `proposed` or `blocked` (`STALL_STATES`) more than that long after it was filed counts
  as an ended attempt. "Filed" means the event's `timestamp`, or the task's `created_at` for a filing read from the
  graph. A second filing can then be made, and at the cap the note is escalated as `prior_art_work_exhausted`, whose
  payload now lists `stalled`.
- **What does not stall:** `accepted` and `in_progress` are being worked.
- **Basis, stated beside the constant:** the census shows hand recoveries ended holds 3 to 6 hours after they began,
  and a launchable task launches within one 300 s poll interval. There is no measured basis for how long a verdict
  task legitimately stays proposed, because none has been seen doing so.

Tests:
- `test_sel100_a_filing_left_proposed_or_blocked_past_the_interval_counts_as_ended`
- `test_sel100_a_filing_inside_the_interval_or_running_stays_open`
- `test_sel100_the_new_keys_are_validated_with_defaults`

### F-05: one write

**Chosen:** the property route.
- `filing.file_task` and `register_task_file` take a new `properties=`, recorded on the task's one `artifact_created`.
  A key that registration sets itself is refused before anything is created (`_REGISTRATION_OWNED_PROPERTIES`).
- `act` passes `{verdict_work_for: <family head>, verdict_work_sha256: <family sha256>}`.
- The dispatcher's `_verdict_work` reads every `ResearchTask` with `verdict_work_for` (`filings_in_graph`), and `plan`
  merges those with the events, deduplicated by task id.
- An `emit` of `prior_art_work_filed` that raises after the filing is now printed ("was filed and registered, but its
  ... event was not recorded"), and the pass goes on to the other families. The registration carries the filing.
- Both properties are declared in `seldon/domain/research.yaml`.

Tests:
- `test_sel100_a_filing_in_the_graph_with_no_event_is_not_filed_again`
- `test_sel100_act_records_the_filing_on_the_registration_and_survives_a_failed_emit`
- `test_sel100_a_failed_filed_emit_files_nothing_more_on_the_next_pass`. This one is end to end: real git, the real
  hook and real Neo4j. `S._emit` raises for `prior_art_work_filed`; the `artifact_created` carries `verdict_work_for`;
  the second pass files nothing and reports the task open.

### F-06 and F-07: registration's verify

**F-06, chosen: the comment is corrected; the call is not moved.** `verify_missing` cannot move after the last
refusal. `gc.commit` must carry the verdict's ledger lines in the same commit as the note (SEL-006), and the
`ledger_paths` refusal is computed from what was verified. The comment at `seldon/commands/cc.py` now says this:
- the verify runs after every static refusal, but before those two;
- a registration either of them refuses has already recorded the verdict;
- the next pass's `commit_leftovers` commits those lines;
- a verdict is a fact about the note's bytes, so recording it is not undone.

**F-07, chosen: a configured bound.** The new key is `dispatch.verdict_work.registration_verify_timeout_s`, default
600 s.
- **Basis:** SEL-089 verified 139 notes: median 55 s, p95 211 s, max 326 s. One verify that rebuilt old library
  releases took over 10 minutes (SEL-039). That case is left to the verdict task.
- **How it works:** `gc.verify_missing(..., timeout_s=, say=)` runs each family's verify through `_bounded`, a daemon
  thread joined with the bound. Past the bound nothing is recorded for that note, registration prints
  "not verified at registration: ... nothing recorded, the hold stands", and the hold stays. The verdict is then
  `missing`, which `held_notes` reports as `state: missing`, so the dispatcher's verdict work files the work.
- **Known cost:** an abandoned verify runs on in its thread and may append to the prior-art query log. The next
  pass's `commit_leftovers` commits those lines, as it does for a refused registration's.

Tests:
- `test_sel100_registrations_verify_is_bounded_and_records_nothing_past_the_bound`: the verify blocks, the bound is
  0.3 s, the call returns in under 10 s, nothing is recorded, and the message names the key and the family.
- `test_sel100_registration_passes_its_configured_bound_to_the_verify`

### Tests changed, and why

- `test_sel088_the_dispatch_block_validates_verdict_work` pinned the settings dict. It now includes the two new keys.
- `test_sel088_a_held_fail_gets_one_registered_verdict_task_then_is_escalated_after_the_cap` asserted that the event
  names the addendum. It now names the family's base, with `family_sha256` (F-01).
- `test_sel095_verdict_work_reads_the_family_verdict` asserted per-member keying. It now asserts the family head with
  the member listed.

### Checks

- Red first: all 14 new tests failed on `26cfab04`'s code, each for the finding's reason (wrong key, unexpected
  keyword, `KeyError: 'stalled_after_s'`, a held consumer AD-036, a second filing).
- Acceptance: `python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k
  "sel100 or sel088 or sel084"` gives **32 passed**.
- Related files (`test_prior_art*`, `test_cc_register_commits*`, `test_domain*`, `test_relationship_types`,
  `test_cypher_unlabelled_lint`, `test_disp003_governing_header`, `test_sel023`, `test_sel066`, `test_sel081`,
  `test_sel095_addendum_family_verdict`) all pass after the SEL-095 assertion update.

## Full suite

`python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -n 6` was run in this
worktree on commit `f0fb72b6`, with Neo4j live: **4716 passed, 8 skipped, exit 0**, in 22 min 39 s. The gate plan
selects the full suite for this change, because every changed source file is unmatched.

## Not done, and for later

- **AD-036-R38's text is not amended.** It says "one verdict task for each note c14 holds" and "while a verdict task
  it filed for that note has not ended". This task reads "note" as the family, because R40 judges a member by its
  family, and "has not ended" as excluding a stall. Both readings are now code, not ruling text.
  - It was not done here because this task's Touches name no design note, and an addendum carries its own prior-art
    receipts and register records.
  - **For later:** an AD-036 addendum stating R38 per family, with the stall interval and the registration bound.
- No consumer was checked live for a qualified Governing id. None carries one, by the 2026-12-02 grep of seldon's
  `cc_tasks/`. A glob of `~/GitHub/*/docs/design/*AD-036_*.md` outside seldon found nothing (REVIEW-008).
- F-02 and F-08 are SEL-101's and were not touched.
