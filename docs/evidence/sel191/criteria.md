# SEL-191 criteria: what belongs in an always-loaded file, a skill, a hook, or a referenced document

Every criterion below is quoted (14 words or fewer) from a source held in `sources/` (see `sources/README.md` for URLs,
dates and hashes). Nothing here is stated from recall. Source keys:

- **MEM**: Claude Code docs, "How Claude remembers your project", `sources/code_claude_docs_memory.md`
  (https://code.claude.com/docs/en/memory)
- **SK**: Claude Code docs, "Extend Claude with skills", `sources/code_claude_docs_skills.md`
  (https://code.claude.com/docs/en/skills)
- **BP**: Claude Code docs, "Best practices", `sources/code_claude_docs_best_practices.md`
  (https://code.claude.com/docs/en/best-practices)
- **CE**: Anthropic, "Effective context engineering for AI agents",
  `sources/anthropic_effective_context_engineering.txt`
- **NR**: Anthropic (claude.com/claude.dev blog), "The new rules of context engineering for Claude 5 generation
  models", `sources/claude_blog_new_rules_context_engineering_claude5.txt`

## C1. Size guidance (exact wording)

| # | Criterion | Source, line |
|---|---|---|
| C1.1 | "**Size**: target under 200 lines per CLAUDE.md file." | MEM:90 |
| C1.2 | "Longer files consume more context and reduce adherence." | MEM:90 |
| C1.3 | "[Imports] help you organize a long file but don't reduce its context cost" | MEM:90 |
| C1.4 | "Files over 200 lines consume more context and may reduce adherence." | MEM:626 |
| C1.5 | "every line in it takes a little of Claude's attention on *every* task" | BP:135 |
| C1.6 | "Keep `SKILL.md` under 500 lines. Move detailed reference material to separate files." | SK:582 |
| C1.7 | "find the smallest possible set of high-signal tokens" | CE:73 |
| C1.8 | "minimal does not necessarily mean short" | CE:81 |

## C2. What stays in the always-loaded file (`keep`)

| # | Criterion | Source, line |
|---|---|---|
| C2.1 | "Keep it to facts Claude should hold in every session" | MEM:51 |
| C2.2 | "build commands, conventions, project layout, "always do X" rules" | MEM:51 |
| C2.3 | "only holds what Claude couldn't work out from the code itself" | BP:135 |
| C2.4 | "Decisions that aren't in the repo" | BP:139 |
| C2.5 | "Anything you've had to correct twice already" | BP:140 |
| C2.6 | "spend most of the tokens on gotchas inside of the codebase" | NR:133 |
| C2.7 | "keeps pitfalls, rationale, and conventions that differ from tool defaults" | MEM:630 |

## C3. What moves to a skill (`skill`)

| # | Criterion | Source, line |
|---|---|---|
| C3.1 | "If an entry is a multi-step procedure ... move it to a skill" | MEM:51 |
| C3.2 | "a section of CLAUDE.md has grown into a procedure rather than a fact" | SK:11 |
| C3.3 | "a skill's body loads only when it's used" | SK:11 |
| C3.4 | "For task-specific instructions that don't need to be in context all the time" (then: use skills) | MEM:174 |
| C3.5 | "create a verification skill and reference it from your CLAUDE.md" | NR:135 |
| C3.6 | "Use progressive disclosure heavily" | NR:135 |
| C3.7 | "consider having a tree of files that can be loaded at the right time" | NR:95 |
| C3.8 | "skill descriptions are loaded into context ... full skill content only loads when invoked" | SK:621 |

## C4. What becomes a hook or a gate (enforcement, not instruction)

| # | Criterion | Source, line |
|---|---|---|
| C4.1 | "They aren't enforced configuration." | MEM:36 |
| C4.2 | "To block an action regardless of what Claude decides, use a PreToolUse hook" | MEM:36 |
| C4.3 | "a line ... in this file works most of the time, not every time." | BP:160 |

## C5. What becomes a referenced document or path-scoped rule (`pointer`)

| # | Criterion | Source, line |
|---|---|---|
| C5.1 | "or only matters for one part of the codebase, move it to ... a path-scoped rule" | MEM:51 |
| C5.2 | "it cuts content Claude can derive from the codebase, such as directory layouts" | MEM:630 |
| C5.3 | "dependency lists, and architecture overviews" (continues C5.2) | MEM:630 |
| C5.4 | "maintain lightweight identifiers (file paths, stored queries, web links, etc.)" | CE:101 |
| C5.5 | "Avoid stating 'the obvious' things Claude should know by looking at your file system" | NR:133 |

## C6. What is removed (`stale`, `duplicate`)

| # | Criterion | Source, line |
|---|---|---|
| C6.1 | "if two instructions contradict each other, Claude may pick one arbitrarily" | MEM:92 |
| C6.2 | "periodically ... remove outdated or conflicting instructions" | MEM:92 |
| C6.3 | "instructions written for older models, references to files or commands that don't exist" | MEM:96 |
| C6.4 | "We found we could delete these repeat examples" | NR:103 |
| C6.5 | "we were overconstraining Claude Code ... in our CLAUDE.md files and skills" | NR:47 |
| C6.6 | "Claude now automatically saves memories that are relevant to the work" | NR:109 |

## C7. How the auditing tool is named

| # | Criterion | Source, line |
|---|---|---|
| C7.1 | "run `/doctor prompt-audit` in a session" | MEM:96 |
| C7.2 | "For read-only installation diagnostics without starting a session, run `claude doctor`" | SK:50 |
| C7.3 | "the always-loaded guidance that remains, which Claude offers to migrate into skills" | SK:46 |

## How the classes in `classification.csv` apply these

- `keep`: true in every session under `~/GitHub` (C2.1), not derivable from the code (C2.3), or a gotcha or decision
  corrected more than once (C2.4, C2.5). Kept in the operator's wording.
- `skill`: a multi-step procedure, or a rule that binds only some sessions (C3.1, C3.2, C3.4). The file keeps one line
  naming the skill, its trigger and its path (C3.5). The path is given because Desktop threads read this file through
  `seldon go` (`seldon/commands/go.py:121`), not through Claude Code's loader, and reach a skill by reading its file.
- `pointer`: reference material Claude can read on demand (C5.2 to C5.5); one line names where it lives.
- `stale`: no longer true, or names something that no longer exists (C6.2, C6.3); evidence given.
- `duplicate`: the same instruction is already in context from another always-loaded place or a skill it points to
  (C6.4); the other place is named.

## Scope note

The 200-line target is the vendor's per-file target (C1.1). This file is one of three always-loaded instruction
sources in a session under `~/GitHub`: `~/.claude/CLAUDE.md` (user scope, MEM:60), `~/GitHub/CLAUDE.md` (an ancestor
of every project directory, MEM:64) and the project's own `CLAUDE.md`. The task scopes this proposal to
`~/GitHub/CLAUDE.md` only.
