# SEL-191 step 2: doctor output, verbatim

Claude Code 2.1.337 (`claude --version`), 2026-12-08, run from this session's shell. Four captures follow, each fenced and unedited. Run 1 is the installation checkup the task names (`claude doctor`); it does not read instruction files. The instruction audit is `/doctor prompt-audit` (criteria.md C7.1), which needs a session; runs 2 and 3 invoked it headless with `claude -p ... --permission-mode plan` from `/tmp/sel191_audit` so that it could not edit anything. Each wrote its full report to a plan file under `~/.claude/plans/`; those are captures 2b and 3b. Nothing was applied from either audit; `classification.csv` cites the findings it takes up.

## 1. `claude doctor < /dev/null` (exit 0)

```text
Claude Code doctor

Running: npm-global (2.1.337)
Commit: 880a43ce831a
Platform: darwin-arm64
Path: /opt/homebrew/lib/node_modules/@anthropic-ai/claude-code/bin/claude.exe
Config install method: global
Search: OK (bundled)
Auto-updates: enabled
Auto-update channel: latest
Last update attempt: success → 2.1.337 (2026-12-06)
Managed settings (remote): not fetched — requires an Enterprise or Team subscription
Organization policy: not applicable to individual subscription plans

API connectivity
- API (api.anthropic.com): answered HTTP 200 in 123 ms
- Sign-in (platform.claude.com): answered HTTP 200 in 118 ms
- ANTHROPIC_BASE_URL: not set · NODE_EXTRA_CA_CERTS: not set · CLAUDE_CODE_CLIENT_CERT: not set

Remote Control
Control this session from claude.ai/code or the Claude mobile app

No installation issues found.

For a full setup checkup that can also fix issues, run /doctor in a Claude Code session on this machine.
```

## 2. `claude -p "/doctor prompt-audit /Users/brock/GitHub/CLAUDE.md" --permission-mode plan` (exit 0), stdout

```text
Warning: this sign-in can end at any time from now until 2026-12-10. Renewing it does not move that date. Run claude auth login now, or use claude setup-token for unattended jobs.
The audit of `/Users/brock/GitHub/CLAUDE.md` is done, and nothing was edited. Plan mode was on and you didn't ask for changes, so the full report and proposed diff are in the plan file: `~/.claude/plans/prompt-audit-users-brock-githu-splendid-pearl-of-445ab299-80ef-4b5f-8565-340e02cce88b.md`.

I checked it against Claude Opus 5.5, the model running this audit. There's no git history anywhere up the tree, so I couldn't tell which of two conflicting rules is newer.

**Result: mostly clean.** Most of the file is context only you can supply: the conventions, the Seldon commands and checks, the §15 checkpoint spec, and the system map. All of that stays. I looked up the commands it names in the seldon and squiddy source. `seldon closeout`, `seldon paper audit`, `seldon paper build --no-render`, `seldon paper sync` and `python -m squiddy.secret_scan` are all there. `seldon go`, `seldon handoff` and `seldon verify` only match function names, so I couldn't confirm them as actual commands.

**Findings worth acting on:**
1. **Wrong cross-reference (§7.5, line 132).** It says Section 14 is "never assert what's running without reading on-disk state". Section 14 is about not overwriting files.
2. **History in §6.1 (lines 93–103).** It says the earlier "gitignored" rule "is withdrawn", which the model never saw. It also cites ruling dates and the "arnold" precedent, and has the heading "Everywhere. Final." The rule itself stays; only the history and emphasis go.
3. **Overwriting conflict, which needs your decision.** §11 (line 195) says "Never overwrite… Always use a new filename", but §14 (lines 235–237) allows an announced full rewrite. Without history I can't tell which is current. You need to decide which wins: limit §11 to task outputs, or drop the §14 exception.

**Smaller rewrites in the diff:**
- **"No exceptions." (line 3):** this also contradicts the spike exception on line 13.
- **The run of "No shortcuts / No band-aids / No duct tape" slogans (lines 9–11):** they repeat one rule in an anxious tone. I folded them into one plain sentence; the `# KLUDGE:` rule on line 13 stays.
- **The Squiddy H-009 incident ID and date in §15:** dropped, but the reason it illustrates stays.
- **"Until tooling automates this" in §10:** removed, since the steps already call Seldon's `go` and `closeout`.
- **`str_replace` in §14:** changed to `Edit` and `Write`, which are Claude Code's actual file tools.

There are also two low-confidence notes with no edit proposed: "If you refactor and tests break, the tests were wrong" (line 68), and the single homonym example in §7.5.

