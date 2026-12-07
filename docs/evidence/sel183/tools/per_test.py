"""SEL-183: per-test seconds for named test files from a JUnit XML (markdown table rows)."""
import sys
import xml.etree.ElementTree as ET

junit = sys.argv[1]
files = set(sys.argv[2:])
root = ET.parse(junit).getroot()
rows = {}
for tc in root.iter("testcase"):
    cls = tc.get("classname", "")
    stem = next((p for p in cls.split(".") if p.startswith("test_")), cls)
    if stem in files:
        rows.setdefault(stem, []).append((tc.get("name"), float(tc.get("time") or 0)))
for stem in sys.argv[2:]:
    r = rows.get(stem, [])
    print(f"## {stem}: {len(r)} tests, {sum(t for _, t in r):.0f} s")
    for name, t in sorted(r, key=lambda x: -x[1]):
        print(f"- {name}: {t:.1f} s")
