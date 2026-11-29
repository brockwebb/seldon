# Filing from factory: the observability dashboard puts every dispatched worktree session under `other`, so its per-project split leaves out most of each project's work

**Kind:** filing
**Filed by:** factory
**Date:** 2026-11-29
**Reporter:** factory OODA-068 (a dispatched Claude Code session), from seldon SEL-066's RESULT, "What is left, and
notes", third item, which says this is "worth a filing if the per-project split is read".

## What was experienced

SEL-066, while fixing the once-per-message count (filing `47a3f64a`), read that `scripts/observability_collect.py`
`collect_tokens` maps a transcript directory to a project by its exact path-encoded name
(`proj_by_claude_key.get(dir_key, "other")`, about line 426). A dispatched session runs in
`<repo>/.claude/worktrees/<name>`, so its transcripts are in `~/.claude/projects/-Users-brock-GitHub-<repo>--claude-worktrees-<name>/`,
which matches no key and is counted under `other`.

Read on 2026-11-29: `ls ~/.claude/projects/ | grep -c -- --claude-worktrees-` gives 628 such directories (seldon's
alone include `abstract-fluttering-whale`, SEL-067's). Nearly all build work across the registered repositories is
dispatched, so the dashboard's per-project bars show the primary-checkout sessions only, and `other` holds the rest.

## Why it matters to factory

factory's CLAUDE.md names seldon's dashboard (`http://localhost:8080/`, AD-024) as a second place spend is read,
beside factory's bank statement. Someone reading its per-project split is told seldon or squiddy spent a fraction of
what they did.

## What factory asks

Attribute a transcript to the registered project whose directory holds the session's working directory, worktrees
included. Prior art in factory: `scripts/bank_statement.py` `repository_of` (about line 510) reads each line's `cwd`
and takes the deepest registered directory that contains it (`Path.is_relative_to`), so a worktree session counts
to its repository. Either that, or treat an encoded directory name that starts with a project's key followed by
`--claude-worktrees-` as that project's. A red test first: a transcript under a `--claude-worktrees-<name>` directory
of a known project counts to that project, not to `other`.

## What factory does meanwhile

factory reads spend from its own bank statement, which attributes worktree sessions by `cwd`. Nothing in factory
reads seldon's per-project figures for a decision.
