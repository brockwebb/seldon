"""SEL-088 Part B: every recorded PASS that a later verdict on the SAME note bytes overturned, in every registered
repository's verdict ledger, with what the overturning verdict's failing receipts said. Read only: nothing is written
to any repository. Prints JSON to stdout.

Run as `python scripts/sel088/flips.py <directory holding the primary checkouts>`.

A "flip" is a (note, sha256) whose verdict sequence holds a `pass` followed later by a `fail`. Each flip records
whether the verified set differed (the addenda carried with the note), the tool version on each side, the failing
receipts' statuses, and whether a later `pass` on the same bytes ended it.
"""
import json
import sys
from pathlib import Path

import yaml

from seldon.core import prior_art as pa

GITHUB = Path(sys.argv[1])
REPOS = ["seldon", "squiddy", "hazbrief-mcp", "ai-readiness-kg", "icsp_notebook", "arnold", "aacps-ai-policy",
         "critical-thinking-ai", "factory"]


def rows_of(repo: Path, config: dict) -> list:
    path = pa.verdict_ledger(repo, config)
    out = []
    if not path.is_file():
        return out
    for ln in path.open(encoding="utf-8", errors="replace"):
        if pa.VERDICT_EVENT not in ln:
            continue
        e = json.loads(ln)
        if e.get("type") != pa.VERDICT_EVENT:
            continue
        p = e.get("payload") or {}
        out.append({"ts": e.get("ts") or e.get("timestamp") or e.get("created_at"), "note": p.get("note"),
                    "sha": p.get("sha256"), "verdict": p.get("verdict"), "tool": p.get("tool"),
                    "addenda": {a["path"]: a["sha256"] for a in p.get("addenda", [])},
                    "failing_statuses": sorted({r.get("status") for r in p.get("receipts", [])
                                                if r.get("status") not in pa.NOT_FAILING}),
                    "problems": p.get("problems", [])})
    return out


report = {"repositories": {}, "flips": []}
for name in REPOS:
    repo = (GITHUB / name).resolve()
    cfg_path = repo / "seldon.yaml"
    config = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) if cfg_path.is_file() else {}
    if not isinstance((config or {}).get("prior_art"), dict):
        report["repositories"][name] = {"gate": False}
        continue
    rows = rows_of(repo, config)
    by_key: dict = {}
    for r in rows:
        by_key.setdefault((r["note"], r["sha"]), []).append(r)
    same_bytes_reruns = sum(1 for seq in by_key.values() if len(seq) > 1)
    report["repositories"][name] = {"gate": True, "verdicts": len(rows), "keys": len(by_key),
                                    "keys_verified_more_than_once": same_bytes_reruns}
    for (note, sha), seq in by_key.items():
        for i, r in enumerate(seq):
            if r["verdict"] != "fail":
                continue
            prior = [p for p in seq[:i] if p["verdict"] == "pass"]
            if not prior:
                continue
            last_pass = prior[-1]
            later = [x for x in seq[i + 1:] if x["verdict"] == "pass"]
            report["flips"].append({
                "repository": name, "note": note, "sha256": (sha or "")[:12],
                "pass_at": last_pass["ts"], "fail_at": r["ts"],
                "ended_by_pass_at": later[0]["ts"] if later else None,
                "same_addenda": last_pass["addenda"] == r["addenda"],
                "tool_pass": last_pass["tool"], "tool_fail": r["tool"],
                "failing_statuses": r["failing_statuses"],
                "only_unrunnable_receipts": bool(r["failing_statuses"])
                and set(r["failing_statuses"]) <= {pa.RELEASE_UNAVAILABLE}
                and len(r["problems"]) == sum(1 for p in r["problems"] if pa.RELEASE_UNAVAILABLE in p),
                "problems": [p[:300] for p in r["problems"]],
            })
            break          # one flip per key: the first FAIL that overturned a PASS
print(json.dumps(report, indent=1))
