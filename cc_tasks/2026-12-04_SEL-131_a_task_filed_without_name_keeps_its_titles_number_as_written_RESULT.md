# RESULT: SEL-131, a task filed without --name keeps its title's number as written, and a file named any other way still holds its number

**Task:** SEL-131. **Answers:** seldon:2026-12-02_filing_from_factory_two_numbers_are_held_twice_because_cc_file_writes_a_lowercase_token (filing `a1d441e6`).
**Branch:** `worktree-parsed-waddling-kay`, based on main at `033042db`. **Commit:** `fa3e0209` (code and tests).
**Addenda:** none (`ls cc_tasks/ | grep SEL-131` lists the base task only).

Recall used: seldon:AD-038-R13, seldon:2026-11-03_SEL-023_a_consumer_filing_is_a_kind_the_registrar_accepts_and_a_desktop_commit_reaches_origin_RESULT

- AD-038-R13 is the rule both changes serve: a number is held once, and `number_taken` and `next_number` read the
  holders. Both changes feed that one reader, `numbering`; neither adds a second grammar.
- SEL-023 added the parenthetical form (`SQ-121 (idea): ...`) to `_DESC_RE`. The default name reuses that same
  regex, so `# FAC-180 (idea): ...` is read the way registration reads it.
- AD-038-R20, SEL-082, SEL-094, SEL-095, SEL-106 and SEL-052 did not change the approach. SEL-052 gave the
  `## For factory` form, which the task already named.

Spend: 111,407 tokens by `seldon dispatch part-complete --part A` (wall 2,567 s), against the 0.4M estimate.

## Part A

- **The default name** (`seldon/core/filing.py` `default_name`). When the `# <title>` line starts with a token that
  `numbering._DESC_RE` reads, the name is `<today>_<TOKEN as written>_<slug of the rest>.md`. So
  `# SEL-094: each gate run ...` becomes `2026-12-04_SEL-094_each_gate_run_....md`, and `# FAC-180 (idea): x` becomes
  `..._FAC-180_x.md`. A suffix or re-filing mark (`SEL-010R2`, `HB-01b`, `SQ-021M2`) is kept as written. The rest
  of the title is everything after the colon or dash, so a parenthetical is dropped. `SLUG_MAX` (70) bounds only the
  rest, never the token. If the title is only a token, the name is `<today>_<TOKEN>.md`, not `_return`, which is
  `slug`'s empty default. A title with no leading token keeps the old whole-title slug, including a title that
  mentions a token later (`# Filing from factory: SEL-094 ...`). `numbering._DESC_RE` now also captures the token as
  a named group, `token`, and `numbering.description_match` exposes the match. `description_token` is unchanged in
  behaviour.
- **The graph holder** (`seldon/core/numbering.py` `graph_holders`). When a task's `source_file` name carries no
  token, the holder is read from `description_token` of its description. A file whose name carries a token keeps
  its file's token, even when its description leads with a different one. `_FILE_RE` is not widened (What NOT to do).
- **Renumbering still works.** AD-038-R18's `ooda.repair` rewrites a default name's token on `number_taken`: the
  file name and the title become `SEL-131`, and the renamed file is still its title's default name (test below). No
  code change was needed there: `renumbered_name` reads `file_token`, which now reads default names.
- **Step 4: the pairs already registered, read from each graph on 2026-12-04, renamed: none.**

  | Number | Upper-case file's task | Lower-case file's task |
  |---|---|---|
  | seldon SEL-082 | `24d364d3` completed | `b0ce4240` completed |
  | seldon SEL-094 | `7fcf79f7` completed | `e460f42c` completed |
  | seldon SEL-095 | `da172847` completed | `3599df8e` completed |
  | factory FAC-168 | `d5c18a60` completed | `4b8d16c6` completed |
  | factory FAC-180 | `6fe374ce` withdrawn | `077d11bd` completed |

  None of the ten lower-case or upper-case tasks is `proposed`, so factory has nothing to supersede or re-file.