The diff has one change per finding, so you can take them one at a time. Every edit changes rules that all `~/GitHub` projects load. The audit didn't run any code, so test each change before you rely on it.
```

## 2b. Plan file written by run 2: `~/.claude/plans/prompt-audit-users-brock-githu-splendid-pearl-of-445ab299-80ef-4b5f-8565-340e02cce88b.md`

````markdown
# Prompt audit — `/Users/brock/GitHub/CLAUDE.md`

## Context

`/claude-api prompt-audit /Users/brock/GitHub/CLAUDE.md`: a check for dated wording, stale facts and rules that disagree with each other. This produces a report and a proposed diff. Nothing is applied, because the request did not ask for edits.

## Assumptions (stated, not asked)

- **Scope:** only `/Users/brock/GitHub/CLAUDE.md`. Its project root is `/Users/brock/GitHub`. This file loads into **every project under `~/GitHub/`**, so every edit below changes all of those projects. Other files were read only to check facts this file states, in `seldon/` and `squiddy/`.
- **Target model:** Claude Opus 5.5. This file is coding-agent configuration, so it is checked against the model running this audit.
- **Git history:** not available. No `.git` was found in `/Users/brock/GitHub` or any directory above it. As a result, blame cannot show which of two conflicting rules is newer.
- **Not checked:** `~/GitHub/claude-skills/skills/fixing-a-fault/SKILL.md` (line 276) was skipped because the audit's path rules don't follow `~` paths. Per-project relative paths (`handoffs/`, `cc_tasks/`, `paper/conventions.md`, `paper/paper_qc_config.yaml`, `paper/paper_style_config.yaml`) were skipped because there's no single directory to resolve them against.
- **Commands checked by reading source, not by running them:**
  - These appear in `seldon/seldon/commands/paper.py` or `seldon/seldon/paper/sync.py`: `seldon closeout`, `seldon paper audit`, `seldon paper build --no-render` and `seldon paper sync`.
  - `seldon go`, `seldon handoff` and `seldon verify` only match function names. They were not confirmed as CLI commands.
  - `python -m squiddy.secret_scan` exists (`squiddy/squiddy/secret_scan.py`).
  - None of the commands is contradicted.
- .env files, credential files, private keys, and a coding agent's settings and MCP files are outside this audit, so a prompt or model ID kept in one may not have been checked.

## Summary

Mostly clean. Most of the file is context only you can supply: the conventions, the Seldon commands and checks, the checkpoint/restart requirements, and the system map. All of that stays.

The highest-impact findings:

1. **Wrong cross-reference** (§7.5:132): it says Section 14 is about "never assert what's running without reading on-disk state". Section 14 is actually about not overwriting files.
2. **Rule-change history in §6.1** (95–103): the section narrates a withdrawn earlier rule, cites ruling dates and a precedent, and has the heading "Everywhere. Final." The model has never seen the rule being withdrawn.
3. **Unresolved conflict about overwriting files:** §11:195 says "Never overwrite… Always use a new filename". §14:235–237 allows an announced full rewrite. Without history, you have to decide which rule wins.

**Counts by group:**
- Group 1 (dated wording): 3 findings, all emphasis/booster wording.
- Group 2 (configuration files): 6 findings: 2 stale facts, 2 history narratives, 1 rule conflict, 1 tool-name fact.
- Group 3 (tool descriptions): not applicable.
- Group 4 (API request code): not applicable.
- Low-confidence flags: 2.

This audit did not run your code or prompts, so it has not measured what any change does on your project. Test each change before you rely on it.

About the emphasis cleanup: if responses seem shallower after removing the "No exceptions / No shortcuts" wording, raise effort in Claude Code's own settings rather than adding emphasis back.

## Findings

| # | Location | Evidence | Pattern | Why it no longer fits | Conf. | Action |
|---|---|---|---|---|---|---|
| 1 | CLAUDE.md:132 | "(Section 14: never assert what's running without reading on-disk state)" | G2 Volatile specifics (stale cross-reference) | Section 14 is "File Modification Discipline" ("Never overwrite a file you haven't read"). It says nothing about what's running. The file contradicts itself. | High | rewrite |
| 2 | CLAUDE.md:102–103 | "The earlier "gitignored" rule here was the source of every repo that still disagrees; it is withdrawn." | G1d Migration-relative phrasing / G2 History narrative | This describes a change from a version the model never saw. Lines 101–102 already make an ignoring `.gitignore` a defect, so the sentence adds no rule. | High | remove |
| 3 | CLAUDE.md:93, 95, 98 | "Everywhere. Final." / "Operator rulings 2026-09-25, 2026-10-12 and 2026-10-14:" / "arnold's 2026-08-13 precedent" | G2 History narrative + G1a Boosters | A rule gets its authority from what it requires, not from ruling dates or emphasis. Current models follow the plain rule as written. | Medium | rewrite |
| 4 | CLAUDE.md:3 | "Every Claude Code session, every CC task, every commit. No exceptions." | G1a Boosters | Emphasis that current models over-apply. Line 13 also states an exception (the documented, time-boxed spike), so "No exceptions" contradicts it. | Medium | rewrite |
| 5 | CLAUDE.md:9–11 | "No shortcuts. No band-aids. No "fix it later." No mickey mouse kludges. No duct tape…" / "always higher" | G1a Boosters / G1c Padding (repetition used for emphasis) | Five slogans repeat one rule, in an anxious register that carries over into output. The rule itself is at line 13 and stays. One plain reason is enough. | Medium | rewrite |
| 6 | CLAUDE.md:255 | "(Squiddy H-009, 2026-09-20: a 1,740-call scorer … did not carry it across)" | G2 History narrative | Incident IDs and dates are history. The reason stays (results held only in memory, no progress, a kill throws away the spend), without the IDs. | Medium | rewrite |
| 7 | CLAUDE.md:161 | "Until tooling automates this, every work session follows this protocol:" | G2 Time-sensitive content | The condition depends on a future event, and the steps already call Seldon's `go`/`closeout`. Nothing tells the model when the condition stops holding. | Medium | rewrite |
| 8 | CLAUDE.md:233, 235 | "(or `str_replace` in CC sessions)" | G2 Volatile specifics (tool names) | `str_replace` is a command of the API's text-editor tool. Claude Code's file tools are `Edit` and `Write`. (This can't be confirmed from the repository, since these are installed tools.) | Medium | rewrite |
| 9 | CLAUDE.md:195 vs 235–237 | "Never overwrite an existing file with a "new version." Always use a new filename." vs "Use `Filesystem:write_file` (full overwrite) only for: … Explicitly announced end-to-end rewrites" | G2 Rules that contradict each other | The two rules disagree on whether a file you've read may be fully rewritten. Current models tend to follow the more cautious one. No history shows which is newer, and the change would loosen a prohibition. | High (conflict) | **flag**: decide whether §11's "always use a new filename" applies to task deliverables only, or whether §14's announced-rewrite exception is withdrawn |
| 10 | CLAUDE.md:68 | "If you refactor and tests break, the tests were wrong." | Heuristic, no documented pattern | A model that takes this literally may rewrite failing tests after a refactor that actually changed behavior. Possible rewrite: "A refactor that preserves behavior shouldn't break behavior tests; when one does, check whether the test was pinned to the implementation or the refactor changed behavior." | Low | flag |
| 11 | CLAUDE.md:136 | "Reading "geometric similarity cannot separate homonyms…" … three successive gates fail" | G1c Single worked example | One incident is used as the only example. Current models can copy a lone example's framing too closely. It is also a useful illustration. | Low | flag |

Checked and kept:
- §15's eight-point checkpoint spec: fragile operations keep exact steps, and it cites prior art.
- §14's Seldon artifact edit sequence.
- §6.1's `squiddy.secret_scan` gate: a safety control.
- §12's names and the architecture table: context.
- The overlap between §10/§13 and §11/§15: the copies agree, so the redundancy is working.
- §14:239's "dispatch a CC task" rule: it states when to delegate, so it isn't a blanket delegation rule.

## Proposed diff

These are proposed only. Hunks 1–8 change rules every `~/GitHub` project loads, so take them one at a time. Hunks 1 and 2 are stale-fact edits under Group 2 and need your confirmation.

```diff
@@ hunk 1 — finding 1 (CLAUDE.md:132)
-The file-reading discipline (Section 14: never assert what's running without reading on-disk state) applies to *literature* exactly as it applies to *files*.
+The read-before-acting discipline (Section 14: read a file in full before changing it) applies to *literature* exactly as it applies to *files*.
```

```diff
@@ hunk 2 — finding 2 (CLAUDE.md:102-103)
 commits the handoff; a `.gitignore` that ignores either directory defeats both and is a defect that
-`seldon verify` refuses (AD-039). The earlier "gitignored" rule here was the source of every
-repo that still disagrees; it is withdrawn.
+`seldon verify` refuses (AD-039).
```

```diff
@@ hunk 3 — finding 3 (CLAUDE.md:93-98)
-### 6.1 cc_tasks/ and handoffs/ are tracked. Everywhere. Final.
+### 6.1 cc_tasks/ and handoffs/ are tracked in every project
 
-Operator rulings 2026-09-25, 2026-10-12 and 2026-10-14: task files, their RESULTs and addenda, and
+Task files, their RESULTs and addenda, and
 handoffs are the work's record and travel with the repository. Nothing in either directory is
 gitignored except data blobs by SIZE (`cc_tasks/*.json`, `cc_tasks/*.jsonl`, `handoffs/*.json`,
-`handoffs/*.jsonl`; arnold's 2026-08-13 precedent). Every handoff is run through
+`handoffs/*.jsonl`). Every handoff is run through
```

```diff
@@ hunk 4 — finding 4 (CLAUDE.md:3)
-**This file governs all projects under `~/GitHub/`.** Every Claude Code session, every CC task, every commit. No exceptions. Project-level `CLAUDE.md` files add project-specific context but do not override these standards.
+**This file governs all projects under `~/GitHub/`**: every Claude Code session, CC task and commit in them. Project-level `CLAUDE.md` files add project-specific context but do not override these standards.
```

```diff
@@ hunk 5 — finding 5 (CLAUDE.md:9-11)
-No shortcuts. No band-aids. No "fix it later." No mickey mouse kludges. No duct tape. If you don't have time to do it right, you don't have time to do it twice.
-
-**"Fix it later" means "create a landmine for future-me."** Every shortcut is technical debt with compound interest. The cost of doing it wrong now and fixing it later is always higher than doing it right once.
+Build the durable fix, not a temporary workaround: an undocumented shortcut becomes a landmine for whoever works here next, and unwinding it later costs more than doing it right once.
```

```diff
@@ hunk 6 — finding 6 (CLAUDE.md:255)
-... There is no "it is only a harness" exemption: the harness is where this was violated (Squiddy H-009, 2026-09-20: a 1,740-call scorer held every result in memory and printed only at the end; 77 minutes in, nobody could say how far along it was, and a kill would have discarded all of the spend. The same repo had already fixed this for its daemon in H-007 and did not carry it across).
+... There is no "it is only a harness" exemption: one-off harnesses are where this fails — a scorer that holds every result in memory and prints only at the end cannot say how far along it is, and killing it discards all of the spend.
```

```diff
@@ hunk 7 — finding 7 (CLAUDE.md:161)
-Until tooling automates this, every work session follows this protocol:
+Every work session follows this protocol:
```

```diff
@@ hunk 8 — finding 8 (CLAUDE.md:233, 235)
-**Default to `Filesystem:edit_file` (or `str_replace` in CC sessions) for modifications to existing files.** ...
+**Default to `Filesystem:edit_file` (the `Edit` tool in Claude Code sessions) for modifications to existing files.** ...
-**Use `Filesystem:write_file` (full overwrite) only for:**
+**Use `Filesystem:write_file` (`Write` in Claude Code; full overwrite) only for:**
```

(The `...` in hunks 6 and 8 stand for the unchanged rest of the line.)

## Verification (for you, after taking hunks)

- Hunks 1–2, 7–8 are factual. Re-read §14, and confirm `seldon go` / `seldon closeout` cover the session start and end steps.
- Hunks 3–6 change wording, not rules. In a scratch project, run a session that would cross the §1 rule (e.g., ask for a quick hack) and one that touches `cc_tasks/`, before and after the change. Check that the behavior is unchanged: the shortcut gets a `# KLUDGE:` marker plus a task, and `.gitignore` is left alone.
- Finding 9 needs your ruling before any edit.

````

## 3. `claude -p "/doctor prompt-audit /Users/brock/GitHub/claude-skills/skills" --permission-mode plan` (exit 0), stdout

```text
Warning: this sign-in can end at any time from now until 2026-12-10. Renewing it does not move that date. Run claude auth login now, or use claude setup-token for unattended jobs.
I audited the 12 skill files and 1 script under `/Users/brock/GitHub/claude-skills/skills` against Claude Opus 5.5. They're mostly in good shape: one clear factual error, three medium fixes, and seven low-confidence flags. Nothing was edited (plan mode was on); the full report and the proposed diff are in `~/.claude/plans/prompt-audit-users-brock-githu-structured-cocke-of-7443195b-82b0-4701-9e06-b8a6568d237c.md`.

**Findings with proposed fixes:**
- **High — `writing-great-skills/GLOSSARY.md` gets the mechanics wrong.** It says you make a skill user-only by deleting its `description`, and that "there is no model-only state." Both are false:
  - **What actually happens:** without a description, Claude Code uses the body's first non-empty line and the skill stays model-invoked.
  - **The real switches:** `disable-model-invocation: true` makes a skill user-only and `user-invocable: false` makes it model-only. I confirmed this in the Claude Code skills docs.
  - **Repo evidence:** the glossary's own `SKILL.md:16` and four of your skills (`handoff`, `code-review`, `grill-me`, `writing-great-skills`) already do it the right way. The diff rewrites six passages in the glossary.
- **Medium — `writing-great-skills` tells authors to fix a weak word with a louder one** ("_relentless_" at `SKILL.md:82` and `GLOSSARY.md:199`). Current models over-apply that kind of emphasis. The rewrite points to words that name something observable, like your own _red_ and _tight_.
- **Medium — `diagnosing-bugs/SKILL.md:16`** has "Be aggressive. Be creative. Refuse to give up." The proposed hunk keeps only "Spend disproportionate effort here."
- **Medium — `code-review` caps each sub-agent report at "Under 400 words"** (lines 66 and 72). On a large diff that forces the reviewer to drop findings, and the reports are shown to you verbatim. The fix replaces the cap with "findings only, one per entry."

**Low-confidence flags (no edits proposed):**
- **Rule conflict:** `tdd:22` forbids writing a test at a seam you haven't confirmed. `diagnosing-bugs` Phase 5 has the agent pick the seam and write the test itself. `fixing-a-fault` says to follow both. You need to pick one: exempt regression tests from the seam confirmation, or add a confirmation step to Phase 5.
- **Machine-specific pointer:** `fixing-a-fault` cites "`~/GitHub/CLAUDE.md` section 7.5". That file is outside the scope so I didn't open it, and a section number breaks silently if the file is renumbered. Citing the section by its heading would be safer.
- **References to another repo:** `document-ingest` names paths, commands and a "13 tests" count that only exist in `ai-readiness-kg`.
- **Minor items:**
  - an incident story in `document-ingest`
  - "read CLAUDE.md" instructions that Claude Code already handles
  - repeated emphasis in `diagnosing-bugs`
  - `tdd` pointing to `code-review`, which the model can't invoke on its own

There was nothing in scope for tool descriptions or API request code. Each file came in with a single commit, so git history couldn't show which conflicting line is newer.

Nothing was run, so none of these changes has been measured; the plan file lists a before-and-after check for each one. Apply any hunk from the plan file you agree with.
```

## 3b. Plan file written by run 3: `~/.claude/plans/prompt-audit-users-brock-githu-structured-cocke-of-7443195b-82b0-4701-9e06-b8a6568d237c.md`

````markdown
# Prompt audit — `/Users/brock/GitHub/claude-skills/skills`

## Context
`/claude-api prompt-audit` run on the claude-skills repo's `skills/` directory. Deliverables: an audit report and a proposed diff. No edits are applied: the request didn't ask for any, and plan mode was active.

## Assumptions (Step 0)
- **Project root:** `/Users/brock/GitHub/claude-skills/skills`. The request named this directory, which is outside the working directory (`/private/tmp/sel191_audit`). It is not a symbolic link. Files outside it (`README.md`, `install.sh`) were neither read nor searched.
- **Scope:** 12 instruction files plus 1 script, all read in full. None were skipped, and there are no symbolic links in the tree.
- **Target model:** Claude Opus 5.5. These are Claude Code skills, so they are audited against the model running the audit. No skill pins its own model.
- **Git history:** available (git 2.50.1; `../.git` passed the ownership, symbolic-link, `commondir`, `alternates`, `.mailmap` and config checks). Every file has exactly one commit, so `git blame` adds nothing, and history can't say which of two conflicting lines is newer:
  - `266f396` (2026-07-10): "Initial curation from mattpocock/skills (MIT) + custom handoff skill". This covers all files except the two below.
  - `8ecfbf5` (2026-08-31): `document-ingest`.
  - `e1cd52b` (2026-12-06): `fixing-a-fault`.
- **Provider markers:** none (no OpenAI or other non-Anthropic code).
- .env files, credential files, private keys, and a coding agent's settings and MCP files are outside this audit, so a prompt or model ID kept in one may not have been checked.
- **Not checked** (outside the project, so not probed):
  - `~/GitHub/CLAUDE.md` (fixing-a-fault:12)
  - `ai-readiness-kg` paths and commands (document-ingest:102–109)
- **External fact check:** the Claude Code skills docs (code.claude.com/docs/en/skills, frontmatter reference) were fetched to verify the `description`, `disable-model-invocation` and `user-invocable` behaviour.

## Inventory (Step 1)
| File | Kind | Invocation |
|---|---|---|
| writing-great-skills/SKILL.md, GLOSSARY.md | reference skill + disclosed glossary | user (`disable-model-invocation`) |
| handoff/SKILL.md | steps | user |
| code-review/SKILL.md | steps + sub-agent briefs | user |
| grill-me/SKILL.md | alias to `/grilling` | user |
| diagnosing-bugs/SKILL.md (+ scripts/hitl-loop.template.sh) | steps | model |
| tdd/SKILL.md, tests.md, mocking.md | reference + examples | model |
| document-ingest/SKILL.md | contract + gate | model |
| fixing-a-fault/SKILL.md | add-on to diagnosing-bugs/tdd | model |
| grilling/SKILL.md | interview | model |

No tool definitions and no request-building code were found.

## Summary
These skills are in good shape. Most of the text is context, contracts and checkable completion criteria, which is the keep-list. The highest-impact findings:

1. **GLOSSARY.md describes the wrong mechanism for user-invoked skills (high).**
   - What it says: a skill becomes user-invoked by deleting its `description`, and "there is no model-only state".
   - Why that's wrong: Claude Code falls back to the body's first non-empty line when `description` is missing. `disable-model-invocation: true` is the real switch, and `user-invocable: false` is a model-only state.
   - The skill's own SKILL.md:16, and the four user-invoked skills in this repo, already use the correct mechanism.
   - A skill author following the glossary would end up with a skill that is still model-invoked, with a degraded trigger.
2. **writing-great-skills tells authors to fix a weak leading word with a louder one (_relentless_) (medium).** This is the booster register. Current models over-apply it.
3. **diagnosing-bugs:16 carries generic boosters, and code-review caps sub-agent reports at 400 words (medium).** The boosters invite over-application. The cap can truncate findings on a large diff, and those reports are shown to you verbatim.

**Counts:**
- Group 1 (dated text): 3 medium, 1 low.
- Group 2 (skill/config files): 1 high, 6 low/flag.
- Group 3 (tool descriptions): not applicable.
- Group 4 (request config): not applicable.

This audit did not run your code or prompts, so it has not measured what any change does on your project. Test each change before you rely on it.

When you remove a booster: if reasoning still looks shallow afterwards, raise `effort` in Claude Code instead of putting the emphasis back.

## Findings

### H1. Wrong invocation mechanics in the glossary (high)
- **Location:** `writing-great-skills/GLOSSARY.md:21, 27, 33, 45, 57, 97`
- **Evidence:**
  - "There is no model-only state"
  - "A skill with its **description** stripped — invisible to the agent"
  - "delete it and the skill is **user-invoked**"
  - "since neither has a description"
- **Pattern:** Group 2. It is a volatile specific (an API claim that has gone stale), and it contradicts the skill's own `SKILL.md:16` ("set `disable-model-invocation: true`; the `description` becomes human-facing").
- **Why obsolete:** both the repository and the Claude Code docs contradict it.
  - In the repo, `handoff`, `code-review`, `grill-me` and `writing-great-skills` all keep a description and set `disable-model-invocation: true`.
  - The docs say an omitted description "uses the first non-empty line of the markdown content", and `user-invocable: false` means "Only Claude can invoke the skill".
- **Action:** `rewrite` (hunks 1a–1e below).

### M1. Boosters in diagnosing-bugs (medium)
- **Location:** `diagnosing-bugs/SKILL.md:16`
- **Evidence:** "**Be aggressive. Be creative. Refuse to give up.**"
- **Pattern:** 1a, Boosters.
- **Why obsolete:** generic effort boosters over-apply on current models. Lines 47–49 already say what to try and report before giving up, and that line stays (keep-list item 11).
- **Action:** `remove` the three imperatives and keep "Spend disproportionate effort here." That sentence is a priority signal, not a booster.

### M2. Word caps on sub-agent reports (medium)
- **Location:** `code-review/SKILL.md:66, 72`
- **Evidence:** "Under 400 words."
- **Pattern:** 1b/1f (hard word caps, numeric output ceilings).
- **Why obsolete:**
  - Numeric caps tuned against older models' verbosity starve exhaustive output.
  - On a large diff, a 400-word cap forces the Standards agent to drop findings.
  - Step 5 presents these reports verbatim, so a shape instruction does the cap's real job.
- **Action:** `rewrite` (hunks 3a–3b).

### M3. Guidance that teaches the booster register (medium)
- **Location:** `writing-great-skills/SKILL.md:82`, `GLOSSARY.md:145, 199`
- **Evidence:**
  - "the fix is a stronger word (_relentless_), not a different technique"
  - "Raised by a leading word (_comprehensive_, _thorough_)"
- **Pattern:** 1a. This is guidance that generates pressure language.
- **Why obsolete:**
  - Current models over-apply intensity, and depth is controlled by `effort`.
  - The skill's own strong examples (_red_, _tight_) work because they name an observable state, not because they are louder.
  - Line 145 also calls _thorough_ a legwork lever, while line 199 calls the same word a no-op. That is an internal inconsistency.
- **Action:** `rewrite` (hunks 2a–2c).
- `grilling`'s "relentlessly" is **not** flagged. The sentences after it define the behaviour concretely (every branch, one question at a time, a recommended answer for each).

### L1. Seam gate conflicts with diagnosing-bugs Phase 5 (flag)
- **Location:** `tdd/SKILL.md:22` vs `diagnosing-bugs/SKILL.md:110–119`, chained by `fixing-a-fault/SKILL.md:10–11`.
- **Evidence:**
  - tdd: "No test is written at an unconfirmed seam."
  - diagnosing-bugs: the agent judges the "correct seam" itself and writes the failing test.
  - fixing-a-fault: diagnosing-bugs is to be followed "as written", and "`tdd` owns the failing test first".
- **Pattern:** Group 2 conflict involving an approval gate.
- **Why flagged, not fixed:** history can't order the lines, because they arrived in the same commit, and the passage that would change is a gate.
- **Decision for you:** choose one.
  - Exempt regression tests written under diagnosing-bugs from tdd's confirmation step.
  - Or add a seam confirmation to diagnosing-bugs Phase 5. Line 92's non-blocking checkpoint is a ready template.

### L2. Machine-specific pointer in fixing-a-fault (flag)
- **Location:** `fixing-a-fault/SKILL.md:12, 22`
- **Evidence:** "`~/GitHub/CLAUDE.md` section 7.5"
- **Pattern:** Group 2 volatile specifics (a hardcoded path and a section number).
- **Status:** not checked, because the path is outside the project.
- **Problem:** a section number breaks silently when that file is renumbered, and a skill installed globally points at one machine's file.
- **Suggestion:** cite the section by its heading. You know the heading; the audit could not read it.

### L3. References that only resolve in another repo (flag)
- **Location:** `document-ingest/SKILL.md:48, 102–109`
- **Evidence:**
  - "delegated to the existing PDF path"
  - the `ai-readiness-kg` paths
  - "13 tests"
  - `python -m kg.ingest.gate`
- **Pattern:** Group 2 volatile specifics.
- **Status:** not checked. These resolve only inside `ai-readiness-kg`, and the test count will drift.
- **Suggestion:** name the repo as the condition, e.g. "In `ai-readiness-kg`: …". Drop the test count.

### L4. Incident narrative in document-ingest (low, flag)
- **Location:** `document-ingest/SKILL.md:13–17`
- **Evidence:** the `slsa` story ("sat for eight days").
- **Pattern:** Group 2 history narratives.
- **Likely keep:** lines 77–79 use it as the worked proof for why both features are needed, which makes it context. Only the "sat for eight days…" clause is pure archaeology.

### L5. Instruction to read CLAUDE.md (low, flag)
- **Location:** `diagnosing-bugs/SKILL.md:10`, `tdd/SKILL.md:10`
- **Evidence:** "read `CLAUDE.md` (if it exists)"
- **Pattern:** Step 3 restates harness default behaviour. Claude Code loads `CLAUDE.md` automatically.
- **Keep:** the ADR clause and tdd's "match the domain language" purpose. The instruction may still matter under other agents that use these skills.

### L6. Repetition as reinforcement in diagnosing-bugs (low, flag)
- **Location:** `diagnosing-bugs/SKILL.md:14, 31, 41`
- **Evidence:** "This is the skill…", "the bug is 90% fixed", "a debugging superpower".
- **Pattern:** 1c, padding through repetition.
- This is rhetorical restatement of one meaning, which is the skill's own **duplication** failure mode.

### L7. Pointer to a skill the model can't invoke (low, flag)
- **Location:** `tdd/SKILL.md:36` (plus the description on line 3)
- **Evidence:**
  - "It belongs to the review stage (see the `code-review` skill)"
  - the description triggers on "red-green-refactor"
- **Pattern:** Group 2 (an unreachable pointer).
- **Problem:** `code-review` is `disable-model-invocation: true`, so the model can't invoke it. The pointer can only be followed by telling the user to run `/code-review`.
- Also, the trigger phrase advertises the refactor step that the body excludes.

### Not flagged
These are on the keep-list:
- handoff's checklist and completion criterion
- diagnosing-bugs' phase gates (order matters) and Phase 6 checklist (specific checks)
- code-review's smell baseline (reference data) and parallel sub-agent design (the context-isolation reason is stated)
- document-ingest's thresholds and the "Invent no third" line (cited provenance)
- grilling's one-question-at-a-time and "do not enact" gate (the skill's purpose)
- grill-me as an alias (zero context load)

