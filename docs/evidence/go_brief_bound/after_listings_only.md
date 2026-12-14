# SEL-253: `seldon go --brief` size, listings bounded only (go.py at bbb01cf7)

Measured 2026-12-14T07:55:06Z by `docs/evidence/go_brief_bound/measure.py` over `/Users/brock/GitHub/factory/seldon.yaml`'s `portfolio.repositories`, `assemble_go_context(brief=True, in_claude_code=False)` (the MCP tool's path), the code at this checkout.

| Repository | Characters | Lines | Est. tokens (chars/4) | Seconds |
|---|---|---|---|---|
| seldon | 79,658 | 875 | 19,914 | 7.4 |
| squiddy | 53,322 | 546 | 13,330 | 2.8 |
| hazbrief-mcp | 75,735 | 913 | 18,933 | 3.3 |
| ai-readiness-kg | 55,718 | 517 | 13,929 | 5.6 |
| icsp_notebook | 25,711 | 348 | 6,427 | 1.1 |
| arnold | 47,397 | 750 | 11,849 | 1.7 |
| aacps-ai-policy | 13,727 | 225 | 3,431 | 1.1 |
| critical-thinking-ai | 27,641 | 369 | 6,910 | 1.6 |
| factory | 127,388 | 1,210 | 31,847 | 16.5 |

## Per repository

### seldon (`/Users/brock/GitHub/seldon`)

