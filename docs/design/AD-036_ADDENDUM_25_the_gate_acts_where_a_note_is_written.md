# AD-036 ADDENDUM 25: the gate acts where a note is written, a task that cites a note is never held for its verdict, and the look is run at filing

**Date:** 2026-12-04. **Status:** Accepted. Decided by SEL-130
(`cc_tasks/2026-12-04_SEL-130_the_prior_art_gate_acts_where_a_note_is_written_and_a_task_that_cites_a_note_is_never_held_for_that_notes_verdict.md`
and its ADDENDUM 01), from the operator's words in Desktop thread FCT-14, 2026-12-03 20:41, 22:18 and 22:35 EST.
**Amends:** AD-036-R4 (its registration point, as moved to the dispatcher by ADDENDUM 05), AD-036-R38 (the
dispatcher files verdict work), AD-036-R40 (ADDENDUM 22: where a gate reads a family's verdict). **New:** AD-036-R43
to AD-036-R47. **Reads, does not amend:** AD-036-R1, R2 and R4's commit point; R37 (registration verifies a note
with no verdict, bounded); RECALL-001's recall at registration; R41 and R42 (an erratum corrects a receipt line).
**Code:** `seldon/core/dispatch.py` (`evaluate`, `first_refusal_reason`, `governing_unverified`),
`seldon/core/prior_art.py` (`unverified_notes`), `seldon/core/verdict_work.py` (`ENABLED_DEFAULT`, `_c14_notes`),
`seldon/core/filing_look.py` (new), `seldon/commands/cc.py` (registration), `seldon/commands/go.py`
(`_get_prior_art_backlog_section`), `seldon/core/governing_commit.py` (`hold_line`), `seldon/commands/dispatch.py`
(status), `seldon/mcp_server.py`, `seldon/core/sync.py`. **Tests:**
`tests/test_sel130_a_citing_task_is_not_held_for_a_notes_verdict.py`. **Evidence:** `docs/evidence/sel130/cause.md`,
`docs/evidence/sel130/red_proof.txt`, `docs/evidence/sel130/held_before_after.md`.

## 1. Why

His words, 2026-12-03 20:41 EST: "Whole thing was just intended to make sure that we actually look at what's already
been done, just to make sure we aren't doing something stupid or duplicating or relearning something already figured
out for us. It was never intended to be a super constraining pinch point." And: "If something from the past is
causing us problems now, then it's a chance to rethink". At 22:18: "if it's before designing something, before fixing
something, if we're having a problem, it should always be common sense to see if someone else already solved the
problem. That's the adopt before create." And: "I just don't want to swing the pendulum too far back the other way and
open things up again." At 22:35: "it just seems to be turned into a Plinko machine of brittle proportions."

The record (`docs/evidence/sel130/cause.md`): criterion c14 re-ran the authoring gate at the launch of every task
citing a note, and since SEL-095 (`6f69cef9`, on main 2026-12-02 05:05 EST) over the note's whole family. Four
receipt lines of squiddy's DN-043 ADDENDUM 03, committed 2026-10-21, had let eight DN-043 tasks launch from 2026-11-10
to 2026-12-02; from 2026-12-03 they held four squiddy tasks, none of which designs anything under DN-043, and the
dispatcher filed verdict work for them twice (SQ-184, SQ-194) that cannot pass without correcting committed lines.
seldon's SEL-118 was held 13 hours the same way. Holding a citing task made nobody look at prior art. And no fix task
filed in the last 14 days (853 task files across nine repositories) was shown a library hit at filing, because
registration never ran the library arm.

## 2. Prior art

### External

- Record at the time of the work. WHO TRS 1033 Annex 4 (good data and record management practices): "Personnel
  should record data and information at the time these are generated and acquired." The look is evidence of the
  design, so it is checked where the design is written (R43), not later at each use of the design.
  - library receipt: query "gate at authoring time versus gate at time of use" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows doc_who_trs1033_annex4_1#b1373:380069-381144
- Control at the source. The NIOSH hierarchy of controls: elimination and substitution "are best used at the design
  or development stage"; retrofitting them into an existing process is the hardest place to apply them. Re-applying a
  design-time control to every downstream use is the retrofit the hierarchy warns against.
  - library receipt: query "search for existing solutions before designing a fix" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows niosh_hierarchy_of_controls#b32:2464-3000, browning2014doorstop#b29:7029-7050
