"""SEL-242 Part A step 2: list the test files of release and promotion, of the check-in (`seldon.core.stations`) and of
`hooks.ensure_installed`, found BY IMPORT, with each file's tests and test-seconds from one gate JUnit.

SEL-183's `docs/evidence/sel183/tools/per_test_seconds.py` reads seconds per named file; this finds the names first.
A file is in a group when its source matches the group's import pattern. For each file it also says whether the file
runs a whole dispatcher pass (imports `tests/dispatch_scaffold.py` or `stations_scaffold.py`, or calls
`dispatch_once`/`_dispatch_once`), because a port or rule seam only retires or stands in for whole-pass time.

Usage: python list_files.py <junit.xml> <tests_dir>
"""
import collections
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

GROUPS = {
    # The release module (`seldon/release.py`) and its command (`seldon/commands/release.py`): pin, build, promotion.
    "release": re.compile(r"seldon\.release\b|from seldon import [^\n]*\brelease\b|seldon\.commands\.release\b"
                          r"|from seldon\.commands import [^\n]*\brelease\b"),
    # The check-in's stations module.
    "check-in": re.compile(r"seldon\.core\.stations\b|from seldon\.core import [^\n]*\bstations\b"),
    # The commit gate's installer, which every pass asks first (SEL-239).
    "ensure_installed": re.compile(r"\bensure_installed\b"),
}
WHOLE_PASS = re.compile(r"dispatch_scaffold|stations_scaffold|dispatch_once\b|_dispatch_once\b|\"dispatch\", \"run\""
                        r"|'dispatch', 'run'")

junit, tests_dir = Path(sys.argv[1]), Path(sys.argv[2])
per_file = collections.defaultdict(lambda: [0, 0.0])
total = 0.0
for tc in ET.parse(junit).getroot().iter("testcase"):
    stem = next((p for p in tc.get("classname", "").split(".") if p.startswith("test_")), None)
    t = float(tc.get("time") or 0)
    total += t
    if stem:
        per_file[stem][0] += 1
        per_file[stem][1] += t

print(f"JUnit: {junit.name}; {sum(n for n, _ in per_file.values())} tests, {total:.0f} test-seconds\n")
for group, pat in GROUPS.items():
    rows = []
    for p in sorted(tests_dir.glob("test_*.py")):
        src = p.read_text(errors="replace")
        if pat.search(src):
            n, s = per_file.get(p.stem, (0, 0.0))
            rows.append((s, n, p.stem, bool(WHOLE_PASS.search(src))))
    rows.sort(reverse=True)
    s_all = sum(r[0] for r in rows)
    s_wp = sum(r[0] for r in rows if r[3])
    print(f"## {group}: {len(rows)} files, {s_all:.0f} test-seconds ({100 * s_all / total:.1f} %); "
          f"whole-pass files {s_wp:.0f} s\n")
    print("| File | Tests | Test-seconds | Whole pass |\n|---|---|---|---|")
    for s, n, stem, wp in rows:
        print(f"| {stem} | {n} | {s:.1f} | {'yes' if wp else 'no'} |")
    print()
