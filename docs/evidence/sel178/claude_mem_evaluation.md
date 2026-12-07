---
id: EV-2026-12-07-claude-mem
name: claude-mem
url: https://github.com/thedotmack/claude-mem
kind: tool
license: Apache-2.0 (LICENSE and README, read 2026-12-07). The "open-source core" is Apache-2.0. Hosted cloud, team sync and enterprise features are "reserved outside the Apache-2.0 public implementation" (docs/license.md)
seen: 2026-12-07; package.json version 17.2.5; main at 6815b4a8 (2026-12-07T18:41:23Z); 122,128 stars; created 2025-08-31
read: held copies of the README, LICENSE, docs/license.md, docs/ip-boundary.md, package.json and plugin/hooks/hooks.json,
      in the Library inbox (`~/kg-archive/inbox/agent_context_and_memory_2026-12-07/`, digests in `prior_art_held.md`).
      The source code, the hosted documentation (docs.claude-mem.ai, off the task's allowlist) and the observer's
      prompts were not read. Nothing was installed, run or registered (SEL-180 stop conditions)
asked_by: operator (2026-12-07 07:14 EST, "revisit what people have developed"); scope set by the coordinator (factory DN-024 row 6)
verdict: borrow
similar_to: [EV-2026-11-13-claude-mem, EV-2026-11-01-mcp-agent-mail, EV-2026-11-24-codebase-memory-mcp]
supersedes: EV-2026-11-13-claude-mem
---
Written by seldon SEL-180 on 2026-12-07, in the form of factory `docs/evaluations/README.md` (F-025). It is filed
here, under the task's evidence path, and is offered to factory's register in the RESULT. EV-2026-11-13 rested on
search results only ("Seen in search only, not held"). This one rests on the held files named above.

## What it is

A memory add-on for coding agents. In its own words: "Claude-Mem runs a second agent beside it that takes notes while
it works. The next session starts with a short index of what matters, and pulls in the details only when it needs
them."

- **Capture.** Hooks hand "each tool call (what it reads, edits and runs) to a small local worker" (`PostToolUse`,
  `PostToolUseFailure`). `Stop`, `SubagentStop` and `SessionEnd` ask for a summary. `UserPromptSubmit` runs
  `session-init`.
- **Compression.** "A second agent turns that activity into short observations, and writes a summary when the
  session ends." The observer model is one of: the hosted "claude-mem observer" (a 30-day trial that asks for a payment
  method), the user's own OpenRouter or Gemini key, or the user's Anthropic plan.
- **Store.** "SQLite at `~/.claude-mem/claude-mem.db` holds sessions, observations and summaries. Chroma adds
  semantic search on top of SQLite's keyword search". A local HTTP worker, managed by Bun, serves it.
- **Injection.** At `SessionStart` (`startup|clear|compact`), `claude-mem hook claude-code context` gives the agent
  "a compact index of the observations that matter for this project". Injection "starts on your second session in a
  project". A `PreToolUse` hook (`file-context`) fires on Read, Bash, Grep and Glob. The README does not say what it
  injects.
- **Retrieval on demand.** Three MCP tools, `search` (an index at "~50-100 tokens/result"), `timeline`, and
  `get_observations` ("~500-1,000 tokens/result"), driven by a mem-search skill.

## On this machine, read-only (corrects "no record found of the fresh install")

Read 2026-12-07 with `ls`, the plugin registry JSON and a read-only, `immutable=1` SQLite connection (counts only;
nothing written, nothing run):
- `~/.claude/plugins/installed_plugins.json`: `claude-mem@thedotmack`, installed 2026-04-19T07:31Z (cache
  `beea7899b93c`). The marketplace checkout's `package.json` says 12.2.0. It is the fresh install Phase C promised
  after retiring v10.5.2. `~/.claude/settings.json` `enabledPlugins` does not list it.
- `~/.claude-mem/claude-mem.db` (99.9 MB, last written 2026-08-25 by mtime; WAL 2026-09-10): 1,456 observations
  dated 2026-03-01 to 2026-08-09, 188 SDK sessions, 377 session summaries (2026-03-01 to 2026-04-29). The WAL was not
  read, so the newest rows may be missing. By project: Wintermute 876 observations (all 377 summaries); three other
  projects of the operator's 578 (names left out of this committed record); arnold 2; **seldon and factory none**. Newest log: `logs/claude-mem-2026-09-11.log`.
  `supervisor.json` (2026-10-02) lists no running process.
- So it was installed and captured for about five months, never for seldon or factory, and has been silent since
  2026-09-11.

**The record disagrees with itself.** seldon AD-023 (accepted, operator-stated, register `00012`, 2026-05-10): "Per
operator decision 2026-04-18, **claude-mem is adopted (Option A)** as the capture layer. Wintermute consumes
claude-mem observations via bridge". factory F-018 second amendment (2026-11-13): "Looked at and not adopted". The two
are about different uses (Wintermute's capture layer, and the factory's shared memory), but AD-023 still stands with
nothing consuming it on the machine since September.

## Where data goes

- **By default:** the store is local ("Your memory lives in `~/.claude-mem` on your machine"). Tool activity goes to
  whichever observer model is chosen, which is a remote model in every option the README lists for Claude Code.
  "Anonymous usage analytics are on by default". Screenshots are kept locally under `~/.claude-mem/media-v1/`.
  The installer offers a sign-in by email magic link.
- **Opt-in:** Cloud Sync to cmem.ai ("Cloud sync is opt-in"), which also uploads the screenshots; TeamBrain (a hosted
  shared workspace).
