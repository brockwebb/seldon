# SEL-191 step 6: what the thinned file changes, and how to install it

Live file: `~/GitHub/CLAUDE.md`, sha256 `7d7cd780810780499efacfdf9eb5386b804b12248c881c1d7cbe7727037d2930`, measured
2026-12-08 by `wc` and `build_classification.py`. Proposed file: `CLAUDE.proposed.md` in this directory.

## Counts

| | Lines | Words | Bytes |
|---|---:|---:|---:|
| `~/GitHub/CLAUDE.md` (live) | 298 | 3,235 | 21,085 |
| `CLAUDE.proposed.md` | 176 | 1,853 | 12,306 |
| Change | −122 (−41%) | −1,382 (−43%) | −8,779 (−42%) |

What every session still pays for the moved material: the five new skills' `description:` lines, 1,326 bytes in total,
which Claude Code lists in every session (criteria C3.8). Net always-loaded saving: about 7,450 bytes. The skill
bodies (3,784 + 2,171 + 2,634 + 1,622 + 1,666 bytes) load only when their trigger fires.

`seldon go` prints the whole file into every session that runs it (`seldon/commands/go.py:121`, `:1269`), so the
same saving applies a second time there.

Of the 122 lines removed, 34 are the 17 `---` separators and their blank lines; they carried no instruction.

## Classification totals (`classification.csv`, 150 rows, 0 empty destinations)

| Class | Rows | Live lines | Bytes |
|---|---:|---:|---:|
| keep | 91 | 188 | 10,392 |
| skill | 48 | 93 | 9,097 |
| duplicate | 3 | 5 | 968 |
| stale | 5 | 7 | 422 |
| pointer | 3 | 5 | 206 |

## Every removed line range and where its instruction now lives

| Live lines | Content | Class | Now lives in |
|---|---|---|---|
| 5-6 and every other `---` | section separators | (format) | nowhere; headings separate sections |
| 77-92 | standard project layout tree | skill | `project-conventions` skill; pointer in proposed §6 |
| 102 (2nd sentence)-103 | "The earlier "gitignored" rule ... withdrawn." | stale | dropped (names a rule no longer in the file; prompt audit finding 2) |
| 105-112 | naming conventions | skill | `project-conventions` skill; pointer in proposed §6 |
| 132-141 | §7.5 body | skill | `reading-prior-art` skill; pointer in proposed §7.5 |
| 164 | "Read the project's `CLAUDE.md`" | duplicate | Claude Code loads it (memory doc lines 40, 64); `seldon go` prints it (`go.py:138`) |
| 173 | paper-prose bullet in §10 | duplicate | §13, now the `paper-authoring` skill |
| 187-199 | §11 body (task file contents, checkpoint plan) | skill | `writing-a-cc-task` skill; pointer in proposed §11 |
| 208-228 | §13 body | skill | `paper-authoring` skill; pointer in proposed §13 (keeps "never write literal research numbers" as the guard) |
| 239-240 | "dispatch a CC task" for large edits | skill | `writing-a-cc-task`, "When to dispatch instead of editing inline" |
| 255-273 | §15 body | skill | `checkpointed-runs` skill; pointer in proposed §15 keeps the scope list as the trigger |
| 278-279 | §16 "In short" | duplicate | `fixing-a-fault` skill, which line 276 already points to |
| 280-283 | task file that changes machinery | skill | `writing-a-cc-task`, "A task that changes machinery"; `fixing-a-fault`, "The evidence trail" |
| 284-293 | Cross-Project Architecture table | pointer + stale | `~/GitHub/factory/registry.md`; four rows stale (below) |
| 294 (middle sentence) | "Cross-project connections go through Wintermute" | stale | dropped (below) |

Kept section headings: every numbered heading (1 to 16, 6.1, 7.5) stays, so the references in other
repositories to "`~/GitHub/CLAUDE.md` section N" or "§N" (at least 46, counted by grep over seldon, factory, squiddy
and claude-skills; the top 20 forms cover §1, 2, 3, 4, 5, 6, 7.5, 9, 10, 13, 15 and 16)
still land on a heading; a moved section's heading is followed by one line naming its skill, path and trigger.

## Dropped as stale, with evidence

| Live line | Text | Evidence |
|---|---|---|
| 289 | Wintermute, "Cross-domain knowledge graph" | `~/.wintermute/handoffs/2026-09-10_mothball-and-next-thread.md` (cited as DI-135, `squiddy/docs/DECISIONS_INHERITED.md:209`); no row in `factory/registry.md` |
| 290 | LeStat | no directory under `~/GitHub/`; no row in `factory/registry.md` |
| 291 | Hermes | no directory under `~/GitHub/`; no row in `factory/registry.md` |
| 292 | ClaudeClaw | no directory under `~/GitHub/`; no row in `factory/registry.md` |
| 294 | "Cross-project connections go through Wintermute" | the same mothball record |
| 102-103 | "The earlier "gitignored" rule ... is withdrawn." | the live file holds no such rule; prompt audit finding 2 (`doctor_output.md` 2b) |

The table's missing systems (factory, squiddy, the bank, the Library) are not added: the registry already lists the
repositories, and a second list here is what went stale. "Bank" and "Library" were not found as repositories under
`~/GitHub/` or rows in the registry, so nothing is stated about them.

