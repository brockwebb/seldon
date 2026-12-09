"""DIAG-004 relaunch (2026-12-09), read-only. Episode E9, squiddy 2026-12-09: what the store, the pass log, git and
the last-pass record hold. Writes stdout only.

    /opt/anaconda3/bin/python episode9.py
"""
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

SQ = Path("/Users/brock/GitHub/squiddy")
TASK = "4456f5dc"  # SQ-206
store = SQ / "seldon_events.jsonl"
print(f"store: {store} (in the working tree: {store.exists()}, symlink: {store.is_symlink()})")
tracked = subprocess.run(["git", "-C", str(SQ), "ls-files", "--error-unmatch", "seldon_events.jsonl"],
                         capture_output=True, text=True)
print(f"git tracks seldon_events.jsonl in squiddy: {tracked.returncode == 0}")

print("\n1. SQ-206's station events on 2026-12-09 (store line | time | type | actor | what):")
lines = store.read_text(encoding="utf-8", errors="replace").splitlines()
last_before = None
for n, line in enumerate(lines, 1):
    try:
        e = json.loads(line)
    except json.JSONDecodeError:
        continue
    ts = e.get("timestamp", "")
    if ts.startswith("2026-12-09") and ts < "2026-12-09T18:50":
        last_before = (n, ts[:19], e.get("event_type"))
    if TASK not in line or not ts.startswith("2026-12-09") or e.get("event_type") == "link_created":
        continue
    p = e.get("payload") or {}
    props = p.get("properties") or {}
    what = {k: (str(v)[:110]) for k, v in {**p, **props}.items()
            if k in ("to_state", "from_state", "claimed_by", "block_reason", "outcome", "worktree", "branch", "by",
                     "cleared_block_reason", "exit_code", "reason", "criterion")}
    print(f"  {n} | {ts[:19]}Z | {e.get('event_type')} | {e.get('actor')} | {json.dumps(what, sort_keys=True)}")
print(f"\n   last store line written on 2026-12-09 before 18:50Z: {last_before}")
stuck = [json.loads(l) for l in lines if '"dispatch_stuck"' in l and "2026-12-09" in l]
stuck = [e for e in stuck if e.get("timestamp", "").startswith("2026-12-09")]
print(f"   dispatch_stuck events of any criterion in squiddy's store on 2026-12-09: {len(stuck)}")
held = Counter(json.loads(l).get("event_type") for l in lines
               if "2026-12-09T1" in l and ('"dispatch_held"' in l or '"dispatch_observed_stop"' in l))
print(f"   dispatch_held / dispatch_observed_stop events 10:00Z to 19:59Z: {dict(held)}")

print("\n2. squiddy's pass log on 2026-12-09, by hour: fires | passes that refused dirty_tree | lease-held or in-flight "
      "lines | 'nothing evaluated'")
log = SQ / "logs" / "squiddy_dispatch.log"
FIRE = re.compile(r"^=== (20\S+Z) \| (\S+) fire")
passes, cur = [], None
for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
    m = FIRE.match(line)
    if m:
        cur = {"at": m.group(1), "dirty": False, "lease": False, "nothing": False, "head": None, "reap": False}
        passes.append(cur)
        continue
    if cur is None:
        continue
    if cur["head"] is None:
        cur["head"] = line[:150]
    if re.match(r"^\s+[0-9a-f?]{1,8} dirty_tree: ", line):
        cur["dirty"] = True
    if re.search(r"lease|in flight|supervis", line, re.I):
        cur["lease"] = True
    if "nothing evaluated" in line:
        cur["nothing"] = True
    if re.search(r"holder_gone|reap", line, re.I):
        cur["reap"] = True
day = [p for p in passes if p["at"].startswith("2026-12-09")]
for hour in sorted({p["at"][11:13] for p in day}):
    h = [p for p in day if p["at"][11:13] == hour]
    print(f"  {hour}Z: {len(h)} | {sum(p['dirty'] for p in h)} | {sum(p['lease'] for p in h)} | "
          f"{sum(p['nothing'] for p in h)}")
heads = Counter(re.sub(r"\d+", "N", p["head"] or "(no line)")[:110] for p in day)
print("   first line after the fire, 2026-12-09 (digits folded):")
for k, v in heads.most_common(8):
    print(f"     {v} x {k}")
gap = [(a["at"], b["at"]) for a, b in zip(day, day[1:]) if a["at"][:13] != b["at"][:13] and
       (int(b["at"][11:13]) - int(a["at"][11:13])) > 1]
print(f"   gaps of more than an hour between fires: {gap}")
print(f"   passes naming a reap or holder_gone on 2026-12-09: {sum(p['reap'] for p in day)}")
ref = [p["at"] for p in day if p["dirty"]]
print(f"   refusing passes: {len(ref)}, first {ref[0] if ref else '-'}, last {ref[-1] if ref else '-'}")
after = [p for p in day if ref and p["at"] > ref[-1]]
print(f"   first pass after the last refusal: {after[0]['at'] if after else '-'}: {after[0]['head'] if after else ''}")

print("\n3. squiddy commits 2026-12-09T03:50Z to 19:30Z that touched seldon_events.jsonl (the commits that ended the dirt):")
out = subprocess.run(["git", "-C", str(SQ), "log", "--since=2026-12-09T03:50:00Z", "--until=2026-12-09T19:30:00Z",
                      "--date=format-local:%Y-%m-%dT%H:%M:%S", "--format=%h | %cI | %s", "--", "seldon_events.jsonl"],
                     capture_output=True, text=True).stdout.splitlines()
for line in out[:12]:
    print("  " + line[:230])
print(f"   ({len(out)} commit(s))")

print("\n4. squiddy seldon.yaml dispatch keys that decide the pass's form:")
import yaml  # noqa: E402
cfg = (yaml.safe_load((SQ / "seldon.yaml").read_text()) or {}).get("dispatch") or {}
print(f"   max_parallel: {cfg.get('max_parallel')!r}; coordination_lane: {cfg.get('coordination_lane')!r}; "
      f"stuck thresholds: {cfg.get('stuck_passes')!r}")
last = SQ / ".seldon" / "dispatch_last_pass.json"
if last.exists():
    d = json.loads(last.read_text())
    print(f"\n5. last-pass record now: at {d.get('at')}, outcome {d.get('outcome')}, claim_in_flight "
          f"{d.get('claim_in_flight')}, refused {[(r.get('task_id', '')[:8], r.get('criterion')) for r in d.get('refused', [])]}, "
          f"dirty_paths {d.get('dirty_paths')}")
stuckf = SQ / ".seldon" / "dispatch_stuck.json"
print(f"   .seldon/dispatch_stuck.json now: {stuckf.read_text()[:300] if stuckf.exists() else '(absent)'}")
