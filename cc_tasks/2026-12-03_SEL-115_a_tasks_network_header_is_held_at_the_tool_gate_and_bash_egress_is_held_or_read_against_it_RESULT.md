# RESULT: SEL-115, the Network header is held at the tool gate for WebFetch, WebSearch and MCP calls, and Bash egress is read against it from the log

**Task:** SEL-115 (`c22be401`). **Answers:** seldon:2026-12-01_filing_from_factory_the_network_header_is_applied_nowhere
(filing `0ce7f383`).
**Branch:** `worktree-calm-beaming-bubble`, based on main at `0bbe8f50`.
**Commits:** `c255a26a` (code, tests, evidence, addendum), `7fd167b3` (two pending amend records), and the follow-ups
listed under "Commits" below (`225a70ac`).
**Addenda:** none. A glob for `*SEL-115*ADDENDUM*.md` found nothing.

Recall used: none

- The listed hits were SEL-105, AD-038-R44, SEL-054, SEL-104 and FRICTION-001, plus three term-overlap hits: squiddy
  R-349, arnold ADR-010 and squiddy DI-231.
- The first five are what the task's **Governing:** line already names. I read them from that line, not from recall.
- SEL-104 shows how an amendment is recorded. I followed SEL-113's register record and AD-038 ADDENDUM 23's form, which
  I found by listing `docs/design`.
- No hit changed the approach.

Spend: 300,761 tokens at the Part B boundary (`seldon dispatch part-complete --part B`, wall 5,772 s), against the 0.8M estimate. It was 287,243 at Part A.

## Part A: the tool gate holds the header

**The gate (`seldon/commands/dispatch_stations.py`).**
- `tool_gate_command` takes `--network-held`.
- After the path guard, and before the event store is read, a gate with that flag calls
  `controls.network_refusal(hook, allowlist_from_env(SELDON_NETWORK_ALLOWLIST))`.
- A hit is denied, with a reason that names the tool, the host or server, and the header.
- `_record_network_refused` writes one `network_refused` for a dispatched session. Its payload is `task_id`,
  `child_session_id`, `tool_name`, `host` or `server`, `url`, `allowlist` and `network_kind`.
- A call with no launch behind it (a planted control) records nothing.
- If the record cannot be written, the refusal still stands, and the failure is said on stderr and in the reason. A
  hook that raised would exit 1, and the CLI lets a call through on any non-zero exit except 2.

**The rule (`seldon/core/controls.py`, `network_refusal`).**
- Empty or unset list (the header said `none`, or the cadence form, which parses to no host): refuse WebFetch,
  WebSearch and every `mcp__*` tool.
- An allowlist:
  - admits a WebFetch whose URL host, as `urllib.parse.urlsplit(...).hostname` reads it, is exactly on the list
    (case-insensitive, trailing dot dropped). There is no suffix match, because the grammar admits no wildcard.
  - admits an MCP tool whose server name is on the list;
  - refuses WebSearch and every other call of those three kinds.
- Every other tool is untouched (`test_a_tool_that_is_none_of_these_is_unchanged`).
- One parser: the gate reads back the comma-joined `parse_network` hosts that `_run` wrote. The header's grammar is
  still parsed only in `core/dispatch.py`.

**The launch line (`seldon/commands/dispatch.py`, `_session_settings`).** The PreToolUse command now carries
`--network-held` before the guard's `--deny-path`s.

**The control (`controls.network_controls`, `try_limits`).**
- The `network` row is no longer `tried: false`. Eleven plants (`NETWORK_PLANTED_SPELLINGS`) are fed to the installed
  hook command, each with the `SELDON_NETWORK_ALLOWLIST` it names:
  - under `none`: WebFetch, WebSearch and an MCP call;
  - under the planted list `docs.planted.example, plantedserver`:
    - the parent host, a subdomain, the listed name as a prefix of another host, and the listed name as userinfo;
    - a WebSearch, and an unnamed MCP server.
- Every plant above must be refused.
- Two plants carry `admit: true`, a WebFetch to the listed host and a call to the listed MCP server, and must go
  through. A gate that refuses everything therefore fails its control, as one that refuses nothing does.
- `_went_wrong` decides failure in both directions. `seldon dispatch controls` prints `admitted` for an admit plant
  that held.

