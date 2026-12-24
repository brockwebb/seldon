"""Cut SEL-286's fixture from critical-thinking-ai CTAI-134's dispatch log: the first session of task 6ce976d1
(launched 2026-12-22T19:39:03Z), which the closed lid cut off and which woke to an expired sign-in, exit 1, recorded
`session_failed` (factory filing a4a4b3e1, section 1).

Kept, from that session's segment (log lines 1 to 734; the file goes on with a later session):

- line 719, the session's last model turn (an assistant record from `claude-opus-5-6`, 20:06:46Z), its content cut to
  the tool call's name;
- lines 724 to 730, the seven `api_retry` records (no HTTP status), verbatim but for their identifiers;
- line 731, the CLI's synthetic 401 turn (`error: authentication_failed`), its words verbatim;
- line 732, the `result` record, cut to how it ended and which model served it.

Every session, request, message and record identifier is dropped. The log holds no token; `assert_clean` checks the
fixture for the shapes of one, and for an account or an address.

SEL-252's cutter (`docs/evidence/usage_limit_after_work/cut_fixture.py`) is the model.

Usage: python docs/evidence/expired_sign_in/cut_fixture.py <critical-thinking-ai checkout> <fixture dir>
"""
import json
import re
import sys
from pathlib import Path

NAME = "ctai134_expired_sign_in_after_sleep.jsonl"
AUTH_FIELDS = ("error", "is_api_error_message", "api_error_status", "api_error_params", "api_error_type",
               "api_error_origin")


def keep(o: dict) -> dict:
    t = o.get("type")
    if t == "system":
        return {k: o.get(k) for k in ("type", "subtype", "attempt", "max_retries", "retry_delay_ms", "error_status",
                                      "error", "written_at")}
    if t == "assistant":
        m = o["message"]
        content = [{"type": "text", "text": c.get("text")} if c.get("type") == "text"
                   else {"type": c.get("type"), "name": c.get("name"), "input": "(cut)"}
                   for c in m.get("content") or []]
        out = {"type": t, "timestamp": o.get("timestamp"),
               "message": {"id": "(cut)", "model": m.get("model"), "role": "assistant",
                           "stop_reason": m.get("stop_reason"),
                           "usage": {k: (m.get("usage") or {}).get(k) for k in ("input_tokens", "output_tokens")},
                           "content": content}}
        out.update({k: o[k] for k in AUTH_FIELDS if k in o})
        return out
    if t == "result":
        out = {k: o[k] for k in ("type", "subtype", "is_error", "stop_reason", "num_turns", "result",
                                 "terminal_reason", "api_error_status", "total_cost_usd", "written_at") if k in o}
        out["modelUsage"] = {name: {k: u.get(k) for k in ("inputTokens", "outputTokens")}
                             for name, u in (o.get("modelUsage") or {}).items()}
        return out
    raise SystemExit(f"unexpected record type {t!r}")


def assert_clean(text: str) -> None:
    for shape in (r"sk-ant", r"Bearer\s", r"req_", r"msg_", r"@", r"session_id", r"uuid", r"account", r"organi[sz]ation"):
        assert not re.search(shape, text, re.I), f"the fixture holds {shape!r}"


def main(repo: Path, dest: Path) -> None:
    log = repo / ("logs/dispatch/2026-12-22_CTAI-134_a_work_two_authorities_have_not_confirmed_enters_the_graph_as_"
                  "metadata_marked_unconfirmed.log")
    lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
    assert lines[733] == "EXIT=1", lines[733]                         # the segment's end, log line 734
    kept = [keep(json.loads(lines[n - 1])) for n in (719, *range(724, 733))]
    assert kept[0]["message"]["model"] == "claude-opus-5-6", kept[0]
    assert [r["attempt"] for r in kept[1:8]] == list(range(1, 8)), kept[1:8]
    assert kept[8]["message"]["model"] == "<synthetic>" and kept[8]["api_error_status"] == 401, kept[8]
    assert kept[9]["type"] == "result" and kept[9]["is_error"] is True, kept[9]
    text = "\n".join(json.dumps(r) for r in kept) + "\n"
    assert_clean(text)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / NAME).write_text(text, encoding="utf-8")
    print("wrote", len(kept), "records ->", dest / NAME)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
