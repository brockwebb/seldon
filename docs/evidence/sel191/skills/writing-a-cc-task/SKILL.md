---
name: writing-a-cc-task
description: The standard for a Claude Code task file (cc_tasks/). Use when writing, amending or reviewing a CC task, or when deciding whether an edit should be dispatched as a task instead of made inline.
---

# CC Task Standards

Moved from `~/GitHub/CLAUDE.md` section 11, the dispatch paragraph of section 14, and the last paragraph of section 16
(SEL-191). Section 11's number still resolves there to a pointer here.

Claude Code tasks are specifications, not conversations. They include:

- **Date and project** — Where and when
- **Goal** — One sentence: what does "done" look like
- **Prerequisites** — What must be true before starting
- **Steps** — Numbered, concrete, unambiguous
- **Success criteria** — How to verify it worked
- **What NOT to do** — Explicit boundaries to prevent scope creep
- **New files get new names** — Never overwrite an existing file with a "new version." Always use a new filename. If a file needs updating, use edit operations, not replacement.
- **Checkpoint plan (the `checkpointed-runs` skill, `~/GitHub/CLAUDE.md` section 15)**: any task with a loop of paid, networked or slow calls states its unit of work, its checkpoint file, its resume rule, its pilot size and its abort ceilings. A task file without them is incomplete; CC stops and reports rather than building the loop without them.

## A task that changes machinery

A task file that changes machinery carries, or points to: the observation, the cause, the prior art read, the hypothesis and its refutation condition, the experiment, and the number that will show the fix worked. (`fixing-a-fault` says what each of these is.)

## When to dispatch instead of editing inline

**For larger or repetitive edits, dispatch a CC task.** A CC task running `sed`, `awk`, Python, or direct `str_replace` is token-cheap for the dispatching session and produces a reviewable verification cycle (tests, `seldon verify`) that an inline edit doesn't. Right call for: (a) same-pattern edits across many files, (b) structural changes to YAML/JSON where parse-and-rewrite beats regex, (c) anything consequential enough to deserve test coverage.
