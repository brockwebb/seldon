# AD-021 ADDENDUM 02: the project CLAUDE.md in the brief has a bound and names the rest

**Date:** 2026-12-20. **Written by:** SEL-269 (`cc_tasks/2026-12-20_SEL-269_filing_097aa1f9_is_answered_the_briefs_project_context_is_bounded_by_go_claude_md_chars.md`, task 815551b1).
**Answers:** factory's filing `097aa1f9` (`cc_tasks/2026-12-19_filing_from_factory_the_desktop_brief_embeds_the_project_claude_md_whole.md`, factory FAC-484).
**Amends:** AD-021 ADDENDUM 01 (AD-021-R1), section 4's last paragraph, which ruled "The project CLAUDE.md is not
cut". This addendum adds one ruling, AD-021-R2, and replaces that sentence.

## 1. Evidence

On the Desktop path (`assemble_go_context(brief=True, in_claude_code=False)`, the MCP tool's path; PRUNE-002 Part B),
the project's own CLAUDE.md is embedded whole as "## Project Context", and no `go.*` key bounded it. Factory measured it
as the brief's largest section: 32,601 of 84,618 characters before FAC-484, 22,074 of 56,898 after factory moved text
out (factory `docs/evidence/fac484/sections_before.md`, `sections_after.md`). Factory's tests pin passages of its
CLAUDE.md, so a project cannot always shrink it, and the size was the one in the brief only the project's own file
set. Measured today, before this change: seldon 2,527, factory 22,055, hazbrief-mcp 17,698
(`docs/evidence/sel269/sizes.md`). The Claude Code path embeds neither CLAUDE.md, since the CLI loads them.

ADDENDUM 01 chose not to cut it ("a thread working without part of them is the drift the filing describes") and
relied on the size line to say when it grew past the ceiling's room. The size line says so but leaves the thread
holding all of it; nothing a project could set changed that.

## 2. Prior art followed

- SEL-253's handoff bound (`go.handoff_chars`, `ListingBounds.cut_handoff`; ADDENDUM 01 section 3): a head cut at a
  line end and one line naming the file and the `--listing` that prints it whole. Followed exactly; the two now share
  one function (`seldon/commands/go.py` `_cut_head`).
- Anthropic, "Writing effective tools for agents" (2025-09-11), the source ADDENDUM 01 cites: a response has a
  sensible default size and a truncated one tells the agent how to get the rest. Followed: the cut line names the
  file's absolute path (a Desktop thread reads it with its Filesystem connector) and `seldon go --listing claude_md`.
- Liu et al., "Lost in the Middle" (TACL 2024), cited by AD-036-R49: what is at the head of a context is what is used.
  Followed: the head is kept verbatim, nothing is summarised.
- Factory FAC-486 and FAC-487 (cited by the task's Prior art line): a rule's distance from where it is applied
  predicts whether it is followed more strongly than size alone does. This argues for a head cut with a pointer over
  dropping the section, and is why the section is still embedded below the bound.
- Departed from: ADDENDUM 01's ruling that the project CLAUDE.md is never cut, for the reason in section 1. The
  default is set so that no CLAUDE.md measured today is cut; the departure binds only a file that grows past it.

## 3. The rule

- **AD-021-R2. On the embedded (Desktop) path, `seldon go` embeds the project CLAUDE.md whole when it is at most `go.claude_md_chars` characters (default `seldon.commands.go.DEFAULT_CLAUDE_MD_CHARS`, 30,000), and otherwise its head to the last line end within the bound, followed by one line naming how much was kept, the key, the file's absolute path and `seldon go --listing claude_md` (MCP: `seldon_go(listing="claude_md")`), which prints it whole. The text and the JSON forms read one function (`_project_context`), so they cut alike. A value that is not a positive integer is said on the brief's second line and the default used; `seldon go` never fails to render. The Claude Code path still embeds nothing.**
  Code: `seldon/commands/go.py` `DEFAULT_CLAUDE_MD_CHARS`, `CLAUDE_MD_LISTING`, `ListingBounds.cut_claude_md`,
  `_cut_head`, `_project_context`, `listing_bounds`, `listing_text`; tests
  `tests/test_sel269_the_brief_bounds_the_project_claude_md.py`.

## 4. The value

| Key | Default | Basis |
|---|---|---|
| `claude_md_chars` | 30,000 | ADDENDUM 01 section 4 divided the 100,000 ceiling as: CLAUDE.md about 32,000 (factory then 32,455), role contract 4,336, bounded state about 31,000, handoff 30,000. 30,000 keeps the CLAUDE.md's share with the same margin the handoff's bound kept. The largest measured today (factory 22,055) prints whole. |

The default lives in code as a named constant and the project's config overrides it, as with `handoff_chars`. No
project's seldon.yaml is edited (the task's "What not to do"): the default serves a project that sets nothing.
Seldon's own seldon.yaml does not declare the key; its CLAUDE.md is 2,527 characters.

## 5. Hypothesis and its test

Predicted: with the default, every brief measured is unchanged byte for byte (every CLAUDE.md is under 30,000); with a
bound below a file's size, the Project Context is at most the bound plus one line (under 400 characters). Refuted if
any measured brief changed at the default, or a cut section exceeded the bound plus 400. Actual
(`docs/evidence/sel269/sizes.md`): the three briefs are equal before and after; at a 10,000 bound factory's section is
10,130 and hazbrief-mcp's 10,138. Not refuted.

The number that shows this works: the Project Context's characters in a measured brief never exceed
`claude_md_chars` plus the cut line. Where it is recorded: the size line every brief carries above `go.ceiling_chars`
(ADDENDUM 01), which names the largest sections, and a re-run of the `sizes.md` script.
