# Consumer filing from factory: a dispatched session loads whatever plugins his claude.ai account has

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-26
**Reporter:** a Desktop thread, while evaluating a video on skills (factory `docs/evaluations/2026-12-26_skills-instead-of-agents-video.md`).

## What was experienced

On the evening of 2026-12-25 the number of skills listed to a dispatched session went from 148 to 223. No task or commit did it. Seven plugins
marked `@synced`, which come from the operator's claude.ai account, began loading into unattended builds: mattpocock-skills,
claude-context-optimizer, system-design-skills, mcp-server-dev, skill-creator, frontend-design, claude-code-setup.

So what a build runs with changes when he turns something on in his chat app. Plugins can carry hooks as well as instructions, and most sessions since
show three SessionStart hooks where two were usual. Which plugin adds the third was not identified.

## Evidence

Read from the `system/init` record of every `*/logs/dispatch/2026-12-19..26*.log` (619 sessions, all repositories):

- 145 to 148 skills listed before, 223 since. The `plugins` field went from 32 entries to 39.
- 160 sessions (26%) called any skill, by 16 different names. None of the seven plugins' skills was called.
- Median first-call tokens, before and since: factory 59,806 and 61,373; seldon 58,476 and 61,503; squiddy 50,492 and 52,452. Other causes are not separated.
- The vendor's skills page (`docs/evidence/sel191/sources/code_claude_docs_skills.md` line 1089): when the listing passes 1% of the context window,
  descriptions are dropped, least-used skills first. Not measured: whether the listing is over that now.

## What would answer it

A dispatched session loads a declared list of plugins and skills, and a change to what is loaded shows in the record.

Two cautions for whoever designs it:

- **Turning account sync off outright would lose skills that are used.** `short-form-reports@synced` (called in 25 sessions) and
  `fixing-a-fault@synced` (18) come by the same route as the seven. The same route already brought in brand-voice, design,
  product-management, productivity and others before 12-25.
- The vendor's settings index names `syncClaudeAiPlugins`, `syncClaudeAiSkills` and `enabledPlugins`. Whether each can be set for one launch without
  touching his own interactive sessions was not checked. His interactive setup is not part of this filing.
