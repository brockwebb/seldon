# Filing from factory: the Network header is applied nowhere, and 27 sessions reached hosts their header did not allow

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-01
**Reporter:** factory OODA-133, from factory FAC-139 (task `addaf511`). Evidence: factory
`docs/after_action/2026-11-30_fmea_of_the_factorys_irreversible_guards.md` rows N1 to N3 and N6, and factory
`docs/evidence/fac139/guards_tally.json`, read at zero tokens from the dispatch logs of factory, seldon, squiddy,
hazbrief-mcp and critical-thinking-ai (1,060 logs; 713 joined to a task's Network header).

## What was experienced

- **What reads the header.**
  - The `**Network:**` header is parsed for its grammar (`seldon/core/dispatch.py:1417-1447`). A header that does
    not parse is refused `network_undeclared`.
  - At launch its hosts go into `SELDON_NETWORK_ALLOWLIST` (`seldon/commands/dispatch.py:2509-2522`).
  - Nothing else reads it. The grammar's comment says "macOS offers no cheap per-process egress filter, so the
    dispatcher enforces nothing at the socket" (`dispatch.py:245-249`).
- **What a session can reach.** Dispatched sessions run `permission_mode: bypassPermissions`, and no per-launch
  rule touches WebFetch, WebSearch, Bash network commands or MCP servers.
- **Sessions that declared `Network: none`.**
  - 8 fetched from or searched the public web: seldon 3 (DESK-001, SEL-040, SEL-062), squiddy 4 (SQ-022, SQ-022b,
    SQ-038R, SQ-143) and hazbrief-mcp 1 (HB-111).
  - Others called an MCP server, for example squiddy SQ-154, factory FAC-63 and critical-thinking-ai
    REVIEW-001-F1.
- **Sessions that declared an allowlist.** 15 reached a host off it or ran a web search, which no allowlist can
  name: factory FAC-01, FAC-19 and FAC-15, seldon SEL-037, and 11 in hazbrief-mcp.
- **What the record shows.** No event records any of these. `limits_tried` marks the network "untried" on 43 of 43
  runs (`seldon/core/controls.py:28-29`).
- **`git push`.** Every Network form implies it (`dispatch.py:243`). Only the launch prompt tells a session not to
  push.
- **The comment's premise may no longer hold.** Claude Code ships two mechanisms that apply per session:
  - permission rules: deny rules for `WebFetch(domain:...)`, `WebSearch` and `mcp__...`;
  - its sandbox, which on macOS runs Bash under Seatbelt with a network proxy limited to allowed domains.

  This filing has not checked whether deny rules hold under `bypassPermissions`, or whether the sandbox covers a
  headless `claude -p` launch.

## The question

Can the dispatcher turn each Network form into the launch's own rules, so that a session can reach only what its
header declares? For example:
- `none` becomes deny rules for WebFetch, WebSearch and MCP, plus a sandbox with no allowed domains;
- an allowlist becomes `WebFetch(domain:...)` rules and the sandbox's allowed domains.

If it cannot, should each session's network-reaching calls in the dispatch log be read against its header after
the session ends, and the result recorded?

This report records what was seen. It proposes no fix.
