"""SEL-194: dump `seldon task show` for every open task id in a repo's list file."""
import re
import subprocess
import sys

repo, listfile, out = sys.argv[1:4]
ids = []
for line in open(listfile):
    m = re.match(r"^[▸ ]\s+([0-9a-f]{8})\s", line)
    if m:
        ids.append(m.group(1))
with open(out, "w") as f:
    for i in ids:
        p = subprocess.run(["seldon", "task", "show", i], cwd=f"/Users/brock/GitHub/{repo}",
                           capture_output=True, text=True)
        f.write(f"===== {i} rc={p.returncode}\n{p.stdout}{p.stderr}\n")
print(repo, len(ids))
