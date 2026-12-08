# SEL-185 Part A step 1: the sources, held and read

Everything below was read on disk, not from memory. Held copies (2026-12-08):

| Source | Held at | sha256 / pin |
|---|---|---|
| The article, "Claude Code Memory as a Graph" (relate-coding-memory) | `~/kg-archive/inbox/agent_memory_2026-12-07/Claude Code Memory as a Graph relate-coding-memory.md` | `4e4fbbbe…` (the operator's copy) |
| relate-coding-memory repository, 26 files: README, LICENSE, CLAUDE.md, PLAN.md, both `hooks.json`, the Claude Code adapter, `hosts/hook.ts`, `hosts/shared.ts`, `pipeline/{recall,format,capture,evolution}.ts`, `core/{anchors,keys,toolscope}.ts`, `extract/prompt.ts`, `mcp/tools.ts`, the MCP skill, `worker/client.ts`, `config.ts`, the `swe-context`, `read-gate` and `memory-qa` eval READMEs, `eval/perf/results/cold-*.json` | `~/kg-archive/inbox/agent_memory_2026-12-07/relate-coding-memory_16302aa3/` | commit `16302aa32a08f7595501f123213d1a69aa960a8f` (main, 2026-12-03); fetched by `/tmp/sel185/hold.py` |
| Claude Code hooks reference | `…/agent_memory_2026-12-07/claude_code_hooks_reference.md` | `5a6948cb…` (code.claude.com/docs/en/hooks.md) |
| Claude Code hooks guide | `…/agent_memory_2026-12-07/claude_code_hooks_guide.md` | `d449ad5e…` |
| Agent Plugins specification, index page | `…/agent_memory_2026-12-07/agent_plugins_index.html` | `7042e7b3…` |

## 1. relate-coding-memory, at the source

**What it is.** It is a Claude Code plugin with ports to Codex, Cursor and Gemini CLI, under the Apache-2.0 licence. Thin hook
processes (`node hook.ts <host> <Event>`) talk over loopback HTTP to **one long-lived worker**. The first hook starts
the worker, and only the worker opens the store (`~/.relate-coding-memory`, RelateDB plus a local embedding model).
The first install pulls about 930 MB of native packages.

**The hooks, as registered** (`src/hosts/claude-code/hooks/hooks.json`):

| Event | Matcher | Timeout | What it does (`adapter.ts`) |
|---|---|---|---|
| `SessionStart` | `startup\|resume\|clear\|compact` | 20 s | capture the start; **adds context**: the project's memory |
| `UserPromptSubmit` | — | 10 s | capture the prompt only (no context) |
| `PreToolUse` | `Read\|Edit\|Write\|MultiEdit\|NotebookEdit\|Bash` | 5 s | **adds context**: file knowledge, or command knowledge plus the files the command names |
| `PostToolUse` | `*`, async | 10 s | capture the call |
| `PostToolUseFailure` | `*` | 5 s | capture; **adds context** on the error, unless the user interrupted |
| `Stop` | — , async | 10 s | capture the turn's end (extraction runs here) |
| `SessionEnd` | — | 10 s | capture |

So the coordinator's reading is right that there are **four context moments**: start, before a file, before a
command, and after a failure. It is also right that capture is at the turn's end. It missed three hooks that only
capture: the prompt, each call, and the session's end.

**How a payload becomes a lookup key (`core/keys.ts`, `pipeline/recall.ts`).** No payload is ever used as a search
query. Each moment uses an exact key:

- **File:** the payload's `file_path`, normalized to a project-relative path. Knowledge is linked to the file
  (`APPLIES_TO`), and the lookup also follows `RENAMED_TO` back to old paths. At most 8 items (`FILE_CONTEXT_ITEMS`).
- **Command:** the command's *names*. For each segment of the shell line, the program plus up to two words, shortest
  first ("docker", "docker compose", "docker compose up"). Assignments and wrappers (`sudo`, `env`, `time`…) are
  dropped, and anything quoted or redirected ends the name. Knowledge tied to an entity of kind `command` with that
  name is returned, at most 5. Up to 3 of the files the command names also get their file context.
- **Failure:** every recorded `error` entity whose text (at least 8 characters, `MIN_ERROR_NAME_CHARS`) occurs, case- and
  whitespace-folded, *inside* the failure message. Then the knowledge about the failed command's names, at most 4.
- **Start:** the project's active knowledge heads (a pool of 300). It shows up to 30 items, conventions first (15), then
  setup (10: environment, procedures, and gotchas that govern only commands), within an 8,000-character budget,
  because "Claude Code truncates hook context at 10,000".
- **Each item is pushed once per session per channel.** Per-session "shown" sets keep a file read twice in a session
  from repeating the same items.

This answers ADDENDUM 03 item 5. The measured gap (16 of 21 questions answered from a few words, 5 of 21 from a whole
sentence) is about free-text queries. The article's mechanism never sends a payload as free text: it keys on structure.
A seldon hook must do the same.

**Cost.** Hooks wait at most 2.5 s for capture and 3 s for context (`hook.ts`). Measured (`eval/perf/results`): opening
the store takes 81 ms at 10,000 memories and 342 ms at 50,000. The first context query takes 8.6 ms and 37 ms. Rebuilding
the vector index takes 2.1 s and 13.5 s, but the worker does that once. The article's "0.2 ms" is the per-file query on a
warm worker. **A per-event hook is affordable there only because the store stays loaded in a resident process.**

**Failures are silent by design.** `hook.ts`: "every failure here is swallowed and the process always exits 0", with
stderr only when `RELATE_MEMORY_DEBUG` is set. This is a **departure seldon cannot take**: `~/GitHub/CLAUDE.md` section 4
forbids silent failure, and SEL-185 ADDENDUM 01 item 5 requires that nothing run unseen. A seldon hook that cannot
look up must not block the session. It must still leave a record saying so.

**Knowledge, not episodes (`extract/prompt.ts`).** Six kinds: decision, fact, gotcha, convention, environment,
procedure. The test for leaving an item out: "would someone who reads the changed lines and their commit already know
it?" Each item needs a checkable statement, its reason, the files and symbols it applies to, and, for code, 1 to 3 lines
quoted exactly from a tool call. Extraction runs only after a turn that created or edited a file, or that got a failing
command to work. A local check decides that, with no model. The model is Claude Haiku, with at most two calls per such
turn (extract, then judge).

**The judge (`pipeline/evolution.ts`).** It compares each new item with up to 8 existing ones (the same files or symbols,
plus vector neighbours). It returns one of five verdicts, each with a confidence and a reason:

- `same`: at confidence 0.8 or more, the existing item is reinforced.
- `supersedes`: the existing item is retired, with its reason.
- `refines`: the two are linked and both stay current.
- `contradicts`: the two are linked, both stay current, and the existing item is shown as DISPUTED.
- `unrelated`: nothing changes.

Nothing is deleted. The coordinator's reading is right on this.

**Staleness (`core/anchors.ts`, `pipeline/format.ts`).** An anchor is up to 8 distinctive lines per file (each at least
16 characters after squashing whitespace, quotes and trailing commas). An item whose anchor lines are gone from the
file is **shown, not hidden**: at session start it sits under "## Not in the code now", explained as "how the code was,
not how it behaves now ... a starting point, not a verdict". A command that could not run at all (`command not found`,
`missing script`, exit 126 or 127) is shown with "(COULD NOT BE RUN when last tried …; check it before relying on it)"
until a run works. That settles Part B's "shown as such or not shown": **shown, marked and set apart.**

