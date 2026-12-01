# AD-038 ADDENDUM 23: a coordinator's held task escalates to the operator once, at its second ring

**Date:** 2026-12-01. **Status:** Accepted. Implemented by SEL-083
(`cc_tasks/2026-12-01_sel_083_a_coordinators_held_task_has_a_reader_or_a_page_the_lane_look_reserves_running_launches_disk.md`).
**Answers:** REVIEW-006 F-03 (`docs/reviews/2026-12-01_REVIEW-006_review_617_changed_lines_of_seldon_code_merged_since_2cf974c1/review.md`).
**Amends:** AD-038-R52 (a held coordination-lane task is the coordinator's; ADDENDUM 22).
**Code:** `seldon/commands/dispatch.py` (`_held`), `seldon/core/dispatch.py` (`HELD_COORDINATOR_ESCALATE_RING_DEFAULT`,
`load_dispatch_config`), `seldon.yaml` (`dispatch.held_coordinator_escalate_ring`).
**Tests:** `tests/test_sel083_held_reservation_remedy.py`.

## 1. Evidence

R52 records a coordination-lane task's ring as `dispatch_held` with `owner: coordinator` and runs no notifier, on the
grounds that the coordinator reads that event. REVIEW-006 (2026-12-01) found no reader of `dispatch_held` in seldon or in
factory's `scripts/`, so a lane task blocked while its coordinator was down or stuck rang into nothing for as long as it
stayed blocked.

Read again for this addendum: factory's `scripts/coordinator_tick.py` (factory 2df10b0, FAC-132, `held_ooda_fact`) now
reads a blocked OODA itself, from the graph's blocked state rather than from the event, and makes it one change for the
coordinator: a block the dispatcher wrote (reason led by `dispatcher: `) is the coordinator's judgment, a declared hold is
settled ("lifted only by whoever placed it"). So the coordinator has a reader while its tick runs. What still rings into
nothing is the case REVIEW-006 named: the tick is not running, or runs and does not clear the block.

- internal receipt: query "dispatch_held coordinator escalate" | repo factory@2ee7534ac7b7603228a9adcdb54e290dda83a36e | hits none

(The query's words are not the reader's: `held_ooda_fact` names `dispatch_held` in its docstring and was found by
`grep -rln dispatch_held factory/scripts`, which the internal arm does not run.)

## 2. Prior art

Cited from memory (the task's Network line is `none`); the library arm was searched and holds no alerting text:

- library receipt: query "escalation policy unacknowledged alert next receiver" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows doc_premis_3_0_1#b856:386177-386556, doc_premis_3_0_1#b185:66603-66756, doc_premis_3_0_1#b775:354259-354430, doc_who_trs1033_annex4_1#b1097:320938-321025, doc_who_trs1033_annex4_1#b1119:322562-322589, doc_who_trs1033_annex4_1#b1078:317579-317635, doc_omg_sysml_v2_1#b4032:887194-887303, doc_omg_sysml_v2_1#b4007:880243-880697, doc_omg_sysml_v2_1#b4026:884192-884508, doc_nasa_swe_072_1#b417:69603-70010, doc_nasa_swe_072_1#b991:179936-179985, doc_nasa_swe_072_1#b85:6858-6894, doc_rfc9162_1#b333:60686-60988, doc_rfc9162_1#b300:51813-52278, doc_rfc9162_1#b26:5700-5893, amodei2016concrete#b34:16226-17174, amodei2016concrete#b87:46469-46592, amodei2016concrete#b301:110564-110728, doc_omg_kerml_1#b4659:775929-775950, doc_omg_kerml_1#b5097:799627-799868, doc_omg_kerml_1#b6297:924759-924793, zhao2024expel#b182:59915-60669, zhao2024expel#b61:26069-26524, zhao2024expel#b32:12796-14005, doc_sw_sphinx_needs_2#b502:45066-45353, xiong2026alma#b450:182606-184760, xiong2026alma#b214:87345-87374, xiong2026alma#b222:88059-88138, arxiv_2104_03986#b225:81959-82215, arxiv_2104_03986#b186:69453-69763, arxiv_2104_03986#b244:88021-88389, chen2023chatgpt#b65:28424-28793, chen2023chatgpt#b60:26377-27577, chen2023chatgpt#b97:38089-38312, doc_argondigital_verification_methods_1#b64:9851-9871, doc_w3c_prov_o_1#b1555:126327-126344, doc_omg_reqif_1_2_1#b1431:121682-121725, doc_sw_openfasttrace_ug_reference_console_tracing_report#b12:1278-1311, yu2026multiagentmemory#b46:6803-6847, yu2026multiagentmemory#b79:15185-15385, yu2026multiagentmemory#b59:10450-10707, nasa_oig_ig_12_012#b73:23967-23997, nasa_oig_ig_12_012#b148:47649-47961, nasa_oig_ig_12_012#b134:42006-42155, doc_sw_openfasttrace_2#b18:4514-4549, li2024selfroute#b46:16000-16332

  None of these rows is on point (PREMIS, NASA SWE, a safety paper; no alert routing).

- **Escalation policies (PagerDuty; Opsgenie):** an alert routed to a first responder that is not acknowledged within a
  stated time is sent to the next level. Adopted: the coordinator is the first level, the operator's `notify` the next,
  and "not acknowledged" is "still blocked at the escalation ring".
- **Alertmanager's `repeat_interval`** re-sends to the same receiver; it is R36's `held_repeat_s`. The escalation does
  not change it: the coordinator's later rings stay recorded for it.
- **Beyer et al., *Site Reliability Engineering*, ch. 6:** every page should be actionable by the person it reaches.
  The escalation page asks the operator one thing he can act on (is the coordinator running?), not the check-in's own
  question, and it is sent once per block.

## 3. Rulings

- **Amends AD-038-R52: A held task in the project's coordination lane is the coordinator's: its ring is recorded as `dispatch_held` with `owner: coordinator` and `notify` is not run for it, except that the ring numbered `dispatch.held_coordinator_escalate_ring` (default 2; 0 never; 1 refused) of a block the dispatcher wrote runs `notify` once, saying the coordinator has not cleared it; every other held task's ring carries `owner: person` and rings `notify` as R36 says; the ring's remedy reads a dispatcher block reason past its `dispatcher: ` prefix.**

Why each part:

- **The second ring.** The first ring (at `held_alarm_after_s`, 900 s) is the coordinator's alone, as ADDENDUM 22 ruled;
  the second comes one `held_repeat_s` (a day by default) later, so a coordinator that clears its holds within a day is
  never escalated. NO MEASURED BASIS beyond ADDENDUM 22's one observation: of factory's four held lane tasks three rang
  once and OODA-030 twice; under this default OODA-030 alone would have reached the operator, once, a day in.
- **1 is refused.** It would page on every lane task's first ring, which is the page ADDENDUM 22 removed on the
  operator's words. This task may not restore it.
- **`held_repeat_s: 0` with an escalation ring is refused.** A block then rings once, so its second ring never comes and
  the escalation would be configured and never act (a silent failure, constitution §4).
- **Only a block the dispatcher wrote.** A declared hold was placed on purpose and is lifted by whoever placed it;
  factory's coordinator reads it as settled. Paging it would be noise.
- **The outcome stays `held`.** `SELDON_NOTIFY_OUTCOME` is unchanged so a `notify` template keyed on it needs no new
  branch; the message says it was escalated, the payload carries `escalated: true` and `escalate_ring`, and the
  dispatcher's log names the label `held_escalated`.

## 4. What this does not change

- R36's timing, age and repeat; R52's owner field; the person's rings.
- No other repository: factory's tick is read, not changed.
