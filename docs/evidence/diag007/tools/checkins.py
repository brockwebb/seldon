"""DIAG-007 evidence tool: factory's check-ins (OODA tasks) since a time, and which were asked about its own queue.

Read-only. Usage:

    python docs/evidence/diag007/tools/checkins.py <factory checkout> <since ISO Z>

Per check-in registered since then (from the event store): created, launched, finished, and whether its task file
lists factory's own build queue as a numbered change needing judgment (`N. **aged** in **factory**` or
`**ended**`, holding `queue_not_moving`). Then: how many check-ins, how many named the queue, and how many were launched by a pass that
launched nothing else (episodes.py's `L`), with that pass's seconds to the next fire.
"""
import glob
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import episodes as E  # noqa: E402


def main() -> int:
    repo, since = Path(sys.argv[1]), E.ts(sys.argv[2])
    tasks, _ = E.read_tasks(repo)
    passes, _ = E.read_passes(repo, tasks)
    rows = {}
    with open(repo / ".git/seldon/events.jsonl") as fh:
        for line in fh:
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            t, p, when = ev.get("event_type"), ev.get("payload") or {}, E.ts(ev.get("timestamp"))
            if t == "artifact_created" and p.get("artifact_type") == "ResearchTask":
                pr = p.get("properties") or {}
                if re.match(r"^OODA-\d+", pr.get("name") or "") and when >= since:
                    rows[p["artifact_id"]] = {"name": pr["name"], "file": pr.get("source_file") or "", "created": when,
                                              "launched": None, "finished": None}
            elif t == "dispatch_launched" and p.get("task_id") in rows:
                rows[p["task_id"]]["launched"] = when
            elif t == "dispatch_finished" and p.get("task_id") in rows:
                rows[p["task_id"]]["finished"] = when
    lane_pass = {}
    for p in passes:
        if p["lane_only"]:
            for i in p["bg"]:
                lane_pass[i] = p
    n = q = alone = beside = 0
    gaps = []
    print("| check-in | created | launched | by a pass that launched nothing else | names the queue | the queue line |")
    print("|---|---|---|---|---|---|")
    for tid, r in sorted(rows.items(), key=lambda kv: kv[1]["created"]):
        n += 1
        text = ""
        f = repo / r["file"]
        if r["file"] and f.is_file():
            text = f.read_text(errors="replace")
        else:
            hits = glob.glob(str(repo / "cc_tasks" / f"*{r['name'].split()[0]}_*.md"))
            text = Path(hits[0]).read_text(errors="replace") if hits else ""
        # a numbered change of the check-in that is about factory's own queue (not seldon's, not a quoted lesson)
        line = next((ln.strip() for ln in text.splitlines()
                     if re.match(r"^\d+\. \*\*(aged|ended)\*\* in \*\*factory\*\*", ln.strip())
                     and "queue_not_moving" in ln), "")
        q += 1 if line else 0
        lp = lane_pass.get(tid[:8])
        if lp:
            alone += 1
            if lp["next"]:
                gaps.append((lp["next"] - lp["at"]).total_seconds())
        elif r["launched"]:
            beside += 1
        print(f"| {r['name'].split()[0]} | {E.iso(r['created'])} | {E.iso(r['launched'])} | "
              f"{'yes, ' + E.iso(lp['at']) if lp else 'no'} | {'yes' if line else 'no'} | {line[:150]} |")
    gaps.sort()
    print(f"\nCheck-ins registered since {E.iso(since)}: {n}. Named factory's queue as a change needing judgment: {q}. "
          f"Launched by a pass that launched nothing else: {alone}; launched beside a running build or by a pass "
          f"that also launched one: {beside}. Seconds from such a pass's fire to the next fire: median "
          f"{gaps[len(gaps) // 2] if gaps else 'n/a'}, n {len(gaps)}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
