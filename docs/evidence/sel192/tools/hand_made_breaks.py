"""SEL-192 (AD-041-R7): one hand-made break per rule of the pass memory. Each break edits seldon/core/workspace_port.py
in place, runs the port's tests, records which failed, and restores the file (in `finally`).
Usage: python hand_made_breaks.py   (from the worktree root)
"""
import subprocess
import sys

P = "seldon/core/workspace_port.py"
TESTS = "tests/test_sel192_a_pass_asks_a_paths_repository_once.py"
BREAKS = {
    "no isdir check (a removed path served from memory)":
        ("        if os.path.isdir(real):\n            return hit\n        del memory[key]\n", "        return hit\n"),
    "failures remembered": ("    if result.returncode == 0:\n        memory[key] = result\n",
                            "    memory[key] = result\n"),
    "state questions allowed": ("    if question not in INVARIANT:\n", "    if False:\n"),
    "memory outlives the pass": ("        _PASS.reset(token)\n", "        pass\n"),
    "nested scope resets memory": ("    if _PASS.get() is not None:\n        yield\n        return\n", ""),
    "memory never used (every asking goes to git)": ("    if memory is None:\n        return ask()\n",
                                                     "    if True:\n        return ask()\n"),
}
orig = open(P).read()
try:
    for name, (a, b) in BREAKS.items():
        if orig.count(a) != 1:
            sys.exit(f"break {name!r}: its target text is not in {P} exactly once")
        open(P, "w").write(orig.replace(a, b))
        r = subprocess.run([sys.executable, "-m", "pytest", TESTS, "-q", "-p", "no:randomly"], capture_output=True,
                           text=True)
        failed = [ln.split("::")[1].split(" ")[0] for ln in r.stdout.splitlines() if ln.startswith("FAILED")]
        print(f"break: {name}: rc={r.returncode} failed={failed}", flush=True)
finally:
    open(P, "w").write(orig)
