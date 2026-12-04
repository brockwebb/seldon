# RESULT: SEL-110, registration refuses a check that holds shell syntax, since a check runs without a shell

**Task:** SEL-110 (`a11a308e`). **Answers:** seldon:2026-11-30_filing_from_factory_a_check_that_names_an_environment_variable_never_runs
(filing `8f17ed37`, with its ADDENDA 01 and 02).
**Branch:** `worktree-zesty-booping-garden`, based on main at `4ee5d428`. **Commits:** `1a462158` (Part A) and this
RESULT. **Addenda:** none (`ls cc_tasks/ | grep SEL-110` lists the base task only).

Recall used: seldon:AD-037-R24, seldon:2026-11-29_SEL-065_seven_open_filings_about_the_dispatchers_launches_merges_and_stations_are_answered_RESULT, seldon:AD-038-R5

- AD-037-R24 and SEL-065's RESULT gave the form: the refusal sits beside `parts_section_missing` in
  `parts_registration_refusal`, under the same `qc.parts_baseline` exemption, and the rule is recorded as a register
  event on R24.
- AD-038-R5 (a premise runs by exec) is why the premise side is refused before anything runs.
- AD-034-R26, REVIEW-003, SEL-072, SEL-087 and SEL-101 did not change the approach beyond what the task already said.

