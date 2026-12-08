"""SEL-188R: write classification_all.md (one row a test) and by_stage.md from data/all.json, data/cite_check.json and
data/size.json.

Usage: python gen_docs.py <evidence_dir>
"""
import collections
import json
import os
import re
import sys

ev = sys.argv[1]
D = os.path.join(ev, "data")
rows = json.load(open(os.path.join(D, "all.json")))
cites = {c["id"]: c for c in json.load(open(os.path.join(D, "cite_check.json")))}
size = json.load(open(os.path.join(D, "size.json")))


def esc(s, n=None):
    s = (s or "").replace("|", "\\|").replace("\n", " ").strip()
    return s if n is None or len(s) <= n else s[: n - 1] + "…"


def cite_cell(r):
    c = cites[r["id"]]
    base = esc(r["rule"], 90)
    line = esc(r["line"], 70)
    txt = f"{base} {('`' + line + '`') if line and line != '-' else ''}".strip()
    v = c["verdict"]
    if v in ("ok", "outside_ok"):
        mark = "ok"
    elif v in ("near", "elsewhere", "no_line"):
        mark = "corrected: " + esc(c.get("enclosing") or c["fix"])
        if c["fix"] and c.get("enclosing"):
            mark += f"; named function at `{c['fix']}`"
    else:  # no_function, or a cell naming no defined function ("same" as the row above, a pass, a pin): none struck
        mark = "no function named (a pass, a pin, or \"same\" as the row above)"
    return txt, mark


BASIS = {"agreed": "here: blind = first pass", "measured": "here: by JUnit seconds (see notes)",
         "sel183": "adopted from SEL-183 (not part of the first pass)"}

out = []
out.append("# SEL-188R Part A step 6: every scaffold test, classed\n")
out.append("**Date:** 2026-12-08. **Tests:** 1,579 in 103 files that name `dispatch_scaffold` (collected on this "
           "branch, `data/collect.txt`). **Seconds:** SEL-186's merge gate, the newest whole-suite JUnit, run after seam 1 "
           "landed (`2026-12-07_SEL-186_…gate.20261208T051248Z-709dcb81.p17978.junit.xml`). **How each row was "
           "classed:** `first_pass_check.md`. No chunk of the first pass reached 90 % agreement on the sample, so no row "
           "is adopted from it: every chunk row was classed here (a blind reading, then an adjudication from the code "
           "wherever the blind reading and the first pass differed).\n")
out.append("Columns: **class** is the cheapest claim's class; **+** lists the test's other claims (the two-claim rule "
           "in `first_pass_check.md`). **moves** is yes when no claim needs a pass or a real adapter. **cite check** is "
           "Part A step 3's verdict on the rule function and line, by `ast` (`tools/cite_check.py`). **basis**: `here: "
           "blind = first pass` (the two readings agreed on class and on pass-need), `here: adjudicated (A|B|neither)` "
           "(they differed; the adjudicator sided with the first pass (A), the blind reading (B), or neither), `here: by "
           "JUnit seconds` (the 102 cases of `test_sel076_part_a`'s mutation test), or `adopted from SEL-183`.\n")
by_file = collections.defaultdict(list)
for r in rows:
    by_file[r["file"]].append(r)
for f in sorted(by_file, key=lambda f: -sum(x["seconds"] or 0 for x in by_file[f])):
    rs = by_file[f]
    out.append(f"\n## tests/{f} ({len(rs)} tests, {sum(x['seconds'] or 0 for x in rs):.1f} s)\n")
    out.append("| test | class | + | moves | rule function and line | cite check | stage | s | basis |")
    out.append("|---|---|---|---|---|---|---|---:|---|")
    for r in rs:
        txt, mark = cite_cell(r)
        b = BASIS.get(r["basis"]) or ("here: adjudicated (" + r["basis"].split(":")[1] + ")")
        s = "n/a" if r["seconds"] is None else f"{r['seconds']:.2f}"
        out.append(f"| `{esc(r['id'].split('::', 1)[1], 140)}` | {r['cls']} | {','.join(r['also'])} | "
                   f"{'yes' if r['moves'] else 'no'} | {txt} | {mark} | {r['stage']} | {s} | {b} |")
open(os.path.join(ev, "classification_all.md"), "w").write("\n".join(out) + "\n")

# by_stage.md
st = size["stages"]
o = ["# SEL-188R Part A step 6: the scaffold tests by stage\n",
     "**From:** `classification_all.md` (`data/all.json`), seconds from SEL-186's whole-suite gate JUnit. Stages are "
     "AD-041-R2's, plus named groups outside the dispatcher (`other: …`); the readers' ~100 spellings were mapped by "
     "`tools/build_all.py:STAGE_RULES`. **moves** = no claim needs a pass or a real adapter; **stays** = some claim "
     "does. A two-claim test that stays is counted once, under stays, and its rule half is counted in "
     "\"rule halves\".\n",
     "| stage | tests | s now | R1 n / s | R2 n / s | W n / s | W-adapter n / s | moves n / s | of which R1 / R2 | stays n / s | rule halves of stays |",
     "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
stage_rows = collections.defaultdict(list)
for r in rows:
    stage_rows[r["stage"]].append(r)
for name, v in sorted(st.items(), key=lambda kv: -kv[1]["seconds_now"]):
    rs = stage_rows[name]
    def ns(c):
        xs = [r for r in rs if r["cls"] == c]
        return f"{len(xs)} / {sum(r['seconds'] or 0 for r in xs):.0f}"
    halves = sum(1 for r in rs if not r["moves"] and r["cls"] in ("R1", "R2"))
    o.append(f"| {name} | {v['tests']} | {v['seconds_now']:.0f} | {ns('R1')} | {ns('R2')} | {ns('W')} | "
             f"{ns('W-adapter')} | {v['move_n']} / {v['move_s_now']:.0f} | {v['move_r1_n']} / {v['move_r2_n']} | "
             f"{v['stay_n']} / {v['stay_s_now']:.0f} | {halves} |")
tot = len(rows)
o.append(f"| **total** | {tot} | {sum(r['seconds'] or 0 for r in rows):.0f} | | | | | "
         f"{sum(v['move_n'] for v in st.values())} / {sum(v['move_s_now'] for v in st.values()):.0f} | | "
         f"{sum(v['stay_n'] for v in st.values())} / {sum(v['stay_s_now'] for v in st.values()):.0f} | |")
for name, v in sorted(st.items(), key=lambda kv: -kv[1]["seconds_now"]):
    o.append(f"\n## {name}\n")
    o.append(f"- **Rule functions named** (by the R1/R2 rows, checked by `ast`; {len(v['rule_functions'])}): "
             + ", ".join(f"`{x}`" for x in v["rule_functions"]))
    o.append("- **Files with tests that move** (tests): " + ", ".join(f"`{k}` {n}" for k, n in v["files_move"].items()))
    o.append("- **Files with tests that stay** (tests): " + (", ".join(f"`{k}` {n}" for k, n in v["files_stay"].items())
                                                          or "none"))
open(os.path.join(ev, "by_stage.md"), "w").write("\n".join(o) + "\n")
print("ok", len(rows))