| Section | Characters |
|---|---|
| Moving: 1 in progress, 29 proposed with a source file; 7 future ideas; | 180 |
| ## Role & Behavioral Contract | 4,336 |
| ## Project Context | 2,547 |
| ## Latest Handoff | 15,538 |
| ## Project State | 16,731 |
| ## Prior-art backlog | 16,492 |
| ## Audit Pipeline | 91 |
| **dispatch: on** (enabled, launchd job com.brock.seldon-dispatch loade | 5,571 |
| ## Agent Roles | 17,932 |
| **Commands:** the 146 `seldon` commands and 41 MCP tools are printed b | 177 |

| Listing | Rows | Characters |
|---|---|---|
| Chains | 131 | 8,236 |
| Last dispatch per task | 16 | 2,505 |
| Open Tasks | 26 | 2,454 |
| Open huddles (8) | 8 | 1,929 |
| Next ready | 16 | 1,648 |
| Waits on other projects | 11 | 1,608 |
| Open Issues | 16 | 1,453 |
| Incomplete Provenance | 11 | 1,117 |

### squiddy (`/Users/brock/GitHub/squiddy`)

| Section | Characters |
|---|---|
| Moving: 0 in progress, 15 proposed with a source file; 0 future ideas; | 179 |
| ## Role & Behavioral Contract | 4,336 |
| ## Project Context | 2,879 |
| ## Latest Handoff | 11,950 |
| ## Project State | 17,944 |
| ## Prior-art backlog | 8,397 |
| ## Audit Pipeline | 91 |
| **dispatch: on** (enabled, launchd job com.brock.squiddy-dispatch load | 7,313 |
| **Commands:** the 146 `seldon` commands and 41 MCP tools are printed b | 177 |

| Listing | Rows | Characters |
|---|---|---|
| Chains | 154 | 9,761 |
| Last dispatch per task | 16 | 2,619 |
| Open Tasks | 26 | 2,450 |
| Next ready | 16 | 1,648 |
| Incomplete Provenance | 11 | 1,507 |
| Open Issues | 16 | 1,210 |
| Waits on other projects | 7 | 1,153 |
| Blocked by the dispatcher — read the log before re-queueing | 2 | 359 |

### hazbrief-mcp (`/Users/brock/GitHub/hazbrief-mcp`)

| Section | Characters |
|---|---|
| Moving: 0 in progress, 1 proposed with a source file; 0 future ideas;  | 177 |
| ## Role & Behavioral Contract | 4,336 |
| ## Project Context | 17,718 |
| ## Latest Handoff | 11,270 |
| ## Project State | 31,967 |
| ## Prior-art backlog | 6,269 |
| ## Audit Pipeline | 91 |
| **dispatch: off** (STOP file /Users/brock/GitHub/hazbrief-mcp/.seldon/ | 3,674 |
| **Commands:** the 146 `seldon` commands and 41 MCP tools are printed b | 177 |

| Listing | Rows | Characters |
|---|---|---|
| Chains | 434 | 27,119 |
| Incomplete Provenance | 7 | 2,748 |
| Last dispatch per task | 16 | 2,665 |
| Open Issues | 16 | 919 |
| Waits on other projects | 2 | 339 |
| Next ready | 3 | 327 |
| Open Tasks | 3 | 300 |

### ai-readiness-kg (`/Users/brock/GitHub/ai-readiness-kg`)

| Section | Characters |
|---|---|
| Moving: 0 in progress, 4 proposed with a source file; 12 future ideas; | 178 |
| ## Role & Behavioral Contract | 4,336 |
| ## Project Context | 24,748 |
| ## Latest Handoff | 9,016 |
| ## Project State | 9,920 |
| ## Prior-art own graphs | 571 |
| ## Prior-art backlog | 2,564 |
| ## Audit Pipeline | 91 |
| **dispatch: off** (STOP file /Users/brock/GitHub/ai-readiness-kg/.seld | 4,054 |
| **Commands:** the 146 `seldon` commands and 41 MCP tools are printed b | 177 |

| Listing | Rows | Characters |
|---|---|---|
| Chains | 61 | 3,902 |
| Last dispatch per task | 16 | 2,456 |
| Open Tasks | 23 | 2,179 |
| Next ready | 16 | 1,647 |
| Incomplete Provenance | 11 | 1,338 |
| Blocked by the dispatcher — read the log before re-queueing | 2 | 330 |
| Waits on other projects | 2 | 295 |
| Open Issues | 3 | 288 |

### icsp_notebook (`/Users/brock/GitHub/icsp_notebook`)

| Section | Characters |
|---|---|
| Moving: unavailable (ValueError: closed ResearchTask 4301879c-fc02-48b | 219 |
| ## Role & Behavioral Contract | 4,336 |
| ## Project Context | 8,317 |
| ## Latest Handoff | 2,636 |
| ## Project State | 6,414 |
| ## Audit Pipeline | 315 |
| **dispatch: on** (enabled, launchd job com.brock.icsp-notebook-dispatc | 3,248 |
| **Commands:** the 146 `seldon` commands and 41 MCP tools are printed b | 177 |

| Listing | Rows | Characters |
|---|---|---|
| Open Tasks | 26 | 2,425 |
| Last dispatch per task | 10 | 1,915 |
| Next ready | 16 | 1,636 |
| Incomplete Provenance | 11 | 1,293 |
| Chains | 12 | 811 |
| Blocked by the dispatcher — read the log before re-queueing | 1 | 212 |

### arnold (`/Users/brock/GitHub/arnold`)

| Section | Characters |
|---|---|
| Moving: unavailable (ValueError: closed ResearchTask 14a1d5ae-ead9-4b9 | 219 |
| ## Role & Behavioral Contract | 4,336 |
| ## Project Context | 29,381 |
| ## Latest Handoff | 3,411 |
| ## Project State | 5,631 |
| ## Prior-art own graphs | 686 |
| ## Prior-art backlog | 2,600 |
| ## Audit Pipeline | 91 |
| **dispatch: off** (dispatch.enabled is false) | 802 |
| **Commands:** the 146 `seldon` commands and 41 MCP tools are printed b | 177 |

| Listing | Rows | Characters |
|---|---|---|
| Incomplete Provenance | 11 | 2,618 |
| Next ready | 13 | 1,284 |
| Open Tasks | 14 | 1,261 |
| Package | 4 | 655 |
| When to create handoff files | 4 | 290 |
| When to create task files | 4 | 221 |
| Chains | 3 | 212 |
| Migrations | 2 | 198 |

### aacps-ai-policy (`/Users/brock/GitHub/aacps-ai-policy`)

| Section | Characters |
|---|---|
| Moving: 0 in progress, 1 proposed with a source file; 0 future ideas;  | 177 |
| ## Role & Behavioral Contract | 4,336 |
| ## Project Context | 2,111 |
| ## Latest Handoff | 2,557 |
| ## Project State | 821 |
| ## Prior-art own graphs | 566 |
| ## Audit Pipeline | 91 |
| **dispatch: off** (STOP file /Users/brock/GitHub/aacps-ai-policy/.seld | 2,835 |
| **Commands:** the 146 `seldon` commands and 41 MCP tools are printed b | 177 |

| Listing | Rows | Characters |
|---|---|---|
| Last dispatch per task | 10 | 1,677 |
| Waits on other projects | 2 | 297 |
| Next ready | 1 | 121 |
| Open Tasks | 1 | 112 |

### critical-thinking-ai (`/Users/brock/GitHub/critical-thinking-ai`)

| Section | Characters |
|---|---|
| Moving: 0 in progress, 5 proposed with a source file; 0 future ideas;  | 178 |
| ## Role & Behavioral Contract | 4,336 |
| ## Project Context | 4,147 |
| ## Latest Handoff | 39 |
| ## Project State | 10,150 |
| ## Prior-art own graphs | 389 |
| ## Prior-art backlog | 1,862 |
| ## Audit Pipeline | 91 |
| **dispatch: on** (enabled, launchd job com.brock.critical-thinking-ai- | 6,209 |
| **Commands:** the 146 `seldon` commands and 41 MCP tools are printed b | 177 |

| Listing | Rows | Characters |
|---|---|---|
| Chains | 95 | 6,186 |
| Last dispatch per task | 16 | 2,747 |
| Waits on other projects | 11 | 1,708 |
| Open Issues | 16 | 1,108 |
| Open huddles (3) | 3 | 1,100 |
| Open Tasks | 6 | 581 |
| Next ready | 3 | 326 |

### factory (`/Users/brock/GitHub/factory`)

| Section | Characters |
|---|---|
| Moving: 1 in progress, 7 proposed with a source file; 0 future ideas;  | 179 |
| **Brief size:** 127,221 characters, above go.ceiling_chars (100,000);  | 160 |
| ## Role & Behavioral Contract | 4,336 |
| ## Project Context | 32,455 |
| ## Latest Handoff | 59,525 |
| ## Project State | 21,109 |
| ## Prior-art backlog | 5,347 |
| ## Audit Pipeline | 91 |
| **dispatch: on** (enabled, launchd job com.brock.factory-dispatch load | 3,946 |
| **Commands:** the 146 `seldon` commands and 41 MCP tools are printed b | 177 |

| Listing | Rows | Characters |
|---|---|---|
| Chains | 162 | 10,005 |
| Incomplete Provenance | 11 | 4,026 |
| Last dispatch per task | 16 | 2,537 |
| Open Tasks | 26 | 2,453 |
| Waits on other projects | 11 | 1,715 |
| Next ready | 16 | 1,646 |
| Open Issues | 16 | 1,049 |
| Blocked by the dispatcher — read the log before re-queueing | 1 | 202 |
