# RESULT: SEL-180, the read-only half of SEL-178R: the record re-measured, the prior art held, claude-mem evaluated, and the decision written

**Done: Part A is complete and committed on this branch. No code changed. The decision is AD-036 ADDENDUM 26
(R48 to R51), and the AD-036 family verifies `pass`.**

- **The cause is confirmed, and the field names it.** The coordinator threads do not search. In 264 coordinator-hours
  (FCT-6 to FCT-18) they ran 14 seldon searches, and ten of the thirteen threads ran none. Over the same window their own
  handoffs record 24 times they asked or told the operator something the record already held.
  - The search they would have run does not reach the records that hold findings.
  - seldon's recall module already cites the lessons-learned finding that explains this: "a repository a user must
    remember to query is rarely queried, so the lesson is pushed into the process at the decision point". Today
    seldon pushes recall only to a dispatched session when its task is filed.
- **The size of the gap, measured with no model call.** 21 questions were taken from the coordinators' handoffs, each with
  the file that answers it, and pre-registered.
  - Today the internal search puts the answer in its top 5 for **1 of 21**.
  - Adding the RESULTs, evidence and after-action folders as a **tier of their own** answers **16 of 21**, and 17 of
    21 together with the design tier.
  - **Merging** them into one ranked list would also answer 16, but it knocks **7 of 20** questions that pass today
    out of the top 5. The 20 are authors' own receipts, not my writing. So the decision is the separate tier
    (AD-036-R48).
- **A start line alone would not have caught this morning's two misses.** The handoff FCT-18 opened from names neither
  record, and both questions came up mid-thread. Today's recall run on that handoff prints neither.
  - So there are two decisions: print the records at the start (R49), and add a one-command lookup for a question at the
    moment it arises (R50).
  - Both of this morning's questions, put to the record tier, return the answering file first.
- **claude-mem: borrow the mechanism, not the store (R51).** Read from held copies of its README, licence and hooks
  (version 17.2.5). Nothing was installed or run.
  - It loads an index at session start and retrieves at tool use, both by hook. That is what seldon lacks.
  - It keeps a second store, with no link back to sources and no history of what was superseded.
  - Its licence is now Apache-2.0, not AGPL as both earlier records say.
- **Two things the record had wrong.**
  - claude-mem **is installed on this machine**: plugin 12.2.0, installed 2026-04-19. Its store holds 1,456 observations,
    none for seldon or factory, and it has been silent since 2026-09-11.
  - seldon **AD-023 still says claude-mem is adopted** as Wintermute's capture layer, while factory F-018 says "not
    adopted". That is put to the operator below.

Recall used: none

(The eight hits were read for their bearing. SEL-178/SEL-178R are this task's parents; SEL-158 and SEL-176 were the
shape and the spend decision; squiddy R-366/R-372/R-375 share words only. None changed the approach.)

