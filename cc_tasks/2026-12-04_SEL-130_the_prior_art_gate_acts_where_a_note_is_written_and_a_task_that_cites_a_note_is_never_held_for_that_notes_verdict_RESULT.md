# RESULT: SEL-130, the prior-art gate acts where a note is written, and a task that cites a note is never held for that note's verdict

The cause is as stated (`docs/evidence/sel130/cause.md`). Two premises are corrected there: SEL-118 is no longer held (completed after SEL-121), and the dispatcher itself filed 4 verdict tasks, not 14.

**Task:** SEL-130 (`67bfa8c1`), with ADDENDUM 01 (one principle: look before a design and before a fix, run by code
at filing). **Branch:** `worktree-zippy-watching-whistle`. **Commits:** `0e22cbff` (Part A: the addendum, the verdict
ledger line from its recorded verify, and eight pending register records, in one commit), `5f157984` (Part B: code,
tests, evidence), and this RESULT.

Recall used: seldon:2026-12-03_SEL-123_an_erratum_can_correct_one_receipt_line_of_a_committed_note_and_the_verifier_judges_the_correction_in_its_place_RESULT, seldon:2026-12-03_SEL-121_ad_020_addendum_01_gets_a_passing_prior_art_verdict_RESULT

- SEL-123's RESULT: the erratum mechanism (AD-036-R41) already exists. So R45 can say a note is "corrected when next
  amended" without building anything. It also supplied the procedure: fold the recorded verify's ledger commit into
  the addendum's commit with `git reset --soft HEAD~1`, and keep bold rule labels out of prose.
- SEL-121's RESULT: AD-020's family now passes, which is what released SEL-118 and corrects the task's premise. It
  also gave a per-graph library latency (28 to 29 s) for sizing R47's bound.
- The SQ-181, SQ-182 and SQ-186 ADDENDUM 01 hits, SEL-118's RESULT, AD-020 and MODEL-002 were read and did not change
  the approach.

Spend: 287,697 tokens at the Part A boundary (`seldon dispatch part-complete --part A`, wall 1,635 s), against the 0.9M estimate. 306,192 tokens at the Part B boundary (wall 5,770 s, most of it the 35-minute full gate): about a third of the estimate.

## Part A: the cause is confirmed and the ruling is written

- **Cause** (`docs/evidence/sel130/cause.md`). c14 has held a task since DESK-001 (`f4f5214c`, 2026-10-15). It has
  judged whole families since SEL-095 (`6f69cef9`, on main 2026-12-02 05:05 EST).
  - The four lines in DN-043 ADDENDUM 03 that hold prose in their rows field are lines 30 to 33. Their only commit is
    `08f2ed60` (2026-10-21).
  - Eight DN-043 tasks ran between 2026-11-10 and 2026-12-02, and each has a RESULT.
  - On 2026-12-04, squiddy's SQ-181, SQ-182, SQ-186 and REVIEW-008-F1 are still held on c14 under main's code.
  - SEL-118 was held for about 13 h. SEL-121 then got AD-020's family a passing verdict, and SEL-118 completed.
  - Verdict tasks the dispatcher filed (header "the dispatcher (AD-036-R38"): 4. They are SEL-099, SEL-121, SQ-184
    and SQ-194, and the last two are both for DN-043. With the hand-filed verdict work counted, the total since
    2026-11-30 is 16.
- **Addendum 01's questions.**
  - No fix task filed in the last 14 days (853 task files across nine repositories) was shown a library hit at
    filing, because registration never called the library arm.
  - The library arm measured 33.4 to 45.9 s per query (median 39.3 s) on seldon-biblio plus the squiddy library. The
    internal arm took 4.5 to 9.3 s.
  - The bound is 60 s. When it is reached, the graphs that have not answered are dropped and named; part of a graph is
    never kept.
