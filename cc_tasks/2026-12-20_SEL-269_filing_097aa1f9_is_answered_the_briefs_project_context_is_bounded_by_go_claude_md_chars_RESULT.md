# RESULT: SEL-269, filing 097aa1f9 is answered: the brief's Project Context is bounded by `go.claude_md_chars` and names the rest

**Task:** `cc_tasks/2026-12-20_SEL-269_filing_097aa1f9_is_answered_the_briefs_project_context_is_bounded_by_go_claude_md_chars.md` (task 815551b1). **Date:** 2026-12-20.
**Answers:** seldon:097aa1f9 (factory FAC-484's filing).
**Governing:** AD-021 ADDENDUM 02 (AD-021-R2, written here), following AD-021 ADDENDUM 01 (SEL-253).

**Failure class:** unbounded_brief_listing | seen before: 1 fix (seldon:SEL-253), 0 instances | cause: `seldon/commands/go.py` `assemble_go_context` (Section 3) and `assemble_go_context_as_dict` appended `_read_project_claude_md(project_dir)` whole on the embedded path, and `listing_bounds` read no key for it | change: removes the cause (`go.claude_md_chars`, default 30,000, read by `listing_bounds`; both forms read `_project_context`) | sfv: none

Recall used: seldon:2026-12-14_SEL-253_filing_8e66065e_is_answered_every_listing_in_seldon_go_has_a_bound_and_names_the_rest_RESULT, seldon:AD-036-R49
(SEL-253's handoff cut is the pattern followed, now one shared function; AD-036-R49's "Lost in the Middle" reading is why the head is kept.)

Document line: none, the rule is written in `docs/design/AD-021_ADDENDUM_02_the_project_claude_md_in_the_brief_has_a_bound_and_names_the_rest.md` and registered as AD-021-R2; no CLAUDE.md or README line names the brief's bounds.

## What was done

1. Read the filing, AD-021 ADDENDUM 01, `go.py` (`listing_bounds`, `ListingBounds.cut_handoff`, Section 3, the dict
   path, `listing_text`) and the MCP tool's docstring. No ADDENDUM file of this task existed.
2. Decided the bound: the task's recommended rule, unchanged. `go.claude_md_chars`, default
   `DEFAULT_CLAUDE_MD_CHARS = 30_000`, read by `listing_bounds` beside `handoff_chars`. Past it the CLAUDE.md is cut at
   the last line end within the bound and one line names how much was kept, the key, the file's absolute path and
   `seldon go --listing claude_md` (MCP `seldon_go(listing="claude_md")`). Written as AD-021 ADDENDUM 02 (02 was free)
   with the prior art it follows (SEL-253's handoff cut; Anthropic 2025-09-11; Liu et al. TACL 2024; factory FAC-486,
   FAC-487) and the one departure (ADDENDUM 01's "the project CLAUDE.md is not cut"). Registered pending:
   `docs/decisions/register/pending/00001_1481d957e13b2ac6_seldon-ad-021-r2_accept.yaml`; `seldon decision check`:
   register clean.
3. Tests first: `tests/test_sel269_the_brief_bounds_the_project_claude_md.py`, 9 cases. Red run kept in
   `docs/evidence/sel269/red.txt`: 7 failed, 2 passed (the two regression guards: a file under the bound is whole
   byte for byte, and the Claude Code path embeds nothing; both held before the change and are kept to hold after).
4. The change (`seldon/commands/go.py`): `cut_handoff`'s body became `_cut_head`, which `cut_claude_md` shares;
   `_project_context` is the one reader of the section for the text and JSON forms; `listing_text` and
   `listing_names` take `claude_md`. `seldon/mcp_server.py`'s `seldon_go` docstring no longer says the project
   CLAUDE.md and handoff are "printed whole either way".
5. Sizes recorded in `docs/evidence/sel269/sizes.md`, Desktop path, read in each primary:

   | repository | brief before | brief after | Project Context before | after |
   |---|---|---|---|---|
   | seldon | 72,621 | 72,621 | 2,527 | 2,527 |
   | factory | 55,558 | 55,558 | 22,055 | 22,055 |
   | hazbrief-mcp | 56,069 | 56,069 | 17,698 | 17,698 |

   Unchanged, as predicted: all three are under the default. With the bound set to 10,000 in memory only, factory's
   section is 10,130 (cut at 9,913 of 22,055) and hazbrief-mcp's 10,138, each with the pointer line.
6. Return filed to factory with `seldon cc return --to factory` from the section below.

## Tests

- `python -m pytest tests/test_sel269_the_brief_bounds_the_project_claude_md.py tests/test_go_brief_listings_are_bounded.py`: 46 passed.
- Every test file that reads the brief, its Project Context or `seldon_go` (18 files, with `.env` loaded): 362 passed in 221 s.

## Hypothesis, predicted against actual

Predicted: at the default every measured brief is unchanged byte for byte; at a bound below a file's size the section
is at most the bound plus one line (under 400 characters). Refuted if either fails. Actual: equal before and after;
10,130 and 10,138 at a 10,000 bound. Not refuted. The number to watch: a brief's Project Context characters against
`claude_md_chars` plus the cut line, named by the size line any brief over `go.ceiling_chars` prints.

## Departures

- `seldon.yaml` does not declare `go.claude_md_chars`, unlike `handoff_chars`: the task forbids editing any project's
  seldon.yaml, and the default serves a project that sets nothing.
- AD-021 ADDENDUM 01's sentence "The project CLAUDE.md is not cut" is not edited (it is outside this task's Touches);
  ADDENDUM 02 says it supersedes that sentence.
- The JSON form has no field for the bounds' config problems (it had none before for `listing_bounds` either); a bad
  `go.claude_md_chars` is said in the text brief's second line, and the JSON form falls back to the default silently
  as it already does for the other keys. Left as found.

## For factory

The brief's Project Context is now bounded. On the Desktop path (`seldon go --brief`, the `seldon_go` MCP tool) the
project's CLAUDE.md is embedded whole up to `go.claude_md_chars` characters, default 30,000, and past that it is cut at
a line end with one line naming the file's absolute path and `seldon go --listing claude_md`, which prints it whole.
Factory's CLAUDE.md (22,055 characters today) prints whole with no setting. Factory need not move more text out of its
CLAUDE.md for the brief's sake; it may set `go.claude_md_chars` in its seldon.yaml to cut lower if it wants a smaller
brief. Rule: seldon AD-021-R2, `docs/design/AD-021_ADDENDUM_02_the_project_claude_md_in_the_brief_has_a_bound_and_names_the_rest.md`.
Nothing is asked of factory.
