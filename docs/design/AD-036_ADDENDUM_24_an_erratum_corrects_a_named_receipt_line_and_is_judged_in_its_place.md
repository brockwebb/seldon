# AD-036 ADDENDUM 24 (the second of that number): an erratum corrects a named receipt line and is judged in its place

**Date:** 2026-12-03. **Status:** Accepted. Decided by SEL-123
(`cc_tasks/2026-12-03_SEL-123_an_erratum_can_correct_one_receipt_line_of_a_committed_note_and_the_verifier_judges_the_correction_in_its_place.md`),
the coordinator's ruling (factory OODA-227) on squiddy's filing `d14aef34`
(`cc_tasks/2026-12-02_filing_from_squiddy_seven_design_notes_cannot_get_a_passing_prior_art.md`), recommendation 1.
**Numbering:** the task named this file before SEL-111's
`AD-036_ADDENDUM_24_a_return_closes_its_filings_when_its_task_merges.md` merged, and its acceptance checks name this
path, so two addenda carry the number 24. They are told apart by their names and by their rulings (amendment 24.1 of
R17 there; R41 and R42 here). Neither is renumbered: a committed note is not renamed (R7).
**Extends:** AD-036-R1 (the receipt grammar), AD-036-R7 (a committed note is immutable), AD-036-R40 (a member is
judged by its family's verdict; ADDENDUM 22's erratum decision). **New:** AD-036-R41, AD-036-R42. **Closes:** the gap
AD-036 ADDENDUM 06 section 4 recorded on 2026-10-20 ("clearing it needs a ruling, either an erratum mechanism or an
exception"). **Declines:** the filing's recommendation 2 (read a prose rows word as `none`).
**Code:** `seldon/core/prior_art.py` (`_CORRECTION_START_RE`, `_CORRECTION_RE`, `ERRATUM_MARKERS`, `Correction`,
`_parse_correction`, `parse_note`, `apply_corrections`, `verify_note`, `Verdict.substitutions`),
`seldon/commands/prior_art.py` (`verify` prints each substitution). **Tests:** `tests/test_sel123_receipt_erratum.py`.
**Evidence:** `docs/evidence/sel123/searches.txt` (every query of this note, with the passages each returned),
`docs/evidence/sel123/red_proof.txt`, `docs/evidence/sel123/verify_addendum.txt`.

## 1. Why

Four squiddy tasks (SQ-181, SQ-182, SQ-186 and REVIEW-008-F1) are refused by c14 because each names squiddy's DN-043
on its Governing line, and the DN-043 family fails. Its ADDENDUM 03, lines 30 to 33, carries prose in a library
receipt's rows field (`rows off-topic ...`); the author meant `rows none`. DN-042's family fails the same way (its
ADDENDUM 04, lines 48 and 49, carry a parenthetical after the row ids). Both addenda are committed, so R7 forbids
editing them. Under R40 a bad receipt in any member fails the family, and an erratum could add receipts but never
replace a sibling's line. No act squiddy may take clears the seven notes, and the dispatcher's verdict work (R38) for
them cannot succeed. AD-036 ADDENDUM 06 met the same shape in seldon's own family on 2026-10-20 and left it for a ruling.

## 2. Prior art

### External

- Good documentation practice: the WHO guideline on data and record management (WHO TRS 1033, Annex 4) states the
  correction rule this note adopts: "Where incorrect information had been recorded, this may be corrected provided that
  the reason for the error is documented, the original entry remains readable and the correction is signed and dated"
  (row `b1361`), and lists among its controls "no use of correction fluid or otherwise, obscuring the original record"
  (row `b1288`). R41 carries each part: a reason is required, the original line is never edited and stays in the
  verdict (R42), and the erratum is a dated, committed file whose sha256 enters the family's verdict key (R40).
  - library receipt: query "erratum correction notice linked to the original article" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows clark2014micropublications#b320:77051-77426, clark2014micropublications#b359:86498-86656, clark2014micropublications#b449:104805-104949, doc_who_trs1033_annex4_1#b1361:375182-375576, doc_who_trs1033_annex4_1#b1288:357775-357849, doc_who_trs1033_annex4_1#b526:136292-136338, han2017checklists#b6:459-723, han2017checklists#b36:12623-13483, han2017checklists#b117:44124-44237, sae_as9102b#meta, li2024selfroute#b163:46657-47023, li2024selfroute#b138:40405-40540, li2024selfroute#b168:47318-51643, doc_w3c_prov_o_1#b250:28918-29422, doc_sw_strictdoc_1#b84:2123-2130, doc_rfc8493_1#b12:2195-2211, doc_rfc9162_1#b12:2322-2338, zhao2024expel#b238:69736-70285, zhao2024expel#b119:46051-46185, zhao2024expel#b71:31483-32135, doc_sw_openfasttrace_ug_introduction_concepts_and_terms#b34:2963-3143, doc_sw_sphinx_needs_2#b168:9798-9818, doc_sw_openfasttrace_ug_use_cases_understanding_and_fixing_broken_requirement_branches#b19:4280-4616, doc_sw_openfasttrace_ug_use_cases_understanding_and_fixing_broken_requirement_branches#b13:2445-3049, doc_omg_kerml_1#b388:187424-187498, doc_omg_kerml_1#b1114:348950-349161, doc_omg_kerml_1#b16:9979-10295, fuchss2025lissa#b196:77085-77327, fuchss2025lissa#b182:73259-73512, fuchss2025lissa#b178:72211-72565, ilyas2023growing#b102:36864-36994, ilyas2023growing#b94:34790-34942, ilyas2023growing#b65:22582-22769, doc_sw_openfasttrace_ug_oft_api_using_oft_from_java#b22:2106-2141, doc_sw_openfasttrace_ug_reference_xml_tracing_report#b12:1602-1648, doc_omg_sysml_v2_1#b6713:1053124-1053301, doc_omg_sysml_v2_1#b2221:644620-645054, doc_omg_sysml_v2_1#b2185:641868-642481, liu2024lostmiddle#b52:15558-15968, liu2024lostmiddle#b16:2591-2774, liu2024lostmiddle#b130:43425-43543
- Provenance: W3C PROV-O defines "A revision is a derivation for which the resulting entity is a revised version of
  some original" (row `b1372`), and its worked example relates a corrected blog post to the one it corrects without
  replacing it: "he related the new version (:post9821v2) as a revision of the previous (:post9821v1)" (row `b250`).
  A receipt correction is such a revision of one receipt line: the corrected line is derived from the original and
  names it (`<member path>:<line>`), and the original entity is kept. PROV-O's invalidation, by contrast, means "The
  entity is no longer available for use" (row `b1049`); a correction does not invalidate the committed member, only
  supersedes one of its lines for judgment.
  - library receipt: query "retraction and correction linked to the original publication" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows doc_who_trs1033_annex4_1#b1288:357775-357849, doc_who_trs1033_annex4_1#b1361:375182-375576, doc_who_trs1033_annex4_1#b526:136292-136338, clark2014micropublications#b388:94572-95209, clark2014micropublications#b335:80935-81230, clark2014micropublications#b452:105213-105303, zhao2024expel#b238:69736-70285, zhao2024expel#b71:31483-32135, zhao2024expel#b119:46051-46185, arxiv_2406_14325#b227:89447-89597, arxiv_2406_14325#b93:49973-50994, arxiv_2406_14325#b137:69928-70196, doc_w3c_prov_o_1#b1372:110261-110500, doc_sw_sphinx_needs_2#b168:9798-9818, doc_omg_kerml_1#b388:187424-187498, doc_omg_kerml_1#b1114:348950-349161, doc_omg_kerml_1#b384:185852-186427, doc_omg_sysml_v2_1#b6669:1051844-1051921, doc_omg_sysml_v2_1#b6713:1053124-1053301, doc_omg_sysml_v2_1#b2221:644620-645054, aaai_v40i44_41105#b50:16222-16473, aaai_v40i44_41105#b49:15818-16220, aaai_v40i44_41105#b41:13272-13523, gotel1994traceability#b123:40488-41068, gotel1994traceability#b128:43942-44506, gotel1994traceability#b117:39400-39573, doc_sw_openfasttrace_ug_oft_api_using_oft_from_java#b22:2106-2141, doc_sw_openfasttrace_ug_reference_xml_tracing_report#b12:1602-1648, amodei2016concrete#b278:106943-107141, amodei2016concrete#b287:108396-108542, doc_sw_doorstop_2#b7:2511-2617, doc_premis_3_0_1#b39:16555-16605, doc_premis_3_0_1#b788:363108-363597, doc_premis_3_0_1#b24:13878-14046, niosh_hierarchy_of_controls#b36:3375-3416, fuchss2025lissa#b196:77085-77327, fuchss2025lissa#b230:86809-87056, han2017checklists#b117:44124-44237, han2017checklists#b21:5993-6824, han2017checklists#b36:12623-13483, ilyas2022saga#b209:77821-77969, ilyas2022saga#b194:74553-74693, ilyas2022saga#b63:19535-19818, doc_omg_reqif_1_2_1#b525:88145-88269, doc_omg_reqif_1_2_1#b878:99607-99741, doc_omg_reqif_1_2_1#b310:72432-72844
  - library receipt: query "revision of an entity and invalidation in provenance" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows doc_w3c_prov_o_1#b1049:88042-88298, doc_sw_openfasttrace_ug_introduction_concepts_and_terms#b31:2491-2783, doc_premis_3_0_1#b510:233138-233330, doc_premis_3_0_1#b800:370133-371197, doc_premis_3_0_1#b147:54942-55601, ilyas2022saga#b19:5161-5761, ilyas2022saga#b36:11878-12990, ilyas2022saga#b73:23749-25322, doc_sw_openfasttrace_ug_reference_input_format_support#b17:1868-2025, clark2014micropublications#b184:49802-49957, clark2014micropublications#b34:6512-6611, clark2014micropublications#b421:98884-99307, doc_omg_sysml_v2_1#b3976:873455-873577, doc_omg_sysml_v2_1#b3737:816851-816991, doc_omg_sysml_v2_1#b3975:873352-873453, doc_who_trs1033_annex4_1#b1321:365532-365850, doc_who_trs1033_annex4_1#b537:136722-136754, doc_who_trs1033_annex4_1#b520:136088-136130, doc_rfc9162_1#b226:37317-38082, doc_rfc9162_1#b189:31088-31560, doc_omg_kerml_1#b606:234152-235006, doc_omg_kerml_1#b3393:633652-634112, doc_omg_kerml_1#b2177:497387-497557, han2017checklists#b104:41368-41562, doc_rfc8493_1#b118:19180-19263, doc_slsa_v1_0_1#b6:466-601, nasa_oig_ig_12_012#b292:85233-85357, doc_sw_openfasttrace_ug_use_cases_understanding_and_fixing_broken_requirement_branches#b25:5767-6372, ilyas2023growing#b102:36864-36994, ilyas2023growing#b54:18076-18318, yu2026multiagentmemory#b49:7664-8528, yu2026multiagentmemory#b48:7344-7662, liang2026skillnet#b358:135272-136250, arxiv_2104_03986#b209:76873-77090, arxiv_2104_03986#b162:61389-62139, doc_sw_openfasttrace_ug_reference_xml_tracing_report#b18:2741-3246
- Append-only records: RFC 9162 describes a log as "a single, append-only Merkle Tree of submitted certificate and
  precertificate entries" (row `b192`). A committed note is an entry of that kind for seldon (R7): it is corrected by
  appending a new entry (the erratum), never by rewriting an old one, and the reader resolves the correction.
  - library receipt: query "append-only log compensating entry instead of editing a committed record" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows doc_rfc9162_1#b192:31833-31934, doc_rfc9162_1#b508:88439-88469, doc_rfc9162_1#b49:12348-12560, doc_omg_sysml_v2_1#b1560:514193-514273, doc_omg_sysml_v2_1#b1124:410074-410287, doc_omg_sysml_v2_1#b4110:903238-903867, doc_who_trs1033_annex4_1#b1963:514236-514331, doc_who_trs1033_annex4_1#b1361:375182-375576, doc_who_trs1033_annex4_1#b1287:357575-357773, doc_w3c_prov_o_1#b2564:187352-187396, doc_sw_openfasttrace_ug_reference_oft_command_line#b71:3782-3813, doc_omg_reqif_1_2_1#b62:21832-21955, doc_omg_reqif_1_2_1#b1642:129937-130138, doc_omg_reqif_1_2_1#b1671:133747-133984, han2017checklists#b96:40340-40493, han2017checklists#b76:30540-31847, han2017checklists#b36:12623-13483, doc_premis_3_0_1#b147:54942-55601, doc_premis_3_0_1#b232:78912-80013, doc_premis_3_0_1#b139:52679-53079, ilyas2022saga#b209:77821-77969, ilyas2022saga#b124:44917-45357, ilyas2022saga#b36:11878-12990, arxiv_2406_14325#b25:12749-12958, arxiv_2406_14325#b222:87919-88195, zhao2024expel#b71:31483-32135, zhao2024expel#b238:69736-70285, zhao2024expel#b80:34266-34822, crosby2009tamper#meta, doc_omg_kerml_1#b871:297782-297970, doc_omg_kerml_1#b3434:644568-644814, doc_omg_kerml_1#b4596:770846-771251, fuchss2025lissa#b127:46746-47339, fuchss2025lissa#b196:77085-77327, fuchss2025lissa#b67:19355-19835, clark2014micropublications#b361:87100-87198, clark2014micropublications#b260:63683-64037, clark2014micropublications#b227:57234-58295, arxiv_2104_03986#b188:70259-70476, arxiv_2104_03986#b36:14033-15064, arxiv_2104_03986#b81:32292-32638, amodei2016concrete#b301:110564-110728, amodei2016concrete#b287:108396-108542, browning2014doorstop#b53:14046-14462, liang2026skillnet#b189:83218-83434, liang2026skillnet#b195:84797-85615, liang2026skillnet#b194:84073-84795, cfr21_11_10e#meta
- From recall, not held; not relied on (listed in SEL-123's RESULT for a later fetch): COPE's and ICMJE's correction
  guidance (a correction notice is published, linked to the article, and leaves the article's text unchanged);
  Crossmark's update record on the original publication; PROV-DM section 5.2.2 (revision) in the PROV-DM document
  itself (the held copy is PROV-O); 21 CFR 11.10(e), whose record in seldon-biblio is metadata only. The searches
  for them are in `docs/evidence/sel123/searches.txt`; the Crossmark query returned nothing on Crossmark.

### Internal

- seldon already corrects committed notes by erratum, each naming the note it corrects and editing nothing: a DOI in
  `seldon_architectural_decisions.md` and attributions in `cc5_sleep_function_architecture.md`. ADDENDUM 22 made an
  erratum a member of its note's family (R40), so its receipts already count; R41 gives it the one act it lacked.
  - internal receipt: query "erratum corrects a committed design note" | repo seldon@3b8bb96588da0b540bb676cbc6be2a9811207174 | hits docs/design/seldon_architectural_decisions_erratum_01_saga_doi.md:3, docs/design/AD-036_ADDENDUM_22_c14_judges_a_governing_addendum_or_erratum_by_its_familys_verdict.md:49, docs/design/evolution_burst_2026-04/cc5_sleep_function_architecture_erratum_01_misattributed_authors.md:3, docs/design/AD-036_ADDENDUM_22_c14_judges_a_governing_addendum_or_erratum_by_its_familys_verdict.md:63
- R7 in seldon's register: a committed note's section is completed by an addendum, never edited.
  - internal receipt: query "an addendum completes a committed note never edits it" | repo seldon@3b8bb96588da0b540bb676cbc6be2a9811207174 | hits docs/decisions/REGISTER.md:9
- AD-036 ADDENDUM 06 section 4 recorded the same gap for AD-036 ADDENDUM 03 line 106 and left "either an erratum
  mechanism or an exception" to a ruling. This note is that ruling, and takes the first.
  - internal receipt: query "clearing it needs a ruling, either an erratum mechanism or an exception" | repo seldon@3b8bb96588da0b540bb676cbc6be2a9811207174 | hits docs/design/AD-036_ADDENDUM_06_receipts_resolve_the_named_release.md:94
- squiddy's evidence for the seven notes is `../squiddy/docs/evidence/sq173/receipt_families.md` with the
  `*_verify_before.txt` outputs beside it (verdicts of 2026-12-02, all FAIL).

## 3. Decisions

The correction line's grammar, in an erratum (a fenced example; the verifier skips fenced lines):

```
- receipt correction: <member path>:<line> sha256:<64 hex> | reason <text> | <library|internal|web> receipt: <R1 body>
- receipt correction: docs/design/2026-10-21_DN-043_ADDENDUM_03_revision_retirement_and_holds.md:30 sha256:<that file's sha256> | reason the rows field was prose; the search returned nothing on topic | library receipt: query "<q>" | graph <g> | release <file> sha256:<hex> | rows none
```

- **AD-036-R41. An erratum of a note's family may carry one or more `receipt correction:` lines, each naming one receipt line of another member of the same family as `<member path>:<line>` with that member's sha256 when the correction was written, a reason, and the corrected receipt in R1's grammar; the verifier judges the corrected receipt in place of the named line, in that line's section and by the same arm, only when the named member's bytes still have that sha256; a correction that is malformed, stands in a file that is not an erratum, names a line of the erratum that carries it, names a file outside the family, names a sha256 that is not the member's, names a line that is not a receipt, or names a line another correction also names, substitutes nothing and fails the family with its own reason.**
  Why: R7 keeps a committed member unedited, and R40 fails a family on any bad receipt, so a malformed receipt in a
  committed member could never be cleared; a correction that leaves the original in place and is judged by the same
  arms is the documentation-practice rule above (reason, original readable, dated) and a PROV revision. The sha256
  pins the correction to the bytes it was written against, as R40 pins a verdict to its members' bytes. The carried
  receipt is parsed by the one receipt parser, so a correction cannot smuggle in a looser grammar. Two corrections of
  one line are not chosen between. The filing's recommendation 2 is declined: reading a prose rows word as `none`
  reads intent from prose, which R1's grammar exists to prevent; under R41 the author writes `rows none` and the arm
  re-runs it.
- **AD-036-R42. A verdict reports every substitution it made (the member and line corrected, the member's sha256, the erratum and its line, the reason, the original line's text and the corrected text), in its ledger payload and in `seldon prior-art verify`'s output; nothing committed is edited.**
  Why: a correction notice is linked to what it corrects and the original stays readable. A verdict that judged a
  line other than the one written must say so, or a reader of the member would see a receipt the verdict never ran.

## 4. What is left open

- squiddy writes its six corrections as one erratum per family (DN-043: ADDENDUM 03 lines 30 to 33 as `rows none`,
  re-run on the served release; DN-042: ADDENDUM 04 lines 48 and 49 without their parentheticals) and re-verifies the
  seven notes. That is squiddy's task, answered by SEL-123's return; nothing in squiddy was edited here.
- AD-036 ADDENDUM 03 line 106 (an internal receipt citing its own base, which R14 has judged a self-citation since
  ADDENDUM 07) needs no correction today; R41 is available if a later verdict fails on it.