**The session-start line.** The line is as quoted in the article. It comes from `additionalContext` at `SessionStart`,
together with a header: "It can be out of date: check the code before relying on it."

**Retract with elicitation.** The `retract` MCP tool asks the *user*, by an MCP elicitation form, before it hides an
item. The model cannot answer. A declined retract changes nothing, and a retracted item stays in the graph with its
reason.

**The MCP side.** There are seven tools: `search`, `get`, `decisions`, `why` and `history` read, and `remember` and
`retract` write. `search` and `decisions` are marked `anthropic/alwaysLoad`, so tool search does not hide them. The
server also ships instructions and a skill. The article makes the point the coordinator relayed: an MCP server sees only
the calls the agent chooses to make, and never sees the file, command or error a hook receives.

**What it measured, and how far that goes.**

- **SWE-ContextBench Lite.** 97 of 99 tasks, Claude Sonnet sessions, best run per arm. No plugin: 31 (one run).
  claude-mem 17.0.0: 37 (runs: 34, 37). relate-coding-memory: 40 (runs: 40, 38). The author: "Please don't read too
  much into the exact numbers ... a second run of the same arm moves by a few tasks." The memory arms are best-of-two
  against a single baseline, the gap is within run-to-run variation, and the author measures his own tool.
- **read-gate** (`eval/read-gate/README.md`) re-runs claude-mem's only session eval. By the author's own account it
  measures claude-mem's large-file read gate, "Not memory quality". claude-mem "publishes no eval of whether its memory
  is correct, current or useful."
