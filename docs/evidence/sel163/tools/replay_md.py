"""SEL-169 Part A step 3: render `replay.md` from replay.json and replay_diag.json.

Usage: python replay_md.py <replay.json> <replay_diag.json> <out.md>
"""
import json
import statistics
import sys
from collections import Counter

rp, dg, out = sys.argv[1:4]
d = json.load(open(rp))
diag = json.load(open(dg))
rows = [r for r in d["merges"] if r["code"]]
total, wall, nfiles = d["suite_test_seconds"], d["junit_wall_s"], d["files_total"]
L = []
w = L.append


def stats(key, full_key, files_key):
    sh = sorted(r[key] for r in rows)
    fl = sorted(r[files_key] / nfiles for r in rows)
    return {"median": statistics.median(sh), "p25": sh[len(sh) // 4], "p75": sh[3 * len(sh) // 4], "max": sh[-1],
            "full": sum(r[full_key] for r in rows), "over_half": sum(x > 0.5 for x in sh),
            "le10": sum(x <= 0.1 for x in sh), "files_median": statistics.median(fl)}


A = stats("share_seconds", "full", "files_selected")
B = stats("b_share_seconds", "b_full", "b_files_selected")
C = stats("c_share_seconds", "c_full", "c_files_selected")
w("# SEL-169 Part A step 3: seldon's merged code changes of the last 7 days, replayed against the reach table")
w("")
w(f"`tools/replay.py` (method in its docstring) over main's reflog fast-forwards since {d['since']}: "
  f"{len(d['merges'])} merges, {len(rows)} of which change a `.py` file. Seconds are test-seconds from one whole-suite "
  f"junit (`{d['junit'].rsplit('/', 1)[-1][:60]}...`, {d['junit_tests']} tests, {total:.0f} test-seconds over "
  f"{nfiles} files, {wall:.0f} s wall at `-n 6`). A plan's wall time is roughly its share times that wall time "
  f"(SEL-055 checked that estimate against two measured scoped gates).")
w("")
w("Three readings:")
w("")
w("- **A, functions; non-code by today's slices.** A changed line selects the test files that executed the function it "
  "is in. A line outside every function selects every test file that ran the module's import-time block (in seldon, "
  "nearly all: conftest imports the CLI). A non-code path no slice names makes the plan full (R32 as it stands).")
w("- **B, A plus measured reads.** A non-code path no slice names selects the test files whose process trees read it.")
w("- **C, B plus names.** A module-level line selects by the names its statement binds: the functions, in the same "
  "file or in a file importing it, that load the name (NameRTS's global-variable nodes). An import-time side effect "
  "(a bare call, a `__future__` import) still selects every importer; every module-level change also runs the "
  "cheapest test file that imports the module.")
w("")
w("| reading | plans full | median share of test-seconds | 25th to 75th | max | more than half | 10% or less | median share of test files |")
w("|---|---|---|---|---|---|---|---|")
for name, s in (("A", A), ("B", B), ("C", C)):
    w(f"| {name} | {s['full']} | {s['median']:.2f} | {s['p25']:.2f} to {s['p75']:.2f} | {s['max']:.2f} | "
      f"{s['over_half']} | {s['le10']} | {s['files_median']:.2f} |")
w("")
w(f"**The median code change still selects more than half the suite under every reading** (C: {C['median']:.0%} of "
  f"test-seconds, {C['over_half']} of {len(rows)} changes over half). That is the task's second stop condition.")
w("")
w("## Why: the shared functions")
w("")
over = [r for r in diag["merges"] if r["c_share"] > 0.5]
w(f"Of the {len(diag['merges'])} code changes C does not make full, {len(over)} select more than half the test-seconds. "
  f"In {sum(1 for r in over if r['over_half_alone'])} of those, at least one changed function selects more than half "
  f"on its own. The functions that do it most often (`tools/replay_diag.py`):")
w("")
w("| changes it carried past half | its own share of test-seconds | function |")
w("|---|---|---|")
for name, c in diag["heavy"][:20]:
    share = next((t[0] for r in diag["merges"] for t in r["top"] if t[2] == name), None)
    w(f"| {c} | {share} | `{name}` |")
w("")
w("They are the dispatcher's own pass: its configuration loader, its queue evaluation, the merge and finish of a "
  "session, the event append. seldon's heaviest test files (`test_dispatch_launch`, `test_dispatch_parallel`, "
  "`test_sel054_identity_and_controls`, `test_sel024_gate_record`) run whole dispatcher passes, and most seldon tasks "
  "change that pass. A test-file record cannot separate them; whether a per-test record could is not measured here.")
w("")
w("## What made plans full")
w("")
for name, key in (("A", "reasons"), ("C", "b_reasons")):
    c = Counter(r[key][0].split(":")[0] for r in rows if r[key])
    w(f"- {name}: " + ", ".join(f"{k} {v}" for k, v in c.most_common()) + ".")
unread = Counter(p for r in rows for p in r["b_unread"])
w(f"- Non-code paths no slice names that no test read (B and C select nothing for them): "
  + (", ".join(f"`{p}` ({c})" for p, c in unread.most_common(8)) or "none: every one was read by some test") + ".")
unseen = Counter(p for r in rows for p in r["unseen"])
w(f"- `.py` files changed that no test executed (select nothing by themselves): {sum(unseen.values())} changes to "
  f"{len(unseen)} files, e.g. " + ", ".join(f"`{p}`" for p, _ in unseen.most_common(6)) + ".")
w("")
w("## Every code change")
w("")
w("| merged | branch | subject | paths | A | B | C | C files |")
w("|---|---|---|---|---|---|---|---|")
for r in rows:
    def cell(full, share):
        return "full" if full else f"{share:.2f}"
    w(f"| {r['when'][:16]} | `{r['branch'].removeprefix('worktree-')}` | {r['subject'][:70].replace('|', '/')} | "
      f"{r['changed']} | {cell(r['full'], r['share_seconds'])} | {cell(r['b_full'], r['b_share_seconds'])} | "
      f"{cell(r['c_full'], r['c_share_seconds'])} | {r['c_files_selected']} |")
open(out, "w").write("\n".join(L) + "\n")
print("written", out, {"A": A, "B": B, "C": C})