- **Searches** (step 2). Six internal queries and six library queries are logged in `state/prior_art_queries.jsonl`.
  They cover: gate at authoring against gate at use, stale verification, grandfathering, advisory against blocking,
  lab notebook correction, and adopt before create. Only held passages are cited:
  - WHO TRS 1033 Annex 4, rows b1373 (record at the time) and b1288 (no correction fluid);
  - the NIOSH hierarchy of controls, b32 (controls at the design stage);
  - OpenFastTrace's "Outdated" coverage, b20 and b31 (stale is reported, not blocking);
  - cog `--check`. This query found no direct passage on advisory against blocking, and the note says so.
  - "The Tail at Scale" is cited from knowledge and marked as not in the library.
- **`docs/design/AD-036_ADDENDUM_25_the_gate_acts_where_a_note_is_written.md`**:
  - new rulings R43 (the gate acts where a design is made; unchanged), R44 (never held), R45 (listed, recorded once,
    no verdict work by default), R46 (recall untouched) and R47 (the look at filing);
  - amendments 25.1 to R4, 25.2 to R38 and 25.3 to R40.
  - Recorded verify: **PASS** for the whole AD-036 family (every member). The addendum's 11 receipts all pass
    (ledger event `70dbe290`). The `--no-record` check passes.
  - Pending records: `seldon:AD-036-R43` to `R47` (accept) and `R4`, `R38`, `R40` (amend), decided_by
    `cc:67bfa8c1`.
  - There are now two AD-036 ADDENDUM 25 files: SEL-124's and this one, whose name the task check fixed. SEL-123
    found the same collision at 24. Amendment numbers 25.1 to 25.3 here are scoped to this file.

## Part B: a citing task launches, and the missing verdict is listed

- **Test first** (`tests/test_sel130_a_citing_task_is_not_held_for_a_notes_verdict.py`, 12 tests). The red proof is
  `docs/evidence/sel130/red_proof.txt`: 7 failed on HEAD before the change. The ones that passed there are the draft
  test (R43 is meant to be unchanged) and the unit tests of the new leaf module.
- **The seam.** `seldon/core/dispatch.py::evaluate` no longer adds c14.
  - The note goes on the row as `governing_unverified`, and `seldon dispatch status` prints it as "listed (not a
    hold)".
  - `first_refusal_reason` has no c14 branch.
  - Registration's line is `UNVERIFIED: <note>: <why>. The task is registered and not held (AD-036-R44) ...`
    (`governing_commit.hold_line`).
  - The draft commit of a new note without receipts is unchanged and tested again.
- **The listing.** `prior_art.unverified_notes` returns one entry per family. `seldon go` has a new section,
  `## Prior-art backlog`. On 2026-12-04 it lists 13 families for squiddy (1.2 s) and 12 for seldon (1.6 s).
- **No verdict work by itself.** `dispatch.verdict_work.enabled` now defaults to false (`ENABLED_DEFAULT`). A project
  can set it to true. Its reader takes the row's `governing_unverified`, and rows built before this change still
  read as c14's.
- **The look at filing** (`seldon/core/filing_look.py`, R47).
  - Registration runs the library arm on the task's title (the task code removed) for every task that is not a
    filing.
  - The search runs in a child process, bounded by `prior_art.filing_look.timeout_s` (60 s). The other settings are
    `enabled`, `hits_shown` (3 per graph) and `command`.
  - The hits are printed beside recall, CLI and MCP alike. Each look is recorded as `filing_look_listed`, an
    audit-only event.
  - A project whose graphs have no served export says "Library: not searched (...)" and spawns no child process.
  - A timeout is reported, keeps the graphs that answered, names the ones dropped, and refuses nothing.
  - `seldon go` lists open tasks filed against hits that have no `**Prior art:**` line. That header is already in use
    in 68 task files.
- **Unchanged:** `seldon prior-art verify`, the commit hook, R37's bounded registration verify, and recall.
- **Tests changed because they pinned the old rule:**
  - `test_desk001` (c14 → listed);
  - `test_cc_register_commits_note`, `test_sel084`, `test_sel088`, `test_sel100` (HOLD → UNVERIFIED);
  - `test_sel088`'s config default (enabled false);
  - `test_sel088` and `test_sel100` filing tests now opt in with `enabled: True`.
