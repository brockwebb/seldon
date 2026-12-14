# SEL-253: `seldon go --brief` size, before (go.py at 5ab14e93)

Measured 2026-12-14T07:49:08Z by `docs/evidence/go_brief_bound/measure.py` over `/Users/brock/GitHub/factory/seldon.yaml`'s `portfolio.repositories`, `assemble_go_context(brief=True, in_claude_code=False)` (the MCP tool's path), the code at this checkout.

| Repository | Characters | Lines | Est. tokens (chars/4) | Seconds |
|---|---|---|---|---|
| seldon | 177,248 | 1,691 | 44,312 | 7.1 |
| squiddy | 251,439 | 1,658 | 62,859 | 2.9 |
| hazbrief-mcp | 137,582 | 1,402 | 34,395 | 3.4 |
| ai-readiness-kg | 103,443 | 980 | 25,860 | 6.1 |
| icsp_notebook | 58,015 | 620 | 14,503 | 1.1 |
| arnold | 74,743 | 964 | 18,685 | 1.7 |
| aacps-ai-policy | 34,601 | 420 | 8,650 | 1.2 |
| critical-thinking-ai | 88,021 | 952 | 22,005 | 1.7 |
| factory | 371,285 | 3,011 | 92,821 | 16.6 |

## Per repository

### seldon (`/Users/brock/GitHub/seldon`)

