"""Cut SEL-165's fixture from SEL-110's real session log (2026-12-03, 10:11 to 11:37Z): one `user` tool result that
holds the breaker text (the session read `seldon/core/stations.py`), the session's last real model turn, the tool
result after it, the CLI's ten `api_retry` records (attempt 10 of 10, no HTTP status), its synthetic "API Error ...
(ENOTFOUND)" and its `result` record. Tool output is trimmed to 300 characters either side of the breaker text,
thinking and prompt text are elided; structure, timestamps, retry fields and the CLI's own error text are verbatim.

Usage: python cut_fixture.py <SEL-110 log> > sel110_log_tail.jsonl   (SEL-040's `cut_fixture.py` is the precedent.)
"""
import json
import sys

BREAKER = "too many classifier denials in headless mode"
WINDOW = 300

lines = open(sys.argv[1], encoding="utf-8", errors="replace").read().split("\n")
recs = []
for i, ln in enumerate(lines):
    if ln.startswith("{"):
        try:
            recs.append((i, json.loads(ln)))
        except ValueError:
            continue
first_breaker = next(i for i, o in recs if o.get("type") == "user" and BREAKER in json.dumps(o))
result_at = max(i for i, o in recs if o.get("type") == "result")
last_real = max(i for i, o in recs if o.get("type") == "assistant"
                and (o.get("message") or {}).get("model") != "<synthetic>")


def cut_user(o, trim_breaker):
    content = []
    for c in (o.get("message") or {}).get("content") or []:
        body = c.get("content")
        if isinstance(body, list):
            body = "\n".join(str(b.get("text") or "") for b in body if isinstance(b, dict))
        body = str(body or "")
        at = body.find(BREAKER)
        if trim_breaker and at >= 0:
            body = "[...]" + body[max(0, at - WINDOW): at + len(BREAKER) + WINDOW] + "[...]"
        elif len(body) > 200:
            body = body[:200] + "[...]"
        content.append({"type": c.get("type"), "tool_use_id": c.get("tool_use_id"), "is_error": c.get("is_error"),
                        "content": body})
    out = {"type": "user", "timestamp": o.get("timestamp"), "message": {"role": "user", "content": content}}
    # SEL-110's breaker text sits in the Edit tool's `tool_use_result` (the file's original text), which the CLI
    # writes on the same `user` record. Kept, trimmed to the text's window; its other fields are elided.
    tur = o.get("tool_use_result")
    if trim_breaker and isinstance(tur, dict):
        kept = {}
        for k, v in tur.items():
            s = v if isinstance(v, str) else json.dumps(v)
            at = s.find(BREAKER)
            kept[k] = ("[...]" + s[max(0, at - WINDOW): at + len(BREAKER) + WINDOW] + "[...]") if at >= 0 \
                else "[elided]"
        out["tool_use_result"] = kept
    return out


def cut_assistant(o):
    m = o["message"]
    content = [{"type": "text", "text": c["text"]} if c.get("type") == "text" and m.get("model") == "<synthetic>"
               else {"type": c.get("type"), "elided": True} for c in m.get("content") or []]
    return {"type": "assistant", "timestamp": o.get("timestamp"),
            "message": {"id": m.get("id"), "model": m.get("model"), "role": "assistant",
                        "stop_reason": m.get("stop_reason"), "content": content}}


out = [cut_user(dict(recs[[i for i, _ in recs].index(first_breaker)][1]), True)]
for i, o in recs:
    if i < last_real or i > result_at:
        continue
    t = o.get("type")
    if t == "assistant":
        out.append(cut_assistant(o))
    elif t == "user":
        out.append(cut_user(o, False))
    elif t == "system" and o.get("subtype") == "api_retry":
        out.append({k: o.get(k) for k in ("type", "subtype", "attempt", "max_retries", "retry_delay_ms",
                                          "error_status", "error", "written_at")})
    elif t == "result":
        out.append({k: o.get(k) for k in ("type", "subtype", "is_error", "stop_reason", "num_turns", "session_id")})
for o in out:
    print(json.dumps(o))
