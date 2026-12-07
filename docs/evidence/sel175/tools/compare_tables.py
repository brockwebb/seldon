"""SEL-175: compare the packaged recorder's table with SEL-169's (SEL-171's table, recorded on 5c86077 by
`docs/evidence/sel163/tools/reach_run.py`), unit by unit, and summarise the recording's run.

Usage: python compare_tables.py <old table> <new table> <new checkpoint.jsonl> <progress.log> <out .json>

The two tables were recorded on different commits (5c86077 and 38a53fb0), so code that changed between them differs
by design; the question is whether the instrument changed. Per test file present in both: the (file, function) pairs
each recorded, their Jaccard overlap, and the same restricted to source files that did not change between the two
commits (`git diff --name-only`), where a difference can only be the instrument or the run (timing, order).
No model calls, no tests run: tokens 0.
"""
from __future__ import annotations

import json
import re
import statistics
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from seldon.core import gate_reach as GR  # noqa: E402


def changed_files(repo: Path, a: str, b: str) -> set:
    out = subprocess.run(["git", "diff", "--name-only", a, b], cwd=repo, capture_output=True, text=True, check=True)
    return set(out.stdout.split())


def main() -> int:
    old_p, new_p, ckpt, plog, out = (Path(x) for x in sys.argv[1:6])
    repo = Path(__file__).resolve().parents[4]
    old, new = GR.read_table(old_p), GR.read_table(new_p)
    moved = changed_files(repo, old.commit, new.commit)
    both = sorted(set(old.units) & set(new.units))
    per = {}
    jac, jac_same = [], []
    only_old_same, only_new_same = 0, 0
    for u in both:
        a = {(f, q) for f, qs in old.units[u]["reach"].items() for q in qs}
        b = {(f, q) for f, qs in new.units[u]["reach"].items() for q in qs}
        j = len(a & b) / len(a | b) if a | b else 1.0
        jac.append(j)
        a_s = {x for x in a if x[0] not in moved}
        b_s = {x for x in b if x[0] not in moved}
        js = len(a_s & b_s) / len(a_s | b_s) if a_s | b_s else 1.0
        jac_same.append(js)
        only_old_same += len(a_s - b_s)
        only_new_same += len(b_s - a_s)
        per[u] = {"old": len(a), "new": len(b), "jaccard": round(j, 4), "jaccard_unchanged_files": round(js, 4),
                  "only_old_unchanged": sorted(f"{f}:{q}" for f, q in a_s - b_s)[:20],
                  "only_new_unchanged": sorted(f"{f}:{q}" for f, q in b_s - a_s)[:20],
                  "reads_old": len(old.units[u]["reads"]), "reads_new": len(new.units[u]["reads"])}
    rows = [json.loads(x) for x in ckpt.read_text().splitlines()]
    latest = {}
    for r in rows:
        latest[r["unit"]] = r
    unit_seconds = sum(float(r.get("seconds") or 0) for r in latest.values())
    log = plog.read_text()
    m = re.findall(r"end: (\d+) run this time in (\d+) s", log)
    pilot = re.findall(r"pilot: .*", log)
    summary = {
        "old": {"table": str(old_p), "commit": old.commit, "units": len(old.units), "rows": len(old.by_func),
                "recorder": old.recorder},
        "new": {"table": str(new_p), "commit": new.commit, "units": len(new.units), "rows": len(new.by_func),
                "recorder": new.recorder},
        "units_in_both": len(both), "only_in_old": sorted(set(old.units) - set(new.units)),
        "only_in_new": sorted(set(new.units) - set(old.units)),
        "files_changed_between_commits": len(moved),
        "jaccard_median": round(statistics.median(jac), 4), "jaccard_min": round(min(jac), 4),
        "jaccard_unchanged_files_median": round(statistics.median(jac_same), 4),
        "jaccard_unchanged_files_min": round(min(jac_same), 4),
        "units_identical_on_unchanged_files": sum(1 for x in jac_same if x == 1.0),
        "pairs_only_old_on_unchanged_files": only_old_same, "pairs_only_new_on_unchanged_files": only_new_same,
        "recording": {"rows": len(rows), "units": len(latest), "unit_seconds": round(unit_seconds, 1),
                      "wall_s": [int(x[1]) for x in m], "errors": sum(1 for r in latest.values() if r.get("error")),
                      "hook_errors": sum(int(r.get("hook_errors") or 0) for r in latest.values()),
                      "nonzero_exit": sorted(r["unit"] for r in latest.values() if r.get("exit") not in (0, None)),
                      "pilot": pilot, "processes": sum(int(r.get("n_proc") or 0) for r in latest.values())},
    }
    Path(out).write_text(json.dumps({"summary": summary, "units": per}, indent=1, sort_keys=True) + "\n")
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
