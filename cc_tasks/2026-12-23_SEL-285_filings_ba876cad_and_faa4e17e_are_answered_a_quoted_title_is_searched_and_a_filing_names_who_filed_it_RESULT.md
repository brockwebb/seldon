# RESULT: SEL-285, a title with a double quote is searched, and a filing with no Filed by line is caught when it is filed

**Filing `ba876cad` (a quoted title is never searched): fixed.** The search at registration now puts a space where each quote
was. Factory FAC-534's title, which found nothing before, now returns 6 hits from both graphs. A graph that refuses is named in the
record with its error, and "no hit" is said only of a graph that searched.

**Filing `faa4e17e` (a filing with no `Filed by` line): fixed.** Such a filing is now refused, and the refusal shows the line to
add. For the ones already registered, the answering task adds `**Return to:** <repository>` under its `**Answers:**` header, and
`seldon cc file` accepts it. The advice no longer names an option its command lacks.

**Found on the way, and not fixed here:** six filings in squiddy are still open although finished tasks answered them, and
critical-thinking-ai was never told. The return commands written into SQ-258 and SQ-260 will be refused. Both are under
"For factory".

Recall used: seldon:AD-036-R47, seldon:AD-036-R16, seldon:LESSON-004

**Failure class:** none (looked up: seldon/core/filing_look.py, a candidate group with no key; filing_look_listed, held by no class) | seen before: first | cause: `subject` handed the title to the search unchanged, `terms_of` refuses a double quote, and `payload` dropped each graph's error; and `registration_properties` recorded nothing when a filing had no `Filed by` (record: seldon/core/filing_look.py `subject`, `payload`; seldon/core/prior_art.py `terms_of`; seldon/core/filing.py `registration_properties`, all at 4352c473) | change: removes the cause | sfv: none (rules in deterministic code)

**Addenda read:** ADDENDUM 01. Neither new test file needs squiddy or a sibling checkout, so `README.md` is unchanged.
`tests/test_sel071_part_b.py` passes.
**Model calls from code:** zero. **Network:** none.
**Not done, per the launch instructions:** merge, push, `seldon cc complete`.

## Part A: a title with a double quote

- **The query.** Only the look changed; the receipt grammar's rule stands. A title with no quote is sent byte for byte as before.
- **Other characters.** None is refused the same way. The test tries every other printable ASCII character against the rule.
- **The record.** The `filing_look_listed` event has a new field, `graphs_refused`, with each graph's name and error.
- **The printed block.** With one graph empty and one refusing, it says both. With none searched, it says `not searched`.
- **The run on FAC-534** (`docs/evidence/quoted_titles/after.txt`) took 52.6 s of the 60 s allowed, with tests running beside it. Both
  graphs answered.

**What shows it worked:** looks where no graph answered, none refused, and there was no timeout, error or `not_searched`. There were
15 on 2026-12-23. New ones should be 0.

## Part B: who filed it

Decided in `docs/design/AD-036_ADDENDUM_34_a_filing_names_who_filed_it.md` (33 was taken), with four pending register records.

| | Decision |
|---|---|
| At filing | **Refused**, as `filing_unaddressed` (AD-036-R66), through `cc file`, `cc register` and both MCP tools |
| Already registered without it | **A header on the answering task**, `**Return to:** <repository>` (AD-036-R67). `cc return --answers ... --to ...` stays, for a task already registered |

**Writers of filings.** No seldon code writes one. `seldon go` already told sessions to write the line. The help of `seldon cc file` and
`seldon_cc_file`, the `Kind` grammar and the session protocol now say it too, so nothing needed a warning in place of the refusal.

**Why a header.** The command alone is a later step by hand, and it was missed: four answers in ten days. The header reaches registration, the
Stop gate and the merge through the one function they share.

**One small repair.** `**Filed by:** factory, scripts/...` was recorded as `factory,`. Two withdrawn filings have that. The comma is now dropped.

**The count** (`docs/evidence/filed_by/open_without.md`): 34 of 358 filings lack the line, all in squiddy and all from
critical-thinking-ai. 15 are open. The file gives the command or header for each.

## Evidence

| Check | Result |
|---|---|
| Part A's new test file before the change (`docs/evidence/quoted_titles/red.txt`) | 7 failed, 96 passed |
| The same file after, with four files on the look | 192 passed |
| Part B's new test file before the change (`docs/evidence/filed_by/red.txt`) | 22 failed, 3 passed |
| The same file after, with two tests added | 27 passed |
| 216 test files that name filings, returns, registration or the look, each in its own process, the two new files included | 3731 passed, 0 failed, 7 skipped |
| `prior-art verify` of AD-036 with ADDENDUM 34 | pass, with the tree's code |

The tests that passed before the change are the cases that had to stay as they were. The full suite was not run here.

**Return filed:** factory FAC-589 (`be29be71`). Both filings close when this task merges.

## Outside the task's Touches

- `seldon/core/dispatch.py`: the `Kind` grammar's text and one comment.
- `docs/conventions/dispatched_session_protocol.md`: the two header lines.

## For factory

**Title:** the check-in's filing instruction names the Filed by line, and squiddy's unreturned answers are returned
**Edit needed:** one line in `templates/ooda_task.md`
**Touches:** templates/ooda_task.md, docs/evidence/filed_by/

Both filings are answered. They take effect in each repository once it runs a seldon release that holds SEL-285.

1. **`ba876cad`: nothing to do.** Titles with a double quote are searched. A refusal is in the event's `graphs_refused`.
2. **`faa4e17e`: edit `templates/ooda_task.md`.** Its line "another repository's defect: a filing (`**Kind:** filing`) in that repository"
   leaves out the second header. Add `**Filed by:** factory`. Without it the filing is refused `filing_unaddressed`, and the refusal shows
   the line. `scripts/quiet_window.yaml` already writes it.
3. **When a check-in files a task that answers a filing with no `**Filed by:**` line,** put both lines in its header, and its merge files the
   return: `**Answers:** squiddy:<id>` and `**Return to:** critical-thinking-ai`.
4. **Two tasks carry return commands that will be refused.** SQ-258 also answers factory and SQ-260 also answers seldon, and one task has one
   return (AD-036 ADDENDUM 19). For `2d9e9b20` and `fa37b750` (SQ-258), and for `f4264d8e` once SQ-260 merges, file a small squiddy task with the
   two lines of step 3 and the `## For critical-thinking-ai` section from the first task's RESULT. In future, give each consumer its own task.
5. **SQ-259 carries the right commands.** Run them after it merges, not from its branch: from the branch the return is filed and the filings stay open.
6. **Four answers were never sent:** `6f119b2e` (SQ-222), `da311759` (SQ-226), `d3f25346` (SQ-227) and `2043e5ae` (SQ-228), finished on
   2026-12-14 and 15. Their RESULTs have no `## For critical-thinking-ai` section, so each needs one before its command works. The commands are in
   seldon's `docs/evidence/filed_by/open_without.md`.

critical-thinking-ai's `CLAUDE.md` (its line on filing into squiddy) also names only `**Kind:** filing`, which is where all 34 came from. That
file is critical-thinking-ai's to change. The refusal tells its sessions the line either way.
