"""DIAG-006, read-only. The 52 members of `kind:merge_blocked:regate_red`, each with the mechanism this
diagnosis read for it and the basis of that reading, joined to blocks.json (tools/blocks.py) for the gate, the
class `gate_plan.red_class` gives, who acted next, how long after, and how the next round ended.

The mechanism table is written by hand from the records named in its `basis` column; the join and every count
are code. A row whose basis starts `name:` was classed from the failing test's name and the gate's record only,
with no task or log that states the cause; say so wherever its count is quoted.

    G  the gate gave no test verdict: it timed out, was killed, could not start pytest, or lost its environment
    M  a red every branch met: main, or what main runs against, was red on that file whatever the branch changed
    T  a test whose verdict depends on a bound in seconds, a race or another process
    B  the branch's own change
    U  one test file, not the branch's, cause not read

Writes stdout only.
    python mechanism.py <blocks.json>
"""
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime

# (repo, store line of the block): (mechanism, basis)
M = {
    ("hazbrief-mcp", 13254): ("M", "name: test_package_manifest red in three tasks' gates over three days (gate logs; no gate_run record)"),
    ("seldon", 13904): ("G", "record: gate exit -9, timed_out true (the block's own gate fields)"),
    ("hazbrief-mcp", 13391): ("M", "name: test_package_manifest, as HB-217"),
    ("hazbrief-mcp", 13525): ("M", "name: test_package_manifest, as HB-217"),
    ("seldon", 13940): ("G", "record: gate exit -9, timed_out true"),
    ("seldon", 14132): ("T", "name: test_friction002_stop_hook_gate and _worktree_only; the redrive merged"),
    ("seldon", 14438): ("T", "record: factory DIAG-001 section 2 (test_sel019_project_new, the real squiddy; second gate red on other files)"),
    ("seldon", 14482): ("T", "record: factory DIAG-001 section 2; test_dispatch_parallel union merge is SEL-078's"),
    ("factory", 4817): ("T", "name: test_fac46 log rotation; factory DIAG-005 'passed on the redrive and was never traced'"),
    ("hazbrief-mcp", 14320): ("T", "name: test_hb154_shell @chrome (a browser test); factory DIAG-001 section 2"),
    ("hazbrief-mcp", 14392): ("T", "name: test_hb232_emitter_classes; factory DIAG-001 'what made HB-246's second red' not known"),
    ("hazbrief-mcp", 14442): ("T", "name: test_hb154_shell @chrome, red in four tasks' gates"),
    ("critical-thinking-ai", 775): ("U", "name: test_ctai015 generated files are current; cause not read"),
    ("seldon", 15706): ("T", "record: SEL-078 (the parallel union-merge test fails under load)"),
    ("seldon", 16029): ("T", "record: SEL-078; factory DIAG-001 (redriven 9 min after SEL-078 merged, third gate green)"),
    ("seldon", 16172): ("T", "record: SEL-078"),
    ("seldon", 16197): ("T", "record: SEL-079 (a second parallel dispatch test fails the merge gate under load)"),
    ("seldon", 16443): ("T", "name: test_friction002_auto_mode; factory DIAG-001 section 2"),
    ("critical-thinking-ai", 3198): ("M", "name: test_review003f1_ctai009 red in two tasks' gates 77 min apart, 11 failing lines each; cause not read"),
    ("critical-thinking-ai", 3232): ("M", "name: as CTAI-058"),
    ("seldon", 17455): ("G", "record: factory DIAG-001 (main's gate command cannot start pytest; 0.55 s, no test ran)"),
    ("seldon", 17515): ("G", "record: factory DIAG-001 (0.39 s, no test ran)"),
    ("seldon", 17686): ("G", "record: the same gate, 0.43 s, no test ran, `gate_config_changed: seldon.yaml`"),
    ("factory", 13488): ("T", "record: factory DIAG-005 and FAC-194 (fails about once in some hundreds of runs, on any branch)"),
    ("critical-thinking-ai", 4027): ("B", "record: red_class branch; the failed file is the branch's own test_ctai067.py"),
    ("factory", 15470): ("T", "record: factory FAC-224 (the two extract-driver tests reproduced under load, races removed)"),
    ("factory", 16097): ("G", "record: 79 failed files, 802 ERROR lines; factory FAC-230 (a pytest temp root that vanishes mid-run)"),
    ("factory", 17099): ("T", "name: test_fac127; the redrive merged with nothing changed"),
    ("factory", 17197): ("G", "record: gate exit -15, no failed file named (killed)"),
    ("factory", 17553): ("T", "record: factory FAC-255 (the quiet-window SIGKILL test reproduced under load, race removed)"),
    ("seldon", 19533): ("G", "record: SEL-147 (the gate's subprocesses imported main's seldon; 154 failed in 52 files, the same tip passed 5,275)"),
    ("critical-thinking-ai", 4367): ("M", "record: SEL-163 observed.md and filing 3d50239c (main red at the base, green again at 03:13Z)"),
    ("factory", 19711): ("M", "name: test_fac72 'the readme is current', red in two check-ins' gates 28 min apart that changed only their own task file"),
    ("factory", 19764): ("M", "name: as OODA-300"),
    ("factory", 20944): ("M", "record: factory FAC-296 ADDENDUM 01 and FAC-303 (a seldon merge, SEL-146, turned factory's main red)"),
    ("factory", 21010): ("M", "record: as OODA-321"),
    ("factory", 21018): ("M", "record: as OODA-321"),
    ("factory", 21058): ("M", "record: as OODA-321"),
    ("factory", 21102): ("M", "record: as OODA-321"),
    ("factory", 21156): ("M", "record: as OODA-321"),
    ("factory", 21193): ("M", "record: as OODA-321"),
    ("seldon", 20329): ("T", "record: SEL-154 (fails alone on main and on the branch; the rate follows machine load, not the tree)"),
    ("seldon", 20391): ("T", "record: SEL-154"),
    ("critical-thinking-ai", 4951): ("B", "name: the branch changed 372 paths and four test files failed; superseded 43 min later"),
    ("critical-thinking-ai", 4999): ("B", "name: the branch changed 541 paths and 15 test files failed; still blocked"),
    ("seldon", 22539): ("T", "record: DIAG-008 README section 5 (`not settled after 120 s`; passed 3 of 3 alone)"),
    ("seldon", 22565): ("T", "record: DIAG-008 README section 5 (`not settled after 90 s`; passed 3 of 3 alone)"),
    ("seldon", 22611): ("T", "record: DIAG-008 README section 5 (the session not yet terminated when the test read the finish)"),
    ("seldon", 22651): ("T", "record: DIAG-008 README section 5 and factory DIAG-021 (a 0.1 s wall ceiling passed before the first unit started)"),
    ("seldon", 22756): ("T", "record: DIAG-008 README lines 167 to 173 (test_sel054; the redrive's gate passed with the branch's work unchanged)"),
    ("seldon", 22809): ("B", "record: SEL-168R RESULT line 113 ('one red, this branch's own'), in a test file the branch did not change"),
    ("seldon", 22934): ("B", "record: SEL-204 RESULT lines 38 to 45 (test_sel014r this branch's; test_sel054 and test_sel184 not, a gate started at load 133)"),
}
NAMES = {"G": "the gate gave no test verdict", "M": "a red every branch met", "T": "a bound in seconds or a race",
         "B": "the branch's own change", "U": "not read"}


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


