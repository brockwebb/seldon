# RESULT: SEL-087, the session guard follows a bare cd and a wrapped cd, or lists them as known gaps

**Task:** `cc_tasks/2026-12-01_SEL-087_the_session_guard_follows_a_bare_cd_and_a_wrapped_cd_or_lists_them_as_known_gaps.md`
(`b39752be`).
**Branch:** `worktree-inherited-sauteeing-nest`, base `909b7613`. Not merged or completed here: the dispatcher merges
on green and completes.
**Addenda:** none exist (`*SEL-087*ADDENDUM*.md` matched nothing).
**Finding:** REVIEW-007 F-02 (Issue `7badc7a3`). It is now `disposition: fixed` with three `VERIFIED_BY` tests. The
`REMEDIATED_BY b39752be` edge was already there from REVIEW-007's `issues` run, so it was not passed again (SEL-085).
No `CHANGES` link: no ruling changed (see "Rulings").

**Commits:**
- `f05f1270`: red tests, `tests/test_sel087_part_a.py`. 31 of 45 failed on the base `controls.py` (run in this tree
  before the fix). The 14 that passed are controls: the review's refused spelling `cd ~ && ...`, a `HOME=$D` bare cd
  staying the `shell_variable` gap, bare-cd lines that cannot reach the guarded directory, a `cd` after `env`, `nice`,
  `nohup`, `sudo` or `command -v`/`-V` still read from the starting directory, and the stack forms after `command`
  that already hit from the guarded directory's parent.
- `f6b46f80`: the fix in `seldon/core/controls.py`.
- Last commit: this RESULT and the Issue-trace events (`seldon_events.jsonl`).

Recall used: none. The hits were AD-038-R44 and R45 (the task names both, and I read them through the task and
`controls.py`'s docstring), the REVIEW-005 RESULT and the SEL-054 RESULT (SEL-080's tests and RESULT were what I
used), and AD-038-R18 (a term-overlap hit about registration retries). None changed my approach.

## Part A: what was chosen for each spelling, and why

All in `seldon/core/controls.py`. Tests in `tests/test_sel087_part_a.py`.

