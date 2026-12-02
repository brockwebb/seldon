# AD-036 ADDENDUM 22: c14 judges a governing addendum or erratum by its family's verdict, base note and every addendum and erratum together

**Date:** 2026-12-02. **Status:** Accepted. Implemented by SEL-095
(`cc_tasks/2026-12-01_SEL-095_c14_judges_a_governing_addendum_by_its_familys_verdict_base_note_and_sibling_addenda_together.md`).
**Extends:** AD-036-R7 (a committed note's section is completed by its addenda, never edited). **Amends:** AD-036-R37
(its parenthetical "an addendum named by path is verified as itself"). **New:** AD-036-R40.
**Code:** `seldon/core/prior_art.py` (`FAMILY_MARKERS`, `base_of`, `family_root`, `addenda_of`, `verify_note`,
`judge_path`, `judge_family`, `gate_status`), `seldon/core/governing_commit.py` (`verify_missing`),
`seldon/core/verdict_work.py` (`held_notes`). **Tests:** `tests/test_sel095_addendum_family_verdict.py`.
**Evidence:** `docs/evidence/sel095/family_reverify.md`, `docs/evidence/sel095/red_proof.txt`.

## 1. Evidence

- SEL-089 recorded a verdict for every unverified note and listed 52 FAILs (`docs/evidence/sel089/verdicts.md`). Its
  RESULT says 42 of them have no `## Prior art` section, or no External or Internal subsection. Its own checkpoint,
  read by that definition, holds 44: squiddy has 6 such notes, not 2. All 44 are addenda except two seldon errata and
  factory's DN-010.
- The cause was in the code, not in the notes. c14 judged an addendum named on a Governing line by its own path.
  `verify_note` read an addendum with its sibling addenda (`addenda_of`) but never with its base note. So the base's
  section never counted for its own addenda. `verify_note(base)` already read the base with every addendum, and the
  gate's own configuration says addenda and errata "are verified WITH it". The two readings of one family disagreed.
- Re-verified as families with this change (zero model calls, one recorded verify per family root in its own
  repository): 25 families, 14 PASS and 11 FAIL. **23 of the 44 notes are cleared**: 21 of hazbrief-mcp's 22, factory's
  DN-010 and squiddy's DN-062 ADDENDUM 01. The other 21 still fail, and none of them because of this rule:
  - their base notes carry no complete section either (ai-readiness-kg's four families, squiddy's DN-034, DN-041 and
    DN-035, and seldon's two erratum bases);
  - or a receipt in the family fails (hazbrief-mcp's DN-017);
  - or the member has no single base under the design directory (squiddy's DN-027 ADDENDUM 01).

## 2. Prior art

### External

- PREMIS 3.0 defines a Representation as "the set of files, including structural metadata, needed for a complete
  rendition of an Intellectual Entity". The unit preservation metadata describes is the whole set, not any one file of
  it. Here the set is the base note with its addenda and errata: a note's prior art is the family's.
- BagIt (RFC 8493, section 3) calls a bag *complete* when every file the manifests list is present and every payload
  file is listed, and *valid* when it is complete and "every checksum in every payload manifest ... has been
  successfully verified against the contents of the corresponding file". R40 keys a family verdict the same way: it
  counts only when it read every member, no more and no fewer, at each member's current sha256.
- W3C PROV-O relates a corrected version to the one it corrects (`prov:wasRevisionOf`), and both are forms of one
  long-standing entity (`prov:specializationOf`). The correction does not stand apart from what it corrects. An erratum
  is a correction of this kind, so it joins its note's family.
- library receipt: query "erratum correction linked to the original article" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows clark2014micropublications#b320:77051-77426, clark2014micropublications#b359:86498-86656, clark2014micropublications#b449:104805-104949, han2017checklists#b6:459-723, han2017checklists#b36:12623-13483, han2017checklists#b117:44124-44237, doc_who_trs1033_annex4_1#b1361:375182-375576, doc_who_trs1033_annex4_1#b1288:357775-357849, doc_who_trs1033_annex4_1#b526:136292-136338, li2024selfroute#b163:46657-47023, li2024selfroute#b138:40405-40540, li2024selfroute#b168:47318-51643, doc_w3c_prov_o_1#b250:28918-29422, zhao2024expel#b71:31483-32135, zhao2024expel#b119:46051-46185, zhao2024expel#b238:69736-70285, doc_sw_sphinx_needs_2#b168:9798-9818, sae_as9102b#meta, doc_omg_kerml_1#b388:187424-187498, doc_omg_kerml_1#b1114:348950-349161, doc_omg_kerml_1#b384:185852-186427, doc_sw_openfasttrace_ug_introduction_concepts_and_terms#b31:2491-2783, ilyas2023growing#b102:36864-36994, ilyas2023growing#b94:34790-34942, ilyas2023growing#b101:36412-36862, doc_sw_openfasttrace_ug_oft_api_using_oft_from_java#b22:2106-2141, doc_sw_openfasttrace_ug_reference_xml_tracing_report#b12:1602-1648, doc_sw_openfasttrace_ug_use_cases_understanding_and_fixing_broken_requirement_branches#b19:4280-4616, doc_sw_openfasttrace_ug_use_cases_understanding_and_fixing_broken_requirement_branches#b13:2445-3049, arxiv_2406_14325#b227:89447-89597, arxiv_2406_14325#b215:86409-86717, arxiv_2406_14325#b27:13953-15996, doc_omg_sysml_v2_1#b6713:1053124-1053301, doc_omg_sysml_v2_1#b2221:644620-645054, doc_omg_sysml_v2_1#b2185:641868-642481, amodei2016concrete#b287:108396-108542, amodei2016concrete#b288:108544-108743, amodei2016concrete#b240:100648-100757, fuchss2025lissa#b196:77085-77327, fuchss2025lissa#b182:73259-73512, fuchss2025lissa#b225:85488-85784, aaai_v40i44_41105#b50:16222-16473, aaai_v40i44_41105#b55:18607-18771, aaai_v40i44_41105#b49:15818-16220, doc_premis_3_0_1#b39:16555-16605, doc_premis_3_0_1#b94:37069-37858, doc_premis_3_0_1#b24:13878-14046
- library receipt: query "fixity checksum of every file in a set manifest" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows doc_rfc8493_1#b170:28298-28455, doc_rfc8493_1#b164:27817-27880, doc_rfc8493_1#b165:27882-27949, doc_premis_3_0_1#b378:109631-109668, doc_premis_3_0_1#b913:402692-402993, doc_premis_3_0_1#b450:152717-155155, doc_sw_cog_1#b41:5533-5589, doc_omg_kerml_1#b3641:692044-692625, doc_omg_kerml_1#b3655:694751-695274, doc_omg_kerml_1#b3296:603563-604061, doc_rfc9162_1#b237:40771-41009, doc_rfc9162_1#b669:125151-125261, doc_rfc9162_1#b100:19174-19195, doc_sw_openfasttrace_ug_reference_input_format_support#b26:2587-2726, doc_sw_sphinx_needs_2#b395:25096-25242, doc_omg_sysml_v2_1#b4175:918182-918849, doc_omg_sysml_v2_1#b4255:939129-939453, doc_omg_sysml_v2_1#b4161:914625-914834, zhang2026rlm#b30:11130-11454, zhuge2024agentjudge#b156:46891-47037, doc_omg_reqif_1_2_1#b1656:132003-132064, xiong2026alma#b343:107079-107745, xiong2026alma#b408:129399-130094, browning2014doorstop#b63:15645-15785, browning2014doorstop#b41:9916-10378, browning2014doorstop#b51:13313-13597, doc_who_trs1033_annex4_1#b1397:385593-385810, doc_who_trs1033_annex4_1#b1683:454342-454682, liang2026skillnet#b353:132759-133164, liang2026skillnet#b201:86509-87478, liang2026skillnet#b196:85617-86184, doc_sw_openfasttrace_2#b53:7604-7620, doc_w3c_prov_o_1#b2317:172289-172729, doc_sw_openfasttrace_ug_oft_api_using_oft_from_java#b8:666-696, doc_sw_openfasttrace_ug_reference_oft_command_line#b55:2900-2928, doc_sw_openfasttrace_ug_use_cases_use_cases#b13:2007-2227, doc_sw_openfasttrace_ug_use_cases_use_cases#b11:1661-1871

### Internal

- AD-036-R7 (seldon's register) already says a committed note's prior-art section "is completed, never edited, by an
  addendum". AD-036-R37 verified a missing verdict "as c14 judges it (an addendum named by path is verified as itself)".
  R40 brings the two together, and amends R37's parenthetical to match.
  - internal receipt: query "an addendum is verified as part of its base note" | repo seldon@3a9273d89658ae559a26b49dbf0b13f6a8bd5577 | hits docs/decisions/REGISTER.md:9
- seldon already uses errata to correct committed notes: a DOI in `seldon_architectural_decisions.md`, and attributions
  in `cc5_sleep_function_architecture.md`. Each erratum names the note it corrects and does not edit it. That is R7's
  addendum discipline, applied to a correction.
  - internal receipt: query "erratum corrects a committed design note" | repo seldon@3a9273d89658ae559a26b49dbf0b13f6a8bd5577 | hits docs/design/seldon_architectural_decisions_erratum_01_saga_doi.md:3, docs/design/evolution_burst_2026-04/cc5_sleep_function_architecture_erratum_01_misattributed_authors.md:3
- SEL-084's RESULT: "an addendum is meant to be verified as part of its base note". SEL-088's RESULT, "For later":
  "The verdict key does not cover the addenda ... a verdict and its key describe different sets." R40's family key
  closes that gap for members. These task files are outside the internal arm's roots, so they carry no receipt here.

## 3. Decisions

- **AD-036-R40. An addendum or erratum of a design note is judged, wherever a gate reads its verdict (c14,
  registration's holds, the missing-verdict verify, the dispatcher's verdict work), by its family's verdict: its base
  note read together with every addendum and erratum of that base, verified and recorded under the base's path, and
  counted only when that verdict read the base's current bytes and every member's path and current bytes, no more and
  no fewer; `seldon prior-art verify` on a member verifies its family; a member whose base does not resolve to exactly
  one note beside it is judged as itself, as before.**
  Why: R7 makes a note's section the family's, and `verify_note(base)` already read it that way. Why the full family
  key: a base verdict recorded before a member joined never read that member, and must not clear it (BagIt's
  completeness). A bad receipt in any member still fails the whole family, as it did among siblings before. The base
  resolves by name: first the member's name up to its first marker, then the one non-member note with the same AD-/DN-
  identifier. Two candidates are never guessed between.
- **The erratum decision.** An erratum (`_erratum_`, `_ERRATUM_`) is a family member, exactly as an addendum is. It
  corrects a committed note without editing it (R7's discipline), and the gate exempts both names from the commit gate
  for the one reason that they are verified with their note. Its receipts count for the family, and its bad receipts
  fail it. Before this, `addenda_of` read no erratum at all, so an erratum was verified alone and could not count a
  section its base carried.
- R37 is amended (record `seldon:AD-036-R37`, an amend event). Its parenthetical "(an addendum named by path is verified as itself)" now reads "(an
  addendum or erratum named by path is verified as its family, R40)". Registration verifies each family once, however
  many of its members a task names.
- **Unchanged.** A base note named on a Governing line is judged by its own bytes, as before. A verdict recorded under
  a base, and kept for a member joined after it, still governs the base. Changing that would re-hold every non-baseline
  base whose addenda joined after its verdict, and the task did not ask for it. It is listed below. No verdict is
  waived, and no note's text was edited.

## 4. What is left open

- The base note's own verdict key is still the base's sha256 alone (SEL-088's "For later"). Should a base be held when
  a member joins after its verdict, as a member now is? That is the decision owner's call. The cost is a re-verify of
  every such family at its next registration (R37 does that with zero model calls).
- squiddy's DN-027 ADDENDUM 01 has no base under `docs/design/`: its DN-027 is in `docs/DECISIONS_INHERITED.md`. It is
  judged as itself, and its completion is SQ-169's work.