**Acceptance.** `check: /opt/anaconda3/bin/python -m pytest tests/test_sel115_network_gate.py -q -p no:cacheprovider`
gives 17 passed (18 after `225a70ac` added the replay test). The tests were written first and seen to fail (`AttributeError ... NETWORK_HELD_FLAG`, `KeyError:
'spelling'`, `egress_outside` missing).

## Part B: Bash egress

**The documentation read** is in `docs/evidence/sel115/bash_egress.md`, with URLs and the date. Five pages on
code.claude.com were fetched on 2026-12-03 and nothing else. What they say:
- the sandbox covers shell commands only;
- it can be set per session with `--settings`;
- they do not say whether it applies to `claude -p`;
- under `bypassPermissions` the unsandboxed retry "runs without a prompt".

**What was built: the fallback, because the documentation does not say.**
- `_run` calls `_read_egress` after the session's `EXIT=` line, for a session that has a `dispatch_launched`.
- `_read_egress` reads the log from where that session began and runs `controls.egress_outside` against the list
  `_run` put in the session's environment.
- It writes one `network_outside_header` per Bash command that names an off-header host. The record carries
  `tool_use_id`, the command (400 characters), `hosts`, `via`, `allowlist` and `network_kind`.
- An unreadable log writes `network_read_failed`.
- Reading `_run` covers both launch paths: the serial `_launch_inplace` and the worktree supervisor's `_supervise`. The
  OODA session has no launch record and is not read.

**What a command is read for (`bash_hosts`):**
- URL words, and `--opt=URL` values;
- scp-like remotes, for git's remote subcommands only;
- schemeless curl and wget operands, skipping each option's value;
- pip's and npm's default indexes, unless the command names its own;
- `gh`'s API host.

**What is not read:**
- loopback;
- `git push origin`, a remote named rather than spelled, which every Network form implies;
- URLs given as text to `echo`, `grep` or `git commit -m`.

The planted log in `test_the_reader_records_every_bash_command_naming_a_host_off_the_header` holds each of these
cases. The end-to-end test `test_the_finish_reads_the_sessions_log_against_its_header_and_records_it` runs `_run` on a
real subprocess.

**The decision** is AD-038 ADDENDUM 24 (`docs/design/AD-038_ADDENDUM_24_...md`). It is two pending amend records,
`seldon:AD-038-R44` and `seldon:AD-038-R45`, in `docs/decisions/register/pending/`, written the way SEL-104 and SEL-113
wrote theirs (`seldon decision amend` from a subprocess list).

**Acceptance.**
- `check: test -f docs/evidence/sel115/bash_egress.md` passes.
- `check: /opt/anaconda3/bin/python -m pytest tests/ -q -p no:cacheprovider -k "sel115 or controls or tool_gate"`
  gives 51 passed.

## Other changes

- **`tests/test_sel054_identity_and_controls.py`.** The assertion that the network row is untried now asserts the
  reverse. This is the behaviour the task changes.
- **`tests/fixtures/dispatch_serial_transcript.txt`.** Re-recorded, with an erratum in
  `tests/test_dispatch_serial_transcript.py`.
  - `docs/evidence/sel115/transcript_check.py` prints `True`: the new fixture equals the pre-change fixture (main
    `0bbe8f50`) once ` --network-held` and the network rows are undone, and a planted change reads unequal.
  - The stubs run no Bash, so the reader records nothing in the transcript.
- **`seldon/core/sync.py`.** The three new event types are added to `_AUDIT_ONLY_EVENT_TYPES`, so replay does not warn on them. This file is outside the declared Touches; it is a registry entry, as SEL-113's was. Tested by `test_replay_knows_the_three_network_records_as_audit_only`.

## Full suite

`PYTHONPATH=<worktree> python -m dotenv -f .env run -- /opt/anaconda3/bin/python -m pytest tests/ -q -p no:cacheprovider -n 6` on `7fd167b3`: **4982 passed, 8 skipped in 3457 s**, EXIT=0. The machine's load average was about 136 at the time. The `sync.py` registry entry (`225a70ac`) came after that run. It was tested with `test_sel115_network_gate.py`, `test_replay_check.py`, `test_sel113_held_to_one_lane.py` and `test_sel088_held_fail_gets_verdict_work.py`: 86 passed.

