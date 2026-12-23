# AD-038 ADDENDUM 30: a shell check's script is not a file name

**Date:** 2026-12-23. **Status:** Accepted. Decided in the task that builds it, SEL-278
(`cc_tasks/2026-12-23_SEL-278_filing_b28030e8_is_answered_a_sh_c_check_that_does_not_pass_is_a_failu.md`, filed by
factory OODA-537). The operator may override it afterwards.
**Answers:** factory filing `b28030e8`
(`cc_tasks/2026-12-23_filing_from_factory_a_sh_c_check_that_does_not_pass_is_read_as_a_missing_file_so_it_is_never_a_failure_and_its_task_merges.md`).
**Amends:** AD-038-R4 (Amendment 30.1). No new ruling.
**Code:** `seldon/core/stations.py` (`_script_commands`, `_file_words`, `_files_of`, `missing_file_reading`,
`read_missing_files`).
**Tests:** `tests/test_a_false_shell_check_is_a_failure.py`.
**Evidence:** `docs/evidence/false_shell_check/` (`red.txt`, `green.txt`, `replay.md`).

## 1. Why

R4 makes a check that names an absent file `unrunnable`, which does not fail the Stop gate. The code took any argument
holding a `/` for a file name. The script of `sh -c "<script>"` is one argument, so nearly every script was read as one
file that exists nowhere, and a false check of that form could not fail. Of 442 such rows factory read in nine event
stores, 436 passed, 6 were `unrunnable` and none failed. critical-thinking-ai CTAI-137 merged on 2026-12-23 with a
false acceptance check. Registration recommends this form (SEL-110, SEL-167).

## 2. Prior art

### External

- **POSIX Shell Command Language**, sections 2.3 (token recognition), 2.4 (reserved words), 2.7 (redirection) and 2.10
  (grammar), and the `sh` utility's `-c command_string` (named by the task, not held here, requires verification).
  *Followed:* the operand is a script, and a script is read as tokens, operators and simple commands.
- saved receipt: 93be4fd5e34652ae

  The graphs returned text that matches the words and is not about reading a shell script.

### Internal

- SEL-108: the check limit's category already reads a shell's `-c` word as a command of its own, and does not take a
  word with whitespace for a path. *Followed* on both.
- SEL-110's `shell_syntax`, which recognises tokens with their quoting. *Followed:* the same scan now also returns its
  tokens, so there is one reader of shell text.
- FRICTION-001 (AD-038-R4): an existence test's exit is its own reading. *Followed* inside a script.
- saved receipt: 8bab1f638c3240a8

## 3. The ruling, as amended

<a id="AD-038-R4-SEL-278"></a>Amendment 30.1, of AD-038-R4: A shell's `-c` operand is a script, not a file name. The files such a check names are the files its script's simple commands name, each read as a check without a shell is; a word with whitespace, a `NAME=value` word and `grep`'s pattern are not files, in either form, and a file the script writes by redirection is not one it is missing. When the script cannot be split with confidence (an expansion, a glob, a comment, a here-document, a compound command, a change of directory), or an existence test in it asks about an absent file, no file is known to be missing and the check's own exit decides. A check its limit stopped keeps the limit's failure, whatever files it names. The Stop gate, a first article and a regate read this through one function. A check that names a file truly absent stays `unrunnable`, a huddle and never a stop.

## 4. The choice where a script cannot be split

The two mistakes do not cost the same. A wrong `fail` holds the session, which reads the check's output and can correct
the work. A wrong `unrunnable` is a huddle, and the task merges. So doubt goes to the exit. 163 of the 329 distinct
scripts in the record are of this kind, most of them a glob such as `ls cc_tasks/*_RESULT.md`.

## 5. What this does not cover

- **A check that passes is not read.** `sh -c "! grep -q x <absent file>"` passes, because grep's error is negated too.
- **A file an earlier command in the script should have made**, other than by a redirection
  (`python gen.py --out a.txt && grep x a.txt`), reads as absent when the first command fails, as it does for the plain
  form `python gen.py --out a.txt`.
- **A file whose name has a space** is not read as a path, so a check on one that is absent is a `fail`.
- **A regate** merges nothing that did not pass, so there only the recorded reading changes.

## 6. What to watch

Stop-gate rows of a `sh -c` check whose `missing` holds the script itself: six before, none expected from a release that
carries this. `docs/evidence/false_shell_check/replay.py` lists them.
