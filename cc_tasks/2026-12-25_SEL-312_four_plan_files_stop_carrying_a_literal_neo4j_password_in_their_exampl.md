# SEL-312: four plan files stop carrying a literal Neo4j password in their example commands, and a test keeps it so

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-25. **Authored by:** factory FAC-641 (the one-time scan of every repository's history for secrets), from its scan of this repository.
**Governing:** `~/GitHub/CLAUDE.md` section 2 (credentials go in the environment) and Git Hygiene.
**Prior art:** internal: arnold ARN-002 and its `tests/test_no_script_holds_a_database_password.py` (the same fault in arnold's scripts, fixed the same way); `squiddy.secret_scan`, which names a hit by file, line and variable. External: GitHub Docs, "Removing sensitive data from a repository" (change the secret; rewriting history is the last resort).
**Failure class:** none (no class holds a credential in a tracked document) | seen before: first in seldon | cause: the plans' example commands were written with the value in them, and only `handoffs/` is scanned before a commit (record: seldon.yaml `desktop_commit.scan.roots`) | change: removes the cause in these files and adds a check | sfv: unclassed
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.15M tokens. A reading, not a stop. Basis: judgment: one substitution in four documents and one short test.
**Parts:** A 1.0.
**Network:** none
**Exclusive:** no
**Touches:** docs/superpowers/plans/2026-03-28-ad018-part-a-schema.md, docs/superpowers/plans/2026-03-28-ad018-part-b-cli-verify.md, docs/superpowers/plans/2026-03-28-paper-sync-heading-parser.md, docs/superpowers/plans/2026-03-28-abstract-frontmatter-injection.md, tests/test_no_tracked_file_holds_a_database_password.py
**Premises:**
- premise: the four plans are on main | check: test -f docs/superpowers/plans/2026-03-28-ad018-part-a-schema.md

Glob and read every sibling ADDENDUM of this file's own stem first. **Never print, log, commit or quote the value**, in the RESULT or anywhere else. Use `squiddy.secret_scan`, which names a hit without its value.

## Why, in plain words

Example commands in four old plans set `NEO4J_PASSWORD` to a written-in value. A tracked document should name the variable and never hold a value for it.

## Part A

1. Write the test first, `tests/test_no_tracked_file_holds_a_database_password.py`: no tracked text file gives a variable whose name ends in `NEO4J_PASSWORD` or `NEO4J_PASS` a quoted literal, except an empty one, a variable reference (`$NAME`, `${NAME}`), or a placeholder the test lists with its file. A failure names file and line only. See it fail.
2. In the four plans, replace each written-in value with `$NEO4J_PASSWORD`, so each command still reads as it was meant. FAC-641 counted 35 lines: 11, 13, 8 and 3, in the order of the Touches line.
3. Run `/Users/brock/GitHub/squiddy/.venv/bin/python -m squiddy.secret_scan` over every tracked text file from the worktree's root (`.env` is linked there), and record the count of `env_value:NEO4J_PASSWORD` hits in the RESULT: it is to be 0.

Acceptance:
- `check: python -m pytest tests/test_no_tracked_file_holds_a_database_password.py -q` passes.

## What not to do

- Do not rewrite git history and do not change any password: that work is factory's.
- Do not say in any tracked file of this repository whether a value is in use. Say it in no commit message either.
