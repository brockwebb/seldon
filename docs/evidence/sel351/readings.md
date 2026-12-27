# What the refused and the timed-out calls were (SEL-351)

Factory's FAC-707 counted them (`factory/docs/evidence/recall_at_the_point_of_use/counts.json`, 964 launches in the 14
days to 2026-12-27T23:00Z). `reread.py` reads the same sessions' logs again for what each call was; its output is
`reread.txt`. It finds the same 93 refused and 229 timed-out sessions, and 346 timed-out calls where factory has 345.

## The worktree refusal: LESSON-004 no longer describes it

All 99 refusals are one kind: git run in the task's own primary checkout or another of its worktrees. Their text:

> this command runs git outside it, in the shared checkout or another worktree (...). Refusing to run it — a
> worktree-isolated session's git commands must stay in its own worktree. Run the equivalent there, without that path.

- **None is a shape LESSON-004 warns of.** It says a compound command naming git, a heredoc and a `cd ... &&` chain are
  refused, as "too complex to verify". Factory counts no such refusal in the window.
- **What is still true is already told to every worktree session.** The launch prompt says "Claude Code refuses edits
  and git aimed at the primary" (`WORKTREE_CLAUSE`, `seldon/commands/dispatch_worktree.py`), and the refusal itself says
  what to run instead.
- **There is little left to prevent.** 4 of the 93 sessions were refused again (4%), with no push.

So its scope is not widened, and it is retired: wider, it would give more sessions advice that is out of date.

## The two-minute limit

- 277 of the 346 calls set no limit of their own and stopped at the CLI's default of two minutes, in 197 sessions.
- By the first pattern that matches the command: 65 a `seldon` command, 62 a wait (a `sleep` or a loop), 37 tests, 36 a
  search, 77 other. The order of the patterns decides a call that fits two, so read these as rough.
- 44 of the 69 calls that set their own limit had set more than two minutes, and still ran out.

**What this does not show:** whether a call that stopped at two minutes would have finished in five or ten. A wait that
nothing ends would only wait longer.