d = json.load(open(sys.argv[1]))
rows = sorted([b for r in d["repos"].values() for b in r["blocks"]], key=lambda b: b["at"])
missing = [(b["repo"], b["line"]) for b in rows if (b["repo"], b["line"]) not in M]
if missing or len(M) != len(rows):
    raise SystemExit(f"the hand table and the store disagree: {len(M)} classed, {len(rows)} blocks, missing {missing}")

print(f"blocks: {len(rows)}; attempt values: {dict(Counter(b['attempt'] for b in rows))}; "
      f"the round's own evidence gate: {sum(1 for b in rows if b['evidence_gate'])}; "
      f"a re-gate after a rebase over main's change: {sum(1 for b in rows if not b['evidence_gate'])}")
print(f"gate tier where a gate_run record names it: {dict(Counter((b.get('run') or {}).get('tier') for b in rows if b.get('run')))}; "
      f"no gate_run record: {sum(1 for b in rows if not b.get('run'))}")
by = defaultdict(list)
for b in rows:
    by[M[(b["repo"], b["line"])][0]].append(b)
print("\n| mechanism | blocks | by repository | basis a record / a name only | red_class of the same blocks | next round |")
print("|---|---|---|---|---|---|")
for k in "MTGBU":
    bs = by[k]
    rec = sum(1 for b in bs if M[(b["repo"], b["line"])][1].startswith("record"))
    nxt = Counter((b.get("next_finish") or {}).get("outcome") or "none yet" for b in bs)
    print(f"| {k}: {NAMES[k]} | {len(bs)} | {dict(Counter(b['repo'] for b in bs))} | {rec} / {len(bs) - rec} | "
          f"{dict(Counter(b['class'] for b in bs))} | {dict(nxt)} |")

