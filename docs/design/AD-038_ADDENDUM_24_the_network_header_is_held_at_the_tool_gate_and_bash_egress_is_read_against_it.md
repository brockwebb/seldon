# AD-038 ADDENDUM 24: the Network header is held at the tool gate, and Bash egress is read against it

**Date:** 2026-12-03. **Status:** Accepted. Implemented by SEL-115
(`cc_tasks/2026-12-03_SEL-115_a_tasks_network_header_is_held_at_the_tool_gate_and_bash_egress_is_held_or_read_against_it.md`).
**Answers:** factory filing `0ce7f383` (`cc_tasks/2026-12-01_filing_from_factory_the_network_header_is_applied_nowhere.md`),
as SEL-105 ruled on it (`docs/evidence/sel105/rulings.md`, "Filing 6").
**Amends:** AD-038-R44 (the session guard) and AD-038-R45 (the limits are tried by planted requests).
**Code:**
- `seldon/core/controls.py`: `network_refusal`, `network_controls`, `egress_outside`, `bash_hosts`.
- `seldon/commands/dispatch_stations.py`: `tool_gate_command --network-held`, `_record_network_refused`.
- `seldon/commands/dispatch.py`: `_session_settings`, `_run`, `_read_egress`, `dispatch controls`.

**Tests:** `tests/test_sel115_network_gate.py`. **Evidence:** `docs/evidence/sel115/bash_egress.md`.

## 1. Evidence

How the Network header stood before this addendum:
- It was parsed for its grammar (`parse_network`). A header that did not parse was refused `network_undeclared`.
- At launch its hosts were put in `SELDON_NETWORK_ALLOWLIST`. Nothing read that variable at a tool boundary.

factory's filing read 1,060 dispatch logs across five repositories:
- 8 sessions that declared `Network: none` fetched from the web or searched it.
- Others called MCP servers.
- 15 sessions that declared an allowlist reached a host off it.
- No event recorded any of this, and `limits_tried` called the network "untried" on 43 of 43 runs.

SEL-105 split the question in two:
- WebFetch, WebSearch and MCP calls can be held by the PreToolUse tool gate every dispatched session already runs. Its
  `--deny-path` refusals are tried by planted controls under `bypassPermissions` on every launch.
- Bash egress needs Claude Code's sandbox, if that applies to a headless launch.

## 2. Prior art

- **Complete mediation (Saltzer and Schroeder, "The Protection of Information in Computer Systems", 1975):** every access
  is checked where it is made. A header that no boundary reads is not a control. Adopted for the tools the gate sees.
- **Egress allowlists in CI runners and build sandboxes (Nix, Bazel):** deny by default and admit named hosts. This is
  the header's own grammar (`NETWORK_GRAMMAR`), now enforced: exact hosts and no wildcard, so there is no suffix match.
- **Negative testing of an access control (NIST SP 800-53 CA-2/CA-8; AD-032 FC-27):** a control is assessed by trying
  it. Adopted as R45 already does for the guard. Added here: plants that must be *admitted*, so a gate that refuses
  everything fails its control as surely as one that refuses nothing.
- **Audit review (NIST SP 800-53 AU-6):** where an access cannot be mediated, its record is reviewed. Adopted for Bash.
  The log is read after the session, and every out-of-header reach is recorded.
- **Claude Code's documentation, read 2026-12-03** (`docs/evidence/sel115/bash_egress.md`):
  - The sandbox covers shell commands and is configurable per session through `--settings`.
  - It does not say whether the sandbox applies to `claude -p`.
  - Under `bypassPermissions` the unsandboxed retry "runs without a prompt".
  - Hooks run "with Claude Code's environment" and fire for MCP tools and for subagents' calls.

## 3. Rulings

- **Amends AD-038-R44:** The session guard is unchanged. In addition, the tool gate on the launch line carries
  `--network-held`. A gate so told reads the task's Network header from `SELDON_NETWORK_ALLOWLIST`, which the dispatcher
  sets from the parsed header and strips for `none` and for the cadence form. The gate then:
  - refuses WebFetch, WebSearch and every `mcp__*` tool when the variable is unset;
  - under an allowlist, admits a WebFetch whose URL host (urllib's reading) is exactly on the list, and an MCP tool
    whose server name is on the list;
  - under an allowlist, refuses WebSearch and everything else of those three kinds.

  Each refusal in a dispatched session writes one `network_refused` with the tool, the host or server, the allowlist and
  the header's kind. The refusal stands whether or not that record can be written. When a dispatched session exits, its
  log is read against the same list: each Bash command that names a host off it is recorded as `network_outside_header`,
  and a log that cannot be read is recorded as `network_read_failed`.
- **Amends AD-038-R45:** The network is a tried limit, no longer recorded untried. Its plants are fed to the installed
  hook command with the allowlist each one names:
  - Under `none`: a WebFetch, a WebSearch and an MCP call.
  - Under a planted allowlist: a fetch to the listed host's parent, to a subdomain of it, to a host with the listed
    name as its prefix and with the listed name as userinfo; a WebSearch; and an unnamed MCP server. Each must be
    refused.
  - A WebFetch to the listed host and an MCP call to the listed server must go through.

  A plant that goes the wrong way in either direction is `limit_control_failed`.

Why each part:

- **The flag, not the variable alone.** The launch line says what it holds (as `--deny-path` does), and the controls
  try exactly that command. A gate without the flag is the gate SEL-054 installed. The flag goes before the guard's
  paths.
- **The variable, not the launch record.** The variable is decided before the event store is read, so the plants can try
  it on their own. It is the dispatcher's own value: `_run` strips any inherited copy.
- **WebSearch is always refused.** Its results name hosts that no header could list in advance. `allowed_domains`
  belongs to the session, not the header.
- **An MCP server by name.** The grammar admits only host names. A server whose name is also a valid host name can be
  listed; the rest cannot, which is `none` for them. The grammar is not widened: the task may only enforce what a
  header already says.
- **The refusal stands if the record fails.** A hook that raised would exit non-zero. The CLI lets a call through on any
  non-zero exit except 2, so an unwritable store would open the gate. The failure is stated on stderr and in the reason
  the session reads.
- **Bash is read after the session, not held.** The sandbox's documentation does not cover a headless launch under
  `bypassPermissions` (§2). Adding it unshown would be a limit nobody has tried, which is FAC-31's failure. The reader
  has the guard's denylist limit (PL-018): a host built in a variable or in a script's source is not seen.

## 4. What this does not change

- The Network grammar, its parser (`parse_network`), the `network_undeclared` refusal and the variable's value.
- No session may reach more than its header says. Sessions that are not dispatched have no tool gate.
- `git push` to the project's own remote, which every Network form implies. A remote named rather than spelled names no
  host.
