import os, subprocess, sys, json
H = os.path.expanduser("~") + "/GitHub/"
T = "/Users/brock/GitHub/seldon/.claude/worktrees/idempotent-sparking-pizza/docs/evidence/sel189/"
# squiddy: the only per-test record is SQ-141's measured run of 2026-11-15 (the reading found it)
p = subprocess.run([sys.executable, T + "tools/junit_profile.py", H + "squiddy",
                    os.path.expanduser("~/.cache/squiddy/sq141/full_plain/junit.xml")], capture_output=True, text=True)
open(T + "data/squiddy_junit_profile.json", "w").write(p.stdout)
d = json.loads(p.stdout)
print("squiddy sq141", {k: d[k] for k in d if k not in ("files_ranked", "junits")})
for f in d["files_ranked"][:12]:
    print("   ", f["file"], f["tests"], f["seconds"], f["exists"])
for r in ["factory", "squiddy", "critical-thinking-ai", "hazbrief-mcp"]:
    p = subprocess.run([sys.executable, T + "tools/growth_by_fixture.py", H + r, T + "tools/heavy_markers.json",
                        T + "data/" + r + "_junit_profile.json"], capture_output=True, text=True)
    open(T + "data/" + r + "_growth.json", "w").write(p.stdout)
    if p.returncode:
        print(r, p.stderr[-1000:]); continue
    g = json.loads(p.stdout)
    print("==", r, g["files"], "heavy", g["heavy_files"], g["heavy_seconds"], "of", g["all_seconds"])
    print("   kinds", g["by_kind"])
    for m in g["by_month"]:
        print("  ", m)