- **memory-qa** asks whether the MCP features of 2026-11-24 change how the agent uses memory. It uses 9 target memories
  among 25 in a seeded fixture.
- Nothing in the held sources measures **whether a push at a given moment changes what the agent does**, per moment.
  The benchmark measures the whole plugin against none.

## 2. Claude Code hooks reference

- **Events relevant here:** `SessionStart` (matcher `startup|resume|clear|compact|fork`), `UserPromptSubmit`,
  `PreToolUse`, `PermissionDenied` ("when auto mode denies a tool call"), `PostToolUse`, `PostToolUseFailure`, `Stop`,
  `SessionEnd`.
- **`PostToolUseFailure`** fires only for a tool that started and failed. It "doesn't fire for tool calls rejected
  before execution ... Permission denials fire `PreToolUse` but not this event; see PermissionDenied." This matters for
  seldon (see the demand count): the most frequent known error is a guard refusal, and which event it fires has to be
  probed before a failure trigger is built.
- **`additionalContext`** is wrapped in a system reminder and inserted where the hook fired. It is capped at
  **10,000 characters**: over that, Claude gets a file path and a 2,000-character preview, and "Claude Code doesn't ask
  it to" read the file. When several hooks return it for one event, Claude receives all of them.
- **Write it as facts:** "Write the text as factual statements rather than imperative system instructions ... Text
  framed as out-of-band system commands can trigger Claude's prompt-injection defenses."
- **Resume:** for mid-session events the saved text is replayed on `--resume` and "become[s] stale". `SessionStart`
  runs again with `source: resume`.
- **Handler types:** `command`, `http` (POST the payload to a URL, with no process to start), `mcp_tool` (call a tool on
  a configured MCP server, but at launch `SessionStart` skips it: "use a `type: "command"` hook on `SessionStart`
  instead"), `prompt` and `agent`.
- **Timeouts:** the default is 600 s for `command`, `http` and `mcp_tool`. On `PreToolUse` "a timed-out ... hook
  doesn't block the tool call" unless `onFailure: "block"`.
- **Locations:** `~/.claude/settings.json` (all projects), `.claude/settings.json` (project, committed),
  `.claude/settings.local.json`, a plugin's `hooks/hooks.json`, skill or subagent frontmatter. Hooks "also run inside
  subagents". Entries merge across levels.
- **For instructions that never change, prefer CLAUDE.md.** A hook is for state that depends on the event.

## 3. Agent Plugins specification

The held index page lists plugin manifest, skills, MCP servers and "client extensions". Hooks appear only as a client
directory (`client/ └── hooks/`), not as a portable component. The article says portable hooks are in the 1.1 draft.
That draft is **not held**: the published 1.0 has no portable hook. So nothing here rests on a cross-agent hook
standard. seldon's sessions are Claude Code sessions.

## 4. Corrections to the coordinator's reading (task file, "What the article describes")

1. **Four moments:** correct. **Missing from the reading:** the lookups run in a resident worker. A fresh process per
   event is not what the article does. In seldon a fresh `python -P -m seldon` costs a median of 0.81 s just to start
   (`/tmp/sel185/floor.py`, 5 runs: 0.97, 0.79, 0.81, 0.84, 0.80 s). `seldon recall` takes 19.4 s, and the record tier's
   load about 20 s (ADDENDUM 03 item 1).
2. **"Each is one lookup":** correct. The lookup is an **exact key** (path, command name, recorded error text), never
   free text.
3. **"A superseded item stops being shown":** correct for `supersedes`. A `contradicts` keeps both items, with the
   older one marked DISPUTED.
4. **"Flagged when those lines are gone":** the flag is **shown, set apart and explained**, not suppressed.
5. **Capture:** there are two model calls, and only on turns that edited a file or fixed a failing command. A turn that
   only reads or runs tests makes no call.
6. **Not in the reading:** hook failures are swallowed silently. seldon's own rules forbid copying that.
7. **"Its evidence is thin":** confirmed and sharpened. The memory arms are best-of-two against a single baseline. The
   only other published eval of either plugin measures a read gate, not memory quality.
