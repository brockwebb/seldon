# filing from factory: a redrive made with newer seldon code than the repository's dispatcher runs strands the task

**Status:** proposed
**Kind:** filing
**Filed by:** factory
**From:** factory FAC-711, a dispatched session, 2026-12-27
**Edit needed:** a redrive writes `route: merge` for a repository whose dispatcher's release does not read that route, and the task then stays `blocked` with nothing to move it
**Network:** none beyond git.

## 1. What was seen

SEL-344 (AD-034 ADDENDUM 64) made `redrive` write only a `dispatch_redrive` with `route: merge` when a new gate can answer the block. The
task stays `blocked` and the next pass merges the kept branch (`dispatch_worktree.merge_redriven`). A pass of an older release has no such step.

Three things run a redrive with code that is not the dispatcher's:

- The `seldon_dispatch_redrive` MCP tool runs `python -P -m seldon mcp-call` on the live checkout (`mcp_server._run_in_head`), whatever release
  the target repository is linked to.
- A session's `seldon dispatch redrive` in another repository runs the session's own `SELDON_RELEASE`.
- A command run where no consumer link applies runs `current`.

Read on 2026-12-27 about 19:00 EST from `~/.seldon/releases`: the releases linked to factory (ac6d4b5f), arnold and critical-thinking-ai (bb502fba)
and hazbrief-mcp (eb7cccf2) have no `awaiting_merge` in `seldon/core/redrive.py`; `current` (3ee4f748), which seldon and squiddy run, has it.

This was read from the code and the links. It has not happened yet: no store of those five holding events (factory, seldon, squiddy, arnold,
critical-thinking-ai) has a `dispatch_redrive` with a `route`.

## 2. What follows

The task is `blocked`, its redrive is recorded, and no pass takes it up. A second redrive with the newer code is refused as "already redriven".
What frees it is a redrive with the older release (`env -u SELDON_RELEASE seldon dispatch redrive <id>` in that repository), or the repository's
move to a release that holds SEL-344. The other direction costs less: an older release's redrive in a newer repository puts the task back on the
queue, and a session starts where none was needed.

## 3. What is asked

A redrive takes the merge route only when the release the target repository's dispatcher runs can make that merge. How is seldon's to choose: the
tool running the repository's own release, or `kept_route` reading what that release holds and otherwise walking the task to `accepted` as before.

## 4. What factory did meanwhile

FAC-711: the coordinator's written rule names the command with `env -u SELDON_RELEASE`, and the tick does not read such a redrive as acted on where
the repository's release lacks `awaiting_merge`; it tells the check-in instead. That reader looks for a function's name in seldon's source; a
published reading (a capability a release declares) would replace it.

**AI use:** a Claude session wrote this. No person has reviewed it.