Spend: est. 0.6M tokens (the task file's estimate); the session's actual was not recorded, because the network cut
the session off before this RESULT was written (filled by SEL-129).

## What was built (Part A)

- **One reader, `stations.shell_syntax(command)`.** It scans the command the way POSIX token recognition does
  (Shell Command Language §2.3) and keeps each character's quoting. It returns `[{word, kind}]` for three things:
  - an unquoted operator, made of `& | ; < > ( )` (§2.3, §2.10);
  - a `$NAME`, `${...}`, `$(...)`, special parameter or backtick, unquoted or inside double quotes (§2.6.2, §2.6.3);
  - an unquoted `*` or `?`, or a `[` closed by a later unquoted `]` in the same word (§2.13).
  A quoted character is never named.
- **`file_checks(text)`** returns every `check:` a file carries: each Part's (`part_criteria`), plus the Acceptance and
  bare marked lines anywhere in the file (`unowned_checks`'s reading).
- **`check_shell_refusal(commands)`** writes the `check_needs_shell` refusal. It names each offending check and its
  words with their kind, says checks run by exec with no shell (`stations.check_argv`), and names the two forms that
  run: one check per command, or `sh -c "..."` with the whole command quoted.
- **Where it runs.**
  - Checks: `parts_registration_refusal`, after `parts_section_refusal`. A baseline file stays exempt.
  - Premises: `premises_registration_refusal`, over every `premise: ... | check:` (`at: launch` too), before any
    premise runs.
- **Registration only.** `dispatch.static_checks` takes `registration=False` by default. Only
  `cc.registration_static_refusal` passes `True`, so the dispatcher's `evaluate` never re-reads a registered task for
  this refusal. That follows the task's "do not re-read any registered task" and AD-038-R48. Without the flag, every
  registered task on the scan's list would have been held at its next pass. At registration the failure carries its
  own code, `check_needs_shell`, not `parts_undeclared`.
- **`ooda._SHELL_SYNTAX_RE` is gone.** `ooda._needs_shell` calls `stations.shell_syntax`, so premises and checks share
  one reader.
  - `check_needs_shell` joins `MECHANICAL_CODES`.
  - The new `ooda.wrap_shell_premises` applies AD-038-R18's sh_c rule to every shell premise, true or false. A
    premise with shell syntax is now refused before it runs, so it no longer reaches `premise_false`, which is where
    R18 used to catch it. R18's own text ("a premise check using shell syntax not under sh -c is wrapped in sh -c")
    is not conditioned on falsity.
- **Not changed:** `check_argv` and how any check or premise runs. Nothing is expanded.

### Departures from the task text, with reasons

1. **Not `shlex.shlex(posix=True, punctuation_chars=True)`.** The reader is a hand scanner of §2.3. In POSIX mode
   shlex drops the quotes it reads, so a quoted `*` and an unquoted one become the same token. Its non-POSIX mode
   splits a word that mixes quoted and unquoted parts (`a"b c"d`). The task itself said plain `shlex.split` cannot tell
   quoted from unquoted.
2. **The `-c` script of a shell is never named.** The shells are `sh`, `bash`, `dash`, `zsh` and `ksh`
   (`_SHELL_PROGRAMS`), with an option cluster holding `c`.
   - Read literally, "a `$NAME` ... inside double quotes" would refuse `sh -c "test $(grep -c x f) -le 2"`. That check
     works: `check_argv`'s `shlex.split` expands nothing, so `sh` receives `$(...)` and expands it as the author meant.
   - It is also the form the refusal tells authors to use.
   - The first scan, without this rule, refused 7 more files (25, not 18), each because of a working `sh -c` check
     (SEL-047's, SEL-061's and others).
   - The task's own accepted case, `sh -c "ls dir/prefix_*.json && true"`, is the same principle.
3. **`(` and `)` are named as operators.** §2.3 lists them as operators, and they are in shlex's own
   `punctuation_chars` set. The task's list did not include them.
4. **A lone `[` is not a pattern** (§2.13.1: an unclosed bracket is literal). `[ -f x ]` runs by exec, because `/bin/[`
   exists, and it is accepted.

Known gaps, not named by the reader (outside the task's list): tilde expansion (§2.6.1, `ls ~/x`), assignment prefixes
(`FOO=1 cmd`), an unquoted `#` comment and the `!` reserved word on its own. `! grep a f` passes `!` to exec as a
program name. Each fails the same way: it is unrunnable or literal. None was in the six lost sessions.

## Tests

`tests/test_sel110_check_shell_syntax.py`, 42 tests (parametrized), written first. The red run: 36 failed and 1 passed before any
code (`AttributeError: shell_syntax`, etc.). Two script-word cases were added after the scan, and they were red
(2 failed) before the `-c` rule.

- Refused: every case the task listed, plus `$(...)`, a backtick, `sh -c "a" && b` and `echo -c "$HOME"` (not a shell).
- Accepted: every case the task listed, plus `ls a\*b`, `[ -f x ]`, `grep -c "^end$" f`, three `sh -c` and `bash -lc`
  script forms, and every `check:` line in this task file.
- Registration's Parts refusal, with its text and the baseline exemption. The premise refusal is checked before
  anything runs (`run=_never`).
- `registration_static_refusal` refuses, and `static_checks` called as the dispatcher calls it does not.
- `ooda` has no `_SHELL_SYNTAX_RE`. An R18 retry from `check_needs_shell` wraps the premise in `sh -c` and registers.

Acceptance:
- `check: pytest tests/test_sel110_check_shell_syntax.py -q`: 42 passed.
- `check: grep -q check_needs_shell seldon/core/stations.py`: exit 0.

Full suite (`python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -n 6`): `4966 passed, 8 skipped in 1775.11s (0:29:35)`, exit 0
(`/tmp/sel110_suite.log`, `/tmp/sel110_suite.exit`). It ran on SEL-110's tree at `1a462158`, before SEL-122 rebased
that commit onto main (`77cef92d`, now `8a7a6b79`), and finished after the network cut the session off. It was not
re-run by SEL-122; the merge gate re-runs the suite on the rebased tree.

## The scan: registered tasks the reader would have refused (read-only)

`docs/evidence/sel110/scan_registered_checks.py` reads every tracked base task file in `cc_tasks/` (not `_RESULT`,
`_SUBRESULT` or `_ADDENDUM`) as registration now would. Its output is `docs/evidence/sel110/registered_scan.json`.
Nothing was refused or re-read by the system.

- **18 of 294** base task files would have been refused. None is in `qc.parts_baseline`.
  - 17 carry Part checks (28 checks), and 3 carry premises (3 premises); two carry both.
  - The words named: 19 parameter expansions, 14 operators, 2 patterns.
- **8 files, SEL-062 to SEL-077** (SEL-062, 063, 070, 071, 072, 073, 076, 077), carry the filing's own defect:
  `python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- ...`, 17 checks.
- **The other 10** (SEL-006 twice, FRICTION-002, MCP-001, SEC-001, DISP-001, DISP-001R, DISP-002, STD-001, STD-001R)
  have pipes, `! ... | grep`, `ls ..._*.md | grep` or `"$HOME/..."`. Under exec each is unrunnable or tests something
  other than what it says.

## Decision register

A `decision amend` event on **seldon:AD-037-R24** (pending:
`docs/decisions/register/pending/00001_f49d48466dbf1977_seldon-ad-037-r24_amend.yaml`; the merge numbers it).

- Clause: "is refused at registration (`parts_section_missing`)".
- Text: states the `check_needs_shell` refusal, the reader's three classes with their POSIX sections, the quoted-word
  and `-c` script exemptions, and that the refusal is registration's only.
- It records the ruling's choice of refusal over expansion, with the reason: an allowlist would give a check a second
  meaning beside its argv, which REVIEW-003 F-01 and SEL-072 removed from merge evidence.
- Prior art in its reason: POSIX.1-2017 Shell Command Language §2.2, §2.3, §2.6.2, §2.6.3, §2.10 and §2.13; the Python
  `shlex` documentation; poka-yoke (Shingo 1986); and fail-safe defaults (Saltzer and Schroeder 1975, AD-034-R26).
- The consumers now include this task, its test and `seldon/core/stations.py`.
- `seldon decision check`: register clean.
- No design addendum was written. Touches names `docs/decisions/` only, and an AD-037 addendum would change AD-037's
  family bytes (AD-036-R40), reopening its prior-art verdict for every task AD-037 governs.

## Not done, by the task's instruction

No variable, glob or operator is expanded. No registered task is re-read, and how a check runs is unchanged. No
`for_operator` item was written.