## Proposed diff
There is one finding per hunk. Removal check: none of "400 words", "Refuse to give up" or "_relentless_" appears anywhere else under `skills/`. The repo-root README was not searched.

**1a — H1** `writing-great-skills/GLOSSARY.md:21`
```diff
-A skill that keeps its **description** field, so the agent can see it and fire it autonomously — and the human can still type its name, so model-invocation always _includes_ user reach. There is no model-only state: a description only ever _adds_ agent discovery, never removes the human's. Pays a permanent **context load** ...
+A skill whose **description** is loaded into the agent's context (the default — no `disable-model-invocation`), so the agent can see it and fire it autonomously — and the human can still type its name. (`user-invocable: false` makes a model-only skill: hidden from the `/` menu, still agent-reachable.) Pays a permanent **context load** ...
```
In the same paragraph, change the closing clause "if it never fires except by hand, drop the description and pay no context load." to "if it never fires except by hand, set `disable-model-invocation: true` and pay no context load."

**1b — H1** `GLOSSARY.md:27`
```diff
-A skill with its **description** stripped — invisible to the agent and reachable only by the human typing its name (user-_only_, where **model-invoked** is user-_and-agent_). Trades agent-discoverability for zero **context load**. Because it has no description, nothing but the human can reach it: no other skill can fire it.
+A skill with `disable-model-invocation: true` — its **description** is kept out of the agent's context, so it is reachable only by the human typing its name (user-_only_, where **model-invoked** is user-_and-agent_), and its description becomes a human-facing one-line summary. Trades agent-discoverability for zero **context load**. Because the agent cannot invoke it, no other skill can fire it either.
```

