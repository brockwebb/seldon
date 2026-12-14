"""SEL-251 step 1/4: run `rereferenced` on CTAI-102's lines 13 and 35 (the filing's section 1) plus a glob line."""
import sys
import tempfile
from pathlib import Path

from seldon.core import ooda as O

OLD_STEM = "2026-12-10_CTAI-100_bastani_2025_reopened_and_admitted_by_ctai099_is_extracted_and_its_release_sealed"
NEW_STEM = OLD_STEM.replace("CTAI-100", "CTAI-102")
TEXT = ("**Touches:** graphs/critical-thinking-evidence/, docs/evidence/ctai100/, scripts/ctai100/\n"
        '- `check: sh -c "grep -q cand_bastani2025 docs/evidence/ctai100/spot_check.md"` passes.\n'
        "Glob and read every sibling `*CTAI-100*ADDENDUM*.md` first.\n")

kw = {}
if len(sys.argv) > 1 and sys.argv[1] == "--project":
    kw["project_dir"] = Path(tempfile.mkdtemp())
out, changes = O.rereferenced(TEXT, OLD_STEM, NEW_STEM, "CTAI-100", "CTAI-102", **kw)
print("## Input\n\n```\n" + TEXT + "```\n")
print("## Output\n\n```\n" + out + "```\n")
print(f"## Changes ({len(changes)})\n")
for c in changes:
    print(f"- line {c['line']}: `{c['before']}` -> `{c['after']}`")
