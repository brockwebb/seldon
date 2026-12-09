"""DIAG-008: for each whole-suite gate a stale reach table caused, whether its change would have read the table at all.

Read-only: it reads the store file and asks git (in the tree it is run from) for `git diff --name-only <fork> <commit>`
of each gate record. A changed path is classed by the project's own declarations in `seldon.yaml`
(`dispatch.gate.slices`, `test_globs`, `full_paths`, `coverage_map.forced`), read with the project's own loader:

  slice    a declared slice names it (its tests are the slice's, no table is read)
  test     a test file (it always runs, R31; no table is read)
  full     conftest.py, a full_path, the table or a forced path: full whatever the table's age
  table    anything else: planned from the reach table, so a stale table matters to it

    python changed_paths.py <events.jsonl> <since, ISO UTC>
"""
import json
import subprocess
import sys
from pathlib import Path

import yaml

from seldon.core import gate_plan as GP


def main() -> int:
    store, since = sys.argv[1], sys.argv[2]
    cfg = yaml.safe_load(Path("seldon.yaml").read_text(encoding="utf-8"))["dispatch"]
    gcfg = GP.load_gate_config(cfg.get("gate"), cfg.get("gate_command"))
    cmap = gcfg["coverage_map"]
    n_gates = n_no_table = 0
    with open(store, encoding="utf-8") as fh:
        for line in fh:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            p = e.get("payload") or {}
            if e.get("event_type") != "gate_run" or (e.get("timestamp") or "") < since:
                continue
            stale = [r for r in (p.get("reasons") or []) if r.startswith("coverage_map_stale")]
            if not stale:
                continue
            r = subprocess.run(["git", "diff", "--name-only", p["fork"], p["commit"]], capture_output=True, text=True)
            if r.returncode != 0:
                print(f"{e['timestamp'][:19]}Z task {(p.get('task_id') or '')[:8]}: git cannot diff "
                      f"{p['fork'][:10]}..{p['commit'][:10]}: {r.stderr.strip()[:120]}")
                continue
            kinds = {"slice": [], "test": [], "full": [], "table": []}
            for path in r.stdout.split():
                if (Path(path).name == "conftest.py" or GP._any(path, gcfg["full_paths"]) or path == cmap["table"]
                        or GP._any(path, cmap["forced"])):
                    kinds["full"].append(path)
                elif any(GP._any(path, s["paths"]) for s in gcfg["slices"]):
                    kinds["slice"].append(path)
                elif GP._any(path, gcfg["test_globs"]):
                    kinds["test"].append(path)
                else:
                    kinds["table"].append(path)
            other = [x for x in (p.get("reasons") or []) if not x.startswith(("coverage_map_stale", "requested: --full"))]
            n_gates += 1
            needs = bool(kinds["table"] or kinds["full"] or other)
            n_no_table += not needs
            print(f"{e['timestamp'][:19]}Z task {(p.get('task_id') or '')[:8]} {p.get('tests_run')} tests "
                  f"{p.get('seconds'):.0f} s {p.get('outcome')}: slice {len(kinds['slice'])}, test "
                  f"{len(kinds['test'])}, full {len(kinds['full'])}, table {len(kinds['table'])}"
                  + (f"; other reasons {other}" if other else "")
                  + ("" if needs else "   <-- no path of this change reads the table"))
            for k in ("test", "full", "table"):
                for path in kinds[k]:
                    print(f"      {k:5s} {path}")
    print(f"\n{n_gates} gate(s) made whole by a stale table; {n_no_table} of them changed no path the table plans")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
