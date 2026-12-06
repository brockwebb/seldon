"""Step 5, one question: was the machine asleep in the hours no dispatcher fired?

Two readings. (1) Every `asleep_s` over 60 s that a gate or check record carries in the window (seldon measures the
machine's sleep inside a timed run). (2) Hours in which no repository's pass log shows a `fire` line for over 30 min:
all four dispatchers dark at once.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import lib  # noqa: E402

found = []


def walk(x, when, repo):
    if isinstance(x, dict):
        a = x.get("asleep_s")
        try:
            if a is not None and float(a) > 60:
                found.append((x.get("started_at") or when, repo, float(a)))
        except (TypeError, ValueError):
            pass
        for v in x.values():
            walk(v, when, repo)
    elif isinstance(x, list):
        for v in x:
            walk(v, when, repo)


fires = []
for n in lib.REPOS:
    r = lib.Repo(n)
    for typ in ("gate_run", "stop_gate", "milestone", "gate_recorded", "dispatch_regated"):
        for e in r.by_type.get(typ, []):
            if lib.in_window(e["timestamp"]):
                walk(e["payload"], e["timestamp"], n)
    logs = list((r.root / "logs").glob("*_dispatch.log*")) + list((r.root / "logs" / "dispatch").glob("seldon_dispatch.*.log"))
    for p in logs:
        with open(p, errors="replace") as f:
            for line in f:
                m = re.match(r"=== (\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ) \|", line)
                if m and lib.in_window(m.group(1)):
                    fires.append(m.group(1))
seen = {}
for when, repo, a in found:
    seen[(when[:16], round(a))] = (when, repo, a)
rows = sorted(seen.values())
print(f"records with asleep_s over 60 s: {len(rows)}; total {sum(x[2] for x in rows)/3600:.1f} h (a sleep seen by two records is counted once per start minute)")
for when, repo, a in rows:
    print(f"   {when[:16]} {repo} asleep {a/60:.0f} min inside one timed run")
fires = sorted(set(fires))
dark = [(a, b, lib.hours(a, b)) for a, b in zip(fires, fires[1:]) if lib.hours(a, b) > 0.5]
print(f"\nno dispatcher of the four fired for over 30 min: {len(dark)} times, {sum(d[2] for d in dark):.1f} h")
for a, b, h in dark:
    print(f"   {a[:16]} to {b[5:16]} {h:.1f} h")
