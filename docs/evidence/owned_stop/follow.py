"""Print what followed a detached start: python follow.py <verdict> [first [last]] (run scan.py first)."""
import csv, json, sys
from scan import FULL, ROOT, result_text


def LAST(rows):
    """Only the last start of each session: what runs at a session's end is among these first."""
    best = {}
    for r in rows:
        k = (r["repo"], r["launched"], r["task"])
        if k not in best or int(r["calls_after"]) <= int(best[k]["calls_after"]):
            best[k] = r
    return best.values()


rows = [r for r in LAST(csv.DictReader(open(FULL)))
        if r["end_seen"] == sys.argv[1]]
a = int(sys.argv[2]) if len(sys.argv) > 2 else 0
b = int(sys.argv[3]) if len(sys.argv) > 3 else len(rows)
for i in range(a, min(b, len(rows))):
    r, on, ev = rows[i], False, []
    for line in open(f"{ROOT}/{r['repo']}/logs/dispatch/{r['task']}.log", errors="replace"):
        if line.startswith("=== "):
            on = line[4:23] == r["launched"]
        elif on and line[:1] == "{" and ('"tool_use"' in line or '"tool_result"' in line or '"text"' in line):
            try:
                d = json.loads(line)
            except ValueError:
                continue
            for x in (d.get("message") or {}).get("content") or []:
                if isinstance(x, dict):
                    if x.get("type") == "tool_use":
                        ev.append(("CALL", " ".join(str((x.get("input") or {}).get("command") or x["name"]).split())))
                    elif x.get("type") == "tool_result":
                        ev.append(("OUT", " ".join(result_text(x).split())))
                    elif x.get("type") == "text" and d.get("type") == "assistant":
                        ev.append(("SAYS", " ".join(x["text"].split())))
    at = next((k for k, (t, s) in enumerate(ev) if t == "CALL" and s[:700] == r["command"]), None)
    print(f"\n[{i}] {r['repo']} {r['task'][:50]} {r['launched']} {r['session_end']} start {at}")
    if at is None:
        continue
    for t, s in ev[at:at + 1] + ev[at + 1:at + 12]:
        print("  ", t, "…" + s[-330:] if t == "CALL" else s[-260:])
    print("   LAST", ev[-1][0], ev[-1][1][-300:])