**1c — H1** `GLOSSARY.md:33`
```diff
-... Its mere presence _is_ the invocation axis: keep it and the skill is model-invoked (and reachable by other skills); delete it and the skill is **user-invoked**, reachable only by the human. ...
+... Whether it is loaded _is_ the invocation axis: loaded (the default) and the skill is model-invoked (and reachable by other skills); kept out with `disable-model-invocation: true` and the skill is **user-invoked**, reachable only by the human. Deleting the field does not do this — Claude Code then uses the body's first non-empty line as the description. ...
```

**1d — H1** `GLOSSARY.md:45, 57`
```diff
-... What **user-invoked** skills escape by having no description, ...
+... What **user-invoked** skills escape by keeping their description out of context, ...
-... user-invoked skills have no **description**, so nothing but the human can reach them. ...
+... user-invoked skills keep their **description** out of the agent's context, so nothing but the human can reach them. ...
```

**1e — H1** `GLOSSARY.md:97`
```diff
-... the only shared home two **user-invoked** skills can use, since neither has a description and so neither can fire the other.
+... the only shared home two **user-invoked** skills can use, since neither is agent-invocable and so neither can fire the other.
```

**2a — M3** `writing-great-skills/SKILL.md:82`
```diff
-... A weak leading word (_be thorough_ when the agent is already thorough-ish) is a no-op; the fix is a stronger word (_relentless_), not a different technique.
+... A weak leading word (_be thorough_ when the agent is already thorough-ish) is a no-op; the fix is a word that names an observable behaviour or state (_red_, _tight_), not a louder intensifier — current models over-apply emphasis, and depth is set with effort, not volume.
```

