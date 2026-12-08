"""SEL-191 step 3: write classification.csv from the live ~/GitHub/CLAUDE.md.

Each row is a line range of the live file (1-based, inclusive). The script reads the live file, computes each range's
bytes (UTF-8, newlines included), and refuses to write unless the ranges cover every line exactly once and every row has
a class from the task's five and a non-empty destination. Run: python3 docs/evidence/sel191/build_classification.py
"""
import csv
import hashlib
import pathlib
import sys

LIVE = pathlib.Path.home() / "GitHub" / "CLAUDE.md"
OUT = pathlib.Path(__file__).with_name("classification.csv")
CLASSES = {"keep", "skill", "pointer", "stale", "duplicate"}
P = "CLAUDE.proposed.md"
SK = "~/GitHub/claude-skills/skills"
MOTHBALL = "~/.wintermute/handoffs/2026-09-10_mothball-and-next-thread.md (cited as DI-135 in squiddy/docs/DECISIONS_INHERITED.md:209)"
REG = "~/GitHub/factory/registry.md (no row; no directory under ~/GitHub)"

ROWS = [
    (1, 4, "title, scope", "keep", f"{P} lines 1-3", "true for every session under ~/GitHub (criteria C2.1); operator wording. Audit finding 4 (\"No exceptions\" vs the spike exception) left for the operator, see RESULT"),
    (5, 6, "separator", "keep", f"{P}: removed as formatting; headings separate sections", "a --- rule carries no instruction; removing all 17 saves 34 lines"),
    (7, 10, "1 heading, para 1", "keep", f"{P} section 1", "every session (C2.1); operator wording kept; audit finding 5 (booster tone) left for the operator"),
    (11, 12, "1 para 2", "keep", f"{P} section 1", "every session"),
    (13, 16, "1 spike exception, separator", "keep", f"{P} section 1", "every session; the KLUDGE/HACK marker is a convention not derivable from code (C2.7)"),
    (17, 20, "2 heading, rule", "keep", f"{P} section 2", "every session that writes code (C2.1)"),
    (21, 21, "2 bullet credentials", "keep", f"{P} section 2", "every session"),
    (22, 22, "2 bullet feature flags", "keep", f"{P} section 2", "every session"),
    (23, 23, "2 bullet paths", "keep", f"{P} section 2", "every session"),
    (24, 24, "2 bullet model names", "keep", f"{P} section 2", "every session"),
    (25, 26, "2 bullet magic numbers", "keep", f"{P} section 2", "every session"),
    (27, 30, "2 closing rule, separator", "keep", f"{P} section 2", "every session"),
    (31, 34, "3 heading, para", "keep", f"{P} section 3", "every session"),
    (35, 36, "3 What Gets Documented heading", "keep", f"{P} section 3", "every session"),
    (37, 37, "3 bullet ADs", "keep", f"{P} section 3", "decision convention not in code (C2.4)"),
    (38, 38, "3 bullet why not what", "keep", f"{P} section 3", "convention that differs from tool default (C2.7)"),
    (39, 39, "3 bullet handoffs", "keep", f"{P} section 3", "every session ends with or without one; one line"),
    (40, 40, "3 bullet CC task files", "keep", f"{P} section 3", "one line naming where tasks live; the standard itself moved to writing-a-cc-task"),
    (41, 41, "3 bullet results", "keep", f"{P} section 3", "every session that produces a number"),
    (42, 43, "3 bullet dogfood", "keep", f"{P} section 3", "every session"),
    (44, 45, "3 What Does NOT Count heading", "keep", f"{P} section 3", "every session"),
    (46, 46, "3 bullet prose summaries", "keep", f"{P} section 3", "every session"),
    (47, 47, "3 bullet stale comments", "keep", f"{P} section 3", "every session"),
    (48, 48, "3 bullet README", "keep", f"{P} section 3", "every session"),
    (49, 52, "3 bullet TODO, separator", "keep", f"{P} section 3", "every session"),
    (53, 56, "4 heading, rule", "keep", f"{P} section 4", "every session that writes code"),
    (57, 57, "4 bullet silent failures", "keep", f"{P} section 4", "every session"),
    (58, 58, "4 bullet broad except", "keep", f"{P} section 4", "every session"),
    (59, 59, "4 bullet fail loud", "keep", f"{P} section 4", "every session"),
    (60, 60, "4 bullet env vars", "keep", f"{P} section 4", "every session"),
    (61, 64, "4 bullet validate inputs, separator", "keep", f"{P} section 4", "every session"),
    (65, 66, "5 heading", "keep", f"{P} section 5", "every session"),
    (67, 67, "5 bullet every feature has tests", "keep", f"{P} section 5", "every session"),
    (68, 68, "5 bullet behavior not implementation", "keep", f"{P} section 5", "every session; audit low-confidence flag 10 left for the operator"),
    (69, 69, "5 bullet run the touched tests", "keep", f"{P} section 5", "corrected by the operator 2026-12-08 07:29 EST (C2.5); every session"),
    (70, 70, "5 bullet test before fix", "keep", f"{P} section 5", "every session"),
    (71, 74, "5 bullet integration tests, separator", "keep", f"{P} section 5", "every session"),
    (75, 76, "6 heading", "keep", f"{P} section 6 heading", "kept so `CLAUDE.md` section 6 references in other repositories still resolve; the body below it is a one-line pointer"),
    (77, 78, "6 intro line", "skill", f"new skill project-conventions ({SK}/project-conventions/SKILL.md); pointer line in {P} section 6", "needed only when creating a project or a standard directory (C3.4)"),
    (79, 92, "6 project layout tree", "skill", f"new skill project-conventions; pointer line in {P} section 6", "a directory layout (C5.2); `seldon project new` writes it (seldon CLAUDE.md, SEL-019); needed only when creating one"),
    (93, 94, "6.1 heading", "keep", f"{P} section 6.1", "corrected by operator rulings three times (C2.5); decision not in the repo (C2.4)"),
    (95, 102, "6.1 body through '`seldon verify` refuses (AD-039).'", "keep", f"{P} section 6.1", "operator wording kept; line 102's second sentence is the next row"),
    (103, 104, "6.1 'The earlier \"gitignored\" rule ... withdrawn.' (starts on line 102)", "stale", "dropped; the withdrawn rule is no longer in the file", "names a rule the reader never sees (C6.3); prompt-audit finding 2 (doctor_output.md 2b). Evidence: the live file holds no gitignored rule for these directories"),
    (105, 106, "6 Naming Conventions heading", "skill", f"new skill project-conventions; pointer line in {P} section 6", "needed only when naming a file or branch (C3.4)"),
    (107, 107, "6 naming CC task files", "skill", "new skill project-conventions", "situational; `seldon cc register` also enforces the stem"),
    (108, 108, "6 naming handoff files", "skill", "new skill project-conventions", "situational; `seldon handoff` names the file"),
    (109, 109, "6 naming ADs", "skill", "new skill project-conventions", "situational"),
    (110, 110, "6 naming PL items", "skill", "new skill project-conventions", "situational"),
    (111, 112, "6 naming branches", "skill", "new skill project-conventions", "situational; dispatched sessions run on worktree-<name> branches the CLI names"),
    (113, 114, "6 Git Hygiene heading", "keep", f"{P} section 6 Git Hygiene", "every session commits (C2.1)"),
    (115, 115, "Git bullet credentials", "keep", f"{P} Git Hygiene", "every session"),
    (116, 116, "Git bullet large data", "keep", f"{P} Git Hygiene", "every session"),
    (117, 117, "Git bullet commit messages", "keep", f"{P} Git Hygiene", "every session"),
    (118, 121, "Git bullet generated files, separator", "keep", f"{P} Git Hygiene", "every session"),
    (122, 125, "7 heading, rule", "keep", f"{P} section 7", "every session that builds anything"),
    (126, 129, "7 closing line, separator", "keep", f"{P} section 7", "every session that builds anything"),
    (130, 131, "7.5 heading", "keep", f"{P} section 7.5 heading with a one-line pointer", "kept so `section 7.5` references (fixing-a-fault, other repos) still resolve"),
    (132, 133, "7.5 para 1", "skill", f"new skill reading-prior-art ({SK}/reading-prior-art/SKILL.md)", "binds only sessions that build in a mature domain (C3.4); its cross-reference to section 14 was wrong (audit finding 1) and is corrected in the skill"),
    (134, 135, "7.5 para 2", "skill", "new skill reading-prior-art", "situational elaboration; the always-true rule (prior art first) is in ~/.claude/CLAUDE.md section 1 and the UserPromptSubmit doctrine hook"),
    (136, 137, "7.5 para 3", "skill", "new skill reading-prior-art", "situational"),
    (138, 141, "7.5 para 4, separator", "skill", "new skill reading-prior-art", "situational"),
    (142, 143, "8 heading", "keep", f"{P} section 8", "every session that adds a dependency"),
    (144, 144, "8 bullet frameworks", "keep", f"{P} section 8", "decision not in the repo (C2.4)"),
    (145, 145, "8 bullet stdlib first", "keep", f"{P} section 8", "every session"),
    (146, 146, "8 bullet dependency liability", "keep", f"{P} section 8", "every session"),
    (147, 150, "8 bullet languages, separator", "keep", f"{P} section 8", "every session"),
    (151, 154, "9 heading, AD-003", "keep", f"{P} section 9", "decision not in the repo being worked (C2.4); AD-003 is seldon/docs/design/seldon_architectural_decisions.md:53"),
    (155, 158, "9 rationale, separator", "keep", f"{P} section 9", "rationale (C2.7)"),
    (159, 162, "10 heading, intro", "keep", f"{P} section 10", "every session. Audit finding 7 ('Until tooling automates this') left for the operator"),
    (163, 163, "10 Start label", "keep", f"{P} section 10", "every session"),
    (164, 164, "10 Start 1: read the project's CLAUDE.md", "duplicate", "Claude Code loads it (code_claude_docs_memory.md:40, :64); `seldon go` prints it for Desktop (seldon/commands/go.py:138)", "already in context by both routes (C6.4)"),
    (165, 165, "10 Start 2: latest handoff", "keep", f"{P} section 10 Start 1", "every session"),
    (166, 166, "10 Start 3: seldon go", "keep", f"{P} section 10 Start 2", "every session"),
    (167, 168, "10 Start 4: critical path", "keep", f"{P} section 10 Start 3", "every session"),
    (169, 169, "10 During label", "keep", f"{P} section 10", "every session"),
    (170, 170, "10 During: register results", "keep", f"{P} section 10", "every session"),
    (171, 171, "10 During: track tasks", "keep", f"{P} section 10", "every session"),
    (172, 172, "10 During: file placement", "keep", f"{P} section 10", "every session"),
    (173, 174, "10 During: paper prose", "duplicate", "section 13, now skill paper-authoring (pointer in section 13)", "restates section 13 and says 'See Section 13' (C6.4)"),
    (175, 175, "10 End label", "keep", f"{P} section 10", "every session"),
    (176, 176, "10 End 1: closeout", "keep", f"{P} section 10", "every session; `seldon closeout` exists (seldon --help)"),
    (177, 177, "10 End 2: handoff", "keep", f"{P} section 10", "every session"),
    (178, 178, "10 End 3: checkboxes", "keep", f"{P} section 10", "every session"),
    (179, 180, "10 End 4: commit and push", "keep", f"{P} section 10", "every session; dispatched sessions are told by their launch prompt not to push, which is the more specific instruction"),
    (181, 184, "10 context switching, separator", "keep", f"{P} section 10", "every session"),
    (185, 186, "11 heading", "keep", f"{P} section 11 heading with a one-line pointer", "kept so `section 11` references still resolve"),
    (187, 188, "11 intro", "skill", f"new skill writing-a-cc-task ({SK}/writing-a-cc-task/SKILL.md)", "binds only a session writing or reviewing a task file (C3.4); dispatched sessions execute tasks, they do not write them"),
    (189, 189, "11 bullet date and project", "skill", "new skill writing-a-cc-task", "situational"),
    (190, 190, "11 bullet goal", "skill", "new skill writing-a-cc-task", "situational"),
    (191, 191, "11 bullet prerequisites", "skill", "new skill writing-a-cc-task", "situational"),
    (192, 192, "11 bullet steps", "skill", "new skill writing-a-cc-task", "situational"),
    (193, 193, "11 bullet success criteria", "skill", "new skill writing-a-cc-task", "situational"),
    (194, 194, "11 bullet what NOT to do", "skill", "new skill writing-a-cc-task", "situational"),
    (195, 195, "11 bullet new files get new names", "skill", "new skill writing-a-cc-task", "situational; conflicts with section 14 lines 235-237 (audit finding 9), not settled here, see RESULT"),
    (196, 199, "11 bullet checkpoint plan, separator", "skill", "new skill writing-a-cc-task (cites checkpointed-runs)", "situational"),
    (200, 205, "12 sci-fi names", "keep", f"{P} section 12", "naming rule for every session; the four names are kept as the operator's examples although Hermes and LeStat have no repository (the rule is about not renaming)"),
    (206, 207, "13 heading", "keep", f"{P} section 13 heading with a one-line pointer", "kept so `section 13` / `§13` references (5+ in other repos) still resolve"),
    (208, 209, "13 scope line", "skill", f"new skill paper-authoring ({SK}/paper-authoring/SKILL.md)", "only matters in paper/ directories (C5.1, C3.4)"),
    (210, 211, "13 never write literal numbers", "skill", "new skill paper-authoring; the rule is also restated in the section 13 pointer line", "situational; restated as the guard in case the skill does not fire"),
    (212, 213, "13 read conventions.md", "skill", "new skill paper-authoring", "situational"),
    (214, 214, "13 QC label", "skill", "new skill paper-authoring", "situational multi-step procedure (C3.1)"),
    (215, 215, "13 QC paper audit", "skill", "new skill paper-authoring", "situational"),
    (216, 216, "13 QC build --no-render", "skill", "new skill paper-authoring", "situational"),
    (217, 218, "13 QC build", "skill", "new skill paper-authoring", "situational"),
    (219, 219, "13 reference syntax label", "skill", "new skill paper-authoring", "situational reference"),
    (220, 220, "13 result value", "skill", "new skill paper-authoring", "situational reference"),
    (221, 221, "13 result units", "skill", "new skill paper-authoring", "situational reference"),
    (222, 222, "13 figure", "skill", "new skill paper-authoring", "situational reference"),
    (223, 224, "13 cite", "skill", "new skill paper-authoring", "situational reference"),
    (225, 228, "13 config files, separator", "skill", "new skill paper-authoring", "situational reference"),
    (229, 230, "14 heading", "keep", f"{P} section 14", "every session edits files"),
    (231, 232, "14 never overwrite unread", "keep", f"{P} section 14", "every session"),
    (233, 234, "14 default to edit", "keep", f"{P} section 14 ('or `str_replace` in CC sessions' becomes 'the `Edit` tool in Claude Code sessions')", "every session; the tool name was stale (audit finding 8): Claude Code's tools are Edit and Write (this session's tool list)"),
    (235, 235, "14 write_file only for", "keep", f"{P} section 14 ('(`Write` in Claude Code; full overwrite)')", "every session; same tool-name correction"),
    (236, 236, "14 new files", "keep", f"{P} section 14", "every session"),
    (237, 238, "14 announced rewrites", "keep", f"{P} section 14", "every session; conflicts with section 11 line 195 (audit finding 9), see RESULT"),
    (239, 240, "14 dispatch a CC task for large edits", "skill", "new skill writing-a-cc-task, section 'When to dispatch instead of editing inline'", "binds only a coordinating (Desktop) session deciding whether to dispatch (C3.4)"),
    (241, 241, "14 Seldon-tracked artifact label", "keep", f"{P} section 14", "every repository under ~/GitHub that a session works in is Seldon-active (factory/registry.md); a gotcha (C2.6)"),
    (242, 242, "14 step read", "keep", f"{P} section 14", "as above"),
    (243, 243, "14 step dry-run", "keep", f"{P} section 14", "as above"),
    (244, 244, "14 step apply", "keep", f"{P} section 14", "as above"),
    (245, 246, "14 step verify", "keep", f"{P} section 14", "as above"),
    (247, 248, "14 the principle", "keep", f"{P} section 14", "rationale (C2.7)"),
    (249, 252, "14 data loss, separator", "keep", f"{P} section 14", "rationale"),
    (253, 254, "15 heading", "keep", f"{P} section 15 heading with a one-line pointer naming scope and trigger", "kept so `section 15` references (8 in other repos) still resolve"),
    (255, 256, "15 scope", "skill", f"new skill checkpointed-runs ({SK}/checkpointed-runs/SKILL.md); its scope sentence is also in the section 15 pointer line as the trigger", "binds only sessions that write or run such a loop (C3.4); the scope list is the trigger, so it stays in the pointer"),
    (257, 258, "15 solved problem", "skill", "new skill checkpointed-runs", "situational"),
    (259, 259, "15.1 persist per unit", "skill", "new skill checkpointed-runs", "multi-step procedure (C3.1)"),
    (260, 260, "15.2 deterministic keys", "skill", "new skill checkpointed-runs", "procedure"),
    (261, 261, "15.3 progress", "skill", "new skill checkpointed-runs", "procedure"),
    (262, 262, "15.4 pilot", "skill", "new skill checkpointed-runs", "procedure"),
    (263, 263, "15.5 ceilings", "skill", "new skill checkpointed-runs", "procedure"),
    (264, 264, "15.6 partial results", "skill", "new skill checkpointed-runs", "procedure"),
    (265, 265, "15.7 failures are rows", "skill", "new skill checkpointed-runs", "procedure"),
    (266, 267, "15.8 tested", "skill", "new skill checkpointed-runs", "procedure"),
    (268, 269, "15 Desktop's and CC's obligation", "skill", "new skill checkpointed-runs", "situational"),
    (270, 273, "15 design docs, separator", "skill", "new skill checkpointed-runs", "situational"),
    (274, 275, "16 heading", "keep", f"{P} section 16", "kept so `section 16` references still resolve"),
    (276, 277, "16 follow diagnosing-bugs and fixing-a-fault", "keep", f"{P} section 16", "already the one-line pointer form the sources describe (C3.5); operator wording"),
    (278, 279, "16 'In short' summary", "duplicate", f"skill fixing-a-fault ({SK}/fixing-a-fault/SKILL.md), sections 'Before', 'Do what the sources say', 'The hypothesis', 'Parameters', 'After it lands', 'When the operator sees it', 'The evidence trail'", "every clause is in the skill line 276 points to (C6.4)"),
    (280, 283, "16 task file that changes machinery, separator", "skill", "new skill writing-a-cc-task, section 'A task that changes machinery'; also fixing-a-fault 'The evidence trail'", "binds only a session writing a task file (C3.4)"),
    (284, 285, "Cross-Project Architecture heading", "pointer", f"{P} 'Cross-Project Architecture' one line -> ~/GitHub/factory/registry.md", "architecture overview (C5.3); the registry is kept current (corrected 2026-11-25 by FAC-13)"),
    (286, 287, "table header", "pointer", "~/GitHub/factory/registry.md", "reference material"),
    (288, 288, "row Seldon", "pointer", "~/GitHub/factory/registry.md row 'seldon'", "reference material; the registry has the current role"),
    (289, 289, "row Wintermute", "stale", MOTHBALL, "listed as a live system; mothballed 2026-09-10; no row in factory/registry.md"),
    (290, 290, "row LeStat", "stale", REG, "no repository and no registry row"),
    (291, 291, "row Hermes", "stale", REG, "no repository and no registry row"),
    (292, 293, "row ClaudeClaw", "stale", REG, "no repository and no registry row"),
    (294, 297, "database rule, separator", "keep", f"{P} Cross-Project Architecture line ('Each system has its own database' and the Wintermute v1 lesson)", "decision not in the repo (C2.4). Its middle sentence 'Cross-project connections go through Wintermute' is dropped as stale: " + MOTHBALL),
    (298, 298, "constitution line", "keep", f"{P} last line", "every session; precedence statement"),
]


