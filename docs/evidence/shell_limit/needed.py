#!/usr/bin/env python3
"""SEL-353 step 2: what each shell call that stopped at the CLI's two-minute default went on to need. Read-only.

    needed.py <factory counts.json> <repos root> <out.json>

Takes the sessions `docs/evidence/sel351/reread.py` finds (its launch and log readers are imported, not copied) and,
for each Bash call that set no limit and stopped at 2m 0s, writes the call with every later Bash call of the same
session: its command, its own limit, how long it ran by the stream's timestamps, and how it ended.
"""
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sel351"))
from reread import HEADER, TIMED, _launches, text_of  # noqa: E402


def when(d):
    t = d.get("timestamp")
    return datetime.fromisoformat(t.replace("Z", "+00:00")).timestamp() if t else None


def read(job):
    repo, path, launches = job
    sessions, session, version = {}, None, None
    with open(path, errors="replace") as fh:
        for ln in fh:
            if m := HEADER.match(ln):
                before = [c for t, c in launches if t <= m.group(1)]
                session, version = (before[-1] if before else None), None
                continue
            if session is None or not ln.startswith("{"):
                continue
            try:
                d = json.loads(ln)
            except ValueError:
                continue
            if d.get("subtype") == "init":
                version = d.get("claude_code_version")
            if not isinstance(d.get("message"), dict):
                continue
            calls = sessions.setdefault(session, {})
            for b in d["message"].get("content") or []:
                if not isinstance(b, dict):
                    continue
                if b.get("type") == "tool_use" and b.get("name") == "Bash":
                    i = b.get("input") or {}
                    calls[b["id"]] = {"command": i.get("command") or "", "own": i.get("timeout"), "at": when(d),
                                      "version": version, "end": None, "error": None, "text": ""}
                elif b.get("type") == "tool_result" and b.get("tool_use_id") in calls:
                    t = text_of(b.get("content"))
                    calls[b["tool_use_id"]].update(end=when(d), error=bool(b.get("is_error")), text=t[:400], full=t[:6000] + t[-1500:],
                                                   tail=t[-200:])
    out = []
    for child, calls in sessions.items():
        rows = list(calls.values())
        for n, c in enumerate(rows):
            m = TIMED.search(c["text"]) if c["error"] else None
            c["timed_out"] = m.group(1).strip() if m else None
            c["took"] = round(c["end"] - c["at"], 1) if c["end"] and c["at"] else None
        for n, c in enumerate(rows):
            if c["timed_out"] == "2m 0s" and not c["own"]:
                out.append({"repo": repo, "child": child, "call": c, "later": rows[n + 1:]})
    return out


def main() -> None:
    counts, root, target = sys.argv[1:4]
    want = {s["child"]: s["repo"] for s in json.loads(Path(counts).read_text())["sessions"] if s["timeouts"]}
    jobs = {}
    for repo in sorted(set(want.values())):
        base = Path(root) / repo
        for ln in _launches(base):
            jobs.setdefault((repo, str(base / ln["log"])), set()).add((ln["at"], ln["child"]))
    jobs = [(k[0], k[1], [(t, c if c in want else None) for t, c in sorted(v)]) for k, v in jobs.items()
            if any(c in want for _t, c in v)]
    with ProcessPoolExecutor(4) as pool:        # four, as reread.py: the rest of the machine is for its gates
        rows = [r for got in pool.map(read, jobs) for r in got]
    Path(target).write_text(json.dumps(rows) + "\n")
    print(f"calls at the default limit {len(rows)} in {len({r['child'] for r in rows})} sessions, {len(jobs)} logs")


if __name__ == "__main__":
    main()
