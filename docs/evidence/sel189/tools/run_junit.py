import os, subprocess, sys, json, glob
H = os.path.expanduser("~") + "/GitHub/"
T = "/Users/brock/GitHub/seldon/.claude/worktrees/idempotent-sparking-pizza/docs/evidence/sel189/"
D = H + "{}/logs/dispatch/"
sel = {
    "factory": [D.format("factory") + "2026-12-06_FAC-321_factorys_event_store_leaves_the_working_tree_by_the_cut_over_seldon_built.gate.20261206T174423Z-b2a54875.p422.junit.xml"],
    "critical-thinking-ai": [D.format("critical-thinking-ai") + "2026-12-06_CTAI-089_the_merge_gate_runs_what_a_change_touched_by_declared_slices_as_factory_fac312_did_and_the_whole_suite_runs_on_main_on_a_schedule.gate.20261206T170302Z-83a5058b.p41332.junit.xml"],
    "hazbrief-mcp": sorted(glob.glob(D.format("hazbrief-mcp") + "scheduled.gate.20261204T061627Z-dfc78e23.*.junit.xml")),
}
for r, js in sel.items():
    p = subprocess.run([sys.executable, T + "tools/junit_profile.py", H + r] + js, capture_output=True, text=True)
    open(T + "data/" + r + "_junit_profile.json", "w").write(p.stdout)
    if p.returncode:
        print(r, p.stderr[-1500:]); continue
    d = json.loads(p.stdout)
    print("==", r, {k: d[k] for k in d if k not in ("files_ranked", "junits")})
    for f in d["files_ranked"][:22]:
        print("   ", f["file"], f["tests"], f["seconds"], f["exists"])
