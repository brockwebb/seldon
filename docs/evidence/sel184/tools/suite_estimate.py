"""SEL-184 step 4: the whole-suite saving, ESTIMATED (this session may not run the whole suite; the merge gate's JUnit is
the measurement).

The files a change to `controls.try_limits` selects (the reach table, as `docs/evidence/sel183/tools/reach_share.py`
reads it) are split by how their projects are built:
- stand-in: the file calls `make_project` without `real_probe=True` somewhere, or uses `tests/test_dispatch_launch.py`'s
  `project` fixture (defines none of its own and imports from it);
- real: everything else (the controls' own files given `real_probe=True`, files with their own project fixture, files
  that call `S.try_limits` or the controls command only).
The stand-in files' seconds in SEL-175's gate JUnit are multiplied by the probe share measured in the four non-controls
files of SEL-183's five (low 18 %, aggregate 32 %, high 37 %); this run measured that share falling to 0 % in all four.

Usage: python suite_estimate.py <worktree> <reach_table.json.gz> <junit.xml>
"""
import gzip
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

tree, table_path, junit = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
table = json.load(gzip.open(table_path))
secs = defaultdict(float)
for tc in ET.parse(junit).getroot().iter("testcase"):
    stem = next((p for p in tc.get("classname", "").split(".") if p.startswith("test_")), None)
    if stem:
        secs[f"tests/{stem}.py"] += float(tc.get("time") or 0)
total = sum(secs.values())
reaching = sorted(u for u, row in table["units"].items()
                  if "try_limits" in (row.get("reach") or {}).get("seldon/core/controls.py", []))


def kind(unit: str) -> str:
    f = tree / unit
    if not f.is_file():
        return "absent"
    text = f.read_text(encoding="utf-8")
    if "use_stand_in(" in text:
        return "stand-in"   # its own fixture installs the stand-in (tests/test_dispatch_launch.py)
    calls = re.findall(r"make_project\(([^)]*)", text)
    if any("real_probe=True" not in c for c in calls):
        return "stand-in"
    if "from tests.test_dispatch_launch import" in text and not re.search(r"^def project\(", text, re.M):
        return "stand-in"
    return "real"


groups = defaultdict(list)
for u in reaching:
    groups[kind(u)].append(u)
sel = sum(secs.get(u, 0.0) for u in reaching)
print(f"suite {total:.0f} test-s over {len(secs)} files (JUnit {Path(junit).name[:70]})")
print(f"a change to controls.try_limits selects {len(reaching)} files, {sel:.0f} s ({sel / total:.1%})")
for k in ("stand-in", "real", "absent"):
    s = sum(secs.get(u, 0.0) for u in groups[k])
    print(f"  {k}: {len(groups[k])} files, {s:.0f} s")
s_in = sum(secs.get(u, 0.0) for u in groups["stand-in"])
for name, share in (("low", 0.18), ("aggregate", 0.32), ("high", 0.37)):
    print(f"estimated saving ({name}, {share:.0%} of the stand-in files' seconds): {s_in * share:.0f} test-s "
          f"({s_in * share / total:.1%} of the suite)")
print("\nreal-probe files, by seconds:")
for u in sorted(groups["real"], key=lambda u: -secs.get(u, 0.0)):
    print(f"  {secs.get(u, 0.0):7.0f} s  {u}")