## Findings and limits

- **Worktree tests that spawn the hook run main's installed code.** Run here without `PYTHONPATH=<worktree>`, two
  `test_sel065_seven_filings.py` tests and the transcript failed with `No such option: --network-held`. The cause was
  `python -P -m seldon` resolving to the primary checkout's editable install (a known trap). With the worktree on
  `PYTHONPATH` they pass. After merge, main's code has the option.
- **Bash is audited, not held.** A command off the header has already run when it is recorded. The hold is the sandbox,
  once a planted headless launch shows it holds under `bypassPermissions` with `allowUnsandboxedCommands: false`. That
  is a future task's planted control; it is not built here.
- **The egress reader has the guard's denylist limit (PL-018).** It does not see a host built in a variable, in a
  script's source, or in a heredoc body.
- **MCP servers can be admitted only by a name that is a valid host name.** The grammar is not widened (What NOT to
  do: enforce only what a header already says). So `claude_ai_*` and `plugin_*` servers are refused under every header
  today. This is the intended effect: they reach hosts no header names.
- **Not mediated:** `Agent` with `isolation: remote`, and an MCP reconnect triggered through `ToolSearch`. Neither is a
  WebFetch, WebSearch or `mcp__*` call. Recorded here, not built.
- **No `for_operator` item.** Filings `2aa30e8a` and `56b7439a` were not touched.

## Commits

- `c255a26a`: code, tests, evidence, ADDENDUM 24, and the re-recorded transcript.
- `7fd167b3`: the pending amend records for AD-038-R44 and R45.
- `225a70ac`: the replay audit-only entries.
- This RESULT.

## For factory

**Title:** read SEL-115's answer to filing 0ce7f383: the Network header is held at the tool gate, and Bash egress is read against it
**Spend:** est. 0.15M tokens. Basis: a zero-token read of factory's open task files and its guards tally, plus addenda where a header is short; no model calls of its own.
**Parts:** A 1.00.

The filing asked whether the dispatcher can turn each Network form into the launch's own rules. SEL-115 answered it
in seldon's dispatcher (AD-038 ADDENDUM 24, AD-038-R44 and R45), which factory runs through seldon's current release:

- **Held at the tool gate.** Every dispatched session's PreToolUse gate now carries `--network-held`. Under
  `Network: none` it refuses WebFetch, WebSearch and every `mcp__*` tool. Under an allowlist it admits a WebFetch whose
  URL host is exactly on the list (no suffix match) and an MCP tool whose server name is on the list, and refuses
  WebSearch and everything else of those three kinds. Each refusal is one `network_refused` event. MCP servers whose
  names are not valid host names (`claude_ai_*`, `plugin_*`) are refused under every header.
- **Bash is read, not held.** After a session ends, its dispatch log is read against its header, and each Bash command
  naming a host off the header is one `network_outside_header` event (`network_read_failed` when the log cannot be
  read). The documentation does not say whether Claude Code's sandbox applies to a headless `claude -p` launch, so the
  sandbox is not configured.
- **The control is tried.** `limits_tried` no longer marks the network untried: eleven planted calls are refused and
  two admitted at each launch.

What factory does:

0. Check that the gate is in the release factory runs: `grep -q network_refusal ~/.seldon/releases/current/seldon/core/controls.py`
   passes. If it does not, stop and say so in the RESULT.
1. Read every factory task file that is `proposed`, `accepted` or `blocked` (zero tokens) for work that needs the
   web or an MCP server: a WebFetch or WebSearch, a URL to fetch, an `mcp__` tool, or a step a connector serves. List
   each whose `**Network:**` header does not admit what it needs; under the gate above that session will be refused.
2. For each listed task, file an addendum with `seldon cc file` that corrects its Network header to name the hosts or
   MCP server it needs, or that removes the step if it can be done without the network. A need no header can name (a
   web search, a `claude_ai_*` or `plugin_*` server) is a finding for seldon: file it with `seldon cc file`, not an
   addendum.
3. Point FAC-139's guards tally (`docs/evidence/fac139/guards_tally.json`) at the new records: count
   `network_refused`, `network_outside_header` and `network_read_failed` events per repository since SEL-115 merged,
   and record the counts in this task's evidence.
