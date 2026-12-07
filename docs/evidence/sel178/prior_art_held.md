# SEL-180 Part A step 2: the prior art, held and read

**Date:** 2026-12-07. **By:** SEL-180 (dispatched Claude Code session). **Held at:** the Library inbox,
`~/kg-archive/inbox/agent_context_and_memory_2026-12-07/` (`MANIFEST.tsv` maps file to URL; `README.md` states what
the folder is). It follows the convention of `test_selection_2026-12-06/`. The fetch tool is `tools/fetch_sources.py`. All files were fetched
2026-12-07 13:59 to 14:01 EST from hosts on the task's Network allowlist.

**Off the allowlist, recorded.** The network was not enforced in this session. Two pages were fetched by mistake
from hosts the allowlist does not name: `code.claude.com/docs/en/memory.md` and OpenAI's Codex AGENTS.md page (which
redirected to `learn.chatgpt.com`). Both were deleted unread, and nothing here rests on them. One allowlisted page,
`platform.claude.com/docs/en/claude-code/memory`, returned only a script shell with none of the page's text and was
also deleted.

## 1. What is held

| File | URL | sha256 |
|---|---|---|
| `anthropic_effective_context_engineering_for_ai_agents.html` | https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents (served from `/research/`; published 2025-09-29) | `ce6a566191363ca88120d500ef7e54f2025ea9e01badd8a11105ec8c335b4ec8` |
| `platform_cookbook_context_engineering_tools.html` | https://platform.claude.com/cookbook/tool-use-context-engineering-context-engineering-tools | `04366e95fc626f9f1f0045c9602bd9f7225506a2c1a2bcfdba6acdc48ef6d708` |
| `cookbook_context_engineering_tools.ipynb` | the same page's notebook, `anthropics/claude-cookbooks` `tool_use/context_engineering/` | `3a6e9d388dce54b593b210d6ac70156b3301a00689b880ab9136f80756d5176f` |
| `cookbook_memory_cookbook.ipynb` | `anthropics/claude-cookbooks` `tool_use/memory_cookbook.ipynb` | `09d72b5b42ceaa090b1d2fd1a571d32a9301f662e968fc3f208030c56fb5463f` |
| `cookbook_automatic_context_compaction.ipynb` | `anthropics/claude-cookbooks` `tool_use/automatic-context-compaction.ipynb` | `51675584e68f3e1190752489cf5e480193481d3cd35c14c136d869104964e90f` |
| `platform_docs_memory_tool.md` | https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool.md | `fe87b0e2df91199607c789c77ccb881e196db26924617f42a6503a5c5d95a7fb` |
| `anthropic_effective_harnesses_for_long_running_agents.html` | https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents | `825d187c1002cf45d4bdfca7b439c59a2a5f54ed798bc7416a891e1c8e7f733f` |
| `claude_mem_README.md` | `thedotmack/claude-mem` main `README.md` (commit `6815b4a8`, 2026-12-07T18:41Z) | `3fd31290a027e964622f132a6f48dbe4b4f7c287eca7691965811c305155b291` |
| `claude_mem_LICENSE` | the same repository | `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30` |
| `claude_mem_docs_license.md` | the same repository, `docs/license.md` | `bdcd2f4a5ea68a4ec8689af743ea412df004308a6d05a316ae780a2f8968d160` |
| `claude_mem_docs_ip_boundary.md` | the same repository, `docs/ip-boundary.md` | `1d96ac211d0e03ee67abada3d5fc998a0f6131d25b41df19071dec0c724da46c` |
| `claude_mem_package.json` | the same repository | `46b6e6d97240ef27d08fc090ed80f19ca7b98951ae6c5054b737ec0c517781c8` |
| `claude_mem_hooks.json` | the same repository, `plugin/hooks/hooks.json` | `406b31c2706163a2e702d1a4641078a6c2c6a67a9fb52be7a1de299c649d284c` |
| `claude_mem_repo_api.json` | GitHub API, the repository record | `67dc335e77d3d126279d66f80167681e74d73aa29a6036c77287939943603d90` |
| `claude_mem_commits_api.json` | GitHub API, the newest commit on main | `b168fe3b30ac987c4ee7843aae3f59f0c6c1cbad7f33a59ceed78b2d80a81797` |

"Effective context engineering for AI agents" says (line 84 of its text) that its tips are in "our memory and context
management cookbook". The cookbook page the task names, on memory, compaction and tool-result clearing, is
`context_engineering_tools`, whose notebook opens "Context Engineering for AI Agents: Memory vs. Compaction vs. Tool
Clearing". The memory and compaction cookbooks it links to are held beside it.

## 2. What each says, on the four questions the task asks

Quotations are from the held copies (HTML read as text; notebooks by their markdown cells).

