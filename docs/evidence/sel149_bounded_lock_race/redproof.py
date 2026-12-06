"""SEL-154 red proof: the changed test against a copy whose unstage does not wait (and one whose commit does not either).

Each variant is HEAD's tree + this worktree's changed test file, with `_commit_registered_file` edited in the copy only.
"""
import io
import os
import shutil
import subprocess
import sys
import tarfile

WT = "/Users/brock/GitHub/seldon/.claude/worktrees/functional-floating-knuth"
TEST = "tests/test_sel149_a_filing_leaves_no_registered_uncommitted_file.py"
NODE = f"{TEST}::test_a_commit_that_meets_the_lock_past_its_bound_leaves_the_file_untracked_never_staged"
UNSTAGE = 'undone = run("rm", "--cached", "-q", "--ignore-unmatch", "--", rel_path)'
COMMIT = 'done = run("commit", "-q", "-m", message, "--", rel_path)'
variants = {
    "control (code as on main)": [],
    "unstage does not wait": [(UNSTAGE, UNSTAGE.replace("run(", "_git(project_dir, "))],
    "neither waits (pre-SEL-149)": [(UNSTAGE, UNSTAGE.replace("run(", "_git(project_dir, ")),
                                    (COMMIT, COMMIT.replace("run(", "_git(project_dir, "))],
}
data = subprocess.run(["git", "archive", "--format=tar", "HEAD"], cwd=WT, capture_output=True, check=True).stdout
for name, edits in variants.items():
    dest = f"/tmp/sel154/red_{len(edits)}"
    shutil.rmtree(dest, ignore_errors=True)
    tarfile.open(fileobj=io.BytesIO(data)).extractall(dest, filter="data")
    shutil.copy(f"{WT}/{TEST}", f"{dest}/{TEST}")
    cc = f"{dest}/seldon/commands/cc.py"
    src = open(cc).read()
    for old, new in edits:
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    open(cc, "w").write(src)
    results = []
    for _ in range(5):
        p = subprocess.run([sys.executable, "-m", "pytest", NODE, "-q", "-p", "no:randomly", "-p", "no:cacheprovider"],
                           cwd=dest, env=dict(os.environ, PYTHONPATH=dest), capture_output=True, text=True)
        results.append("pass" if p.returncode == 0 else "FAIL")
        if p.returncode and len(results) == 1:
            print("\n".join(ln for ln in p.stdout.splitlines() if ln.startswith("E "))[:600])
    print(f"{name}: {results}")
    shutil.rmtree(dest)