- **Before and after** (`docs/evidence/sel130/held_before_after.md`). Under this branch's code, squiddy's four tasks
  fail only c6 and c7. Both come from squiddy's session in flight (claim `cb06d7f3`), which every other squiddy
  candidate fails too. Under main they also fail c14. SEL-118 has completed, so it cannot be shown.
- **Full suite:** `python -m seldon gate run --full` on `5f157984`: **pass**, 5,198 tests in 2,124 s (record `28638bed`, log `logs/dispatch/2026-12-04_SEL-130_..._verdict.gate.log`). The subset nearest the change (17 files, 281 tests) had one red before the full run: `test_sel100_act_records_the_filing_on_the_registration_and_survives_a_failed_emit` pinned the old `enabled` default. It now opts in.

## Beyond the Touches line

The Touches line named `prior_art.py`, `dispatch.py`, `criteria.py` and the test. This task also changed
`seldon/commands/{cc,dispatch,go}.py`, `seldon/core/{filing_look,governing_commit,sync,verdict_work}.py`,
`seldon/mcp_server.py` and five existing test files. That was needed because the hold was also printed by
registration and MCP, and the new event needs its audit-only entry. `seldon/core/criteria.py` was not changed:
c14 lives in `dispatch.py`.

## For squiddy

- When this branch is merged and squiddy runs the merged seldon, SQ-181 (`6e356612`), SQ-182 (`db5acefe`), SQ-186
  (`64ac0cf1`) and REVIEW-008-F1 (`260a2f72`) launch at the next pass after the session now in flight ends. Nothing
  else holds them: the reading in `docs/evidence/sel130/held_before_after.md` shows they fail only on that session's
  claim and dirt.
- SQ-184 (`87c4117e`) and SQ-194 (`542379f0`) are verdict work for DN-043 and are no longer needed. Withdraw both.
  This task did not withdraw them. To check that the merged code is in place before withdrawing, run
  `grep -q 'def unverified_notes' ../seldon/seldon/core/prior_art.py`.
- DN-043's family still fails on ADDENDUM 03 lines 30 to 33. They are corrected by an erratum under AD-036-R41
  (SEL-123's mechanism, already merged), as ordinary backlog work, and that work holds nothing. Until then, DN-043 is
  listed in `seldon go`'s Prior-art backlog with 12 other families.
- From now on, registration prints a `Library:` block. A filer who goes ahead against a hit adds one
  `**Prior art:** <why>` line. A task without that line is listed, not refused.

## For factory

- squiddy's four held tasks (SQ-181, SQ-182, SQ-186, REVIEW-008-F1) launch once this is promoted, and the book that
  waits on SQ-181, SQ-182 and SQ-186's answers to critical-thinking-ai moves.
- Withdraw SQ-184 and SQ-194 as no longer needed (squiddy's step). SEL-121 needs nothing: it has already completed
  with a passing verdict.
- SEL-123 (the erratum) is merged and stays the backlog mechanism for correcting the old receipt lines (DN-043,
  DN-042). It holds nothing.
- The dispatcher no longer files verdict work (`prior_art_work_filed`) unless a project sets
  `dispatch.verdict_work.enabled: true`. An age watch that reads that event (FAC-238 and FAC-239) will see no new
  ones.
- A refusal row on `governing_unverified` no longer occurs. A page that counts it should read `seldon go`'s
  `## Prior-art backlog` instead.

## Left open

- No `prior_art.filing_look` block was added to `seldon.yaml`. The defaults are in code, as named constants with
  their basis, so that the swept config stays unchanged. A project overrides them there.
- The look runs on the title only. Whether premises or Part headings should be added to the query is unmeasured.
- Whether a hit a filer goes ahead against should be cited as an R1 receipt rather than in prose is not ruled
  (addendum section 4).