| | Loaded at session start, without the agent choosing | Retrieved at the time of need | Superseded knowledge | Shared between agents |
|---|---|---|---|---|
| **Context engineering (article)** | "Claude Code is an agent that employs this hybrid model: CLAUDE.md files are naively dropped into context up front, while primitives like glob and grep allow it to navigate its environment and retrieve files just-in-time". Advice: "the smallest possible set of high-signal tokens". | "Just in time": agents "maintain lightweight identifiers (file paths, stored queries, web links, etc.) and use these references to dynamically load data into context at runtime using tools"; a trade-off: "runtime exploration is slower than retrieving pre-computed data", and "without proper guidance, an agent can waste context by ... failing to identify key information". | Not addressed as such. JIT retrieval is said to bypass "the issues of stale indexing". After compaction the agent continues with the summary "plus the five most recently accessed files". | Sub-agents work in clean windows and return "a condensed, distilled summary of its work (often 1,000-2,000 tokens)" to a lead agent. No shared store is described. |
| **Cookbook: memory vs. compaction vs. clearing** | The memory tool "auto-injects a system prompt establishing the memory-checking behavior" ("ALWAYS VIEW YOUR MEMORY DIRECTORY BEFORE DOING ANYTHING ELSE"). The protocol is injected; the read itself is the model's tool call. Claude Code: "`CLAUDE.md` files hold user-defined instructions ...; auto memory holds learnings ... Claude writes itself". | "Memory ... is the key primitive for just-in-time context retrieval: rather than loading all relevant information upfront, agents store what they learn in memory and pull it back on demand". "The model decides what and when to save". | Overwrite or delete: "You can rename or delete files that are no longer relevant"; storage hygiene, "consider clearing out memory files that haven't been accessed in an extended time"; a risk named is "stale memory if facts change". No history of what was superseded is kept. | Not addressed beyond: memory is client-side and "You implement the storage backend, so you control what's stored and for how long". |
| **Memory tool docs** | As the cookbook; the injected line is quoted at line 942. | As the cookbook. | "Periodically delete memory files that haven't been accessed in a long time" (line 972). | "A later conversation continues from the same memory when it sends the same `tools` entry and your handler serves the same store" (line 59): sharing is whatever store the client serves. |
| **claude-mem README (v17.2.5)** | Yes, by code: "When a session starts, your agent gets a compact index of the observations that matter for this project, and fetches full details only when it needs them"; "Memory injection starts on your second session in a project". The hooks file runs `claude-mem hook claude-code context` on `SessionStart` (`startup|clear|compact`). | By the agent: a three-step MCP search (`search`, `timeline`, `get_observations`) driven by its mem-search skill. By code: a `PreToolUse` hook (`file-context`) on Read, Bash, Grep and Glob. What that hook injects is not stated in the README, and the code was not read. | Not stated. Observations accumulate in SQLite with IDs. | By default, "limits startup context to the current harness" (`CLAUDE_MEM_SESSION_START_INCLUDE_ALL_SOURCES` widens it). "TeamBrain is an optional shared workspace", a hosted, commercial area (`docs/license.md`). |
| **Long-running harnesses (article)** | By instruction, not code: each session "Read the git logs and progress files to get up to speed", with a `claude-progress.txt` and a feature list the first session writes. | Not the subject. | The feature list is changed "only by changing the status of a passes field". Entries are never removed ("It is unacceptable to remove or edit tests"). | Successive sessions share the progress file and the git history. That is the handoff, written as artifacts. |

**What the sources agree on.** Load a small, standing set at the start without the agent choosing (instruction files,
or an index), and retrieve the rest when it is needed, using identifiers. Seldon already loads its standing set: CLAUDE.md,
`seldon go`, and the handoff. A dispatched session also gets recall when its task is filed. **What none of them
does:** keep superseded knowledge as history (they overwrite or delete), carry provenance on what is loaded, or share
one record between agents by design. The operator's record names all three as requirements (F-018 second amendment;
the seldon research note below).

## 3. More, found by searching the held library and both arms

Searches run 2026-12-07 on both arms for "context engineering", "session start injection", "agent memory retrieval",
"just in time retrieval" and "structured note taking", plus "known item search success rank" (library) and "hooks
accumulated" (internal). Each run is logged and committed (AD-036-R11). What bears on this task:

- **The active-delivery finding, already adopted by seldon.** `seldon/core/recall.py` lines 14 to 19 cite Aamodt and
  Plaza 1994 (case-based reasoning's retrieve step), and Weber, Aha and Becerra-Fernandez 2001, "Intelligent lessons
  learned systems": "a repository a user must remember to query is rarely queried, so the lesson is pushed into the
  process at the decision point". This is the cause of "Observed" item 3, named by the field. RECALL-001 applied it
  to filed tasks only.
- **Position in the context.** Liu et al., "Lost in the Middle" (held, `liu2024lostmiddle`, seldon-biblio):
  "performance is often highest when relevant information occurs at the beginning or end of the input context, and
  significantly degrades when models must access relevant information in the middle of long contexts". This bears on
  where printed recall goes: at the start line, and fresh at the turn of need, not buried mid-thread.
- **Memory shared between agents.** Yu et al., "Multi-Agent Memory from a Computer Architecture Perspective" (held,
  `yu2026multiagentmemory`): it separates shared from distributed memory, and names "cache sharing across agents
  and structured memory access control" as protocol gaps. Its words: "the most pressing open challenge is
  multi-agent memory consistency". Seldon's choice (one record, the repositories and their event stores, read by
  every agent) is the shared-memory paradigm. Consistency comes from one writer per record.
