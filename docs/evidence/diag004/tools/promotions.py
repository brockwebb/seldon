"""DIAG-004, read-only. seldon's passes that promoted a release (`release: promoted A -> B`), each beside (1) whether
A..B changed seldon.yaml and (2) whether the same pass printed `seldon.yaml NOT committed` / a dirty_tree refusal.
An "is / is not" over every promotion on record in the pass logs. Writes stdout only."""
import re
import subprocess
from pathlib import Path

REPO = Path("/Users/brock/GitHub/seldon")
logs = sorted((REPO / "logs" / "dispatch").glob("seldon_dispatch.*.log")) + [REPO / "logs" / "seldon_dispatch.log"]
FIRE = re.compile(r"^=== (20\S+) \| seldon-dispatch fire")
PROMO = re.compile(r"^release: promoted (\w+) -> (\w+)")

passes = []
for log in logs:
    cur = None
    with open(log, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = FIRE.match(line)
            if m:
                if cur:
                    passes.append(cur)
                cur = {"at": m.group(1), "promo": None, "not_committed": False, "dirty_refusals": 0, "what": ""}
                continue
            if cur is None:
                continue
            p = PROMO.match(line)
            if p:
                cur["promo"] = (p.group(1), p.group(2))
            if "seldon.yaml NOT committed" in line:
                cur["not_committed"] = True
                cur["what"] = line.strip()[:140]
            if line.startswith("STUCK:") and "refused as dirty_tree" in line:
                cur["dirty_refusals"] += 1
    if cur:
        passes.append(cur)

promos = [p for p in passes if p["promo"]]
print(f"passes read: {len(passes)} ({passes[0]['at']} to {passes[-1]['at']}); passes that promoted a release: {len(promos)}")
table = {(True, True): 0, (True, False): 0, (False, True): 0, (False, False): 0}
rows = []
for p in promos:
    a, b = p["promo"]
    r = subprocess.run(["git", "-C", str(REPO), "diff", "--stat", a, b, "--", "seldon.yaml"], capture_output=True,
                       text=True)
    touched = bool(r.stdout.strip()) if r.returncode == 0 else None
    refused = p["not_committed"] or p["dirty_refusals"] > 0
    if touched is None:
        rows.append(f"  {p['at']} {a[:8]}->{b[:8]} range unreadable ({r.stderr.strip()[:60]}) refused={refused}")
        continue
    table[(touched, refused)] += 1
    if touched or refused:
        rows.append(f"  {p['at']} {a[:8]}->{b[:8]} range changed seldon.yaml: {touched}; pass refused on seldon.yaml: "
                    f"{refused} ({p['dirty_refusals']} task(s))")
print("promotion range changed seldon.yaml | pass refused dirty_tree on seldon.yaml | passes")
for (t, r), n in table.items():
    print(f"  {t!s:5} | {r!s:5} | {n}")
print("rows where either holds:")
print("\n".join(rows))
other = [p for p in passes if not p["promo"] and (p["not_committed"])]
print(f"passes with `seldon.yaml NOT committed` and no promotion: {len(other)}")
for p in other[:10]:
    print("  ", p["at"], p["what"])