print("\nwho acted next on a block, and how long after (the first redrive, launch, finish or state change):")
actors = Counter()
hours = defaultdict(list)
for b in rows:
    acts = [a for a in b.get("later") or [] if a["what"] in ("dispatch_redrive", "dispatch_launched", "dispatch_main_red_regated")
            or (a["what"].startswith("state ") and "-> blocked" not in a["what"])]
    if not acts:
        actors["nobody yet"] += 1
        continue
    a = acts[0]
    who = a.get("by") or a.get("actor") or "?"
    actors[who] += 1
    hours[M[(b["repo"], b["line"])][0]].append((ts(a["at"]) - ts(b["at"])).total_seconds() / 3600)
print(f"   {dict(actors)}  (cc = a dispatched session, here a check-in; desktop = a Desktop thread; human = the operator "
      f"or a session recorded as him)")
for k in "MTGBU":
    h = sorted(hours[k])
    if h:
        print(f"   {k}: n {len(h)}, median {h[len(h) // 2]:.2f} h, longest {h[-1]:.1f} h, sum {sum(h):.1f} h")
allh = sorted(x for v in hours.values() for x in v)
print(f"   all: n {len(allh)}, median {allh[len(allh) // 2]:.2f} h, longest {allh[-1]:.1f} h, sum {sum(allh):.1f} h")
print(f"   blocks the dispatcher re-gated by itself: "
      f"{sum(1 for b in rows for a in b.get('later') or [] if a['what'] == 'dispatch_main_red_regated')}")

print("\nblocks whose red was the branch's own (B) beside the class the new rule gives them:")
for b in by["B"]:
    print(f"   {b['repo']} {b['code']} line {b['line']}: red_class {b['class']}; failed {len((b.get('run') or {}).get('failed_files') or [])} file(s); "
          f"branch changed {b.get('writes_count')} path(s)")

print("\nstill blocked at the end of the store:")
for b in rows:
    if b.get("last_state") == "blocked":
        print(f"   {b['repo']} {b['code']} line {b['line']} since {b['at'][:19]}Z; red_class recorded on the block: "
              f"{b.get('block_red_class')}; this replay's class: {b['class']}")

print("\nevery block:")
print("| # | repository, task | store line | blocked (UTC) | mechanism | red_class | basis | next act | next round |")
print("|---|---|---|---|---|---|---|---|---|")
for n, b in enumerate(rows, 1):
    k, basis = M[(b["repo"], b["line"])]
    acts = [a for a in b.get("later") or [] if a["what"] in ("dispatch_redrive", "dispatch_launched")
            or (a["what"].startswith("state ") and "-> blocked" not in a["what"])]
    a = acts[0] if acts else None
    nxt = (f"{a['what'].replace('dispatch_', '')} by {a.get('by') or a.get('actor')} after "
           f"{(ts(a['at']) - ts(b['at'])).total_seconds() / 3600:.1f} h") if a else "none"
    fin = b.get("next_finish") or {}
    print(f"| {n} | {b['repo']} {b['code']} | {b['line']} | {b['at'][5:16]} | {k} | {b['class']} | {basis} | {nxt} | "
          f"{fin.get('outcome') or 'none'}{' ' + fin['merge_reason'] if fin.get('merge_reason') else ''} |")
