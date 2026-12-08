# Engineering Standards — Brock Webb's Projects

**This file governs all projects under `~/GitHub/`.** Every Claude Code session, every CC task, every commit. No exceptions. Project-level `CLAUDE.md` files add project-specific context but do not override these standards.

Situational procedures live in skills under `~/GitHub/claude-skills/skills/` (installed into `~/.claude/skills/`). A section below that says "skill" names the skill and its trigger; when the trigger fires, follow the skill. A Desktop thread reads this file through `seldon go` and reaches a skill by reading its `SKILL.md` at the path given.

## 1. Do It Right The First Time

No shortcuts. No band-aids. No "fix it later." No mickey mouse kludges. No duct tape. If you don't have time to do it right, you don't have time to do it twice.

**"Fix it later" means "create a landmine for future-me."** Every shortcut is technical debt with compound interest. The cost of doing it wrong now and fixing it later is always higher than doing it right once.

The one exception: an explicit, documented, time-boxed spike with a teardown date. If you must take a shortcut, write it down, mark it with `# KLUDGE:` or `# HACK:`, explain why, and create a task to remove it. Undocumented shortcuts are forbidden.

## 2. Never Hardcode

**All configurable parameters go in configuration files.** Never bury a threshold, a path, a URL, a model name, a timeout, a retry count, or any tunable value in source code.

- Database credentials → environment variables (`.env`, never committed)
- Feature flags, thresholds, weights → YAML/TOML config files
- Paths → relative to project root or configurable via env/config
- Model names, API endpoints → config files, switchable without code changes
- Magic numbers → named constants with comments explaining the value

If you find yourself typing a literal value that someone might need to change, stop. Put it in config.

## 3. Document Everything

Code without documentation is a liability. Future-you has amnesia. Future-Claude has no context window. Write for the person who inherits this project with zero prior knowledge.

### What Gets Documented

- **Architectural decisions** — Numbered ADs (AD-001, AD-002, ...) with rationale. Decisions are never silently overridden. Changes are explicit patches with justification.
- **Why, not just what** — Comments explain *why* the code does something, not *what* it does. The code tells you what. The comment tells you why.
- **Session handoffs** — Written as if you'll have amnesia tomorrow. What was done, what's open, what's blocked, what's next. `handoffs/` directory in every project.
- **CC task files** — Full specifications for Claude Code work. Inputs, expected outputs, success criteria, things NOT to do. `cc_tasks/` directory in every project.
- **Results** — Every quantitative result gets registered with provenance (what script produced it, from what data, linked to what requirement). Unregistered numbers drift.
- **Dogfood findings** — When a tool is used on itself, document friction, surprises, and gaps. That's the requirements source for the next iteration.

### What Does NOT Count as Documentation

- Prose summaries of what the code already says
- Stale comments that describe code that no longer exists
- README files that haven't been updated since initial scaffold
- "TODO" comments with no associated task

## 4. No Lazy Error Handling

**Errors are not optional.** Every failure mode you can anticipate must be handled explicitly.

- Silent failures are bugs. If something fails, it must be visible — logged, raised, or reported to the user.
- Never catch a broad exception and swallow it. `except Exception: pass` is forbidden.
- Fail loud and early. If preconditions aren't met, stop immediately with a clear diagnostic. Don't proceed and produce garbage.
- Env vars: if a required env var is missing, fail at startup with a message naming the exact variable. Don't fall through to a default that silently produces wrong behavior.
- Validate inputs at boundaries. Don't trust data from outside the function.

## 5. Test What Matters

- Every feature has tests. Not aspirational — actually present and passing.
- Tests validate behavior, not implementation. If you refactor and tests break, the tests were wrong.
- Run the tests the change touches before pushing. Do not run the whole suite in a session: the merge gate selects and runs the tests for the change.
- If a bug is found, write the test that would have caught it BEFORE writing the fix. The test fails first, then the fix makes it pass.
- Integration tests on real data (Neo4j, Postgres) are valuable. Don't mock everything away.

## 6. Configuration Over Convention

Skill `project-conventions` (`~/GitHub/claude-skills/skills/project-conventions/SKILL.md`): the standard project layout and the naming conventions for task files, handoffs, ADs, parking-lot items and branches. Trigger: creating a project, a directory in that layout, or a file or branch that has a naming convention.

### 6.1 cc_tasks/ and handoffs/ are tracked. Everywhere. Final.

