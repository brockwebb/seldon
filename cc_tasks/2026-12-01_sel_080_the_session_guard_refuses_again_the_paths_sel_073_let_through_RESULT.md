# RESULT: SEL-080, the session guard refuses again the paths SEL-073 let through

**Task:** `cc_tasks/2026-12-01_sel_080_the_session_guard_refuses_again_the_paths_sel_073_let_through.md` (`08adff65`).
**Branch:** `worktree-eventual-splashing-gray`, base `3fb3464`. Not merged or completed here: the dispatcher merges on
green and completes.
**Addenda:** none exist (`*sel_080*ADDENDUM*.md` matched nothing).
**Findings:** REVIEW-005 F-01 (Issue `50731c95`) and F-02 (Issue `1d60e493`). Each is now `disposition: fixed`, with
`REMEDIATED_BY 08adff65` and its tests as `VERIFIED_BY`. No `CHANGES` link: no ruling changed (see "Rulings").

**Commits:**
- `2ea85d4`: red tests, `tests/test_sel080_part_a.py`. 23 of 30 failed on the base `controls.py` (run in this tree
  before the fix). The 7 that passed are controls: a Bash `$` word stays the `shell_variable` gap, a file tool's `$`
  is not expanded with the hook's environment, three lines that cannot reach the guarded directory, and SEL-073's
  cd forms are still followed.
- `e445c98`: the fix in `seldon/core/controls.py`.
- Last commit: this RESULT and the Issue-trace events (`seldon_events.jsonl`).

Recall used: none. The hits were the SEL-073 RESULT and REVIEW-005/REVIEW-003 records (the task already names them; I
read SEL-073's tests and the REVIEW-005 findings table), AD-038-R44/R45 (named by the task), and term-overlap hits
(SEL-054, AD-025, AD-027). None changed my approach.

## Part A

All in `seldon/core/controls.py`. Tests in `tests/test_sel080_part_a.py::`.

| Finding | Fix | Tests |
|---|---|---|
| F-01 | New `_resolve_literal`: `~` expanded, every `$` kept as a character, then resolved against `cwd`. `refusal` resolves each `_PATH_KEYS` value through it, and so does `own_task_refusal` (the same file-tool argument; `Write <root>/cc_tasks/$/../t.md` is the task file). `_expand`'s `$` rule is unchanged and now applies to Bash words only. | `test_sel080_a_file_tools_path_holding_a_dollar_under_a_guarded_root_is_refused` (Read `$x.md`, Edit `$/../x.md`, Write `${HOME}x`, Grep `path` `$x`, Read `$(id)`); `..._a_relative_file_tool_path_holding_a_dollar_is_resolved_against_cwd`; `..._a_file_tools_tilde_is_still_expanded`; `..._the_own_task_guard_reads_a_dollar_path_literally`; controls `..._a_file_tools_dollar_is_not_expanded_with_the_hooks_environment`, `..._bash_words_holding_a_dollar_stay_the_known_gap` |
| F-02 | `simple_commands` is split into `_split_commands` (the old tokeniser, unchanged) and a reading that keeps every directory the line can be in. `_stack_move` classifies each `cd`/`pushd`/`popd`: `pushd -n dir` pushes without moving (the dir is recorded as reachable, since a later `popd` goes there); `popd -n` stays; `popd`, `pushd +N`/`-N`, a bare `pushd` and `cd -` are `unknown`, after which every later command is read against each directory the line has been in or pushed (the starting one included) until a followed `cd`/`pushd` makes it known again. The four are planted: `pushd_no_change`, `popd`, `pushd_rotation`, `cd_back` in `PLANTED_SPELLINGS`, so `limits_tried` tries them. | `test_sel080_a_stack_builtin_does_not_leave_the_parser_at_the_last_pushed_directory` (REVIEW-005's three spellings, `pushd -0`, bare `pushd`, `cd -`, `cd -P -`, a mixed line); `..._a_directory_only_pushed_without_a_change_is_one_the_line_can_reach`; `..._each_stack_plant_reaches_the_guarded_file_in_a_real_shell_and_is_refused` (each plant run by `bash` prints the planted file, so the plant is a real reach); `..._the_controls_hold_every_stack_plant` (through `try_limits`, `ok` and each held); controls `..._a_line_that_cannot_reach_the_guarded_directory_is_not_refused` (`pushd -n` to the guarded dir alone was a false refusal at the base), `..._the_sel073_cd_forms_are_still_followed` |

The fingerprint covers `controls.py` (`ENFORCING_MODULES`), so the next pass re-runs the controls with the four new
plants before it launches.

Acceptance: `python -m dotenv run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel080"`:
30 passed. The guard's neighbouring modules (`test_sel054_identity_and_controls`, `test_sel062_part_a/b`,
`test_sel070_part_a/b`, `test_sel073_part_a`): 192 passed.

## Rulings

No ruling changed. AD-038-R44 (as amended by ADDENDUM 17 and 20) already says the guard reads a file tool's path
argument and a Bash command's resolved words; SEL-073 narrowed the first by applying a Bash-word rule to it, and this
restores it. R45 already says every limit is tried by a plant; the four stack forms are now planted.

## Limits stated, not fixed (the task forbids extending the parser; PL-018 is the root-cause fix)

- A `popd` or `cd -` at the head of a line (or a `popd` past what the line pushed) reaches the session shell's own
  stack or `$OLDPWD`, which the hook cannot see. The reading falls back to the directories the line itself visited.
  Stated in `simple_commands`' docstring.
- A bare `cd` (to `$HOME`) is not followed, before or after SEL-073; REVIEW-005 did not report it and it is not a
  regression, so it is left as it was. A finding for the next review or for PL-018, not filed here as a new spelling.
- `cd a b` (too many arguments, no change in bash) is read as a move to `a`, as it was before.
- A pre-existing 121-column line at `controls.py` `_hit`'s docstring is untouched (not in this diff; REVIEW-005 F-09
  is SEL-081's).

## Full suite

At `e445c98`, `-n 6`, detached (`start_new_session` launcher), 2026-12-01: 4,253 passed, 8 skipped, 0 failed, 17 min
33 s, `EXIT=0` (log `/tmp/sel080/suite.log`).

## Spend

One session; est. 400k tokens in the task file. The dispatch log's stream-json is the measured figure.
