# RESULT: SEL-146, a check that needs a shell is refused in every project, and the reader names a tilde, a comment and a leading assignment

**Task:** SEL-146 (`9376c2ee`). **Found in:** REVIEW-013 F-02 (major) and F-03 (minor); F-06's citation fix.
**Branch:** `worktree-cheerful-popping-pizza`, based on main at `fd61eb7f`. **Commits:** `74dae23e` (Part A) and this
RESULT. **Addenda:** none (`ls cc_tasks/ | grep SEL-146` listed the base task only).

Recall used: seldon:2026-12-02_SEL-110_registration_refuses_a_check_that_holds_shell_syntax_it_runs_without_a_shell_RESULT, seldon:AD-037-R24, seldon:AD-038-R48

- SEL-110's RESULT gave the reader's design (hand §2.3 scanner keeping quoting, the `-c` script exemption) that the
  three new forms extend, and its read-only scan script, which the open-task scan here follows.
- AD-037-R24 (as amended by record 00510) is the rule amended again; AD-038-R48 is why the check stays
  registration-only (`registration=True` from `cc.registration_static_refusal` alone).
- DIAG-002, SEL-105 (refusal over expansion, already the task's "may not"), SEL-065 and AD-037-R26 did not change the
  approach. AD-037-R26 was read to confirm that only SEL-110's citations of it are wrong: SEL-114's citations
  (`cli.py`, `commands/dispatch.py`, `dispatch_worktree.py`, `release.py`) are the release repin rule and were left.

Spend: est. 200k tokens (the task file's estimate); the session's actual is not visible to it.

## What was built (Part A)

- **F-02: one refusal for every project's checks.** `stations.checks_registration_refusal(text)` =
  `check_shell_refusal(file_checks(text))`, its own registration-only static check. `dispatch.static_checks` calls it
  under `registration` only, outside the Parts block, so it runs whether or not the project names
  `qc.parts_baseline`, and even without `project_dir`. `parts_registration_refusal` no longer carries the shell
  check, and its `registration` parameter is gone (its only caller was `static_checks`). A filing still returns
  before it (AD-036-R17), and `evaluate` (`registration=False`) never refuses a registered task for it (AD-038-R48).
  It sits in `static_checks`, not beside `premises_registration_refusal` in `cc.register_task_file`. Reason:
  registration already reports every static failure in one turn (SEL-010), and SEL-110's
  `registration_static_refusal` test pins the code there. The premise side was already ungated
  (`premises_registration_refusal`, unchanged).
- **F-03: three more forms in `stations.shell_syntax`.** The reader now records whether each character of a word
  was quoted or escaped, and names:
  - `tilde`: a word that begins with an unquoted `~` (§2.6.1): `test -f ~/x`, `ls ~`;
  - `comment`: an unquoted `#` that begins a word, named together with the rest of its line (§2.3 rule 9):
    `pytest tests/ # slow`. A `#` after an operator (`a;#x`) also begins a word;
  - `assignment`: a word whose unquoted characters before an unquoted `=` form a name (§2.10.2 rule 7). It is named
    while every earlier word of the same command is also an assignment (§2.9.1): `FOO=1 pytest`, and `a && FOO=1 b`
    after the operator.

  These are not named: `"~"`, `'~/x'`, `\~/x`, `a~b`, `'#'`, `"#x"`, `\#`, `a#b`, `x=1` as a later argument,
  `env PYTHONPATH=. python ...`, `"FOO"=1`, `1X=2`, `=1`, and anything inside a `sh -c` script.
- **F-06:** the SEL-110 comments that cited AD-037-R26 (`stations.py`, `ooda.py`, `dispatch.py`) now cite
  AD-037-R24, and so does the refusal text.
- **AD-037-R24 amended** with `seldon decision amend` (`--decided-by cc:9376c2ee`), clause "The refusal is
  registration's only". The amendment says the refusal holds in every project, the baseline exempts only on the Parts
  side, and it lists the three forms. Consumers now include `seldon/core/dispatch.py`, this task file and its test.
  The pending record is `docs/decisions/register/pending/00001_f651fc2b9f69c971_seldon-ad-037-r24_amend.yaml`; the
  merge numbers it.
- **Issues traced:** F-02 (`cd26f79c`) and F-03 (`8d581564`) each have two `VERIFIED_BY` links to tests in
  `tests/test_sel146_check_shell_every_project.py` and `CHANGES seldon:AD-037-R24`. `REMEDIATED_BY` SEL-146 was
  already in place. The dispatcher's completion closes them.

### Outside Touches

`tests/test_sel110_check_shell_syntax.py::test_registration_refuses_a_part_check_that_needs_a_shell` pinned the
refusal's old place: it expected `parts_registration_refusal` to return `check_needs_shell`. Moving the check, which is
what this task asks for, broke that test. It now asserts the refusal through `checks_registration_refusal`, and still
asserts that the Parts gate passes the cleaned file. `docs/evidence/sel146/` (the scan script and its output) is new
evidence.

## The count (step 2, read only)

`docs/evidence/sel146/scan_open_checks.py` read each project's open ResearchTasks from its own graph, using the
default set of `seldon task list`. It then read each base task file's `check:` lines. Output:
`docs/evidence/sel146/open_scan.json`.

| project | names `qc.parts_baseline` | open tasks | open base files read | refused by the wider rule | of them newly refused |
|---|---|---|---|---|---|
| seldon | yes | 55 (14 with no source file) | 41 | 0 | 0 |
| factory | yes (`docs/evidence/fac279/parts_baseline.txt`) | 7 | 7 | 0 | 0 |
| squiddy | yes | 37 (12 with no source file) | 25 | 0 | 0 |

No open premise uses one of the three new forms either.

**Total: 0 open task files.** Factory now names a baseline (FAC-279), which it did not when REVIEW-013 read it. So
the F-02 gap no longer touches factory's current files. It still applies to any project without a `qc:` block.

As a sanity check, the same reader was run over every tracked base task file, closed ones included:

| project | base files | files with a hit | hits by kind |
|---|---|---|---|
| seldon | 351 | 17 | all SEL-110 kinds (operator 12, expansion 18, pattern 2) |
| factory | 661 | 3 | pattern 2, command substitution 1 |
| squiddy | 413 | 0 | none |

No file anywhere uses a tilde, a comment or a leading assignment in a check. None of these files is re-read
(AD-038-R48).

## Tests

- Red first, on main's code (`fd61eb7f`): `tests/test_sel146_check_shell_every_project.py` gave 12 failed, 22 passed.
  The failures:
  - `no_qc` and `qc_without_baseline` registered the `&&` file;
  - `checks_registration_refusal` did not exist;
  - every tilde, comment and assignment case returned `[]`.

  The passing cases were the baseline project, the dispatcher's non-refusal, a baseline file's Parts exemption, and
  every not-named case.
- Green: `python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel146 or sel110"`
  gave 76 passed. The related Parts-gate files (`test_parts_gate_in_projects`, `test_dispatch_milestone`,
  `test_sel065_seven_filings`, `test_sel017_links_hook_parts`, `test_sel010r2_ooda_gate_and_adopt`) passed
  alongside them.
- pyflakes is clean on the changed files.
- Full suite on `74dae23e`, with credentials from the primary checkout's `.env` and `PYTHONPATH` set to the
  worktree, run as `pytest tests/ -q -p no:cacheprovider -n 6`: 5430 passed, 8 skipped, 0 failed, in 44 min 51 s
  (EXIT 0).
