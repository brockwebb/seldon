# AD-036 ADDENDUM 26: the record reaches a coordinator at its start and at the turn of need, and the search reaches results as a tier of its own

**Date:** 2026-12-07. **Status:** Accepted. Decided by SEL-180
(`cc_tasks/2026-12-07_SEL-180_the_read_only_half_of_sel178r_the_record_the_prior_art_held_claude_mem_evaluated_and_the_decision_written.md`
and its ADDENDUM 01), Part A of SEL-178R, on the operator's words of 2026-12-07 07:00 and 07:14 EST (quoted in the
task): "This is just not looking up prior art. This is not leveraging the knowledge graph. This is not grounding in
the data." and "What's the point of developing decision support stuff if the system doesn't use its own stuff to help
support decisions or actions or context?" **New:** AD-036-R48 to AD-036-R51. **Reads, does not amend:** AD-036-R3 (the
internal arm), R46 and R47 (recall and the library look at registration), AD-031 and its ADDENDUM 01 (recall by what a
task cites and touches). **Built by:** SEL-178R Part B. This addendum changes no code. **Evidence:**
`docs/evidence/sel178/` (`observed_remeasured.md`, `prior_art_held.md`, `claude_mem_evaluation.md`,
`h1_questions.yaml`, `h1_baseline.json`, `h1_control.json`, `h2_preview_fct17.txt`, `tools/`).

## 1. Why

Twice on the morning of 2026-12-07 the factory coordinator asked or stated something whose answer was on record:
CTAI-089's RESULT held the whole-suite tabulation, and SEL-158, SEL-170 and DN-022 held the spend decision.
Re-measured (`observed_remeasured.md`):

- **The search does not reach results.** `prior_art.internal.default_include` leaves out `cc_tasks/**`,
  `docs/after_action/**` and `docs/evidence/**`. That covers 4,281 files today, while 8,430 more sit under those three paths. On 21
  questions drawn from the coordinator handoffs of the last two weeks, each with its known answering file, the
  internal arm puts the answer in its top 5 for 1.
- **A coordinator does not search.** 14 seldon searches in 264 coordinator-hours (13 threads, FCT-6 to FCT-18), and
  ten threads ran none. The same handoffs record 3 questions or waits put to the operator, and 21 statements to him or
  filings, whose answer was on record and unread: 2.2 per coordinator-day.
- **When asked, the store answers.** "spend estimate actual statistical quality control" returns DN-022 first in
  5.3 s.
- **A start line alone would not have caught either miss.** The handoff FCT-18 opened from names neither record, and
  today's recall run on it prints neither (`h2_preview_fct17.txt`). Both questions arose mid-thread.

## 2. Prior art

### External

Held in the Library inbox, `~/kg-archive/inbox/agent_context_and_memory_2026-12-07/`, read at the page; digests and
what each says on the four questions are in `docs/evidence/sel178/prior_art_held.md`.

- Anthropic, "Effective context engineering for AI agents" (2025-09-29). Its hybrid model: "CLAUDE.md files are naively dropped into context up front, while
  primitives like glob and grep allow it to navigate its environment and retrieve files just-in-time". Its warning:
  "Without proper guidance, an agent can waste context by ... failing to identify key information." R49 is the up-front
  half, R50 the just-in-time half.
- Anthropic cookbook, "Context Engineering for AI Agents: Memory vs. Compaction vs. Tool Clearing", and the memory tool
  documentation. Memory is "the key primitive for just-in-time context retrieval", but the agent decides what to save,
  and superseded notes are renamed or deleted. Seldon keeps its own record instead (RESULTs, decisions, events), with
  supersession kept as history (AD-033). So R48 to R50 retrieve from that record and add no store.
- Anthropic, "Effective harnesses for long-running agents". Each fresh session reads "the git logs and progress files to
  get up to speed", by instruction. In seldon the handoff is the progress file, and R49 makes the read code's job.
- claude-mem 17.2.5 (README, licence and hooks file, held). It injects an index at `SessionStart` and retrieves at
  `PreToolUse` by hook. That is the mechanism seldon lacks. Its store is a second record beside the repositories,
  without provenance or supersession history. Evaluated in `docs/evidence/sel178/claude_mem_evaluation.md` (verdict:
  borrow).
- Position in the context. Liu et al., "Lost in the Middle": "performance is often highest when relevant information
  occurs at the beginning or end of the input context". So recall is printed at the start line and fresh at the turn
  of need (R49, R50), never left to be found mid-thread.
  - library receipt: query "just in time retrieval" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows liu2024lostmiddle#b67:20868-21404
