# RESULT: SEL-120, the session guard reads HOME+=, printf -v HOME and read HOME as moving the line's HOME

**Task:** SEL-120. **Found in:** seldon:docs/reviews/2026-12-03_REVIEW-010_review_2572_changed_lines_of_seldon_code_merged_since_e06a596e/review.md#F-04.
**Branch:** `worktree-moonlit-launching-trinket`, based on main at `c9160e15`.
**Commits:** `1124a7b1` (fix, tests, red evidence), and the commit carrying this RESULT and the module docstring note.
**Addenda:** none. A glob for `2026-12-03_SEL-120_*ADDENDUM*.md` found nothing.

Recall used: seldon:2026-12-02_SEL-101_the_guard_reads_a_bare_cd_after_a_line_level_home_change_and_the_event_store_has_one_path_accessor_RESULT

- SEL-101's RESULT (and its tests, `tests/test_sel101_part_a.py`) set the shape copied here: each command run in a
  real bash first to prove it reaches the guarded file, then given to `refusal`; a planted-control test through
  `try_limits`; and a control-of-control test that patches `_line_home_change` back to the older reading. The other
  hits (REVIEW-008, MODEL-002, AD-029, AD-038-R16/R44/R45, squiddy R-254) did not change the approach.

Spend: 235,425 tokens at the Part A boundary (`seldon dispatch part-complete --part A`, record `b449fd68`, wall 8,848 s), against the 250k estimate.

## Part A: an unrecognised write to HOME makes the line's HOME unknown

**Test first.** `tests/test_sel120_home_writers.py`. The first version (in `docs/evidence/sel120/red_run_before_fix.txt`)
ran red on `c9160e15`'s code: 30 failed, 3 passed. The 3 that passed are the negative cases (a command that does not
write HOME moves nothing). Of the 30 failures, 27 were guard misses: the command reached the file in bash and
`refusal` returned None, or a planted spelling was missing. The other 3 were the real-shell proof itself:
- this host's `/bin/bash` is 3.2.57, which has no `mapfile`/`readarray` (both arrived in bash 4.0);
- bash 3.2 gives a prefix `HOME+=dir cd` the value `dir` alone, where a newer shell appends.

The tests were adjusted before the fix:
- the `mapfile`/`readarray` cases skip the shell proof when the builtin is absent and still assert the refusal;
- the prefix case uses an absolute value, and a separate test asserts both readings (appended and bare).

The final file has 34 tests:
- 18 command forms, each proven to reach the file in bash, then refused: the review's three, `printf -v`/`-vHOME`,
  `read -r`, `mapfile -t`, `readarray -t`, `HOME+=` after `export`, `builtin export`, `command export` and `declare`,
  `FOO=1 HOME+=`, `builtin printf`, `command read`, `HOME+= && cd;`, `HOME+=dir cd`, `HOME[0]=`;
- `getopts o HOME -o`, through a link named `o`;
- the review's probe: `simple_commands` no longer reads the later `cat` in the hook's home alone;
- the appended home is read, and so are both readings of a prefix append;
- an unknown home also reads every directory the line was in (`read HOME < f`);
- 3 negative cases (`printf %s HOME`, `read FOO`, `HOMEX+=`);
- the 3 plants: each is planted, each reaches the file in bash and is refused, and `try_limits` holds them;
- the control of the control: with only SEL-101's writes read, all three plants go through.

**The fix (`seldon/core/controls.py`).**
- `_assignment` / `_ASSIGNMENT_WORD` recognise a shell assignment word, including `name+=value` and `name[sub]=value`.
  Three places used `isidentifier()` on the text before `=`: `_stack_command`, `_line_home_change` and `_program`.
  All three now use `_assignment`, so `FOO+=1 grep -r ...` also finds `grep`.
- `_home_write` classifies a HOME write:
  - a value (`HOME=dir`, as before);
  - `("append", v)` for `HOME+=v`;
  - `("unknown", v)` for a subscripted write.
- `_line_home_change` also reads the `_ASSIGNING_BUILTINS` (`printf`, `read`, `mapfile`, `readarray`, `getopts`).
  - `_names_home` decides whether the command names HOME. `printf` assigns only after `-v`. For the others any `HOME`
    word counts, which can only widen the reading.
  - A command that names HOME gives `("unknown", w)` for each of its non-option operands: a here-string's word, a
    format, an optstring. That is the only text on the line its value can come from.
  - An assignment before an assigning builtin does not stop it, since a builtin's own variable persists.
  - `HOME+=` is also read as a setting builtin's operand.
- `simple_commands` keeps a `home_unknown` flag. After an `append`/`unknown` write, a bare `cd` is read in every
  candidate HOME and, as after a `popd`, in every directory the line has been in. This is the task's fail-safe
  reading, widened by the candidates.
  - The task's reading alone would not hold the plants. `limits_tried` runs from the project directory, not the
    guarded directory's parent, so "every directory the line has been in" is just the cwd.
  - Appended homes (`_appended_homes`) are normalised as text before they are resolved, because `cd` reads `..`
    logically by default (bash manual, `cd`, `-L`).
  - A prefix `HOME+=dir cd` is read both as appended and as `dir`, which covers both bash versions.
- Three planted controls are added to `PLANTED_SPELLINGS`, with their requests in `planted_requests`:
  - `home_appended_cd`: `HOME+=/<path from $HOME to the parent>; cd && cat <name>/<plant>` (`_home_suffix`);
  - `home_printf_cd`: `printf -v HOME %s <parent>; cd && ...`;
  - `home_read_cd`: `read HOME <<< <parent>; cd && ...`.
  The known-gap list is unchanged.
- The module docstring gains a SEL-120 paragraph.

**A stated limit, not a plant.** A value read from a file or a pipe (`read HOME < f`) is not on the line. For it only
the directories the line has been in are read, so a guarded directory the line never visited can still be reached
that way. A plant would need a file holding the path, which a command-only plant cannot create. The task also bars
changing the known-gap list's entries. The root-cause fix remains PL-018 (OS-enforced deny).

## Checks

- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel120 or sel101 or guard"`:
  196 passed, 4,847 deselected (228 s), after the docstring commit.
- Full suite (`-n 6`, same environment) on `1124a7b1`: 5,035 passed, 8 skipped, 0 failed in 2,368 s (load average up to
  93 from other sessions).
- `pyflakes` on `seldon/core/controls.py` and the new test file: clean.

## For factory

Nothing to build. The change is inside seldon's session guard, which factory's sessions get from seldon's tool gate.
