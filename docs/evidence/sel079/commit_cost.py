"""SEL-079: what one hooked store commit costs, against the same commit without the hooks.

usage: python commit_cost.py <seldon tree> <n>
Makes a scratch repository with seldon's tracked hooks installed (as the dispatcher's scaffold does), then n times
appends one line to seldon_events.jsonl and commits it, once through the hooks and once with
`-c core.hooksPath=/dev/null`, and prints the wall time of each and the medians, with load1.
"""
import os
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

tree, n = Path(sys.argv[1]), int(sys.argv[2])
env = {**os.environ, "PYTHONPATH": str(tree)}
d = Path(tempfile.mkdtemp(prefix="sel079_commit_"))


def git(*a, **kw):
    return subprocess.run(["git", *a], cwd=d, env=env, check=True, capture_output=True, text=True, **kw)


git("init", "-q", "-b", "main")
git("config", "user.email", "t@t")
git("config", "user.name", "t")
(d / "seldon_events.jsonl").write_text("")
subprocess.run([sys.executable, "-c", "import sys; from pathlib import Path; from seldon.core.hooks import install; "
                f"install(Path({str(d)!r}), python=sys.executable, commit=False)"], env=env, check=True)
git("add", "-A")
git("commit", "-q", "-m", "init")
hooked, bare = [], []
for i in range(n):
    for kind, extra, out in (("hooked", [], hooked), ("bare", ["-c", "core.hooksPath=/dev/null"], bare)):
        with open(d / "seldon_events.jsonl", "a") as fh:
            fh.write(f'{{"event_id": "{kind}{i}"}}\n')
        git("add", "seldon_events.jsonl")
        t0 = time.monotonic()
        subprocess.run(["git", *extra, "commit", "-q", "-m", f"record: {kind} {i}"], cwd=d, env=env, check=True,
                       capture_output=True)
        out.append(time.monotonic() - t0)
print(f"tree {tree} load1 {os.getloadavg()[0]:.1f}")
print("hooked", [round(x, 2) for x in hooked], "median", round(statistics.median(hooked), 2))
print("bare  ", [round(x, 2) for x in bare], "median", round(statistics.median(bare), 2))
