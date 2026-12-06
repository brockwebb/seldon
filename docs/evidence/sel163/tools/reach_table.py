"""SEL-169 Part A step 2: write `reaches.md` (the table, readable) and `data/reaches.json.gz` (the table, whole) from
reach_run.py's checkpoint.

Usage: python reach_table.py <checkpoint.jsonl> <evidence dir> <clone>
"""
from __future__ import annotations

import gzip
import json
import statistics
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reach_index as RI  # noqa: E402

ckpt, ev, clone = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
table = RI.load_table(ckpt)
units = table["units"]
n = len(units)
tracked = set(subprocess.run(["git", "ls-files"], cwd=clone, capture_output=True, text=True).stdout.splitlines())
tracked_dirs = {"/".join(p.split("/")[:i]) for p in tracked for i in range(1, p.count("/") + 1)}


def real_reads(row: dict) -> list[str]:
    """Recorded reads of tracked files and directories (a stat of a path that does not exist is a probe, not a read)."""
    return sorted({r.removeprefix("primary:") for r in row.get("reads") or []
                   if r.removeprefix("primary:") in tracked or r.removeprefix("primary:") in tracked_dirs})


# Per function: how many test files executed it. Per module: how many executed its module-level block.
func_reach = Counter({k: len(v) for k, v in table["by_func"].items()})
module_rows = {}
for (f, q), c in func_reach.items():
    m = module_rows.setdefault(f, {"module": 0, "funcs": []})
    if q == "<module>":
        m["module"] = c
    else:
        m["funcs"].append(c)
funcs = [c for (f, q), c in func_reach.items() if q != "<module>"]
over_half = sorted(((c, f, q) for (f, q), c in func_reach.items() if q != "<module>" and c > n / 2), reverse=True)

errors = [u for u, r in units.items() if r.get("error")]
hook_err = sum(r.get("hook_errors", 0) or 0 for r in units.values())
exits = Counter(str(r.get("exit")) for r in units.values())
primary_units = [u for u, r in units.items() if r.get("primary_files")]
procs = [r.get("n_proc", 0) for r in units.values()]
secs = [r.get("seconds", 0) for r in units.values()]
reads_by_unit = {u: real_reads(r) for u, r in units.items()}
readers = Counter(p for rs in reads_by_unit.values() for p in rs if p in tracked)

lines = []
w = lines.append
w("# SEL-169 Part A step 2: which code and files each seldon test file reaches")
w("")
w(f"Recorded by `tools/reach_run.py` (method in its docstring) on a shared clone of this branch at "
  f"`{next(iter(units.values()))['commit'][:10]}`, one pytest process per test file, coverage.py in that process and "
  f"every Python descendant. The whole table is `data/reaches.json.gz` (per test file: functions executed per source "
  f"file, tracked files read). This page is its summary.")
w("")
w("## The run")
w("")
w(f"- Test files: {n}. Unit exits: " + ", ".join(f"{k}: {v}" for k, v in sorted(exits.items())) +
  " (1 = some test in the file failed under the recorder; its reach is still recorded).")
w(f"- Units that errored (timeout or driver error): {len(errors)}" + (f": {', '.join(errors)}" if errors else "") + ".")
w(f"- Recorder errors written by the hook: {hook_err}.")
w(f"- Python processes measured per test file: median {statistics.median(procs):.0f}, max {max(procs)}, "
  f"total {sum(procs)}.")
w(f"- Seconds per unit: median {statistics.median(secs):.1f}, max {max(secs):.1f}, sum {sum(secs):.0f}.")
w(f"- Test files with a process that ran the PRIMARY checkout's seldon instead of the tree under test: "
  f"{len(primary_units)}" + (f" ({', '.join(primary_units[:12])}{' ...' if len(primary_units) > 12 else ''})"
                             if primary_units else "") + ".")
w("")
w("## How wide the reach is")
w("")
w(f"- Source files executed by any test: {len(module_rows)}. Functions executed by any test: {len(funcs)}.")
w(f"- Test files per function: median {statistics.median(funcs):.0f}, mean {statistics.mean(funcs):.1f}, "
  f"max {max(funcs)} (of {n}).")
mods = [m["module"] for m in module_rows.values() if m["module"]]
w(f"- Test files per module-level block (`<module>`, what runs at import): median {statistics.median(mods):.0f} "
  f"of {n}. A change outside any function selects these.")
w(f"- Functions executed by more than half the test files: {len(over_half)}. The 25 widest:")
w("")
w("| test files | function |")
w("|---|---|")
for c, f, q in over_half[:25]:
    w(f"| {c} | `{f}:{q}` |")
w("")
w("## Per source file (seldon/ and scripts/; tests/ helpers below)")
w("")
w("| source file | test files running its module block | functions executed | test files per function: median | max |")
w("|---|---|---|---|---|")
for f in sorted(module_rows):
    m = module_rows[f]
    fs = m["funcs"] or [0]
    w(f"| `{f}` | {m['module']} | {len(m['funcs'])} | {statistics.median(fs):.0f} | {max(fs)} |")
w("")
w("## Tracked files read at run time (not `.py`), by number of test files that read them; the 40 most read")
w("")
w("| test files | path |")
w("|---|---|")
for p, c in readers.most_common(40):
    w(f"| {c} | `{p}` |")
w("")
w("## Per test file")
w("")
w("| test file | exit | seconds | processes | source files | functions | tracked files read |")
w("|---|---|---|---|---|---|---|")
for u in sorted(units):
    r = units[u]
    nf = sum(1 for q in (x for qs in r["reach"].values() for x in qs) if q != "<module>")
    w(f"| `{u}` | {r.get('exit')} | {r.get('seconds')} | {r.get('n_proc')} | {len(r['reach'])} | {nf} | "
      f"{sum(1 for p in reads_by_unit[u] if p in tracked)} |")
(ev / "reaches.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
(ev / "data").mkdir(exist_ok=True)
whole = {u: {"commit": r.get("commit"), "recorder": r.get("recorder"), "exit": r.get("exit"),
             "error": r.get("error"), "seconds": r.get("seconds"), "n_proc": r.get("n_proc"),
             "primary_files": r.get("primary_files"), "reach": r["reach"], "reads": reads_by_unit[u]}
         for u, r in sorted(units.items())}
with gzip.open(ev / "data" / "reaches.json.gz", "wt", encoding="utf-8") as fh:
    json.dump(whole, fh, sort_keys=True)
print(f"{n} units; functions {len(funcs)}; median tests/function {statistics.median(funcs)}; "
      f">half {len(over_half)}; errors {len(errors)}")
