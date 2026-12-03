# SEL-115 Part B: can Claude Code's sandbox hold a dispatched session's Bash egress?

**Read:** 2026-12-03, under this task's `Network: allowlist: code.claude.com, docs.claude.com, docs.anthropic.com`.
Fetched with WebFetch, which goes through this session's own tool gate. No other host was fetched.

## Pages read

| Page | URL |
|---|---|
| Sandboxing | https://code.claude.com/docs/en/sandboxing |
| Settings | https://code.claude.com/docs/en/settings |
| Hooks reference | https://code.claude.com/docs/en/hooks |
| Headless (`claude -p`) | https://code.claude.com/docs/en/headless |
| Permissions | https://code.claude.com/docs/en/permissions (`/en/iam` returned the authentication page) |

None of the pages shows a publication or revision date.

## What the documentation says

**What the sandbox covers, and how egress is limited.**
- Sandboxing: "The sandbox covers shell commands only." Bash, PowerShell and Monitor run inside it. Built-in file and
  web tools, MCP servers and hooks "run outside it".
- It runs on macOS, Linux and WSL2, and it is "off by default".
- Egress, from the sandboxing page's table: "Connections go through a proxy on your machine that checks each host
  against your allowed domains, which start empty."
- Its keys are `sandbox.enabled`, `sandbox.network.allowedDomains` and `sandbox.network.deniedDomains`.
- The escape hatch: "Claude may retry the command with the `dangerouslyDisableSandbox` parameter". It is closed by
  `"allowUnsandboxedCommands": false`: "With the retry disabled, Claude Code ignores the `dangerouslyDisableSandbox`
  parameter".
- `excludedCommands` run outside the sandbox.

**Per-session configuration.**
- Sandboxing: "To change the sandbox for one session without writing to a settings file, start Claude Code with
  `--settings`." Its example: `claude --settings '{"sandbox": {"enabled": true, "allowUnsandboxedCommands": false}}'`.
- Settings: `--settings` takes "a key as JSON, inline or as a path to a file" and sits "above your user, project, and
  local files and below managed settings".
- The dispatcher already passes a per-launch `--settings` (`_session_settings`). So if the sandbox applied, its per-launch
  configuration would be one more key there.

**A headless `claude -p` launch.** The sandboxing page does not address `-p`. Its mode rules are scoped to "an
interactive terminal session". The headless page says only: "In a Manual mode `claude -p` run, a call that needs
approval is denied unless something approves it". It does not say what a sandboxed command that needs an unlisted domain
does in a `-p` run.

**`permission_mode: bypassPermissions`.** The sandboxing page does not say whether OS-level sandboxing still applies
under `bypassPermissions`. Its one statement about that mode concerns the unsandboxed retry: "`bypassPermissions` mode:
the retry runs without a prompt". So under the mode every dispatched session runs in (`seldon.yaml`
`dispatch.permission_mode`), a command the sandbox blocks can be retried outside it with no prompt, unless
`allowUnsandboxedCommands: false` is also set. The page does not say whether that setting holds under bypass either.

**Hooks (what Part A rests on).**
- Hooks: "Handlers run in the current directory with Claude Code's environment". So the tool gate reads the
  `SELDON_NETWORK_ALLOWLIST` the dispatcher put in the session's environment.
- "MCP server tools appear as regular tools in tool events (`PreToolUse`, `PostToolUse`...)", named
  "`mcp__<server>__<tool>`".
- "When a subagent calls a tool, tool events such as `PreToolUse` and `PostToolUse` fire the same configured hooks as in
  the main conversation".
- The pages do not say whether a `PreToolUse` deny holds under `bypassPermissions`. Seldon's own record says it does:
  the `--deny-path` guard's planted controls are refused through the same hook every launch (SEL-054, AD-038-R44/R45).

## Decision: the fallback reader was built, not the sandbox

The task's rule: configure the sandbox if the documentation shows it applies to a headless `claude -p` launch with
`bypassPermissions`; otherwise, or if the documentation does not say, build SEL-105's fallback. The documentation does
not say. It is silent on `-p`, and on `bypassPermissions` it says only that the unsandboxed retry runs without a prompt.
Configuring the sandbox anyway would add a limit nothing shows holds. That is the FAC-31 failure the controls exist to
catch (`controls.py` module docstring): a limit nobody has tried is not known to work.

**What was built** (`seldon/core/controls.py` `egress_outside`, `bash_hosts`; `seldon/commands/dispatch.py`
`_read_egress`, called at the end of `_run`):
- When a session the dispatcher launched exits, its dispatch log is read from where that session began.
- Every Bash `tool_use` is read against the session's header, using the same list `_run` put in its environment (empty
  is `none`).
- One `network_outside_header` is recorded per command that names a host not on the list. It carries the task, the
  session, the tool-use id, the command (first 400 characters), the hosts and how each was read.
- A log that cannot be read records `network_read_failed`.

**What a command is read for:**
- a URL word, or an option's `=URL` value, given to any program except printing and matching programs;
- a `user@host:path` git remote, for git's remote-contacting subcommands;
- a schemeless curl or wget operand;
- pip's and npm's default index when the command does not name its own;
- the GitHub CLI's API host.

**What it does not read:**
- loopback;
- a remote named rather than spelled (`git push origin`), since every Network form implies the project's own push;
- a URL as text (`echo`, `grep`, a commit message).

**Limits, stated:**
- This is an audit after the session, not a hold. A command off the header has already run when it is recorded.
- It reads the command's words, so it has the guard's denylist limit (PL-018). It does not see a host built in a shell
  variable, in a script's own source, or in a heredoc body.
- The complete form is an OS-enforced egress filter for the session's process tree. That is the sandbox, once its
  documentation (or a planted control run against a real headless launch) shows that it holds under `-p` and
  `bypassPermissions`.

**What would change the decision:** a documentation statement that the sandbox and `allowUnsandboxedCommands: false`
apply to `claude -p` under `bypassPermissions`, or a planted control showing it. The control would be a headless launch
whose Bash `curl` to an unlisted host fails. Either one makes the sandbox the hold and leaves this reader as its audit.
