# SEL-115: a task's Network header is held at the tool gate for WebFetch, WebSearch and MCP calls, and Bash egress is held or read against it

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-03. **Authored by:** factory OODA-209 (the coordinator's check-in), filing SEL-105's ruling on filing `0ce7f383`, which SEL-105 ruled fix and left open for the next check-in (four-task limit).
**Answers:** seldon:2026-12-01_filing_from_factory_the_network_header_is_applied_nowhere
**Filing answered:** `0ce7f383`, `cc_tasks/2026-12-01_filing_from_factory_the_network_header_is_applied_nowhere.md`.
**Governing:** SEL-105's ruling on filing 6 (`docs/evidence/sel105/rulings.md`, section "Filing 6, `0ce7f383`"), which is this task's design; AD-038-R44 and SEL-054 (the tool gate's planted controls, `controls.py` `try_limits`); factory CLAUDE.md section 2 ("the network allowlist" is one of the stops kept in code). Prior art: complete mediation (Saltzer and Schroeder 1975): every access is checked where it is made, so a header no boundary reads is not a control.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.8M tokens. Basis: SEL-105's expected Spend for this filing ("0.8M or less"); the build reference class SEL-105 cites (377 tasks, actual median 226k, 80th percentile 351k), times two Parts, one of which reads documentation and may build a post-session reader.
**Parts:** A 0.6, B 0.4.
**Network:** allowlist: code.claude.com, docs.claude.com, docs.anthropic.com
**Exclusive:** no
**Touches:** seldon/commands/dispatch_stations.py, seldon/core/controls.py, seldon/core/dispatch.py, seldon/commands/dispatch.py, tests/test_sel115_network_gate.py, docs/evidence/sel115/, docs/decisions/

Read first: SEL-105's ruling on filing 6 in full, the filing itself, `seldon dispatch tool-gate`
(`seldon/commands/dispatch_stations.py` `tool_gate_command`), `controls.py`'s `network` control (it is recorded as
untried today), and `dispatch.py`'s `NETWORK_ALLOWLIST_ENV`. Glob and read every sibling `*SEL-115*ADDENDUM*.md`.

## Part A: the tool gate holds the header for WebFetch, WebSearch and MCP calls

1. Write the test first (`tests/test_sel115_network_gate.py`) and see it fail. With `SELDON_NETWORK_ALLOWLIST`
   empty (the header said `none`) the gate refuses `WebFetch`, `WebSearch` and any `mcp__*` tool. With an allowlist,
   it admits `WebFetch` whose URL host is on it (exact host match, no suffix match unless the header names one), and
   refuses `WebSearch` and every MCP server the header does not name. Each refusal writes one `network_refused` event
   carrying the tool, the host or server, and the allowlist. A tool that is none of these is unchanged.
2. Implement it in the tool gate. Read how the header is parsed today; keep one parser.
3. `controls.py`: the `network` control stops reporting these tools as untried; it is tried each launch by a planted
   call, as the path guard is (AD-038-R44).

Acceptance:
- `check: /opt/anaconda3/bin/python -m pytest tests/test_sel115_network_gate.py -q -p no:cacheprovider` passes.

## Part B: Bash egress

1. Read Claude Code's documentation on its sandbox (hosts in this task's Network line) and record in
   `docs/evidence/sel115/bash_egress.md`, with the page URLs and the date read, whether its domain-limited network
   proxy applies to a headless `claude -p` launch with `permission_mode: bypassPermissions`, and how it is configured
   per session.
2. If it does: configure each dispatched session's sandbox from the task's Network line, with a test of the settings
   written. If it does not, or the documentation does not say: build SEL-105's fallback, a reader that reads the
   session's dispatch log after it ends against the header and records `network_outside_header` events for every
   Bash command that names a host not on the list (curl, wget, git push/fetch/clone, pip, a URL argument), with a
   test on a planted log. Say in the evidence file which was built and why.
3. Record the decision as an AD-038 amendment in `docs/decisions/` the way SEL-104 recorded its amendments.

Acceptance:
- `check: test -f docs/evidence/sel115/bash_egress.md` passes.
- `check: /opt/anaconda3/bin/python -m pytest tests/ -q -p no:cacheprovider -k "sel115 or controls or tool_gate"` passes.

## What NOT to do

- Do not widen what any session may reach; this task only enforces what a header already says.
- Fetch nothing but documentation pages on the hosts listed in the Network line.
- Do not answer filings `2aa30e8a` or `56b7439a`; they have their own tasks or wait for the next check-in.
- Nothing is asked of the operator; write no `for_operator` item.
