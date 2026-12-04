# SEL-130 Part A step 1: the cause, confirmed from the record

Read 2026-12-04 (EST) from: `seldon dispatch status` in squiddy's and seldon's primaries (read-only; saved
outputs `/tmp/sel130/{squiddy,seldon}_status_before.txt`, quoted below), seldon's and squiddy's graphs (task
states), seldon's event store, the verdict ledger (`prior_art.verdicts`), git history, and the task files of the
sibling repositories. Scripts: `/tmp/sel130/{count_verdict_tasks,facts,seldon_record,states}.py`, all read-only.

**Verdict: the cause is as stated.** The gate that asks "did you look before you designed" was re-run at the launch of
every task citing a note (criterion c14), and since SEL-095 over the whole family. Two lines of "What was observed"
are corrected below (SEL-118 and the count of verdict tasks); neither changes the cause.

## When c14 began, and when it began to judge families

| when | commit | what |
|---|---|---|
| 2026-10-15 07:39 EDT | `f4f5214c` feat(DESK-001) | AD-036 ADDENDUM 05: R4's registration refusal becomes c14, a dispatcher hold on a task whose governing note has no passing verdict (`governing_unverified`). |
| 2026-12-01 14:58 EST | `c63040ac` feat(SEL-088 A) | AD-036-R38: the pass files verdict work for every note c14 holds a task on. |
| 2026-12-02 05:05:29 EST (10:05Z), on main | `6f69cef9` fix(SEL-095) | AD-036 ADDENDUM 22, R40: c14 judges an addendum or erratum named on a Governing line by its **family's** verdict (base plus every member). First commit on main's first-parent line containing it: `6a2e5eba` at the same second. |

## "What was observed", line by line