- Stale verification is reported, not blocking. OpenFastTrace marks coverage "Outdated" when "an existing
  specification item was updated" after the item covering it: the trace reports the stale link for the next revision
  to repair, and the items depending on it keep working. R45 lists a note without a passing verdict the same way.
  - library receipt: query "grandfathering existing items when a new rule is introduced" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows doc_sw_openfasttrace_ug_use_cases_understanding_and_fixing_broken_requirement_branches#b20:4618-4855, doc_sw_openfasttrace_ug_introduction_concepts_and_terms#b31:2491-2783
- Lab notebook correction. WHO TRS 1033 Annex 4: "no use of correction fluid or otherwise, obscuring the original
  record". A committed note is corrected by an addendum or erratum (R7, R41), never edited, and the correction is
  made when the note is next amended, not by holding work until someone makes it.
  - library receipt: query "laboratory notebook correction without erasing the original entry" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows doc_who_trs1033_annex4_1#b1288:357775-357849
- Advisory against blocking. The library holds no passage on advisory checks against blocking checks in continuous
  integration; the nearest is cog's `--check`, a blocking check "useful in continuous integration" that asks one
  question of the file it is about. Recorded as a search that found no direct answer.
  - library receipt: query "advisory check versus blocking check in continuous integration" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows doc_sw_cog_1#b44:5723-5918
- Stale verification as a named problem. The library holds the INCOSE paper "A Day in the Life of a Verification
  Requirement" (metadata only) and WHO's "verification of documentation being current" as an audit item, which is a
  periodic review, not a gate on each use.
  - library receipt: query "stale verification revalidation of an approved document" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows scukanec2010verification#meta, doc_who_trs1033_annex4_1#b1121:322663-322710
- Partial results under a deadline. A request with a deadline returns what answered in time and says what did not
  (Dean and Barroso, "The Tail at Scale", CACM 56(2), 2013; cited from knowledge, not in the library). R47's bound
  keeps the graphs that answered and names the ones dropped.

### Internal

- The operator's ruling of 2026-12-03 22:18 EST, kept by factory: "That's the adopt before create. It's a standard
  principle." One principle for designs and fixes (R47).
  - internal receipt: query "adopt before create" | repo factory@ec9bf1c517e6bcdd38d24326e44153362894f5ae | hits docs/2026-12-03_operator_dictation_one_principle_look_first_and_our_own_failures_are_classed_by_sfv.md:24
- The registration hold and its verdict work, as recorded: AD-036-R38's record (verdict work for a held note) and R37's
  (registration verifies a missing verdict), which R44 and R45 amend or keep.
  - internal receipt: query "governing note verdict holds task" | repo seldon@78be89035dc8ef9ec627654e53df8e66bd66fabf | hits docs/decisions/register/00470_seldon-ad-036-r38_accept.yaml:1, docs/decisions/register/00469_seldon-ad-036-r37_accept.yaml:1
- Grandfathering already exists: R4's baseline (notes on main at AD-036's merge are listed and not re-litigated). R44
  extends the same treatment from those notes to every note a task merely cites.
  - internal receipt: query "grandfathered baseline notes" | repo seldon@78be89035dc8ef9ec627654e53df8e66bd66fabf | hits docs/decisions/register/00225_seldon-ad-036-r4_accept.yaml:1, docs/decisions/register/00250_seldon-ad-036-r4_amend.yaml:1
- Errata already correct committed notes in seldon without editing them, the discipline R45's "corrected when next
  amended" relies on.
  - internal receipt: query "erratum corrects committed note" | repo seldon@78be89035dc8ef9ec627654e53df8e66bd66fabf | hits docs/design/seldon_architectural_decisions_erratum_01_saga_doi.md:3, docs/design/evolution_burst_2026-04/cc5_sleep_function_architecture_erratum_01_misattributed_authors.md:3
- factory's prior-art notes, read for the gate at authoring: its long-horizon prior-art note and its gaps list.
  - internal receipt: query "prior art gate at authoring" | repo factory@ec9bf1c517e6bcdd38d24326e44153362894f5ae | hits docs/2026-11-01_long_horizon_prior_art.md:72, docs/gaps.md:6

## 3. Decisions

