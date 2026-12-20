"""SEL-268 same_rows comparison. Args: <clone> <out> <primary> <unit>...

Builds the second recording's table three ways and prints a markdown report:
  A_old: main's table_from_checkpoint (the primary checkout's code, run in a child with PYTHONPATH=<primary>);
  C_new: this branch's, no previous table;
  B_new: this branch's, previous = the first recording's table, tree = the clone.
"""
import gzip
import json
import os
import subprocess
import sys
from pathlib import Path

from seldon.core import gate_reach as GR

clone, out, primary = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
units = sorted(sys.argv[4:])
head = subprocess.run(["git", "-C", str(clone), "rev-parse", "HEAD"], capture_output=True, text=True,
                      check=True).stdout.strip()
rcfg = {"code_roots": ["scripts", "seldon", "tests"], "test_roots": ["tests"]}
copies = {"seldon_gate_recorder.py": "seldon/core/gate_recorder_plugin.py"}
ckpt = out / "second" / GR.CHECKPOINT

old_code = (
    "import json,sys\nfrom pathlib import Path\nfrom seldon.core import gate_reach as GR\n"
    "a=json.loads(sys.argv[1])\n"
    "GR.table_from_checkpoint(Path(a['ckpt']),Path(a['dest']),units=a['units'],commit=a['commit'],rcfg=a['rcfg'],"
    "copies=a['copies'],source='sel268')\n")
env = dict(os.environ, PYTHONPATH=str(primary))
arg = json.dumps({"ckpt": str(ckpt), "dest": str(out / "A_old.json.gz"), "units": units, "commit": head,
                  "rcfg": rcfg, "copies": copies})
subprocess.run([sys.executable, "-c", old_code, arg], env=env, check=True, cwd="/tmp")
C = GR.table_from_checkpoint(ckpt, out / "C_new.json.gz", units=units, commit=head, rcfg=rcfg, copies=copies,
                             source="sel268")
first = GR.read_table(out / "first.json.gz")
B = GR.table_from_checkpoint(ckpt, out / "B_new.json.gz", units=units, commit=head, rcfg=rcfg, copies=copies,
                             source="sel268", previous=first, tree=clone)
A = GR.read_table(out / "A_old.json.gz")


def pairs(row):
    return {(f, q) for f, qs in (row.get("reach") or {}).items() for q in qs}


same_bytes = (out / "A_old.json.gz").read_bytes() == (out / "C_new.json.gz").read_bytes()
with gzip.open(out / "B_new.json.gz", "rt") as fh:
    bdoc = json.load(fh)
print(f"first recording commit {first.commit}, second {head}, recorder {GR.recorder_version()} (both)")
print(f"A_old (main's code) and C_new (this branch, no previous table) byte-identical: {same_bytes}")
print(f"B_new carry block: {json.dumps(bdoc.get('carry'), sort_keys=True)}")
print()
print("| unit | pairs, first | pairs, second (A) | in first not second | carried into B | B row == A row "
      "| B reach == A reach + carried |")
print("|---|---|---|---|---|---|---|")
for u in units:
    f1, a, b = pairs(first.units[u]), pairs(A.units[u]), pairs(B.units[u])
    carried = {(f, q) for f, qs in (B.units[u].get("carried") or {}).items() for q in qs}
    print(f"| `{u}` | {len(f1)} | {len(a)} | {len(f1 - a)} | {len(carried)} | {B.units[u] == A.units[u]} "
          f"| {b == a | carried} |")
for u in units:
    lost = sorted(pairs(first.units[u]) - pairs(A.units[u]))
    gained = sorted(pairs(A.units[u]) - pairs(first.units[u]))
    if lost or gained:
        print(f"\n`{u}`: in first not second {lost}; in second not first {gained}")
