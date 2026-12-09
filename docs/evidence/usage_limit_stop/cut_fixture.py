"""Cut SEL-155's fixture from SEL-147's dispatch log: the launch of 2026-12-05T01:53:02Z that the weekly usage limit
refused (task 52bb68ae, `dispatch_finished` exit 1, 3.2 s, served null). Its stream lines 23 to 25 are kept: the
rejected `rate_limit_event`, the CLI's synthetic "You've hit your weekly limit" turn and its `result` record. The
`rate_limit_event` is verbatim; the synthetic turn and the result keep their structure and the CLI's own words, with
usage and identifiers trimmed. A second file holds line 52, an `allowed_warning` event of a later session whose
`overageStatus` is `rejected`: the field the classification must not read as a refusal.

Usage: python docs/evidence/usage_limit_stop/cut_fixture.py <primary checkout> <fixture dir>
"""
import json
import sys
from pathlib import Path

primary, dest = Path(sys.argv[1]), Path(sys.argv[2])
log = primary / "logs/dispatch/2026-12-04_SEL-147_the_merge_gate_imports_the_branchs_own_seldon_in_every_subprocess.log"
lines = log.read_text(encoding="utf-8", errors="replace").splitlines()


def keep(o: dict) -> dict:
    t = o.get("type")
    if t == "rate_limit_event":
        return o
    if t == "assistant":
        m = o["message"]
        return {"type": t, "timestamp": o.get("timestamp"),
                "message": {"id": m.get("id"), "model": m.get("model"), "role": "assistant",
                            "stop_reason": m.get("stop_reason"),
                            "usage": {k: (m.get("usage") or {}).get(k) for k in ("input_tokens", "output_tokens")},
                            "content": [{"type": "text", "text": c.get("text")} for c in m.get("content") or []
                                        if c.get("type") == "text"]}}
    if t == "result":
        return {k: o.get(k) for k in ("type", "subtype", "is_error", "stop_reason", "num_turns", "result",
                                      "terminal_reason", "modelUsage", "total_cost_usd")}
    raise SystemExit(f"unexpected record type {t!r}")


refused = [keep(json.loads(lines[i])) for i in (22, 23, 24)]      # 0-based: log lines 23, 24, 25
assert refused[0]["rate_limit_info"]["status"] == "rejected", refused[0]
(dest / "sel147_refused_launch.jsonl").write_text("\n".join(json.dumps(r) for r in refused) + "\n", encoding="utf-8")
warning = json.loads(lines[51])                                       # log line 52
assert warning["rate_limit_info"]["status"] == "allowed_warning", warning
(dest / "allowed_warning_overage_rejected.jsonl").write_text(json.dumps(warning) + "\n", encoding="utf-8")
print("wrote", len(refused), "+ 1 records ->", dest)