| Section | Characters |
|---|---|
| Moving: 1 in progress, 29 proposed with a source file; 7 future ideas; | 180 |
| ## Role & Behavioral Contract | 4,336 |
| ## Project Context | 2,547 |
| ## Latest Handoff | 15,538 |
| ## Project State | 43,218 |
| ## Prior-art backlog | 18,204 |
| ## Audit Pipeline | 91 |
| **dispatch: on** (enabled, launchd job com.brock.seldon-dispatch loade | 54,051 |
| ## Agent Roles | 17,932 |
| ## Available Seldon Commands | 21,088 |

| Listing | Rows | Characters |
|---|---|---|
| Last dispatch per task | 298 | 50,985 |
| Chains | 376 | 23,901 |
| Incomplete Provenance | 38 | 5,419 |
| Next ready | 43 | 4,448 |
| Open Tasks | 43 | 4,061 |
| Open Issues | 36 | 3,544 |
| Open huddles (8) | 8 | 1,929 |
| Waits on other projects | 11 | 1,630 |

### squiddy (`/Users/brock/GitHub/squiddy`)

| Section | Characters |
|---|---|
| Moving: 0 in progress, 15 proposed with a source file; 0 future ideas; | 179 |
| ## Role & Behavioral Contract | 4,336 |
| ## Project Context | 2,879 |
| ## Latest Handoff | 11,950 |
| ## Project State | 163,024 |
| ## Prior-art backlog | 11,763 |
| ## Audit Pipeline | 91 |
| **dispatch: on** (enabled, launchd job com.brock.squiddy-dispatch load | 36,073 |
| ## Available Seldon Commands | 21,088 |

| Listing | Rows | Characters |
|---|---|---|
| Incomplete Provenance | 560 | 134,227 |
| Last dispatch per task | 175 | 29,660 |
| Chains | 310 | 19,607 |
| Next ready | 28 | 2,900 |
| Open Tasks | 29 | 2,742 |
| Open Issues | 38 | 2,180 |
| Waits on other projects | 7 | 1,153 |
| Blocked by the dispatcher — read the log before re-queueing | 2 | 359 |

### hazbrief-mcp (`/Users/brock/GitHub/hazbrief-mcp`)

| Section | Characters |
|---|---|
| Moving: 0 in progress, 1 proposed with a source file; 0 future ideas;  | 177 |
| ## Role & Behavioral Contract | 4,336 |
| ## Project Context | 17,718 |
| ## Latest Handoff | 11,270 |
| ## Project State | 40,119 |
| ## Prior-art backlog | 6,269 |
| ## Audit Pipeline | 91 |
| **dispatch: off** (STOP file /Users/brock/GitHub/hazbrief-mcp/.seldon/ | 36,458 |
| ## Available Seldon Commands | 21,088 |

| Listing | Rows | Characters |
|---|---|---|
| Last dispatch per task | 189 | 35,449 |
| Chains | 546 | 34,426 |
| Incomplete Provenance | 7 | 2,748 |
| Open Issues | 25 | 1,764 |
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
| ## Project State | 28,816 |
| ## Prior-art own graphs | 571 |
| ## Prior-art backlog | 2,564 |
| ## Audit Pipeline | 91 |
| **dispatch: off** (STOP file /Users/brock/GitHub/ai-readiness-kg/.seld | 11,972 |
| ## Available Seldon Commands | 21,088 |

| Listing | Rows | Characters |
|---|---|---|
| Chains | 188 | 12,151 |
| Incomplete Provenance | 71 | 11,349 |
| Last dispatch per task | 91 | 10,374 |
| Next ready | 22 | 2,283 |
| Open Tasks | 23 | 2,179 |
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
| ## Project State | 17,844 |
| ## Audit Pipeline | 315 |
| **dispatch: on** (enabled, launchd job com.brock.icsp-notebook-dispatc | 3,211 |
| ## Available Seldon Commands | 21,088 |

| Listing | Rows | Characters |
|---|---|---|
| Incomplete Provenance | 35 | 7,451 |
| Next ready | 47 | 4,831 |
| Open Tasks | 48 | 4,502 |
| Last dispatch per task | 10 | 1,878 |
| Chains | 12 | 811 |
| Blocked by the dispatcher — read the log before re-queueing | 1 | 212 |

### arnold (`/Users/brock/GitHub/arnold`)

| Section | Characters |
|---|---|
| Moving: unavailable (ValueError: closed ResearchTask 14a1d5ae-ead9-4b9 | 219 |
| ## Role & Behavioral Contract | 4,336 |
| ## Project Context | 29,381 |
| ## Latest Handoff | 3,411 |
| ## Project State | 9,523 |
| ## Prior-art own graphs | 686 |
| ## Prior-art backlog | 5,143 |
| ## Audit Pipeline | 91 |
| **dispatch: off** (dispatch.enabled is false) | 802 |
| ## Available Seldon Commands | 21,088 |

| Listing | Rows | Characters |
|---|---|---|
| Incomplete Provenance | 19 | 6,510 |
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
| **dispatch: off** (STOP file /Users/brock/GitHub/aacps-ai-policy/.seld | 2,798 |
| ## Available Seldon Commands | 21,088 |

| Listing | Rows | Characters |
|---|---|---|
| Last dispatch per task | 10 | 1,640 |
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
| ## Project State | 24,636 |
| ## Prior-art own graphs | 389 |
| ## Prior-art backlog | 1,862 |
| ## Audit Pipeline | 91 |
| **dispatch: on** (enabled, launchd job com.brock.critical-thinking-ai- | 31,192 |
| ## Available Seldon Commands | 21,088 |

| Listing | Rows | Characters |
|---|---|---|
| Last dispatch per task | 154 | 27,730 |
| Chains | 241 | 15,420 |
| Open Issues | 106 | 4,331 |
| Waits on other projects | 25 | 3,737 |
| Open huddles (3) | 3 | 1,100 |
| Open Tasks | 6 | 581 |
| Next ready | 3 | 326 |

### factory (`/Users/brock/GitHub/factory`)

| Section | Characters |
|---|---|
| Moving: 0 in progress, 8 proposed with a source file; 0 future ideas;  | 179 |
| ## Role & Behavioral Contract | 4,336 |
| ## Project Context | 32,455 |
| ## Latest Handoff | 67,639 |
| ## Project State | 87,563 |
| ## Prior-art backlog | 8,484 |
| ## Audit Pipeline | 91 |
| **dispatch: on** (enabled, launchd job com.brock.factory-dispatch load | 149,394 |
| ## Available Seldon Commands | 21,088 |

| Listing | Rows | Characters |
|---|---|---|
| Last dispatch per task | 907 | 148,028 |
| Chains | 596 | 37,859 |
| Incomplete Provenance | 45 | 26,827 |
| Waits on other projects | 72 | 10,807 |
| Open Issues | 123 | 6,307 |
| Next ready | 28 | 2,900 |
| Open Tasks | 28 | 2,648 |
| Blocked by the dispatcher — read the log before re-queueing | 1 | 202 |