- **Retrieval of an agent's own experience.** Zhao et al., ExpeL (held, `zhao2024expel`): "we focus on retrieving
  the ExpeL agent's self-generated experiences". This is the same retrieve step that RECALL-001 runs over RESULTs.
- **The operator's own position on agent memory.** seldon `docs/research/2026-04-12_cross-source-synthesis-memory-landscape.md`
  line 133: "existing agent memory systems optimize for retrieval quality ... Seldon optimizes for **validity
  preservation** (ensuring that whatever is found is trustworthy, traceable, and falsifiable)".
- **The record on claude-mem.** seldon `docs/design/evolution_burst_2026-04/phase_c_retirement_list.md` lines 31 to
  35 and 104: the v10.5.2 install was orphaned (`.orphaned_at` 2026-04-11) and retired. Option A ("adopt claude-mem")
  was chosen on 2026-04-18 with AGPL tolerated "for personal infra". factory F-018 second amendment (2026-11-13,
  register `00025`): "Looked at and not adopted ... Seen in search only, not held". factory DN-024 row 6
  (2026-12-07). The "hook-accumulation incident in March 2026" is cited from the task file and DN-024 row 6. Its primary record was
  not found in seldon's or factory's `docs/` by search ("hooks accumulated": no hits) or by grep.
- **Codex and Claude Code, held in this repository.** `docs/research/2026-10-17_vendor_survey_codex_claude_code.html`
  (fetched from both vendors' documentation on 2026-10-17). Its relevant row: "AGENTS.md is guidance only; nothing runs
  it" against "Hooks run commands; Stop hook can refuse completion". Its conclusion: "Mechanism, not instruction".
- **No prior art held for the measurement method.** Neither library graph holds a passage on known-item retrieval
  evaluation (the query "known item search success rank" returned no relevant passage). H1's measure (the share of
  known-answer questions answered in the top k) is the success-at-k measure of the TREC question-answering track
  (Voorhees, "The TREC-8 Question Answering Track Report", 1999). That is cited from knowledge and not held, the same treatment
  AD-036 ADDENDUM 25 gives Dean and Barroso. Seldon's own precedent, also on record: SEL-001's recall@10
  and SEL-060's open counts.

## 4. The operator's paste comparing two harnesses (SEL-180 ADDENDUM 01)

Held as received at `~/kg-archive/inbox/agent_harness_comparison_2026-12-07/codex_vs_claude_code_three_answers.txt`
(sha256 `168d54db969457ff02b24b80fd60e9abe0c34f5dd8b00c8384635b34e7e9c694`), read as leads. The allowlist reaches
Anthropic's documentation but not OpenAI's (`developers.openai.com` and `learn.chatgpt.com` are not on it), so no Codex
statement is verified here.

1. **Both tools re-read a short persistent instruction file at the start, and one re-reads it after compaction.**
   Claude Code at start: **verified**, against the held context-engineering article ("CLAUDE.md files are naively dropped into
   context up front") and the cookbook (CLAUDE.md and auto memory as two memory systems). Claude Code re-reading
   after compaction: **not verified**. The held article says only that compaction continues with the summary "plus the five most
   recently accessed files". Codex: **not verified**, because its documentation host is off the allowlist. The 2026-10-17 survey held here
   records only that AGENTS.md "is guidance only; nothing runs it".
2. **Static standing instructions at the front and new material at the end, so the cached prefix is reused.** The
   mechanism, for Claude's API: **verified**, against the held cookbook ("clearing invalidates cached prompt prefixes ... You'll
   incur cache write costs each time clearing fires"). That the paste's tool (Codex) is built this way: **not verified**
   (off the allowlist). Bearing: printed recall is appended where it is printed (a start line or a tool result) and never
   edits earlier context, so it keeps a thread's prefix. Liu et al. (above) puts the same material best at the
   beginning or the end.
3. **One task per thread, and a fresh thread over a long one.** For Anthropic: **verified in substance**, against the held
   harnesses article ("the next iteration of the coding agent was then asked to work on only one feature at a time.
   This incremental approach turned out to be critical") and the context-engineering article ("context rot: as the
   number of tokens in the context window increases, the model's ability to accurately recall information from
   that context decreases"). Codex's advice: **not verified**. Bearing: the 13 coordinator threads measured (264 hours,
   3 to 42 hours each) each started fresh from a handoff. What carries across is the handoff, so the start line is
   one place recall must land (H2). The other is the turn of need, because both misses of 2026-12-07 arose
   mid-thread (`h2_preview_fct17.txt`).
