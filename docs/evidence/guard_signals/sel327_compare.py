"""SEL-327: the recorded calls (`extract.py`) whose verdict differs between an old guard and the live one. Runs none.

    git show beb17a06:seldon/core/controls.py > "$TMPDIR/old_controls.py"
    PYTHONPATH=. python docs/evidence/guard_signals/sel327_compare.py "$TMPDIR/old_controls.py" <calls.jsonl>
"""
import importlib.util, json, os, sys
sys.path.insert(0, "docs/evidence/guard_signals")
import replay
from seldon.core import controls as N
spec = importlib.util.spec_from_file_location("seldon.core.old_controls", sys.argv[1]); O = importlib.util.module_from_spec(spec); spec.loader.exec_module(O)
n = ch = start = 0
for l in open(sys.argv[2]):
    r = json.loads(l); os.environ["TMPDIR"] = replay.place(r); n += 1
    h = {"tool_name": "Bash", "tool_input": {"command": r["command"]}, "cwd": r["cwd"]}
    a, b = O.signal_refusal(h), N.signal_refusal(h)
    start += N.START_LINE in r["command"]
    if bool(a) != bool(b): ch += 1; print(r["repo"], r["at"], bool(a), bool(b), r["command"][:600])
print(n, "calls,", ch, "verdicts changed,", start, "hold the start line")