- Shared memory between agents. Yu et al., "Multi-Agent Memory from a Computer Architecture Perspective": shared
  against distributed memory, "the most pressing open challenge is multi-agent memory consistency". Seldon's record is
  shared memory with one writer per record. The retrieval of an agent's own past experience is ExpeL's (Zhao et al.).
  - library receipt: query "agent memory retrieval" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows yu2026multiagentmemory#b29:2061-2668, zhao2024expel#b20:6365-6873
- Federated search and result merging. Searching two collections with different statistics and showing each
  collection's ranking, instead of merging the scores into one list, is the standard answer when scores are not comparable
  (Callan, "Distributed Information Retrieval", 2000; cited from knowledge, not held). The control below measured
  the failure of the merged list here (7 of 20 passing questions fall).
- Known-item evaluation. The success-at-k measure of the TREC question-answering track (Voorhees 1999; cited from
  knowledge, not held). Neither library graph holds a passage on it ("known item search success rank", searched
  2026-12-07).

### Internal

- Active delivery, already adopted for filed tasks. AD-031 ADDENDUM 01 and `seldon/core/recall.py` cite Weber, Aha and
  Becerra-Fernandez 2001: "a repository a user must remember to query is rarely queried, so the lesson is pushed into
  the process at the decision point". RECALL-001 pushes to a filed task, and nothing pushes to a coordinator. R49 and
  R50 extend the same adoption.
  - internal receipt: query "lessons learned active delivery" | repo seldon@80476b4aa33dbfe58275adc39976db3cda85e623 | hits docs/design/AD-031_ADDENDUM_01_recall_is_chosen_by_what_the_task_cites_and_touches_and_its_use_is_counted_from_the_log.md:93
- The operator's position: retrieval quality is not enough without "validity preservation (ensuring that whatever is
  found is trustworthy, traceable, and falsifiable)".
  - internal receipt: query "agent memory retrieval" | repo seldon@80476b4aa33dbfe58275adc39976db3cda85e623 | hits docs/research/2026-04-12_cross-source-synthesis-memory-landscape.md:133
- The record on claude-mem: Phase C's retirement of the orphaned v10.5.2 install, AD-023's adoption as Wintermute's
  capture layer (2026-04-18, accepted 2026-05-10), and factory F-018's "looked at and not adopted" (2026-11-13).
  - internal receipt: query "claude-mem" | repo seldon@80476b4aa33dbfe58275adc39976db3cda85e623 | hits docs/design/evolution_burst_2026-04/cc2_infrastructure_state_2026-04-18.md:244, docs/decisions/register/00012_seldon-ad-023_accept.yaml:28
  - internal receipt: query "claude-mem" | repo factory@173a619a0871365cd664a0cda1053bdae3037434 | hits docs/design/2026-12-07_DN-024_what_fct18_decided_a_second_read_only_lane_one_kill_point_as_a_parameter_and_a_coordinator_that_searches_the_record_first.md:24
- The store answers when asked (Observed item 4), and the gap (Observed item 2):
  - internal receipt: query "spend estimate actual statistical quality control" | repo factory@f92354d3249ca334da46519e99f12f5202ae2606 | hits docs/design/2026-12-06_DN-022_what_fct16_decided_the_gate_runs_what_a_change_touched_spend_is_monitored_and_the_record_is_a_time_series.md:18
  - internal receipt: query "whole suite runs records-only merges changed nothing any test read" | repo critical-thinking-ai@f8d1bfffc990ef5956cdbd4616ba96575aa66dee | hits none
- factory DN-024 row 5 (2026-12-07): "The coordinator searches the record before it asks the operator a question or
  states a number". R50 is the tool that makes that rule cheap. Its "Not decided" item (running the coordinator in Claude
  Code, where hooks can force the lookup) stays factory's.

## 3. Decisions

- **AD-036-R48. The internal arm searches a second tier, the record (`prior_art.internal.record_include`, first value `cc_tasks/**`, `docs/after_action/**`, `docs/evidence/**`), as a corpus of its own with its own BM25 statistics, and prints its hits beside the design tier's under their own heading; the design tier's include, ranking and receipts are unchanged; a receipt for a record-tier hit names its tier, and `verify` re-runs that tier at the receipt's commit.**
  Why: a merged widening answers 16 of 21 coordinator questions in the top 5, against 1 today. But it pushes 7 of 20
  questions that pass today out of the top 5, because RESULTs that name an identifier outrank the note that defines it
  (`h1_control.json`). A tier of its own answers 16 of 21 alone and 17 of 21 together with the design tier, while
  the design tier cannot move. Median time per query after load: 1.35 s for the record tier and 0.38 s for the design tier
  (`h1_baseline.json`).

