"""SEL-169 Part A step 4: render `seeds.md` from the judged seeds, the reach table's selections (row formats 1 and 2)
and testmon's.

A seed's failing files are those the judge found: failing in the seeded whole-suite run with the seed's name in the
failure text, plus any failing file re-run with the seed alone on that failed (and passed with nothing on). A
selection CATCHES a seed when it holds every one of those files; each failing file outside it is a MISS.

Usage: python seeds_md.py <judged.json> <reach_select_v1.json> <reach_select_v2.json> <tm_select.json> <out.md>
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import seeds as S  # noqa: E402

judged = json.load(open(sys.argv[1]))
v1, v2, tm = (json.load(open(a)) for a in sys.argv[2:5])
out = sys.argv[5]
L = []
w = L.append
rows = []
for sid in sorted(judged):
    j = judged[sid]
    failing = sorted(set(j["failing_by_text"]) | set(j["misses"]))
    res = {}
    for name, sel in (("v1", v1), ("v2", v2), ("tm", tm)):
        chosen = set(sel[sid]["selected"])
        res[name] = {"n": len(chosen), "missed": [f for f in failing if f not in chosen]}
    rows.append((sid, j, failing, res))
real = [r for r in rows if r[2]]
void = [r for r in rows if not r[2]]
w("# SEL-169 Part A step 4: seeded code changes, judged by the whole suite")
w("")
w("Protocol: `tools/seeds.py` (written before the first seeded run) and `tools/seeds.yaml` (the 25 seeds and how they "
  "were chosen, none from the reach table). Each seed raises `RuntimeError(\"SEL169_SEED_<id>\")` at the top of a "
  "function, or gives a module constant a wrong value, when the file `/tmp/sel169/seeds_on/<id>` exists. A file "
  "switch reaches grandchildren with a scrubbed environment. The whole suite (`-n 6`) ran twice in a seeded clone: "
  "once with the 18 narrow seeds on and once with the 7 broad ones (`git` hooks, Stop and PreToolUse hooks, scaffold "
  "helpers), so the broad ones could not hide the narrow ones. S14 and S15 then ran the whole suite each alone: in the "
  "broad run S13's `pre-commit` failed first, so `commit-msg` and `prepare-commit-msg` never ran and both looked void. "
  "Their rows are from the runs alone. A failing file belongs to a seed when its failure text "
  "names the seed, or when it fails again with only that seed on and passes with none on. A file that failed in the "
  "whole run but passes with none on and with all of its group on is a failure of that run alone (load or order), and "
  "belongs to no seed.")
w("")
w(f"**{len(real)} seeds broke at least one test file; {len(void)} broke none (void: they say nothing either way).**")
w("")
for name, label in (("v1", "reach table, row format 1"), ("v2", "reach table, row format 2 (copies mapped)"),
                    ("tm", "pytest-testmon 2.3.1")):
    caught = sum(1 for r in real if not r[3][name]["missed"])
    files_missed = sum(len(r[3][name]["missed"]) for r in real)
    w(f"- **{label}:** caught {caught} of {len(real)}; {files_missed} failing test files missed in all.")
w("")
w("| seed | kind | changed | failing files | table v1: selected / missed | table v2: selected / missed | testmon: selected / missed |")
w("|---|---|---|---|---|---|---|")
for sid, j, failing, res in rows:
    s = S.SEEDS[sid]
    what = f"`{s['path']}:{s.get('function') or s.get('name')}`"

    def cell(r):
        m = r["missed"]
        return f"{r['n']} / {len(m)}" + (f" ({', '.join(x.removeprefix('tests/') for x in m[:3])}{' ...' if len(m) > 3 else ''})" if m else "")
    w(f"| {sid} | {s['kind']} | {what} | {len(failing) if failing else 'void'} | {cell(res['v1'])} | "
      f"{cell(res['v2'])} | {cell(res['tm'])} |")
w("")
w("## The misses, each re-run alone")
w("")
for sid, j, failing, res in rows:
    for f in j["misses"]:
        w(f"- {sid}: `{f}` fails with {sid} alone on and passes with nothing on; not in table v1's selection"
          + ("; in v2's" if f not in res["v2"]["missed"] else "; NOT in v2's either") + ".")
w("")
w("## Failures that belong to no seed")
w("")
base = sorted({f for _, j, _, _ in rows for f in j.get("baseline_unattributed", [])})
only = sorted({f for _, j, _, _ in rows for f in j.get("failed_in_the_full_run_only", [])})
w(f"- Fail with nothing on (main's own in this clone, or the clone's location): {', '.join(f'`{f}`' for f in base) or 'none'}.")
w(f"- Failed only in a whole seeded run (pass alone with nothing on and with the group on): "
  f"{', '.join(f'`{f}`' for f in only) or 'none'}.")
w("")
w("## Limits of this judging")
w("")
w("- A file whose failure text names one seed was not re-run under the other seeds of its run. If two seeds of one "
  "run both break it, the second one's selection is judged without it (masking). The groups were split to keep this "
  "rare.")
w("- A seed is a raise at the top of one function, or one constant. It shows whether the tests that execute the "
  "function are selected. It does not test changes that alter behaviour without failing a test, and it does not "
  "test `inspect.getsource` readers (section 7 of the note).")
open(out, "w").write("\n".join(L) + "\n")
print("written", out)
