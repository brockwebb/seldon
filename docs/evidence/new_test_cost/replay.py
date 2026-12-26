"""SEL-329 step 6: the recorded budgeted gates, budgeted again by the seldon that PYTHONPATH names.

`python replay.py plan <primary checkout> <from> <to>` prints one JSON row per gate. The candidates, the always-run lists
and the change set are the record's; the reach table and `source_readers` are those of the gate's own commit; the events
are those written before it. So only the costs and the order can differ. `python replay.py table <before> <after>` prints
the two as markdown. Read-only: git objects and logs are read, no checkout is touched, no test is run.
"""
import inspect
import json
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import yaml

GUARD = "tests/test_a_repository_that_enters_needs_no_row.py"


def gate_seconds(root: Path, past: list, files: set) -> float:
    """What the files took in the newest scoped gate that ran each, tabled files too: the plan in the gate's own clock."""
    from read_times import file_times
    left, total = set(files), 0.0
    for e in reversed(past):
        q = e["payload"]
        if left and q.get("tier") == "scoped" and left & set(q.get("tests") or []):
            got = file_times(root, q)
            total += sum(got[f] for f in left & set(got))
            left -= set(got)
    return round(total, 1)


def plan(root: Path, lo: str, hi: str) -> None:
    from seldon.core import gate_budget as GB
    from seldon.core import gate_plan as GP
    from seldon.core import gate_reach as GR

    def git(*a) -> bytes:
        return subprocess.run(["git", "-C", str(root), *a], capture_output=True, check=True).stdout

    events = [json.loads(x) for x in (root / ".git/seldon/events.jsonl").open(encoding="utf-8")
              if '"gate_run"' in x]
    events = [e for e in events if e["event_type"] == "gate_run"]
    tables = {}
    for i, e in enumerate(events):
        q = e["payload"]
        if not (lo <= e["timestamp"] < hi) or not (q.get("budget") or {}).get("always"):
            continue
        started = q["started_at"]
        block = yaml.safe_load(git("show", f"{q['commit']}:seldon.yaml"))["dispatch"]
        cfg = GP.load_gate_config(block["gate"], block["gate_command"])
        blob = git("rev-parse", f"{q['commit']}:{cfg['coverage_map']['table']}").decode().strip()
        if blob not in tables:
            with tempfile.TemporaryDirectory() as d:
                (Path(d) / "t.json.gz").write_bytes(git("cat-file", "blob", blob))
                tables[blob] = GR.read_table(Path(d) / "t.json.gz")
        table = tables[blob]
        always = dict(q["always"])
        new = set(always.get("not_in_table") or [])
        changed = git("diff", "--name-only", f"{q['fork']}...{q['commit']}").decode().split()
        named = sorted(new & {f for c in changed for f in GR.source_readers_of(c, cfg["coverage_map"])})
        if named and hasattr(GB, "NEW_NAMED"):
            always[GB.NEW_NAMED] = named
        candidates = sorted(set(q["tests"]) | set(q["budget"]["left_out"]))
        past = [x for x in events[:i] if x["timestamp"] < started]
        if hasattr(GB, "costs_of"):
            costs = GB.costs_of(candidates, table, past, root, cfg["file_cost_s"])
        else:
            costs = GB.Costs(table, GB.whole_run_costs(past, root), cfg["file_cost_s"])
        p = {"tests": candidates, "always": always, "changed": changed, "change_set": q["change_set"]}
        b = GB.apply(p, table, past, cfg["budget"], costs=costs,
                     now=datetime.fromisoformat(started.replace("Z", "+00:00")))
        ran = set(p["tests"])
        print(json.dumps({"at": e["timestamp"][:19], "site": q["call_site"], "new": len(new), "named": len(named),
                          "new_out": len(new - ran), "named_out": len(set(named) - ran), "files": len(ran),
                          "other": len(ran - new), "planned_s": b["planned_s"],
                          "gate_s": gate_seconds(root, past, ran), "guard": (GUARD in ran) if GUARD in candidates else None,
                          "guard_s": round(costs(GUARD), 1), "never_timed": len([f for f in new if f not in costs.known]),
                          "as_recorded": sorted(ran) == sorted(q["tests"]),
                          "code": inspect.getsourcefile(GB)}), flush=True)


def table(before: Path, after: Path) -> None:
    a, b = ([json.loads(x) for x in p.read_text().splitlines()] for p in (before, after))
    assert [r["at"] for r in a] == [r["at"] for r in b]
    yes = {True: "runs", False: "left out", None: "no candidate"}
    print("| gate (2026-12-26) | new files (named by the change) | new left out, before | after | planned s, before | after "
          "| other files run, before | after | guard test, before | after |\n|---|---|---|---|---|---|---|---|---|---|")
    for x, y in zip(a, b):
        print(f"| {x['at'][11:]} {x['site']} | {x['new']} ({x['named']}) | {x['new_out']} | {y['new_out']} | "
              f"{x['planned_s']:.0f} | {y['planned_s']:.0f} | {x['other']} | {y['other']} | {yes[x['guard']]} | "
              f"{yes[y['guard']]} |")
    for name, rows in (("before", a), ("after", b)):
        print(f"\n{name}: new files left out {sum(r['new_out'] for r in rows)} of {sum(r['new'] for r in rows)}; named "
              f"ones left out {sum(r['named_out'] for r in rows)} of {sum(r['named'] for r in rows)}; planned "
              f"{sum(r['planned_s'] for r in rows):.0f} test-seconds, which by each file's newest gate took "
              f"{sum(r['gate_s'] for r in rows):.0f} s (median gate {sorted(r['gate_s'] for r in rows)[len(rows) // 2]:.0f} s); never timed {sum(r['never_timed'] for r in rows)}; "
              f"plans equal to the recorded one {sum(r['as_recorded'] for r in rows)} of {len(rows)}.")


if __name__ == "__main__":
    if sys.argv[1] == "plan":
        plan(Path(sys.argv[2]), sys.argv[3], sys.argv[4])
    else:
        table(Path(sys.argv[2]), Path(sys.argv[3]))
