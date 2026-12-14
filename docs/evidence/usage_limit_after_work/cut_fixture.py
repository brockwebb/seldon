"""Cut SEL-252's fixture from squiddy SQ-214's dispatch log: the first session of task b7888994 (launched
2026-12-12T07:30:35Z), which the weekly usage limit cut off at 08:18:26Z after 249 turns, exit 1, recorded
`session_failed` (factory filing bfd97bf0, section 1).

Kept, from that session's segment (log lines 1 to 1206):

- line 1195, the session's last model turn (an assistant record from `claude-opus-5-5`), with its content cut to the
  tool call's name: it is in the fixture only so the stream shows the session worked before the limit;
- lines 1202 to 1204, the stream's last three records: the rejected `rate_limit_event` (verbatim, `resetsAt`
  1797645600 = 2026-12-19T02:00:00Z), the CLI's synthetic 429 turn (`api_error: usage_limit_reached`, its usage and
  identifiers trimmed) and the `result` record (`terminal_reason: api_error`, `num_turns` 249, `modelUsage` naming the
  model that served it, usage trimmed).

SEL-155's cutter (`docs/evidence/usage_limit_stop/cut_fixture.py`) is the model.

Usage: python docs/evidence/usage_limit_after_work/cut_fixture.py <squiddy checkout> <fixture dir>
"""
import json
import sys
from pathlib import Path

squiddy, dest = Path(sys.argv[1]), Path(sys.argv[2])
log = squiddy / ("logs/dispatch/2026-12-12_SQ-214_a_short_titled_copy_is_checked_by_its_authors_and_a_retracted_"
                 "work_has_its_own_disposition.log")
lines = log.read_text(encoding="utf-8", errors="replace").splitlines()


def keep(o: dict) -> dict:
    t = o.get("type")
    if t == "rate_limit_event":
        return o
    if t == "assistant":
        m = o["message"]
        content = []
        for c in m.get("content") or []:
            if c.get("type") == "text":
                content.append({"type": "text", "text": c.get("text")})
            elif c.get("type") == "tool_use":
                content.append({"type": "tool_use", "name": c.get("name"), "input": "(cut)"})
        out = {"type": t, "timestamp": o.get("timestamp"),
               "message": {"id": m.get("id"), "model": m.get("model"), "role": "assistant",
                           "stop_reason": m.get("stop_reason"),
                           "usage": {k: (m.get("usage") or {}).get(k) for k in ("input_tokens", "output_tokens")},
                           "content": content}}
        for k in ("error", "is_api_error_message", "api_error_status", "api_error"):
            if k in o:
                out[k] = o[k]
        return out
    if t == "result":
        out = {k: o.get(k) for k in ("type", "subtype", "is_error", "stop_reason", "num_turns", "result",
                                     "terminal_reason", "api_error_status", "api_error_type", "api_error",
                                     "total_cost_usd", "written_at")}
        out["modelUsage"] = {name: {k: u.get(k) for k in ("inputTokens", "outputTokens", "cacheReadInputTokens")}
                             for name, u in (o.get("modelUsage") or {}).items()}
        return out
    raise SystemExit(f"unexpected record type {t!r}")


assert lines[1205] == "EXIT=1", lines[1205]                          # the segment's end, log line 1206
kept = [keep(json.loads(lines[i])) for i in (1194, 1201, 1202, 1203)]  # 0-based: log lines 1195, 1202, 1203, 1204
assert kept[0]["message"]["model"] == "claude-opus-5-5", kept[0]
assert kept[1]["rate_limit_info"]["status"] == "rejected", kept[1]
assert kept[2].get("api_error") == "usage_limit_reached", kept[2]
assert kept[3]["terminal_reason"] == "api_error" and kept[3]["num_turns"] == 249, kept[3]
dest.mkdir(parents=True, exist_ok=True)
(dest / "sq214_cut_off_after_work.jsonl").write_text("\n".join(json.dumps(r) for r in kept) + "\n", encoding="utf-8")
print("wrote", len(kept), "records ->", dest)
