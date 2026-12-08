"""SEL-189 step 3 (SEL-183's method on `git log`): test files first committed per month, split by whether their
current source uses a heavy fixture (any regex of the repository's block in heavy_markers.json), with each month's
files' test-seconds and seconds per test from the repository's whole-suite JUnit profile when one exists.

As in SEL-183's growth.py, a file is classed by its source today, not as first committed.
Usage: python growth_by_fixture.py <repo_dir> <markers.json> [<junit_profile.json>]
Prints JSON. Reads only (git log in the repository).
"""
import collections
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

repo = Path(sys.argv[1]).resolve()
markers = {k: re.compile(v, re.M) for k, v in json.loads(Path(sys.argv[2]).read_text())[repo.name].items()}
secs = {}
if len(sys.argv) > 3:
    for f in json.loads(Path(sys.argv[3]).read_text())["files_ranked"]:
        secs[f["file"]] = (f["tests"], f["seconds"])


def first_day(rel):
    r = subprocess.run(["git", "-C", str(repo), "log", "--diff-filter=A", "--follow", "--format=%cs", "--", rel],
                       capture_output=True, text=True, check=True)
    days = r.stdout.split()
    return days[-1] if days else None


rows = []
for p in sorted((repo / "tests").rglob("test_*.py")):
    rel = str(p.relative_to(repo))
    src = p.read_text(encoding="utf-8", errors="replace")
    kinds = [k for k, rx in markers.items() if rx.search(src)]
    day = first_day(rel)
    m = day[:7] if day else None
    week = ("%d-W%02d" % date.fromisoformat(day).isocalendar()[:2]) if day else None
    t, s = secs.get(rel, (None, None))
    rows.append({"file": rel, "month": m, "week": week, "heavy": bool(kinds), "kinds": kinds, "tests": t, "seconds": s})


def bucket(field):
    """New test files per `field` (month or ISO week), heavy among them, and their JUnit seconds per test."""
    by = collections.defaultdict(lambda: {"new": 0, "heavy": 0, "s_all": 0.0, "n_all": 0, "s_heavy": 0.0,
                                          "n_heavy": 0, "s_light": 0.0, "n_light": 0})
    for r in rows:
        if r[field] is None:
            continue
        b = by[r[field]]
        b["new"] += 1
        b["heavy"] += r["heavy"]
        if r["seconds"] is not None:
            b["s_all"] += r["seconds"]
            b["n_all"] += r["tests"]
            kind = "heavy" if r["heavy"] else "light"
            b["s_" + kind] += r["seconds"]
            b["n_" + kind] += r["tests"]
    table = []
    for m in sorted(by):
        b = by[m]
        table.append({field: m, "new_files": b["new"], "heavy_files": b["heavy"],
                      "heavy_share": round(b["heavy"] / b["new"], 2),
                      "test_seconds": round(b["s_all"], 1) if secs else None,
                      "s_per_test": round(b["s_all"] / b["n_all"], 3) if b["n_all"] else None,
                      "s_per_test_heavy": round(b["s_heavy"] / b["n_heavy"], 3) if b["n_heavy"] else None,
                      "s_per_test_light": round(b["s_light"] / b["n_light"], 3) if b["n_light"] else None})
    return table


kind_count = collections.Counter(k for r in rows for k in r["kinds"])
kind_secs = collections.Counter()
for r in rows:
    for k in r["kinds"]:
        kind_secs[k] += r["seconds"] or 0
print(json.dumps({"repo": repo.name, "files": len(rows), "heavy_files": sum(r["heavy"] for r in rows),
                  "heavy_seconds": round(sum(r["seconds"] or 0 for r in rows if r["heavy"]), 1),
                  "all_seconds": round(sum(r["seconds"] or 0 for r in rows), 1),
                  "by_kind": {k: {"files": kind_count[k], "seconds": round(kind_secs[k], 1)} for k in markers},
                  "by_month": bucket("month"), "by_week": bucket("week"), "rows": rows}, indent=1))
