#!/usr/bin/env python3
"""SEL-351: what the refused calls and the timed-out calls of factory's FAC-707 count actually were. Read-only.

    reread.py <factory counts.json> <repos root> [--out reread.json]

Factory's `counts.json` names each launch's session. This rereads only the logs of the sessions it marks as refused by
the CLI's worktree guard or as timed out, pairs each failed result with its tool call by id, and prints:

- the guard's refusals by the reason in their text, and by repository;
- the timed-out Bash calls by the limit they stopped at, by whether the call set its own `timeout`, and by kind.

Logs are read in four processes: the parse is the processor's work, and four leaves the machine room for its gates.
"""
import argparse
import json
import re
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HEADER = re.compile(r"^=== (\S+) \|")
GUARD = "This session is isolated in the worktree"
TIMED = re.compile(r"Command timed out after ([0-9msh ]+)")
KINDS = (("waits (sleep, or a loop until a line appears)", re.compile(r"\bsleep\b|\buntil\b|\btail -f")),
         ("tests", re.compile(r"\bpytest\b|gate (run|main|plan)")),
         ("seldon command", re.compile(r"\bseldon\b")),
         ("search (grep, find, rg)", re.compile(r"\b(grep|find|rg|ugrep)\b")))


def text_of(content) -> str:
    if isinstance(content, str):
        return content
    return "\n".join(b.get("text", "") for b in content or [] if isinstance(b, dict))


def read(job):
    repo, path, launches = job          # every launch into this log as (time, child or None when not wanted), in order
    calls, out, session = {}, [], None
    with open(path, errors="replace") as fh:
        for ln in fh:
            if m := HEADER.match(ln):
                before = [c for t, c in launches if t <= m.group(1)]
                session = before[-1] if before else None
                continue
            if session is None or not ln.startswith("{"):
                continue
            try:
                d = json.loads(ln)
            except ValueError:
                continue
            if not isinstance(d.get("message"), dict):
                continue
            for b in d["message"].get("content") or []:
                if not isinstance(b, dict):
                    continue
                if b.get("type") == "tool_use":
                    calls[b["id"]] = b
                elif b.get("type") == "tool_result" and b.get("is_error"):
                    t = text_of(b.get("content"))
                    m = TIMED.search(t[:400])
                    if GUARD in t or m:
                        call = calls.get(b.get("tool_use_id")) or {}
                        inp = call.get("input") or {}
                        out.append({"repo": repo, "child": session, "what": "guard" if GUARD in t else "timeout",
                                    "limit": m.group(1).strip() if m else None, "tool": call.get("name"),
                                    "own_timeout": inp.get("timeout"), "command": (inp.get("command") or "")[:600],
                                    "text": t[:700]})
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("counts")
    ap.add_argument("root")
    ap.add_argument("--out")
    a = ap.parse_args()
    sessions = [s for s in json.loads(Path(a.counts).read_text())["sessions"] if s["guard"] or s["timeouts"]]
    want = {s["child"]: s["repo"] for s in sessions}
    jobs = {}
    for repo in sorted(set(want.values())):
        base = Path(a.root) / repo
        for ln in _launches(base):
            jobs.setdefault((repo, str(base / ln["log"])), set()).add((ln["at"], ln["child"]))
    jobs = {k: [(t, c if c in want else None) for t, c in sorted(v)] for k, v in jobs.items()
            if any(c in want for _t, c in v)}
    with ProcessPoolExecutor(4) as pool:
        rows = [r for got in pool.map(read, [(k[0], k[1], v) for k, v in jobs.items()]) for r in got]
    if a.out:
        Path(a.out).write_text(json.dumps(rows, indent=1) + "\n")
    guard = [r for r in rows if r["what"] == "guard"]
    timed = [r for r in rows if r["what"] == "timeout"]
    print(f"sessions wanted {len(want)}, with a row {len({r['child'] for r in rows})}; logs {len(jobs)}")
    print(f"\nguard refusals {len(guard)} in {len({r['child'] for r in guard})} sessions")
    reasons = Counter(re.sub(r"/\S+", "<path>", r["text"].split("\n")[0])[:330] for r in guard)
    for k, n in reasons.most_common(12):
        print(f"  {n:4d}  {k}")
    print(f"\ntimed out {len(timed)} in {len({r['child'] for r in timed})} sessions")
    for k, n in Counter((r["limit"], "own timeout" if r["own_timeout"] else "default") for r in timed).most_common(12):
        print(f"  {n:4d}  {k}")
    default = [r for r in timed if not r["own_timeout"]]
    print(f"\ncalls at the default limit, by kind ({len(default)})")
    kind = Counter(next((k for k, rx in KINDS if rx.search(r["command"])), "other") for r in default)
    for k, n in kind.most_common():
        print(f"  {n:4d}  {k}")


def _launches(base: Path):
    """`dispatch_launched` events of a repository: from its own store, wherever `find_logs` sees one."""
    for log in find_logs(base):
        with open(log, errors="replace") as fh:
            for ln in fh:
                if '"dispatch_launched"' not in ln:
                    continue
                try:
                    e = json.loads(ln)
                    p = e["payload"]
                except (ValueError, KeyError):
                    continue
                if p.get("child_session_id") and p.get("log_path"):
                    yield {"at": e["timestamp"], "child": p["child_session_id"], "log": p["log_path"]}


def find_logs(base: Path) -> list:
    """The store in the checkout and, after a cut-over (AD-040-R5), the one in git's common directory."""
    return [p for p in (base / "seldon_events.jsonl", base / ".git" / "seldon" / "events.jsonl") if p.is_file()]


if __name__ == "__main__":
    main()