**Network.** The network was not enforced. Two pages were fetched by mistake from hosts off the declared allowlist
(`code.claude.com`, and OpenAI's Codex docs via `learn.chatgpt.com`). Both were deleted unread, and nothing rests on
them. Everything held came from www.anthropic.com, platform.claude.com, github.com, raw.githubusercontent.com and
api.github.com.
**Outside this worktree.**
- Fetched copies were written to the Library inbox, `~/kg-archive/inbox/agent_context_and_memory_2026-12-07/`
  (`MANIFEST.tsv`, `README.md`).
- One internal search run with `--project ~/GitHub/factory` committed its query-log line to factory's main
  (`173a619a`). That was a side effect of the flag, which I did not use again; it added one line.
- claude-mem's files were read only: `ls`, the plugin JSON files, and a SQLite connection opened read-only and
  `immutable`, for counts only.

## Part A

1. **Observed items 2 to 4, re-measured** (`docs/evidence/sel178/observed_remeasured.md`). All three hold as written.
   - Item 2: the include leaves out `cc_tasks/**`, `docs/after_action/**` and `docs/evidence/**`, and also
     `docs/evaluations/**`, `docs/reviews/**` and factory's top-level `decisions.md`.
     - Both CTAI-089 queries return `hits none`. The critical-thinking-ai root searches 28 files.
     - factory-kg holds 18 records from critical-thinking-ai and 167 from factory.
   - Item 3, counted per coordinator thread from each handoff's stamped session window, against all 13 query logs:
     14 searches in 264.3 hours, 1.27 per coordinator-day. FCT-18's seven came after the operator's words at 07:00 EST.
     - The "WHAT FCT-N GOT WRONG" lists (98 items) hold 3 class A items: questions or waits put to him whose answer was
       on record (4 questions).
     - They hold 21 class B items: statements or filings the record contradicted, made unread.
     - Limits: these are seldon searches only, not every lookup; the lists record only what someone noticed, so the
       counts are lower bounds; one reader classified them, with item ids for re-reading.
   - Item 4: DN-022 is factory's first hit, 5.3 s.
2. **Prior art, held and read** (`docs/evidence/sel178/prior_art_held.md`). Fifteen files, each with its sha256, plus a
   README and manifest in the inbox.
   - Sources: the context-engineering article, the cookbook page (memory, compaction and tool-result clearing) with its
     notebook and the memory and compaction notebooks, the memory-tool docs, the long-running-harnesses article, and
     claude-mem's README, licence, hooks and package files.
   - A four-question table covers each source: what loads at the start unchosen, what is retrieved at need, how
     superseded knowledge is handled, and what is shared between agents.
   - Both arms were searched for the five named phrases. Found and held: "Lost in the Middle" (the position of
     material in the context), a multi-agent memory paper (shared memory and its consistency), and ExpeL.
   - Found on record: the active-delivery finding seldon already adopted, the 2026-10-17 vendor survey held in
     `docs/research/`, and AD-023.
   - **ADDENDUM 01's three statements**, each with one line in section 4:
     - (1) Claude Code loads its instruction file at the start: verified. That it re-reads the file after compaction:
       not verified. Codex: not verified, because its docs host is off the allowlist.
     - (2) The prefix-cache mechanism is verified for Claude's API. That Codex is built this way is not verified.
     - (3) One task per thread is verified in substance for Anthropic. Codex: not verified.
3. **claude-mem, evaluated on the record** (`docs/evidence/sel178/claude_mem_evaluation.md`).
   - It is written in factory's evaluation form as EV-2026-12-07-claude-mem, superseding EV-2026-11-13-claude-mem.
     The verdict is **borrow**.
   - It covers what the tool is, the version and licence read, where data goes by default and with a local provider,
     what it captures and injects, and a table against the five requirements (provenance, supersession kept as
     history, one master, shared between agents, local only).
   - It names the mechanisms seldon lacks: loading by code at a coordinator's start, and retrieval by code at the
     turn of need. It names those it has or deliberately refuses: a second-agent store, an index before details,
     and semantic search.
   - It records what is on the machine.
   - Not installed, run or hooked.
4. **The AD-036 addendum**:
   `docs/design/AD-036_ADDENDUM_26_the_record_reaches_a_coordinator_at_its_start_and_at_the_turn_of_need_and_the_search_reaches_results_as_a_tier_of_its_own.md`.
   - **R48:** a record tier, `prior_art.internal.record_include`, searched and printed beside the design tier. The
     design tier is unchanged, and its receipts name their tier.
   - **R49:** `seldon go --brief <handoff>` prints recall for the handoff, by code, with no model call.
   - **R50:** `seldon recall --query "<text>"` and an MCP tool of the same name, for the turn of need. It installs no
     hook.
   - **R51:** the mechanism is adopted, the component is not, and the component question goes to the operator.
   - **H1:** at least 14 of 21 answered in either tier's top 5, against 1 of 21 today. All 20 controls stay in the
     design tier's top 5, and the record tier's median query time is 3 s or less. It is refuted if any of these fails.
     The bias is stated: I wrote the 21 queries after reading the answering files' headlines.
   - **H2:** (a) the start line prints 1 to 8 records within 30 s for each of FCT-6 to FCT-18. (b) The two misses are
     predicted **not** to be printed by the start line, and to be printed by R50. Each part has its refutation stated.
   - The sensor, read weekly and never a gate: searches per coordinator-day and recorded misses per coordinator-day.
   - R48 to R51 are registered accepted (`decided_by: cc:a8a6f9aa`), pending numbering at merge.

## Checks

- `test -f docs/evidence/sel178/prior_art_held.md`: present, exit 0.
- `test -f docs/evidence/sel178/claude_mem_evaluation.md`: present, exit 0.
- `python -m seldon prior-art verify docs/design/AD-036_prior_art_receipts_gate.md`: **pass**, exit 0.
  - 357 receipts passed and 0 failed, across the note and its 28 addenda files.
  - The verdict is in ledger event `67dac2357d134718ab42420bd47bb629`, commit `95cde63f`. It covers ADDENDUM 26 at
    sha256 `d9b62982…`, the bytes committed in `3798cc12`.
  - The run takes about 12 minutes. A first foreground run was cut off at the 10-minute tool limit, so it was
    re-run detached and polled to its EXIT line. Both runs' query-log lines are committed with the work.

## Stop conditions

- No code under `seldon/`, no test and no key in `seldon.yaml` was changed. The H1 tools change the include only in
  memory.
- Nothing was installed. No hook was registered in `~/.claude`.
- No session was stopped for spend.

## For SEL-178R Part B

- Read `docs/evidence/sel178/` and ADDENDUM 26 sections 3 and 4.
- Build R48 to R50 and run the three tools unchanged: `tools/h1_rank.py` with `h1_questions.yaml`,
  `tools/h1_control.py`, and `tools/h2_preview.py` against the 13 handoffs.
- Record predicted against actual.
- Do not edit `h1_questions.yaml` rows. A row found wrong is withdrawn and a new row added (see the file's header).
- `docs/evaluations/**` (Q14's answering file) is a candidate for `record_include`. Add it only with the same tool's
  numbers.
- Two questions are unanswered in every variant: Q11 (Python processes per gate run) and Q14 (pytest-testmon). They
  are where conjunctive matching misses wording. That is not a reason to change the matcher in Part B.

## For the operator: one question, with the evidence

**Is claude-mem still adopted for Wintermute (seldon AD-023, Option A)?** The record supports withdrawing AD-023's
adoption:
- the install has captured nothing since 2026-09-11 and never for seldon or factory;
- factory F-018 did not adopt it for shared memory;
- seldon now builds the mechanism on its own record (R48 to R51).

Its licence objection no longer holds (Apache-2.0). The full evidence is `docs/evidence/sel178/claude_mem_evaluation.md`.
- To withdraw it: in a Claude Code window in `~/GitHub/seldon`, paste
  `seldon decision deprecate seldon:AD-023 --decided-by operator --receipt docs/evidence/sel178/claude_mem_evaluation.md --reason "claude-mem not consumed since 2026-09-11; mechanism built in seldon (AD-036-R48..R51); SEL-180 evaluation"`.
  This withdraws the decision only; it removes nothing on disk. The install at
  `~/.claude/plugins/marketplaces/thedotmack` and its store at `~/.claude-mem` stay until someone removes them. That
  removal is irreversible for the store's 1,456 observations and is not proposed here.
- To keep it: do nothing. AD-023 stands, and Wintermute's bridge remains the consumer that has not run since September.

## Not done, and follow-ups

- factory's evaluation register (`docs/evaluations/`) does not yet hold EV-2026-12-07-claude-mem. It is filed here under
  the task's evidence path, and copying it is factory's.
- The "hook-accumulation incident (March 2026)" has no primary record found in seldon's or factory's `docs/`. It is
  cited from the task and DN-024 only.
- Claude Code re-reading CLAUDE.md after compaction, and every Codex statement, are left "requires verification". The
  allowlist does not reach the pages that would settle them.