def main() -> int:
    lines = LIVE.read_text(encoding="utf-8").splitlines(keepends=True)
    seen = []
    for s, e, *_ in ROWS:
        seen.extend(range(s, e + 1))
    expected = list(range(1, len(lines) + 1))
    if seen != expected:
        missing = sorted(set(expected) - set(seen))
        dup = sorted({n for n in seen if seen.count(n) > 1})
        print(f"REFUSED: coverage wrong; missing {missing[:20]} duplicated {dup[:20]} order_ok={sorted(seen) == seen}")
        return 1
    bad = [r for r in ROWS if r[3] not in CLASSES or not r[4].strip()]
    if bad:
        print(f"REFUSED: bad class or empty destination: {bad}")
        return 1
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["section", "line_range", "bytes", "class", "destination", "reason"])
        for s, e, sec, cls, dest, why in ROWS:
            b = sum(len(l.encode("utf-8")) for l in lines[s - 1:e])
            w.writerow([sec, f"{s}-{e}", b, cls, dest, why])
    total = {}
    for s, e, _, cls, *_ in ROWS:
        b = sum(len(l.encode("utf-8")) for l in lines[s - 1:e])
        n = e - s + 1
        t = total.setdefault(cls, [0, 0, 0])
        t[0] += 1; t[1] += n; t[2] += b
    sha = hashlib.sha256(LIVE.read_bytes()).hexdigest()
    print(f"live {LIVE} lines={len(lines)} bytes={LIVE.stat().st_size} sha256={sha}")
    for cls, (rows, n, b) in sorted(total.items()):
        print(f"{cls:10s} rows={rows:3d} lines={n:3d} bytes={b:6d}")
    print(f"rows={len(ROWS)} empty_destinations=0 -> {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