- **AD-036-R49. A coordinator's start prints, by code and with no model call, the records that bear on the handoff it opens from: `seldon go --brief <handoff>` (and its MCP form) runs RECALL-001's retrieval and the record tier over the portfolio's repositories on the handoff's open work and the ids it names, and prints at most `recall.top_n` one-line hits with their ids before anything else the brief prints.**
  Why: the context-engineering article's up-front half, and the active-delivery finding. The 13 coordinator threads
  measured each started fresh from a handoff, so the handoff is where a fresh context begins.

- **AD-036-R50. The record answers a free-text question in one command, by code and with no model call: `seldon recall --query "<text>"` (and an MCP tool of the same name) runs the record tier and RECALL-001's candidates across the portfolio's repositories and prints at most `recall.top_n` one-line hits with ids; it is the tool behind factory DN-024 row 5, and it is what a hook would run if a coordinator ran in Claude Code; no hook is installed by this decision, and none in `~/.claude`.**
  Why: both misses of 2026-12-07 were questions that arose mid-thread, so only retrieval at the turn of need could
  have answered them. Their questions put to the record tier rank the answering file first (Q01, Q02 in
  `h1_baseline.json`). A Desktop thread has no hooks. Whether the coordinator moves to Claude Code is factory's open
  question (DN-024 section 3).

- **AD-036-R51. seldon adopts claude-mem's mechanism (load at the start and retrieve at the turn of need, by code) on its own record, and does not adopt the component: it adds no second store, and no task of seldon's installs, enables or registers claude-mem or its hooks; the evaluation is `docs/evidence/sel178/claude_mem_evaluation.md` (EV-2026-12-07-claude-mem, superseding factory EV-2026-11-13-claude-mem), and whether the component is adopted for any other use is the operator's.**
  Why: as read, claude-mem keeps a second record, with no provenance back to its sources and no history of what was
  superseded. Per-harness memory is its default (`claude_mem_evaluation.md`, the requirements table). The licence
  objection of both earlier records no longer holds (Apache-2.0 now). seldon AD-023 still names claude-mem as
  Wintermute's capture layer. The machine's install (12.2.0, 2026-04-19) has captured nothing since 2026-09-11 and never for seldon or
  factory. That disagreement is put to the operator in the SEL-180 RESULT. It is not settled here.

## 4. Hypotheses, with bounds and what refutes them

Measured by SEL-178R Part B with this task's tools, unchanged (`tools/h1_rank.py`, `tools/h1_control.py`,
`tools/h2_preview.py`), after R48 to R50 are built. No model call is made by any of them.

- **H1 (R48).** On the 21 pre-registered questions (`h1_questions.yaml`), the share answered in the top 5 of either
  tier rises from 1 of 21 today (4.8%) to at least 14 of 21 (67%). The preview measured 17 of 21 with the tier built in memory. The
  bound allows for the build differing from the preview. On the 20 control questions that pass today (`h1_control.json`:
  authors' own receipts from the newest design notes), all 20 stay in the design tier's top 5. **Refuted** if fewer
  than 14 of 21 are answered, or if any control falls out of the design tier's top 5, or if the record tier's median
  time per query after load exceeds 3 s. **Known bias:** this session wrote the 21 queries after reading the answering
  files' headlines, and the handoffs use the same words, so the rate flatters the widening. The controls are not this
  session's writing.
- **H2 (R49, R50).** (a) For each coordinator handoff FCT-6 to FCT-18, the start line prints between 1 and
  `recall.top_n` records with ids, within 30 s, with no model call. (b) The two misses of "Observed" item 1 would have
  been printed. As the task wrote it, (b) is predicted **to fail for the start line**: today's recall on FCT-17's
  handoff prints neither, because the handoff names neither record and both questions arose later. (b) is predicted
  **to hold for R50**: `seldon recall --query` on Q01's and Q02's question text puts CTAI-089's RESULT and SEL-158's
  RESULT (or DN-022) in its top 5. **Refuted** if (a) prints nothing or over the bound for any of the 13 handoffs, or if R50
  misses either answering file in its top 5.

## 5. The sensor

This change adds a reading, not a stop (`~/GitHub/CLAUDE.md` section 16). Read weekly from the logs and handoffs with
`tools/item3_searches_per_thread.py` and `tools/item3_went_wrong_lists.py`: seldon searches per coordinator-day
(1.27 over 2026-11-26 to 2026-12-07) and recorded class A and B misses per coordinator-day (2.2 over the same
window). The readings are reported, not gated. They are a lower bound, since a handoff records only what was
noticed.