- **With a local provider:** the README names a local observer only for one agent ("Grok Bot ... Local observer is
  opt-in: `--provider host`"). For Claude Code it lists no local model. Whether one can be configured is **not
  checked** (the configuration guide is on docs.claude-mem.ai, off the allowlist). The sign-in can be skipped with an
  explicit `--provider`, `CLAUDE_MEM_ONLINE_OPTIN=false`, or a non-interactive shell. Analytics are turned off with
  `npx claude-mem telemetry disable`.

## What is good

- It does by code what seldon's coordinator lacks: it loads the record at session start without the agent choosing,
  and it runs retrieval at the time of use by hook (`PreToolUse`), not only when the agent remembers to search. That is
  the "active delivery" the lessons-learned literature asks for (Weber, Aha and Becerra-Fernandez 2001, already
  adopted by seldon's `recall.py`).
- Progressive disclosure: a cheap index first, details by ID on demand. This matches the context-engineering article's
  "lightweight identifiers ... dynamically load data into context at runtime".
- "Every observation has an ID you can cite through the worker API". Secrets in `<private>` tags are never stored.
- Its licence changed. Both earlier records (seldon's phase C list, 2026-04-18, and factory F-018, 2026-11-13) say
  AGPL-3.0. The held LICENSE is Apache-2.0, so the licence objection in both records no longer holds for the core.

## What is not, and risks, against the operator's requirements

| Requirement | claude-mem as read | Source of the requirement |
|---|---|---|
| Provenance | Observations are a model's summaries of tool activity, with IDs. The README states no link from an observation back to the file, commit or record it came from, nor a digest | FC-02 (evidence with receipts, FAC-StRS-007); the research note's "validity preservation" |
| Superseded knowledge kept as history | Not stated. Nothing in the README marks an observation superseded or keeps the old one beside the new | AD-033 (the register: status derived, never edited); lab-notebook correction (AD-036 ADDENDUM 25) |
| One master | A second store (SQLite plus Chroma) beside the repositories, their event stores and the governed graphs: the split brain DN-021 section 1 refused ("a second record of holdings beside the graphs' ledgers") | factory DN-021; Arnold's A1 failure mode |
| Shared between agents | By default "limits startup context to the current harness". Sharing across people is TeamBrain, hosted and commercial. Five agents get "memory search only, so their sessions don't add to it" | F-018 second amendment (the Hive: memory shared between agents) |
| Local only | The store is local, but every listed Claude Code observer is a remote model, analytics are on by default, and the installer offers a hosted trial and sign-in | the operator's standing "local-only" constraint (task text); his record of keeping personal paths out of committed records (DN-021 section 4) |
| Vocabulary | Compression by a general model plus vector search over one agent's past: the approach F-018 says the operator "expects to do poorly on his vocabulary" and FC-23 rules out | factory F-018 second amendment |

Further risks:
- Hook load. It registers hooks on nine events, with a `Setup` hook that runs a long shell script. The operator's
  record holds a hook-accumulation incident (March 2026, per DN-024 row 6; its primary record was not found by this
  task), an orphaned v10.5.2 install (2026-04-11). This session itself received output from a SessionStart and a
  UserPromptSubmit hook already configured on this machine.
- The README addresses agents directly ("Installing for someone as an AI agent? ... run `npx claude-mem install`").
  That was read as data, not instruction, and was not followed.
- The README promotes a third-party token, "CMEM", that the author has "officially embraced". This was noted as a
  signal about the project's incentives. It has no bearing on the code.
- It moves fast (pushed 18:41Z today; major version 17), so anything read here dates quickly.

## Which of its mechanisms seldon lacks

1. **Loading by code at a coordinator's session start.** Seldon pushes recall to a dispatched session when its task is
   filed (RECALL-001). `seldon go --brief <handoff>`, the coordinator's start, prints no recall. *Lacking.*
2. **Retrieval by code at the time of need.** Seldon has `seldon prior-art search` and the MCP tools, which run only when
   the agent chooses (14 searches in 264 coordinator-hours, `observed_remeasured.md`). Nothing fires on an
   operator's message or on a tool call. *Lacking.*
3. **A store of what the agent did, written by a second agent.** Seldon does not lack this so much as refuse it
   deliberately: its record is what sessions write (RESULTs, decisions, handoffs, events), with provenance. What it
   does lack is reach. Its internal search leaves out the RESULTs and evidence where findings are (Observed item 2;
   `h1_baseline.json`: 1 of 21 coordinator questions answered in the top 5 today).
4. **A cheap index before details.** Seldon's recall prints eight one-line headlines with ids, which is the same
   shape. *Not lacking.*
5. **Semantic search.** Seldon's recall fuses squiddy's served hybrid search (FTS5 plus dense) for the repositories
   with a governed graph (seldon, squiddy, arnold). *Partly present.*

## What we take, and where it goes

- The mechanism of items 1 to 3 (load by code at the start, retrieve by code at the turn of need, reach the records
  where findings are), built inside seldon on its own record: AD-036 ADDENDUM 26 (R48 to R51), built by SEL-178R Part
  B.
- The component itself: not installed. Whether to adopt it is the operator's. The evidence for that choice is above and in
  the SEL-180 RESULT.

## Not checked

The source code (what `file-context` and `context` inject, and how observations are ranked for the start index); the
observer's prompts; whether a local model can serve as the observer for Claude Code; what the anonymous analytics
send; how it behaves beside seldon's dispatcher hooks; its token cost per session.

## Look again when

A seldon or factory design needs retrieval at the time of need inside a Desktop thread, where no hooks run. Or
claude-mem's observations come to carry a source reference and digest, keep superseded observations as history, and
run with a local observer by default.