| Spelling | Chosen | Why |
|---|---|---|
| bare `cd` (`cd`, `cd -P`, `cd --`, `cd;`) | **followed** to `~`, planted `cd_bare` | The bash manual says `cd` with no directory uses the HOME variable. The guard already expands `~` and `$HOME` to the hook's home directory as R44's own spellings, so this is the same reading `cd ~` had. With a `HOME=dir` assignment before it, it follows `dir`. A `$` in that value is the `shell_variable` gap, and the reading stays put. |
| `builtin cd` / `command cd` (also `command -p`, `command builtin cd`, and `pushd`/`popd` after either) | **followed** as `cd`, planted `builtin_cd`, `command_cd` | Both run the builtin named next in the line's own shell. The new `_stack_command` finds `cd`/`pushd`/`popd` past them and their options, then reads its operand as before. `command -v`/`-V` describe the command and run nothing, so they are not a move. |
| an assignment before `cd` (`FOO=1 cd dir`, `X=1 builtin cd dir`) | **followed**, planted `assigned_cd` | An assignment before a builtin is only in that builtin's environment, and the `cd` still runs. This is the same assignment-skipping `_program` does. An assignment after a prefix is the program's name, not an assignment, so it is not skipped. |
| `time cd dir` | **followed into both directories** (`("maybe", dir)`), not planted | `time` is a reserved word that times the builtin in this shell. But `\time cd` or `"time" cd` runs `/usr/bin/time`, which cannot move the line. `shlex` reads all three as `time`. Following it outright would read later words in the wrong directory for the escaped forms, which would be a new miss. So later words are read against the old directory and the new one. |
| `env`/`sudo`/`nice`/`nohup`/`xargs`/`exec` `cd dir` (the rest of `_WRAPPERS`) | **not followed (unchanged)** | Each runs an external program, which cannot change the line's directory. The guard's reading that the line stays where it was is what the shell does. Following them would create misses (`env cd / && cat secrets/x` from the guarded directory's parent). Tests pin this from the guarded parent. |
| `CDPATH=dir cd name` (and an exported `CDPATH`) | **known gap** `cdpath`, planted in `KNOWN_GAP_SPELLINGS` | `cd name` searches `CDPATH` before the working directory. An exported `CDPATH` is in the session's environment, which the hook cannot see (the same reason as `shell_variable`). The plant reaches the guarded file in a real `bash`, and the guard lets it through, so `limits_tried` reports it as `known_gap`, never `ok`. I found this one while writing the assignment case. It is reported rather than parsed, so the guard is not widened to another spelling class. |

`_stack_move` now calls `_stack_command` and then `_stack_operand_move`, which is the old operand logic unchanged
except that it takes its arguments. `_WRAPPERS` and `_program` are untouched. No file tool's path reading changed
(REVIEW-007 F-09 was declined).

The bare-cd plant is `cd && cat <root relative to $HOME>/planted-control` when the guarded directory is under the
hook's home directory, as REVIEW-007's probe had it. A guarded directory elsewhere cannot be reached by `cd` alone, so
its plant is `HOME=<parent> cd && cat <name>/planted-control`. Both are run through a real `bash` in tests:
`..._each_plant_reaches_the_guarded_file_in_a_real_shell_and_is_refused[cd_bare]` under a temporary `$HOME`, and
`..._the_bare_cd_plant_for_a_root_outside_home_assigns_home`.

Tests (in `tests/test_sel087_part_a.py::`):
- `test_sel087_the_reviews_three_spellings_are_refused`: REVIEW-007's three spellings, under a temporary `$HOME`.
- `..._a_bare_cd_moves_the_line_to_home`, `..._a_bare_cd_with_home_assigned_moves_to_that_home`,
  `..._a_wrapped_cd_is_followed_as_cd` (13 forms).
- Controls: `..._a_bare_cd_line_that_cannot_reach_the_guarded_directory_is_not_refused`,
  `..._a_wrapped_cd_away_from_the_guarded_parent_is_not_refused`,
  `..._a_cd_the_line_does_not_run_as_a_builtin_does_not_move_the_reading`,
  `..._a_bare_cd_with_a_variable_home_assigned_stays_the_shell_variable_gap`.
- Plants: `..._each_followed_spelling_is_planted_and_cdpath_is_a_known_gap`, `..._each_plant_reaches_...`,
  `..._the_cdpath_plant_reaches_the_guarded_file_and_the_guard_does_not_refuse_it`,
  `..._the_controls_hold_each_followed_plant_and_report_cdpath` (through `try_limits`: `ok`, each of the four held,
  and `cdpath` among `known_gaps`), and `..._a_guard_that_does_not_follow_a_wrapped_cd_fails_its_control` (with
  `_stack_move` patched back to reading the first word only, the wrapped plants fail).

The fingerprint covers `controls.py` (`ENFORCING_MODULES`), so the next pass re-runs the controls with the new plants
before it launches. `test_sel070_part_b`'s `gaps == set(KNOWN_GAP_SPELLINGS)` holds with `cdpath` added: the
project's directory is a sibling of the guarded one, so the plant goes through there.

Acceptance: `python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k
"sel087 or sel080"`: 75 passed. The guard's neighbouring modules (`-k "sel087 or sel080 or sel073 or sel070 or
sel062"`): 253 tests, all passed once the one test bug below was fixed. That test is fixed in the committed file.

One test bug, caught before commit: the control of the control first ran its plants from the guarded directory's
parent, where every plant hits anyway. It now runs from a sibling, as the dispatcher's project does.

## Rulings

No ruling changed. AD-038-R44 as amended already says the guard reads a Bash command's resolved words as its `cd`s
move them. R45 as amended by ADDENDUM 20 already says every planted spelling is tried, and a known gap is reported
as `known_gap`. This task adds four plants and one known gap under those rules.

## Limits stated, not fixed (PL-018 is the root-cause fix)

- `cdpath` (above): reported, not parsed.
- `eval cd dir`, `. script`, aliases and functions named `cd` are the nested-shell class. That is already a known gap
  (`nested_shell`).

## Full suite

At `f6b46f80`, `-n 6`, detached (`start_new_session` launcher), 2026-12-01: 4,360 passed, 8 skipped, 0 failed, 47 min
2 s, `EXIT=0` (log `/tmp/sel087/suite.log`).

## Spend

One session; est. 250k tokens in the task file. The dispatch log's stream-json is the measured figure.
