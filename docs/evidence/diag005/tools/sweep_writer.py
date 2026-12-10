"""DIAG-005 ADDENDUM 01 item 1, read-only. Who wrote the `.DS_Store` line into five repositories' `.git/info/exclude`
on 2026-12-08 between 18:26:03Z and 18:26:12Z. Reads only the registered repositories' own records:

1. every event in each store from 18:15Z to 18:40Z (actor, type, session, what it names);
2. every commit on any branch in that window;
3. every file under handoffs/, cc_tasks/, for_operator/, docs/ and state/ of each repository, modified since
   2026-12-08, that names `info/exclude` or `.DS_Store` (the line, with its file).

The Claude Desktop application's own store is not read: it is not a registered repository.
Writes stdout only.
"""
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

FACTORY = Path("/Users/brock/GitHub/factory")
sys.path.insert(0, str(FACTORY / "scripts"))
import plan_page  # noqa: E402

ROOT = Path("/Users/brock/GitHub")
REPOS = ["critical-thinking-ai", "seldon", "factory", "squiddy", "hazbrief-mcp"]
LO, HI = "2026-12-08T18:15:00", "2026-12-08T18:40:00"
CUT = datetime(2026, 12, 8, 0, 0, tzinfo=timezone.utc).timestamp()

print(f"1. events from {LO}Z to {HI}Z")
for repo in REPOS:
    store = plan_page.event_log_of(ROOT / repo, "seldon_events.jsonl")
    rows = []
    with open(store, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if '"2026-12-08T18:' not in line:
                continue
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            t = e.get("timestamp", "")[:19]
            if not (LO <= t <= HI) or e.get("event_type") == "link_created":
                continue
            p = e.get("payload") or {}
            props = p.get("properties", p)
            what = props.get("source_file") or props.get("name") or props.get("path") or ""
            sid = e.get("session_id") or p.get("session_id") or props.get("session_id") or ""
            rows.append(f"   {n} {t}Z {e.get('event_type')} actor={e.get('actor')} session={str(sid)[:8]} "
                        f"{str(what).split('/')[-1][:70]}")
    print(f" {repo}: {len(rows)} event(s)")
    print("\n".join(rows[:30]))

print(f"\n2. commits on any branch from {LO}Z to {HI}Z")
for repo in REPOS:
    out = subprocess.run(["git", "-C", str(ROOT / repo), "log", "--all", f"--since={LO}Z", f"--until={HI}Z",
                          "--format=%cI %h %an | %s"], capture_output=True, text=True).stdout.strip()
    print(f" {repo}:")
    for ln in out.splitlines()[:20]:
        print("   " + ln[:200])

print("\n3. files modified since 2026-12-08 that name info/exclude or .DS_Store")
for repo in REPOS + ["ai-readiness-kg", "icsp_notebook", "arnold", "aacps-ai-policy"]:
    for sub in ("handoffs", "cc_tasks", "for_operator", "docs", "state"):
        base = ROOT / repo / sub
        if not base.is_dir():
            continue
        for dp, dn, fn in os.walk(base):
            for f in fn:
                fp = Path(dp) / f
                if fp.suffix not in (".md", ".txt", ".yaml", ".yml", ".json", ".jsonl"):
                    continue
                try:
                    st = fp.stat()
                    if st.st_mtime < CUT or st.st_size > 5_000_000:
                        continue
                    text = fp.read_text(encoding="utf-8", errors="replace")
                except OSError as exc:
                    print(f"   UNREAD {fp}: {exc}")
                    continue
                if "info/exclude" not in text and "DS_Store" not in text:
                    continue
                hits = [ln.strip()[:260] for ln in text.splitlines() if "info/exclude" in ln or "DS_Store" in ln]
                mt = datetime.fromtimestamp(st.st_mtime, timezone.utc).isoformat()[:19]
                print(f" {repo}/{fp.relative_to(ROOT / repo)} (modified {mt}Z, {len(hits)} line(s))")
                for h in hits[:3]:
                    print(f"     {h}")
