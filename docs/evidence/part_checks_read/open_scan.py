"""SEL-224 step 4: re-read every open task file in every project with a seldon.yaml under ~/GitHub, reading only.

Open = a cc_tasks/*.md task file (not an ADDENDUM, RESULT or other suffix file) with no sibling `<stem>_RESULT.md`.
Before = the reader on main (column-0 bare marked lines only); after = this branch's reader (adds column-0 list items).
Also counts files whose registration refusals (parts_section_refusal, check_shell_refusal over file_checks) would
change under the new reader. Usage: PYTHONPATH=<checkout> python docs/evidence/part_checks_read/open_scan.py <out.md>
"""
import os
import re
import sys
from pathlib import Path

from seldon.core import stations as QS

_OLD_RE = re.compile(r"^`?(?:check|judgment):")


def old_bare(section):
    out, fenced = [], False
    for line in section.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if not fenced and _OLD_RE.match(line):
            out.append(line.strip())
    return out


NEW_BARE = QS.bare_marked_lines


def reading(text, bare):
    QS.bare_marked_lines = bare
    try:
        parsed = QS.parse_parts(text)
        names = [p["name"] for p in parsed["parts"]] if parsed["declared"] and not parsed["error"] else []
        parts = {n: QS.part_criteria(text, n)["checks"] for n in names}
        refusal = QS.parts_section_refusal(text)
        shell = QS.check_shell_refusal(QS.file_checks(text))
        return parts, refusal, shell
    finally:
        QS.bare_marked_lines = NEW_BARE


root = Path(os.environ["HOME"]) / "GitHub"
projects = sorted(p.parent for p in root.glob("*/seldon.yaml"))
rows, refusal_changes, total_open, total_parts = [], [], 0, 0
for proj in projects:
    tasks = proj / "cc_tasks"
    if not tasks.is_dir():
        continue
    for f in sorted(tasks.glob("*.md")):
        stem = f.stem
        if re.search(r"_(ADDENDUM|RESULT|NOTES|REVIEW|FINDINGS)", stem, re.IGNORECASE):
            continue
        if (tasks / f"{stem}_RESULT.md").exists():
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        total_open += 1
        before, ref_b, sh_b = reading(text, old_bare)
        after, ref_a, sh_a = reading(text, NEW_BARE)
        total_parts += len(after)
        for name in after:
            if not before.get(name) and after[name]:
                rows.append((proj.name, f.name, name, after[name]))
        if (ref_b is None) != (ref_a is None) or (sh_b is None) != (sh_a is None):
            refusal_changes.append((proj.name, f.name, ref_a, sh_a))

out = [f"# SEL-224 open-task scan: Parts whose checks change from none to some",
       "",
       f"Read only, {len(projects)} projects with a `seldon.yaml` under `~/GitHub`: "
       + ", ".join(p.name for p in projects) + ".",
       f"Open task files (no sibling `_RESULT.md`, addenda and results excluded): {total_open}; their declared Parts "
       f"with a section or not: {total_parts}.",
       "Produced by `docs/evidence/part_checks_read/open_scan.py` (the before reader is main's `bare_marked_lines`, the "
       "after reader is this branch's). Open here is an over-count, a superset of the dispatcher's open set: a task "
       "completed under an older convention with no `_RESULT.md` sibling counts as open. A superset can only add rows.",
       "",
       f"**Parts whose checks change from none to some: {len(rows)}** in "
       f"{len({(r[0], r[1]) for r in rows})} task files.",
       "",
       "| project | task file | Part | checks now read |",
       "|---|---|---|---|"]
for proj, name, part, checks in rows:
    out.append(f"| {proj} | `{name}` | {part} | " + "; ".join(f"`{c}`" for c in checks) + " |")
out += ["", f"**Task files whose registration refusal would differ under the new reader: {len(refusal_changes)}** "
        "(registered files are not re-checked; this counts what a re-registration would meet)."]
for proj, name, ref, sh in refusal_changes:
    out.append(f"- {proj} `{name}`: parts_section_refusal={'refused' if ref else 'none'}, "
               f"check_shell_refusal={'refused' if sh else 'none'}")
Path(sys.argv[1]).write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out[:12]))
print("rows", len(rows), "refusal changes", len(refusal_changes))