- **Effects of the graph change on what already exists. They are deliberate, and none needs action.**
  - The five numbers are now held twice in the graph, as they really are.
  - `seldon cc register` of an already-registered file from one of these pairs is now refused `number_taken`
    instead of answering "already registered". The number check runs before the existing-registration check in
    `cc._register_task_file`. The Desktop-commit registrar skips registered files first, so it is unaffected.
  - A return that names `SEL-094` by token alone now gets "held by 2 tasks; name one by its id prefix"
    (`returns._resolve_in`) instead of resolving silently to one of them.
  - `next_number` is unchanged for both prefixes, because each duplicate is below the current highest.
- **Still open:** `registration_refusal` reads the number from the file name only. So a file registered with an
  explicit lower-case `--name` (or by hand) whose title claims a held number is still not refused itself. It does
  now hold its number, so the next upper-case registration of that number is refused. The task kept `--name` as
  given and scoped step 3 to the holder side. This is recorded, not filed.

## Checks

- `/opt/anaconda3/bin/python -m pytest tests/test_default_name_keeps_the_task_token.py -q` (under the `.env`
  credentials, for the live-Neo4j test): 11 passed.
- `/opt/anaconda3/bin/python -c "from seldon.core.filing import default_name as d; ..."` (the task's second check):
  passes (exit 0).
- Test first: on main's code the new file ran 10 failed, 1 passed. The pass was the no-token title, which is
  unchanged by design. With the change: 11 passed. Neighbouring suites `test_num001r_task_numbers_allocated.py` and
  `test_sel014r_registration_retry.py` with the new file: 52 passed.
- Tests in `tests/test_default_name_keeps_the_task_token.py`: a titled token kept (and read by `file_token`); a
  parenthetical before the colon; suffix and re-filing marks; a title with no token; the slug bound applying to the
  rest; a token-only title; `graph_holders` reading a token-less file's description and keeping a named file's own
  token (fake driver); `number_taken` refusing a registration whose number is held only by a lower-case-named file's
  description (live Neo4j), with `allocate` then proposing the next number; and renumbering on `number_taken`
  rewriting a default name's token.
- Full suite (`python -m dotenv -f .env run -- python -m pytest tests/ -q -p no:cacheprovider -n 6`, PYTHONPATH the
  worktree): 5209 passed, 8 skipped, 0 failed in 2,209.87 s (EXIT 0). It was launched before commit `fa3e0209`,
  over the same bytes. Machine load average was about 17.

## For factory

**Title:** read SEL-131's answer to filing a1d441e6: `cc file` without `--name` now keeps the title's number, and a lower-case-named task still holds its number
**Nothing to build:** the change is in seldon's `seldon/core/filing.py` and `seldon/core/numbering.py`; factory runs the seldon it is pinned to and needs no edit.

The filing asked three things. The answers:

1. **Yes.** `seldon cc file` without `--name` now names the file `<date>_<TOKEN as written>_<slug of the rest of
   the title>.md` when the title starts with a token (`# SEL-094: ...` becomes `2026-12-04_SEL-094_...`, and
   `# FAC-180 (idea): ...` becomes `..._FAC-180_...`). Registration's `number_taken` and `seldon task number` read
   that name. A title with no token keeps the old form. An explicit `--name` is still written as given.
2. **Yes.** `graph_holders` now reads a task's description token when its file name carries none. All ten files
   already registered under the five pairs (SEL-082, SEL-094, SEL-095, FAC-168, FAC-180) now hold their numbers, so
   a sixth registration of any of those numbers is refused `number_taken`.
3. **No rename.** All ten tasks have already run or ended: SEL-082, SEL-094, SEL-095, FAC-168 and lower-case FAC-180
   are completed on both sides, and upper-case FAC-180 (`6fe374ce`) is withdrawn. None is `proposed`, so factory
   has nothing to supersede or re-file. A token reference to one of these five numbers (for example in a return's
   `Answers` line) is now reported as held by two tasks. Name the task by its id prefix or file stem instead.