- **AD-036-R43. The gate acts where a design is made: a new design note or addendum is committed as other than a draft only with its searches and receipts (R1) passing verification (R2); `seldon verify`'s commit point (R4) and registration's draft commit of a note without a passing verdict (ADDENDUM 05) are unchanged.**
  Why: his ruling 1 ("That stays as it is") and ADDENDUM 01 ("Nothing here loosens what a new design note must
  carry"). The look is evidence of the design, so it is checked where the design is written.

- **AD-036-R44. A task is never refused registration or launch because a note on its Governing line, or a member of that note's family, lacks a passing verdict: the dispatcher has no criterion c14, `first_refusal_reason` never returns `governing_unverified`, and registration reports such a note as `UNVERIFIED`, never as a hold.**
  Why: his ruling 2. A citing task designs nothing under the note; holding it made nobody look at prior art
  (`docs/evidence/sel130/cause.md`). The note is still carried on the dispatcher's row (`governing_unverified`) and
  shown by `seldon dispatch status` as "listed (not a hold)".

- **AD-036-R45. A note without a passing verdict for its current bytes is recorded once (registration's bounded verify, R37, unchanged) and listed where a session and the operator see it: `seldon go`'s `## Prior-art backlog` (`prior_art.unverified_notes`, one entry per family) and `seldon dispatch status`; it is corrected when it is next amended, or by ordinary backlog work, one at a time; the dispatcher files no verdict work by itself (`dispatch.verdict_work.enabled` defaults to false; a project may set it true).**
  Why: his ruling 3. A note is listed, not chased: SQ-184 and SQ-194 were filed for a family whose verdict cannot
  pass until its committed lines are corrected (R41).

- **AD-036-R46. Recall at registration (RECALL-001's `Recall:` block) is untouched.**
  Why: his ruling 4. It is what puts the repositories' own history in front of whoever files.

- **AD-036-R47. Registration runs the library arm (the project's own graphs, then the shared list, R25) on the task's subject (its title less its task code), for every task that is not a filing, in a child process bounded by `prior_art.filing_look.timeout_s` (default 60 s), and prints the hits beside recall; a timeout keeps the graphs that answered, names the ones dropped, and refuses nothing; a filer who goes ahead against a printed hit says why in one `**Prior art:**` line of the task; nothing is refused for lacking it; a task filed with hits and no such line is listed in `seldon go`'s `## Prior-art backlog` while it is open.**
  Why: his ruling 5 (ADDENDUM 01): "before designing something, before fixing something ... see if someone else
  already solved the problem". Basis for the bound: the library arm took 33.4 to 45.9 s per query on two graphs here
  (`docs/evidence/sel130/cause.md`), 48.7 s in FCT-14; 60 s keeps registration usable and lets the first graph
  answer. `**Prior art:**` is the header 68 task files in seldon, squiddy and factory already use.

- AD-036-R4 is amended (record `seldon:AD-036-R4`, an amend event). Amendment 25.1: its registration bullet, already
  moved to the dispatcher by ADDENDUM 05, now reads: registration reports a governing note without a passing verdict
  and lists it (R45); neither registration nor the dispatcher holds the task (R44). Its commit bullet and baseline are
  unchanged (R43).
- AD-036-R38 is amended (record `seldon:AD-036-R38`, an amend event). Amendment 25.2: the dispatcher files verdict
  work only in a project that sets `dispatch.verdict_work.enabled: true`, for the notes its candidates cite, read from
  the row's `governing_unverified`. By default it files none (R45).
- AD-036-R40 is amended (record `seldon:AD-036-R40`, an amend event). Amendment 25.3: "wherever a gate reads its
  verdict (c14, registration's holds, the missing-verdict verify, the dispatcher's verdict work)" now reads "wherever
  its verdict is read (the commit gate, registration's report and verify, the backlog list, and verdict work where a
  project enables it)". A family is still judged as a family; nothing is held on the judgment.

## 4. What is left open

- squiddy's DN-043 family still FAILs on four committed receipt lines. SEL-123's erratum (R41) is how they are
  corrected, without holding anything; that is squiddy backlog work, listed by R45.
- SQ-184 and SQ-194 (DN-043 verdict work, `proposed`) are no longer needed; withdrawing them is squiddy's to do, not
  this task's.
- Whether a task that names a library hit and goes ahead should cite it as a receipt (R1's grammar) rather than in
  prose is not ruled; R47 asks for one line saying why.
