import subprocess, sys
terms = sys.argv[1:]
for t in terms:
    for repo in ("squiddy", "seldon", "factory"):
        r = subprocess.run(["grep", "-rlE", t, "--include=*.py", f"/Users/brock/GitHub/{repo}/{repo if repo!='factory' else ''}"],
                           capture_output=True, text=True)
        files = [f for f in r.stdout.split() if "/tests/" not in f and ".venv" not in f and "worktrees" not in f][:4]
        print(f"{t!r} {repo}: {len(files)} {files}")