1. **Held by c14: squiddy SQ-181, SQ-182, SQ-186, REVIEW-008-F1. Confirmed, still held on 2026-12-04.**
   squiddy's status (2026-12-04): `6e356612` SQ-181, `db5acefe` SQ-182, `64ac0cf1` SQ-186, `260a2f72` REVIEW-008-F1
   are each `ineligible on c6,c7,c14` (c6/c7 are the in-flight session's; c14 is the standing one), and all four read
   `NO c14: {"unverified": [{"note": "docs/design/2026-10-10_DN-043_governed_admission_in_seconds_tiered_tests_holder_leases.md",
   "why": "prior-art verdict is fail: docs/design/2026-10-21_DN-043_ADDENDUM_03_revision_retirement_and_holds.md:30
   library receipt malformed: rows must be a comma-separated list of row ids, or none; ...:31 ..."`. The graph
   (2026-12-04) holds all four `proposed`.
   **SEL-118: corrected.** It was held on AD-020 ADDENDUM 01's family; the dispatcher filed SEL-121 for it
   (`prior_art_work_filed` 2026-12-03T10:11:05Z), SEL-121 completed, the family's verdict is now `pass`
   (`b497d1088160`), and SEL-118 (`ba8227a9`) is `completed`. It is no longer held under main's code either; it was
   held for about 13 hours by a receipt defect in a note it did not design under.
2. **DN-043 fails on four receipt lines of its ADDENDUM 03, committed 2026-10-21, whose rows field holds prose.
   Confirmed.** Lines 30 to 33 of `squiddy/docs/design/2026-10-21_DN-043_ADDENDUM_03_revision_retirement_and_holds.md`
   are four library receipts; the addendum's only commit is `08f2ed60` (2026-10-21 23:37 EDT, SQ-023). squiddy's
   `docs/evidence/sq173/receipt_families.md` reads the DN-043 family (base and addenda 01 to 04) FAIL on the same four
   lines.
   **Eight tasks governed by DN-043 launched between 2026-11-10 and 2026-12-02. Confirmed:** SQ-134, SQ-136, SQ-140,
   SQ-141, SQ-142, REVIEW-002-F2, SQ-167, SQ-172 carry DN-043 on their Governing line and each has a RESULT. The
   lines did not change between those launches and the holds; the rule did (`6f69cef9`, above).
3. **AD-020 ADDENDUM 01 failed for a different defect and held SEL-118. Confirmed as history** (line 1). SEL-121's
   RESULT records the missing External/Internal subsections; its ADDENDUM 02 sibling completed the family.
4. **The dispatcher answers each such hold by filing verdict work at 0.55M a note. Confirmed, with the count
   corrected.** The filed task's header carries "the dispatcher (AD-036-R38" (`verdict_work.render`); across every
   repository with `cc_tasks/` there are **4** such files, all since 2026-12-01: seldon SEL-099 (AD-031 ADDENDUM 01,
   completed), SEL-121 (AD-020 ADDENDUM 01, completed), squiddy SQ-184 and SQ-194 (both DN-043, both `proposed`;
   SQ-194 is the second filing on the same family). The task's "14 verdict tasks across five repositories" counts
   hand-filed verdict work too: seldon SEL-082, SEL-084, SEL-089, SEL-094, SEL-095, SEL-099, SEL-121; squiddy SQ-169,
   SQ-173, SQ-184 (and now SQ-194); factory FAC-156, FAC-168; hazbrief-mcp HB-261, HB-262; ai-readiness-kg AR-003. By
   name that is 16 since 2026-11-30, 4 of them filed by the dispatcher. Every one is work a hold created.
   For DN-043 the work cannot pass without correcting committed lines (squiddy's filing `d14aef34`); SEL-123 built
   that erratum mechanism (completed).
5. **None of the held tasks designs anything new under the note it cites. Confirmed by reading the four squiddy
   task files:** SQ-181 (retire/texts_held leave no state), SQ-182 (a descriptive revision), SQ-186 (full-page OCR for
   one entry) and REVIEW-008-F1 (review findings) are fixes inside squiddy's admission; none writes or amends a
   design note under `docs/design/`.

## The cause, stated once

`seldon/core/dispatch.py::evaluate` called `governing_unverified` (`prior_art.registration_holds` →
`gate_status` → `judge_path` → `judge_family`) for every candidate on every pass and refused the launch
(`c14`, `first_refusal_reason` → `governing_unverified`) when the family's verdict for its current bytes was not a
pass. So the check that exists to make an author look before designing ran at use, on work that designs nothing,
and after R40 a defect anywhere in a family held every task citing any member. Holding those tasks made nobody look
at prior art; the look happens, or does not, when the note is written (AD-036-R4's commit point, which is unchanged).

## Part B premise: the look at filing (ADDENDUM 01)

- **Fix tasks filed in the last 14 days shown a library hit at filing: none.** Registration
  (`seldon/commands/cc.py::register_task_file`) ran recall (`seldon/core/recall.py`, the repositories' own history)
  and never the library arm: neither file calls `prior_art.Libraries` or `run_search`. Task files dated 2026-11-20 to
  2026-12-04 that are not filings, addenda or RESULTs: 853 across nine repositories (factory 472, critical-thinking-ai
  112, seldon 115, squiddy 84, hazbrief-mcp 54, aacps-ai-policy 9, arnold 4, ai-readiness-kg 2, icsp_notebook 1);
  0 of them were shown a library hit by code at filing.
- **How long the library arm takes per query.** Measured here, 2026-12-04, six queries from seldon (own graph
  seldon-biblio, then the shared squiddy library; `/tmp/sel130/search.jsonl`): 33.4, 37.3, 38.9, 39.7, 39.9 and 45.9 s
  per query (median 39.3 s); the internal arm took 4.5 to 9.3 s. FCT-14 measured 48.7 s for one query on factory-kg
  and the shared library; SEL-121 measured 28 to 29 s per graph.
- **The bound and what it drops.** `prior_art.filing_look.timeout_s`, default 60 s. The worker prints one line per
  graph as it answers, so a run cut at the bound keeps every graph that answered and names the ones it dropped; it
  never keeps part of a graph. At the measured rate the own graph (first) answers inside the bound and the second
  usually does; under load the shared graph is the one dropped. Registration is never refused for it.
