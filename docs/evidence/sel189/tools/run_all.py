import os, subprocess, sys
H = os.path.expanduser("~") + "/GitHub/"
T = "/Users/brock/GitHub/seldon/.claude/worktrees/idempotent-sparking-pizza/docs/evidence/sel189/"
tool = sys.argv[1]
for r in ["factory", "squiddy", "critical-thinking-ai", "hazbrief-mcp"]:
    out = T + "data/" + r + "_" + tool.replace(".py", "") + ".json"
    p = subprocess.run([sys.executable, T + "tools/" + tool, H + r] + sys.argv[2:], capture_output=True, text=True,
                       cwd=T + "../../..")
    open(out, "w").write(p.stdout)
    print(r, p.returncode, p.stderr[-800:])
