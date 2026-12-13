# SEL-229 runs (task `a77e1280`), 2026-12-12

Served release: `SELDON_RELEASE=43d0899441dfb5fa1ea00b1cb6fc3dfc364e9969`, invoked as
`env PYTHONPATH=/Users/brock/.seldon/releases/current /opt/anaconda3/bin/python -P -m seldon ...`.

## Premise

`grep -q "lesson:" /Users/brock/.seldon/releases/current/seldon/domain/decision_register.yaml`: exit 0.

## Step 1a: the missing source

`git checkout worktree-vivid-finding-star -- docs/evidence/sel185_item1/sources.md`, then `shasum -a 256`:

```
7a957ce844239815b8b5e6eb0c2471313b01677f8ecdc83a39254ff76ce33eaa  docs/evidence/sel185_item1/sources.md
7522ecddaafd00d808046be20278ce7f92e6d001aadc0157d6d42c2b34b76d17  docs/evidence/sel185/demand.md
8ef291953120e22796f495912b25c897537de54181b9c9a274f685e5a23c54ef  cc_tasks/2026-12-02_SEL-110_registration_refuses_a_check_that_holds_shell_syntax_it_runs_without_a_shell_RESULT.md
```

All three match the digests the kept records carry (seed 3, seed 1, seed 2).

## Step 2: the three commands (written before running)

From `git show worktree-vivid-finding-star:docs/decisions/register/pending/00001_8ecc7fbb721e51cf_seldon-lesson-001_accept.yaml`:

```sh
env PYTHONPATH=/Users/brock/.seldon/releases/current /opt/anaconda3/bin/python -P -m seldon decision lesson --statement 'In a session launched in a git worktree, the Claude Code CLI'"'"'s worktree isolation refuses a Bash command it cannot verify stays inside the worktree, with the text '"'"'too complex to verify'"'"': a compound command naming git, a heredoc (even one whose body only mentions git), a '"'"'cd ... &&'"'"' chain, and a path outside the worktree in a chain. It refused 3,998 calls in 1,086 of 1,177 dispatched sessions from 2026-11-24 to 2026-12-07, and 77% of the sessions refused once were refused again. The forms that run: edit and create files with the Edit or Write tool; one plain git command per call; compound shell written to a /tmp script with the Write tool and run as one plain command.' --applies-to session --applies-to 'error:too complex to verify' --source docs/evidence/sel185/demand.md --lines 85-87 --reason 'SEL-185 demand.md: the most frequent known failure (73% of failed calls) re-occurs although its title is pushed at start; what no push carries is the workaround for the shape refused. SEL-223 seed 1 of SEL-185'"'"'s plan item 1; the auto-memory note '"'"'Worktree git guard shapes'"'"' says the same.' --receipt docs/evidence/sel185/demand.md:64-87 --receipt docs/evidence/sel185/guard_by_repo.txt --decided-by cc:a77e1280
```

From `git show worktree-vivid-finding-star:docs/decisions/register/pending/00002_54dec32a0ed2fac5_seldon-lesson-002_accept.yaml`:

```sh
env PYTHONPATH=/Users/brock/.seldon/releases/current /opt/anaconda3/bin/python -P -m seldon decision lesson --statement 'A check: line in a task file runs by exec with no shell (seldon.core.stations.check_argv): a $NAME, an operator (&&, |, >, ;) or an unquoted glob is passed through unexpanded, so registration refuses such a check as check_needs_shell (SEL-110), and a check registered before that refusal fails at the stop gate as check_unrunnable (for example missing_file for an unexpanded glob). The forms that run: one plain command per check, or sh -c with the whole command quoted.' --applies-to session --applies-to error:check_needs_shell --source cc_tasks/2026-12-02_SEL-110_registration_refuses_a_check_that_holds_shell_syntax_it_runs_without_a_shell_RESULT.md --lines 29-31 --reason 'SEL-110 answered factory'"'"'s filing 8f17ed37: a check runs without a shell; factory scripts/lessons.yaml disposition check_unrunnable:missing_file (quoted in docs/evidence/sel185_item1/sources.md lines 11-13). SEL-223 seed 2 of SEL-185'"'"'s plan item 1.' --receipt factory:scripts/lessons.yaml:356-358@9b4c1c85 --receipt docs/evidence/sel185_item1/sources.md:11-13 --decided-by cc:a77e1280
```

From `git show worktree-vivid-finding-star:docs/decisions/register/pending/00003_d6f7c07a709ede48_seldon-lesson-003_accept.yaml`:

```sh
env PYTHONPATH=/Users/brock/.seldon/releases/current /opt/anaconda3/bin/python -P -m seldon decision lesson --statement 'A dispatched session'"'"'s RESULT is cc_tasks/<the task file'"'"'s full stem>_RESULT.md, the stem as the file is named, not its short code; a RESULT written under a short name is not found, and the session is recorded session_failed:no_result (factory FAC-01 and FAC-02).' --applies-to session --source docs/evidence/sel185_item1/sources.md --lines 17-19 --reason 'factory scripts/lessons.yaml disposition session_failed:no_result: FAC-01 and FAC-02 wrote their RESULT under a short name (quoted in docs/evidence/sel185_item1/sources.md lines 17-19). SEL-223 seed 3 of SEL-185'"'"'s plan item 1.' --receipt factory:scripts/lessons.yaml:360-362@9b4c1c85 --decided-by cc:a77e1280
```