**2b — M3** `GLOSSARY.md:199`
```diff
-... A leading word too weak to beat the default is a no-op (_be thorough_ when the agent is already thorough-ish), and the fix is a stronger word that passes the verdict (_relentless_), not a different technique. ...
+... A leading word too weak to beat the default is a no-op (_be thorough_ when the agent is already thorough-ish), and the fix is a word that names an observable behaviour (_red_, _tight_) and so passes the verdict — not a louder one, since intensifiers over-apply on current models. ...
```

**2c — M3** `GLOSSARY.md:145`
```diff
-... Raised by a leading word (_comprehensive_, _thorough_) or a **completion criterion** that demands the work be exhaustive — including ...
+... Raised by a **completion criterion** that demands the work be exhaustive ("every modified model accounted for") — including ...
```

**3a — M2** `code-review/SKILL.md:66`
```diff
-... Skip anything tooling enforces. Under 400 words."
+... Skip anything tooling enforces. Findings only, one per entry — this report is shown to the user verbatim."
```

**3b — M2** `code-review/SKILL.md:72`
```diff
-... Quote the spec line for each finding. Under 400 words."
+... Quote the spec line for each finding. Findings only, one per entry — this report is shown to the user verbatim."
```

**4 — M1** `diagnosing-bugs/SKILL.md:16`
```diff
-Spend disproportionate effort here. **Be aggressive. Be creative. Refuse to give up.**
+Spend disproportionate effort here.
```

## Verification
The audit ran no code. To check the changes:
- **H1:** re-read GLOSSARY against SKILL.md:15–16 and the docs. Then confirm `/skills` in Claude Code shows `handoff`, `code-review`, `grill-me` and `writing-great-skills` as user-only. That is a fact check, not a behaviour probe.
- **M2:** run `/code-review` on a large diff (more than 20 files) before and after the change. Compare the finding counts and check whether the Standards report gets cut off.
- **M1 and M3:** run `diagnosing-bugs` on one real hard bug before and after. Check that Phase 1 still produces a red-capable command, and compare the turns and tool calls used.
- **L1:** your decision. After you choose, re-read `fixing-a-fault`, `diagnosing-bugs` and `tdd` together to confirm a single rule governs the first failing test.

````
