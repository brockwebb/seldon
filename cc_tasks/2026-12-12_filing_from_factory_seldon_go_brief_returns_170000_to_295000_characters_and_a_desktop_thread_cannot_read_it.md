# Filing from factory: `seldon go --brief` returns 170,000 to 295,000 characters, and a Desktop thread cannot read it

**Kind:** filing
**Filed by:** factory
**Filed:** 2026-12-12 22:55 EST, Desktop thread FCT-25, on the operator's instruction of 21:59 and 22:16 EST
**Factory's note:** `factory/docs/design/2026-12-12_FCT-25_the_brief_is_too_large_to_read_prior_art_and_what_is_known_of_the_cause.md`
**Factory's backlog task:** `66eb961e`

## What was experienced

A Desktop thread opened with `seldon go --brief` on factory through the MCP tool. The platform refused the result as too large and saved it to a file. The thread read about 5% of it by line range (the role contract, the reconciliation, the task list) and worked without the rest, including factory's own instructions.

The operator, 21:59 EST: "That seems like a severe problem when a brief returns 300,000 characters ... If you got a brief that was that big that you couldn't read it, well, then we're going to get drift. And then what's the point of even writing something that large?" At 22:16 EST: "that's been eating invisible tokens the entire time then."

## Evidence

Measured 2026-12-12 between 21:50 and 22:40 EST, `seldon_go(project_dir, brief=True)`:

| Repository | Characters | Lines | Largest part | Its size |
|---|---|---|---|---|
| factory | 295,308 | 2,444 | Last dispatch per task: 806 lines, back to 2026-11-01 | 133,686 |
| squiddy | 245,771 | 1,617 | Incomplete Provenance: 560 entries | 134,230 |
| seldon | 169,645 | 1,656 | Last dispatch per task: 278 lines, back to 2026-10-12 | 48,282 |

Also in each: Chains printed in full (36,227 / 19,950 / 23,266 characters); Available Seldon Commands, 21,217 characters, the same text in all three; Prior-art backlog (6,814 / 11,770 / 14,968). In factory the latest handoff is about 12,400 characters, 4% of the brief.

The tool's description of `brief`: "If True, skip system CLAUDE.md for a shorter response". No size bound is stated, and no listing in the output shows a cap, a window, or a line saying how to get the rest.

Factory's dispatch listing grew 806 lines in 42 days.

A brief below the platform's limit enters a thread's context whole. So before each repository's brief crossed that limit, every Desktop thread opening paid for all of it.

`seldon/docs/design/DN-session-continuity-graph-backed-handoffs.md` (2026-04-08, status Proposed) states: "Total bootstrap cost: ~600-1,300 tokens for L0-L2", with deep context "on demand, loaded by request". At about four characters a token, factory's brief tonight is near 74,000 tokens.

A Claude Code session does not meet this: the SessionStart hook prints the start of the brief and puts the rest in `.seldon/next_session_go.md`.

Prior art factory found, with receipts in its note: Anthropic "Effective context engineering for AI agents" (held, `docs/evidence/sel191/sources/anthropic_effective_context_engineering.txt`); Anthropic "Writing effective tools for agents" (provisional, requires verification; quoted in hazbrief-mcp's record for its `response_format` change); Chroma "Context Rot" (provisional, requires verification); MemGPT, arXiv 2310.08560 (held in the Library).

## What factory wants to know back

1. What `--brief` leaves out today, read from the code.
2. Whether the April layered design was accepted or built, and if built, what changed after.
3. The brief's size over time for each registered repository, and the date each first exceeded what one tool result can carry to a Desktop thread.
4. Whether the other registered repositories' briefs (icsp_notebook, critical-thinking-ai, hazbrief-mcp, arnold, aacps-ai-policy, ai-readiness-kg) are in the same state. Factory did not measure them.
5. What seldon decides, and whether it holds that decision for the context memory manager (factory `c63898fe`, `59574dfc`) or acts before it. The operator has not ruled on that and said he neither agrees nor disagrees that the two can be separated.
