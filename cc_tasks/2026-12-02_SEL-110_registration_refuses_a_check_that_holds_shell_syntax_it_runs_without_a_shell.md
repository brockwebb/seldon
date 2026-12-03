# SEL-110: registration refuses a check that holds shell syntax, since a check runs without a shell

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-02. **Authored by:** SEL-105 (seldon's rulings on seven waiting filings), ruling on filing `8f17ed37` and its two addenda.
**Answers:** seldon:2026-11-30_filing_from_factory_a_check_that_names_an_environment_variable_never_runs
**Filing answered:** `8f17ed37`, `cc_tasks/2026-11-30_filing_from_factory_a_check_that_names_an_environment_variable_never_runs.md`, with its `_ADDENDUM_01_a_bare_shell_list_operator_is_the_same_defect.md` and `_ADDENDUM_02_a_glob_is_never_expanded.md`.
**Governing:** AD-037-R24 (SEL-065: a check nobody can run is refused at registration, where its author can still fix it); AD-034-R26 fail-safe defaults; AD-038-R5 (a premise runs by exec, with no shell). The ruling, from SEL-105 (`docs/evidence/sel105/rulings.md`): **refuse at registration; do not expand.** Expanding an allowlist of variables would give a check a second meaning beside its argv, which REVIEW-003 F-01 and SEL-072 removed from merge evidence (merge evidence is judged on the argv the runner executes); the refusal adds no meaning and stops the defect where it is written (poka-yoke, Shingo 1986).
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.6M tokens. Basis: measured with `stations.session_tokens` on seldon's dispatch logs: SEL-065, which added the sibling refusal `parts_section_missing`, spent 0.33M in its main session; SEL-087 (a guard-parser change with planted cases) 0.12M; SEL-101 0.52M. This is one detector, its registration call, its premise-side reuse and its tests.
**Parts:** A 1.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/stations.py, seldon/core/ooda.py, tests/test_sel110_check_shell_syntax.py, docs/decisions/

## Why

Six sessions were lost to `check:` lines whose meaning needed a shell: four with `-f "$SELDON_PRIMARY_CHECKOUT/.env"`
(SEL-062, SEL-063, SEL-070, SEL-071), one with `test ! -e a && test ! -e b` (critical-thinking-ai CTAI-043R) and one
with `ls .../prefix_*.json` (factory FAC-78). `stations.check_argv` splits a check with `shlex.split` and execs it,
so none of them could ever pass, and registration accepted every one. The spec cannot be corrected after
registration (AD-038-R48), so each cost a new task.

## Part A: one detector, run at registration on every check and premise

1. Write the test first (`tests/test_sel110_check_shell_syntax.py`) and see it fail. Its planted cases, from the
   filing and its addenda:
   - refused: `python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- pytest`, `ls ${HOME}/x`,
     `test ! -e a && test ! -e b`, `a || b`, `a ; b`, `a | b`, `a &`, `a > out`, `a >> out`, `a < in`, `a 2>&1`,
     `ls dir/prefix_*.json`, `ls a?.txt`, `ls [ab].txt`, and the no-space forms `a&&b`, `a>out`;
   - accepted: `grep -q "a|b" f`, `grep -q 'a*b' f`, `find . -name "*.json"`, `sh -c "ls dir/prefix_*.json && true"`,
     `grep -q '$HOME' f` (single quotes: a literal dollar), `pytest tests/ -q -k "x and part_a"`,
     `test -f docs/evidence/sel105/rulings.md`, and every `check:` line in this file.
2. Write the detector in `seldon/core/stations.py` beside `parts_section_refusal`: it reads the command as POSIX
   shell tokens with their quoting (Python's `shlex.shlex(command, posix=True, punctuation_chars=True)` splits
   unquoted operators into their own tokens; a quoted word must be told apart from an unquoted one, which plain
   `shlex.split` cannot do). It names, for a check: an unquoted control or redirection operator (POSIX Shell Command
   Language §2.3 and §2.10: `&&`, `||`, `;`, `|`, `&`, `>`, `>>`, `<`, `>&`, `2>&1`); a `$NAME`, `${...}` or `$(...)`
   that is unquoted or inside double quotes (§2.6.2 parameter expansion; single quotes make it literal); and an
   unquoted `*`, `?` or `[` in a word (§2.13 pattern matching). A quoted word is one argv word for its program and is
   never named. Replace `ooda._SHELL_SYNTAX_RE` with a call to it, so a premise and a check are read by one reader.
3. Call it from `parts_registration_refusal` (after `parts_section_refusal`) over every `check:` command the file
   carries (`part_criteria` over each Part, plus the Acceptance and bare lines `unowned_checks` reads) and from the
   premise reader at registration over every `premise: ... | check:` command. The refusal code is
   `check_needs_shell`. Its text names each offending check and the word in it, says checks run by exec with no
   shell (`stations.check_argv`), and names the two forms that run: one check per command, or `sh -c "..."` with the
   whole command quoted. A file in `qc.parts_baseline` stays exempt as `parts_section_refusal` is.
4. Record the rule in the decision register as an amendment anchored at AD-037-R24, naming POSIX §2.3, §2.6.2,
   §2.10 and §2.13 and the shlex documentation as its prior art, and naming this ruling's choice of a refusal over
   expansion with its reason. Count, and write into the RESULT, how many registered task files in seldon's
   `cc_tasks/` the new reader would have refused (a read-only scan; refuse nothing already registered).

Acceptance:
- `check: pytest tests/test_sel110_check_shell_syntax.py -q` passes.
- `check: grep -q check_needs_shell seldon/core/stations.py` passes.

## What NOT to do

- Do not expand variables, globs or operators in `check_argv`; a check keeps its one meaning, its argv.
- Do not change how a check runs, and do not re-read any registered task: the refusal is at registration only.
- Do not refuse a quoted word for what it contains.
- Write no `for_operator` item.
