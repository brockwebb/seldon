"""DIAG-004 relaunch, read-only. Before filing the third fix: the facts its draft states that were not yet in an
output, the lint of the draft in memory (factory's own functions, nothing written), and what the primary checkout's
cc_tasks/ already holds for the filing it answers.

    /opt/anaconda3/bin/python prefile3.py <draft>
"""
import json
import re
import subprocess
import sys
from pathlib import Path

FACTORY = Path("/Users/brock/GitHub/factory")
SELDON = Path("/Users/brock/GitHub/seldon")
sys.path.insert(0, str(FACTORY / "scripts"))
import failure_classes as fc  # noqa: E402
import touches_lint  # noqa: E402

draft = Path(sys.argv[1])
text = draft.read_text()

print("1. lint of the draft in memory (touches_lint.findings against seldon's primary):")
found = touches_lint.findings(text, SELDON)
print(f"   findings: {len(found)}")
for f in found:
    print("   ", f)
parsed = fc.parse_line(text)
print("   failure_classes.parse_line:", json.dumps(parsed, sort_keys=True)[:900] if parsed else parsed)
long = [n for n, l in enumerate(text.splitlines(), 1) if len(l) > 120 and not l.startswith("**") and "check:" not in l]
print(f"   body lines over 120 characters: {long}")

print("\n2. the lookup the draft's line copies:")
r = subprocess.run(["/opt/anaconda3/bin/python", "scripts/failure_classes.py", "lookup", "dirty_tree", "--repo", "seldon"],
                   cwd=FACTORY, capture_output=True, text=True, timeout=300)
for line in (r.stdout + r.stderr).splitlines()[:3]:
    print("   " + line[:330])
for n, line in enumerate((FACTORY / "scripts/coordinator_tick.yaml").read_text().splitlines(), 1):
    if re.search(r"filed_task_max_tokens", line):
        print(f"   scripts/coordinator_tick.yaml:{n}: {line.strip()[:160]}")

print("\n3. the primary's cc_tasks/ now: files naming the filing 3ecfeeb6 or a serial dead claim, and the highest SEL:")
names = sorted(p.name for p in (SELDON / "cc_tasks").glob("*.md"))
for name in names:
    if "RESULT" in name:
        continue
    head = (SELDON / "cc_tasks" / name).read_text(errors="replace")[:6000]
    if "3ecfeeb6" in head or "serial_projects_dead_supervisor" in head or "serial_projects_dead_supervisor" in name:
        print("   " + name[:170])
nums = sorted({int(m.group(1)) for n in names for m in [re.search(r"_SEL-(\d+)R?_", n)] if m})
print(f"   highest SEL number on the primary: {nums[-1]}")

print("\n4. seldon's store: the dead-holder finishes of 2026-12-09 (the comparison the draft states):")
store = SELDON / ".git" / "seldon" / "events.jsonl"
with open(store, encoding="utf-8", errors="replace") as fh:
    for line in fh:
        if "holder_gone" not in line or '"dispatch_finished"' not in line:
            continue
        try:
            e = json.loads(line)
        except json.JSONDecodeError:
            continue
        p = e.get("payload") or {}
        if e.get("event_type") == "dispatch_finished" and p.get("outcome") == "holder_gone":
            print(f"   {e.get('timestamp', '')[:19]}Z | {p.get('task_id', '')[:8]} | {Path(p.get('source_file') or '').name[:60]} "
                  f"| holder {p.get('holder')}")
sq = Path("/Users/brock/GitHub/squiddy")
plist = list((Path.home() / "Library" / "LaunchAgents").glob("*squiddy*dispatch*.plist"))
for p in plist:
    m = re.search(r"<key>StartInterval</key>\s*<integer>(\d+)</integer>", p.read_text(errors="replace"))
    print(f"\n5. squiddy's pass interval: {p.name}: StartInterval {m.group(1) if m else 'not found'} s")
import yaml  # noqa: E402
d = (yaml.safe_load((sq / "seldon.yaml").read_text()) or {}).get("dispatch") or {}
print(f"   squiddy seldon.yaml dispatch.poll_interval_s: {d.get('poll_interval_s')!r}")