## Step 2: the runs

### 00001_8ecc7fbb721e51cf_seldon-lesson-001_accept.yaml

exit 0

```
wrote docs/decisions/register/pending/00001_84e67b013b8f360c_seldon-lesson-001_accept.yaml
```

### 00002_54dec32a0ed2fac5_seldon-lesson-002_accept.yaml

exit 0

```
wrote docs/decisions/register/pending/00002_2fdb74359dfe569a_seldon-lesson-002_accept.yaml
```

### 00003_d6f7c07a709ede48_seldon-lesson-003_accept.yaml

exit 0

```
wrote docs/decisions/register/pending/00003_0f2b77b8d02d335d_seldon-lesson-003_accept.yaml
```

## Step 3: `seldon decision check` (served release)

exit 0

```
register: clean
```

## Step 4 (as replaced by ADDENDUM 01): `seldon decision show` for each id

### `decision show seldon:LESSON-001`: exit 0

```
seldon:LESSON-001  [accepted]  lesson
  statement: In a session launched in a git worktree, the Claude Code CLI's worktree isolation refuses a Bash command it cannot verify stays inside the worktree, with the text 'too complex to verify': a compound command naming git, a heredoc (even one whose body only mentions git), a 'cd ... &&' chain, and a path outside the worktree in a chain. It refused 3,998 calls in 1,086 of 1,177 dispatched sessions from 2026-11-24 to 2026-12-07, and 77% of the sessions refused once were refused again. The forms that run: edit and create files with the Edit or Write tool; one plain git command per call; compound shell written to a /tmp script with the Write tool and run as one plain command.
  applies_to: session, error:too complex to verify
  source: docs/evidence/sel185/demand.md:85-87 (sha256 7522ecddaafd)
  rationale: docs/evidence/sel185/demand.md
  scope: seldon
  consumer: factory:scripts/context_manager.py
  decided_by: cc:a77e1280; operator_stated: False; date: 2026-12-12
  events: pending accept
```

### `decision show seldon:LESSON-002`: exit 0

```
seldon:LESSON-002  [accepted]  lesson
  statement: A check: line in a task file runs by exec with no shell (seldon.core.stations.check_argv): a $NAME, an operator (&&, |, >, ;) or an unquoted glob is passed through unexpanded, so registration refuses such a check as check_needs_shell (SEL-110), and a check registered before that refusal fails at the stop gate as check_unrunnable (for example missing_file for an unexpanded glob). The forms that run: one plain command per check, or sh -c with the whole command quoted.
  applies_to: session, error:check_needs_shell
  source: cc_tasks/2026-12-02_SEL-110_registration_refuses_a_check_that_holds_shell_syntax_it_runs_without_a_shell_RESULT.md:29-31 (sha256 8ef291953120)
  rationale: cc_tasks/2026-12-02_SEL-110_registration_refuses_a_check_that_holds_shell_syntax_it_runs_without_a_shell_RESULT.md
  scope: seldon
  consumer: factory:scripts/context_manager.py
  decided_by: cc:a77e1280; operator_stated: False; date: 2026-12-12
  events: pending accept
```

### `decision show seldon:LESSON-003`: exit 0

```
seldon:LESSON-003  [accepted]  lesson
  statement: A dispatched session's RESULT is cc_tasks/<the task file's full stem>_RESULT.md, the stem as the file is named, not its short code; a RESULT written under a short name is not found, and the session is recorded session_failed:no_result (factory FAC-01 and FAC-02).
  applies_to: session
  source: docs/evidence/sel185_item1/sources.md:17-19 (sha256 7a957ce84423)
  rationale: docs/evidence/sel185_item1/sources.md
  scope: seldon
  consumer: factory:scripts/context_manager.py
  decided_by: cc:a77e1280; operator_stated: False; date: 2026-12-12
  events: pending accept
```


## ADDENDUM 02 landing (2026-12-12/13, task branch `worktree-woolly-baking-plum`)

- Step 0: `$SELDON_RELEASE` = `cbb1a0f722f3247544b066b80c9da8395a7611c2`;
  `grep -q "lesson:" ~/.seldon/releases/$SELDON_RELEASE/seldon/domain/decision_register.yaml` exits 0.
- Step 1: the RESULT is on no branch but `worktree-radiant-booping-hammock`; not on main.
- Step 2: `git cherry-pick 67c36e21 0a7835ff e0adf275` applied cleanly as `c88ce71b`, `3c0c8eee`, `7cab5f02`.
  `seldon decision lesson` was not re-run.
- Step 3: `env PYTHONPATH=$HOME/.seldon/releases/$SELDON_RELEASE /opt/anaconda3/bin/python -P -m seldon decision check`

```
register: clean
EXIT=0
```

  Release: `cbb1a0f722f3247544b066b80c9da8395a7611c2`.
  `shasum -a 256 docs/evidence/sel185_item1/sources.md` still prints `7a957ce844239815b8b5e6eb0c2471313b01677f8ecdc83a39254ff76ce33eaa`.