## Every line that did not move verbatim (14, from `check_moved_text.py`)

| Live line | Edit | Why |
|---|---|---|
| 86, 87 | tree comment "(see 6.1)" → "(see ~/GitHub/CLAUDE.md 6.1)" | the tree now lives in a skill |
| 102 | second sentence dropped | stale (above) |
| 132 | "(Section 14: never assert what's running without reading on-disk state)" → "(`~/GitHub/CLAUDE.md` section 14: never overwrite a file you haven't read)" | the cross-reference was wrong: §14 is file modification (prompt audit finding 1) |
| 138 | "Section 7 covers" → "`~/GitHub/CLAUDE.md` section 7 covers" | now in a skill |
| 165-167 | Start steps renumbered 2,3,4 → 1,2,3 | line 164 removed |
| 196 | "(Section 15)" → "(the `checkpointed-runs` skill, `~/GitHub/CLAUDE.md` section 15)" | §15 is a pointer now |
| 233 | "(or `str_replace` in CC sessions)" → "(the `Edit` tool in Claude Code sessions)" | stale tool name (prompt audit finding 8) |
| 235 | "(full overwrite)" → "(`Write` in Claude Code; full overwrite)" | same |
| 265 | "(Section 4)" → "(`~/GitHub/CLAUDE.md` section 4)" | now in a skill |
| 268 | "the checkpoint plan of Section 11" → "of the `writing-a-cc-task` skill (`~/GitHub/CLAUDE.md` section 11)" | §11 is a pointer now |
| 294 | middle sentence dropped | stale (above) |

Added text (new wording, not the operator's): the two-sentence paragraph after the scope line that says how skills are
reached, and the one-line pointers under §6, §7.5, §11, §13, §15 and Cross-Project Architecture.

## Skills

| Skill | New or changed | Body from live lines | Lines / bytes |
|---|---|---|---|
| `checkpointed-runs` | new | 255-270 | 25 / 3,784 |
| `writing-a-cc-task` | new | 187-196, 239, 280 | 28 / 2,171 |
| `reading-prior-art` | new | 132-138 | 16 / 2,634 |
| `paper-authoring` | new | 208-225 | 27 / 1,622 |
| `project-conventions` | new | 77-91, 105-111 | 36 / 1,666 |
| `fixing-a-fault` | changed: two references to "section 7.5" now name `reading-prior-art` | none | 44 / 3,126 |

All five new skills are model-invoked (no `disable-model-invocation`), because each must fire without the operator
typing it (`writing-great-skills`, "Invocation"). Each description front-loads the skill's leading word and lists one
trigger per branch.

## Install steps

Order matters: the skills go in before the file that points at them. Steps 1 to 4 run in a shell (Terminal), in
order, after this task's branch has merged to seldon's `main`. `~/GitHub` itself is not a git repository (prompt
audit, `doctor_output.md` 2b, "Git history: not available"), so step 3's backup is the only undo for step 4.

1. Copy the five new skills and the changed one into the skills repository:

   ```bash
   cp -R ~/GitHub/seldon/docs/evidence/sel191/skills/checkpointed-runs ~/GitHub/seldon/docs/evidence/sel191/skills/writing-a-cc-task ~/GitHub/seldon/docs/evidence/sel191/skills/reading-prior-art ~/GitHub/seldon/docs/evidence/sel191/skills/paper-authoring ~/GitHub/seldon/docs/evidence/sel191/skills/project-conventions ~/GitHub/claude-skills/skills/
   cp ~/GitHub/seldon/docs/evidence/sel191/skills/fixing-a-fault/SKILL.md ~/GitHub/claude-skills/skills/fixing-a-fault/SKILL.md
   ```

2. Link them into Claude Code and commit the skills repository (`install.sh` symlinks every `skills/*` directory into
   `~/.claude/skills`, per its README):

   ```bash
   cd ~/GitHub/claude-skills && ./install.sh
   ls -l ~/.claude/skills/checkpointed-runs ~/.claude/skills/writing-a-cc-task ~/.claude/skills/reading-prior-art ~/.claude/skills/paper-authoring ~/.claude/skills/project-conventions
   git -C ~/GitHub/claude-skills add skills && git -C ~/GitHub/claude-skills commit -m "SEL-191: five skills moved out of ~/GitHub/CLAUDE.md; fixing-a-fault points at reading-prior-art"
   ```

3. Back up the live file:

   ```bash
   cp ~/GitHub/CLAUDE.md ~/GitHub/CLAUDE.md.pre-sel191
   ```

4. Replace it, and check the counts:

   ```bash
   cp ~/GitHub/seldon/docs/evidence/sel191/CLAUDE.proposed.md ~/GitHub/CLAUDE.md
   wc -l -w -c ~/GitHub/CLAUDE.md
   ```

   Expected: `176 1853 12306`.

5. Check it loads (Claude Code, a new session in any repository under `~/GitHub`): run `/context all` and confirm
   `~/GitHub/CLAUDE.md` is under **Memory files** with no size warning, and that `/skills` lists the five new skills.

6. Undo, if needed: `cp ~/GitHub/CLAUDE.md.pre-sel191 ~/GitHub/CLAUDE.md`.

Follow-up for the skills repository (not done here; this task writes nothing outside `docs/evidence/sel191/`): add the
five skills to the Contents table in `~/GitHub/claude-skills/README.md`.
