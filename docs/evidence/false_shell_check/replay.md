# SEL-278: the new reading over every recorded check row

Made by `replay.py` (read only) on 2026-12-23; its output is `replay_output.txt`. It reads both event stores of every
repository beside seldon and runs the changed functions on each `stop_gate`, `dispatch_regated` and first-article row.

**Predicted before the run:** no passing row changes; six `sh -c` rows need a look; three of them change (CTAI-137,
FAC-55R, SQ-170) and three do not.
**Found:** as predicted, plus one plain row whose wording changes and whose outcome does not.

## Counts

| Rows | Form | Recorded | Same | Different |
|---|---|---|---|---|
| Stop gate | plain | pass | 3,892 | 0 |
| Stop gate | `sh -c` | pass | 464 | 0 |
| Stop gate | plain | fail | 134 | 0 |
| Stop gate | plain | unrunnable | 50 | 1, wording only |
| Stop gate | `sh -c` | unrunnable | 3 | 3 |
| Regate | plain | pass / fail / unrunnable | 110 / 109 / 33 | 0 |
| Regate | `sh -c` | pass | 27 | 0 |

No first-article row was found in any store.

## The six `sh -c` rows

| Task | Store line | Exit | Files the script names now | Was the file there? | Before | Now |
|---|---|---|---|---|---|---|
| critical-thinking-ai CTAI-137 | 6305 | 1 | `docs/evidence/ctai134/entries.csv` | yes: added 2026-12-22 (`67649e3d`), five matching rows at the merge commit `9e89acc8` | unrunnable | **fail** |
| factory FAC-55R | 3617 | 1 | `scripts/needs_check.py` | yes: added 2026-11-26 (`526d5610`), two days before | unrunnable | **fail** |
| squiddy SQ-170 | 13075 | none, stopped (`limit_hang`) | none: the script has a glob | not needed: the limit's stop stands | unrunnable | **fail** |
| critical-thinking-ai CTAI-102 | 5242 | 2 | `docs/evidence/ctai100/spot_check.md` | no: grep said so | unrunnable | unrunnable, naming the file |
| seldon task `8315cc7a` | 14034, 14035 | 4 | three test files | no: pytest named `tests/test_sel041_gate_plan.py` as not found | unrunnable | unrunnable, naming the files that were absent |

CTAI-137 and SQ-170 had `pass` as their gate's verdict, and would now have been held. FAC-55R's round was already
blocked by another check.

## The one plain row

factory line 15965, task `fcc02d04`: `! grep -q 'str(SCRIPTS / "hive.yaml")' tests/test_hive.py`, exit 127 because `!`
is not a program (SEL-167 refuses that form now). Its `missing` was the quoted pattern, which has spaces and is no
longer read as a file. It stays `unrunnable` by its exit.

## How the scripts are read

Of 329 distinct `sh -c` scripts in the record, 166 are split into commands. The other 163 are not, so their exit decides
if they do not pass: 149 hold a glob (two of those a command substitution as well), 9 a command substitution, 3 a
parameter expansion and 2 a tilde.

## What cannot be known today

- **A row does not say which files were there.** For the six rows above it was settled from the tail and from git
  history. git history shows committed files, not a file that lay uncommitted in the tree at that moment. FAC-55R's file
  is on factory's main from two days before; that its worktree still held it is inferred.
- **Which of the three files in `8315cc7a`'s rows were absent.** pytest names only the first.
- **Whether any passing row was right.** A check that passes is not read for files at all, before or after. In
  particular `! grep -q x <absent file>` passes, because grep's error is negated too.
