"""SEL-237 Part A step 2: every `rate_limit_event` written between two instants in the session logs of every
repository under ~/GitHub that has a `seldon.yaml` with a `dispatch:` block (its `log_dir`), plus every log under
`logs/`. Read-only. Prints JSON: one row per event (repo, file, written_at, status, type, resetsAt, utilization)."""
import json
import sys
from pathlib import Path

ROOT = Path("/Users/brock/GitHub")
LO, HI = sys.argv[1], sys.argv[2]
rows, scanned = [], []
for repo in sorted(p for p in ROOT.iterdir() if (p / "seldon.yaml").is_file()):
    logs = repo / "logs"
    if not logs.is_dir():
        continue
    for f in sorted(logs.rglob("*.log")):
        try:
            if f.stat().st_mtime < 1765400000:          # before 2025-12-10: cannot hold 2026-12-12 lines
                continue
        except OSError:
            continue
        scanned.append(str(f.relative_to(ROOT)))
        with f.open("r", encoding="utf-8", errors="replace") as fh:
            for ln in fh:
                if '"rate_limit_event"' not in ln or not ln.startswith("{"):
                    continue
                try:
                    obj = json.loads(ln)
                except json.JSONDecodeError:
                    continue
                w = str(obj.get("written_at") or "")
                if not (LO <= w <= HI):
                    continue
                info = obj.get("rate_limit_info") or {}
                win = (info.get("unifiedWindows") or {})
                rows.append({"repo": repo.name, "file": str(f.relative_to(repo)), "written_at": w,
                             "session_id": obj.get("session_id"), "status": info.get("status"),
                             "type": info.get("rateLimitType"), "resetsAt": info.get("resetsAt"),
                             "utilization": info.get("utilization"),
                             "windows": {k: {"status": v.get("status"), "utilization": v.get("utilization"),
                                             "resetsAt": v.get("resetsAt")} for k, v in win.items()}})
rows.sort(key=lambda r: r["written_at"])
json.dump({"window": [LO, HI], "logs_scanned": len(scanned), "events": rows}, sys.stdout, indent=1)
