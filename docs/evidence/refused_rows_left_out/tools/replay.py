"""SEL-289 Part A step 6: the table the scheduled recording of 2026-12-23 would have made, and the plans it gives.

    python -m dotenv -f .env run -- env PYTHONPATH=. python docs/evidence/refused_rows_left_out/tools/replay.py \
        <copy of the checkpoint> <scratch clone of this repository> <scratch directory> <commit> [<commit> ...]

Writes only to the scratch directory and the clone. For each commit, the clone's base is the commit's parent with the
new table committed, and the branch holds the commit's changes under `seldon/core/` alone.
"""
import subprocess
import sys
from pathlib import Path

import yaml

from seldon.core import gate_plan as GP
from seldon.core import gate_reach as GR

ckpt, clone, scratch, commits = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4:]


def git(*a):
    r = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-c", "user.name=replay", "-c", "user.email=r@r", *a],
                       cwd=clone, capture_output=True, text=True)
    assert r.returncode == 0, (a, r.stderr)
    return r.stdout.strip()


rows = list(GR.read_checkpoint(ckpt).values())
(commit,) = {r["commit"] for r in rows}
units = sorted({r["unit"] for r in rows})
git("checkout", "-q", "--detach", commit)
conf = yaml.safe_load((clone / "seldon.yaml").read_text())["dispatch"]
gcfg = GP.load_gate_config(conf["gate"], conf["gate_command"])
cmap = gcfg["coverage_map"]
previous = GR.read_table(clone / cmap["table"])
print(f"checkpoint: commit {commit[:12]}, {len(rows)} rows, {len(units)} units, recorder "
      f"{sorted({r['recorder'] for r in rows})}; this recorder {GR.recorder_version()}")
print(f"previous table: commit {previous.commit[:12]}, recorder {previous.recorder}, {len(previous.units)} units")
built = scratch / "reach_table.json.gz"
t = GR.table_from_checkpoint(ckpt, built, units=units, commit=commit, rcfg=cmap["record"], copies=cmap["copies"],
                             source="SEL-289 replay", previous=previous, tree=clone)
print(f"table: {len(t.units)} test files written, {len(t.by_func)} (file, function) rows, {built.stat().st_size} bytes; "
      f"carry {t.carry}")
print(f"left out (refused_rows): {t.refused_rows}")
print(f"held for their return (held_reach): { {u: sum(map(len, r.values())) for u, r in t.held_reach.items()} }")
for c in commits:
    git("checkout", "-q", "--detach", f"{c}^")
    (clone / cmap["table"]).write_bytes(built.read_bytes())
    git("commit", "-qam", "the replayed table")
    base = git("rev-parse", "HEAD")
    git("checkout", "-q", c, "--", "seldon/core")
    git("commit", "-qm", f"seldon/core of {c}")
    p = GP.plan(clone, gcfg, base=base, gate_command=conf["gate_command"], events=[], branch="replay")
    print(f"\nchange {c}: {git('show', '-s', '--format=%s', c)}\n  changed {p['changed']}\n  tier {p['tier']}: "
          f"{p['reason']}\n  selected {p['files_selected']} of {p['files_total']}"
          f"\n  reach.paths {p['reach']['paths']}")
    new = p["always"].get("not_in_table", [])
    print("  always run, not in the table: "
          f"{ {f: 'left out' if f in t.refused_rows else 'newer than the recording' for f in new} }")
    b = p.get("budget")
    if b:
        print(f"  budget: {b['seconds']} s, selected {b['selected_s']} s, planned {b['planned_s']} s, "
              f"left for the scheduled run {len(b.get('left_out') or [])}")
    assert set(t.refused_rows) <= set(p["tests"])