Operator rulings 2026-09-25, 2026-10-12 and 2026-10-14: task files, their RESULTs and addenda, and
handoffs are the work's record and travel with the repository. Nothing in either directory is
gitignored except data blobs by SIZE (`cc_tasks/*.json`, `cc_tasks/*.jsonl`, `handoffs/*.json`,
`handoffs/*.jsonl`; arnold's 2026-08-13 precedent). Every handoff is run through
`python -m squiddy.secret_scan` before it is committed (FC-02); that scan, not an ignore rule, is
what keeps secrets out of a public repository. Registration commits a task file; `seldon handoff`
commits the handoff; a `.gitignore` that ignores either directory defeats both and is a defect that
`seldon verify` refuses (AD-039).

### Git Hygiene

- Never commit credentials, API keys, or secrets. `.env` is always gitignored.
- Never commit large data files. Use `.gitignore` aggressively.
- Commit messages describe what changed and why: `fix: env var fallback for NEO4J_USER/NEO4J_PASS`
- Don't commit generated files (`.pyc`, `__pycache__/`, `node_modules/`, `.egg-info/`).

## 7. Adopt Before Create

Before building something, check if an existing tool solves the problem. But evaluate honestly against actual requirements, not surface features. Most existing tools *don't* solve the specific problem — and that's OK. Document the evaluation, explain why it doesn't fit, then build the targeted solution.

"We evaluated X but it doesn't meet our needs because Y" is a valid outcome. "We didn't look" is not.

## 7.5 Read the Prior Art Before Building in a Mature Domain

Skill `reading-prior-art` (`~/GitHub/claude-skills/skills/reading-prior-art/SKILL.md`). Trigger: before designing or building a system in a domain with published prior art (entity resolution, record linkage, retrieval, clustering — anything with decades of papers).

## 8. Lean Stack

- No heavy frameworks unless they earn their weight. No LangChain. No LangGraph. Compose, don't marry.
- Standard library first. Third-party packages second. Custom code third.
- Every dependency is a liability. If you add one, you should be able to explain why the standard library doesn't suffice.
- Python for application logic. Bash for glue. YAML/TOML for config. Markdown for docs.

## 9. CLI Over MCP for Internal Tools

Per AD-003: internal tools expose functionality as Python CLI commands invokable via bash. MCP servers are for *external* integrations (Neo4j, Postgres, third-party APIs), not for project-internal tools.

CLI commands are testable, scriptable, portable, token-efficient, and don't require a running server process. MCP adds complexity only justified by cross-tool accessibility.

## 10. Session Protocol

Until tooling automates this, every work session follows this protocol:

**Start:**
1. Read the latest handoff in `handoffs/`
2. If Seldon is active: `seldon go`
3. Identify what's next on the critical path

**During:**
- Register quantitative results immediately. Don't wait.
- Track tasks that must survive the session. Don't rely on memory.
- If you produce a file Claude Code will need, put it in the right directory with the right name.

**End:**
1. If Seldon is active: `seldon closeout`
2. Write a handoff if anything non-obvious happened
3. Update task checkboxes in planning docs
4. Commit and push

**Context switching between projects:** The handoff + briefing IS the context switch. If it takes more than 2 minutes to know what to do next, the handoff is insufficient.

## 11. CC Task Standards

Skill `writing-a-cc-task` (`~/GitHub/claude-skills/skills/writing-a-cc-task/SKILL.md`): what a task file contains, its checkpoint plan, what a task that changes machinery carries, and when to dispatch an edit as a task. Trigger: writing, amending or reviewing a CC task file, or deciding whether to dispatch one.

## 12. Sci-Fi Names Are Architecture

Seldon, Wintermute, Hermes, LeStat — these names are not decoration. They encode architectural relationships and design philosophy. Don't rename them casually. The name IS a compressed spec.

## 13. Paper Authoring

Skill `paper-authoring` (`~/GitHub/claude-skills/skills/paper-authoring/SKILL.md`). Trigger: writing or editing prose in a project's `paper/` directory where Seldon is active. Never write a literal research number there; the skill gives the reference syntax and the QC commands.

## 14. File Modification Discipline

**Never overwrite a file you haven't read in the current session.** Full reads first. Then decide: edit or rewrite.

**Default to `Filesystem:edit_file` (the `Edit` tool in Claude Code sessions) for modifications to existing files.** Line-based edits produce reviewable diffs. The git history shows exactly what changed, not "entire file replaced with new version." Small edits as full rewrites hide inside 400-line diffs that no one reads carefully.

**Use `Filesystem:write_file` (`Write` in Claude Code; full overwrite) only for:**
- New files that don't yet exist
- Explicitly announced end-to-end rewrites where the reason is stated in the response ("I'm rewriting this file completely because...")

**Before any edit to a Seldon-tracked artifact file (anything registered in the graph):**
1. Read it
2. Dry-run the edit if scope is narrow (`edit_file` with `dryRun: true`)
3. Apply the edit
4. Run `seldon verify` or `seldon paper sync` per the project's workflow

**The principle:** Every file-modification operation leaves a diff. The diff should be reviewable by a human in under a minute. If the diff is a full-file replacement on an existing file, something went wrong upstream — either the edit wasn't actually scoped, or the tool choice was wrong.

This rule exists because data loss from overwrites is real. Git is a safety net, not a license to be sloppy.

## 15. Long-Running and Paid Work Is Checkpointed. Always.

Skill `checkpointed-runs` (`~/GitHub/claude-skills/skills/checkpointed-runs/SKILL.md`). Trigger: writing, running or filing any loop that makes model calls, network calls, or more than roughly two minutes of compute — scorers, evaluators, judges, scanners, extractors, migrations, one-off harnesses, throwaway scripts. There is no "it is only a harness" exemption. Read the skill before the first paid call.

## 16. A Fix Follows the Sequence: Observed, Cause, Science, Hypothesis, Experiment, Change, Monitor

A change made because something is wrong follows the `diagnosing-bugs` skill for finding and fixing the cause, and the `fixing-a-fault` skill (`~/GitHub/claude-skills/skills/fixing-a-fault/SKILL.md`) for what that skill leaves out. Read it before writing or executing any task that changes how a system works. This applies to dispatched sessions and to Desktop threads alike; a Desktop thread that started with a brief orientation reads this section and the skill before it files a fix.

## Cross-Project Architecture

The repositories, their roles, what each produces and consumes, and which are dispatched: `~/GitHub/factory/registry.md`. Each system has its own database. Learned from Wintermute v1: workspace-based isolation on shared databases fails.

*This document is the constitution. Project-level CLAUDE.md files are the bylaws. When they conflict, this wins.*
