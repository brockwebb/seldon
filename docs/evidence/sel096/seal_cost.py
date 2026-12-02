"""SEL-096 Part A step 4: what one seal costs, against SEL-079's hooked record commit, measured side by side.

usage: python seal_cost.py <seldon tree> <n> [<seed store>]

SEL-079's `docs/evidence/sel079/commit_cost.py` shape: a scratch repository with seldon's tracked hooks installed, then
n times one line is appended to `seldon_events.jsonl` and committed through the hooks (the tracked placement's record
commit, what AD-040 section 8 compares against; timed as SEL-079 timed it, the commit alone, and with its `git add`). Beside it, a second scratch repository with `event_store.placement:
common_dir` and the same hooks: n times one line is appended to the common-directory store and sealed to
`refs/seldon/events`, timed two ways: in-process (`event_ref.seal`, as the pass calls it) and as a fresh
`python -c` process (the cold-start bound, comparable to a hooked commit that starts the hook interpreter).

The interleaving is per round (commit, seal, cold seal), so each round's three measurements share the machine's load.
With a seed store, both repositories start from a copy of it (the seal hashes the whole file; a realistic size shows
the cost that grows with the store). Prints each time, the medians and load1 before and after.
"""
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

tree, n = Path(sys.argv[1]).resolve(), int(sys.argv[2])
seed = Path(sys.argv[3]) if len(sys.argv) > 3 else None
sys.path.insert(0, str(tree))
env = {**os.environ, "PYTHONPATH": str(tree)}
root = Path(tempfile.mkdtemp(prefix="sel096_seal_"))

from seldon.core import event_ref as ER  # noqa: E402
from seldon.core import events as EV  # noqa: E402


def git(d, *a):
    return subprocess.run(["git", *a], cwd=d, env=env, check=True, capture_output=True, text=True)


def make(name: str, placement: str | None) -> Path:
    d = root / name
    d.mkdir()
    git(d, "init", "-q", "-b", "main")
    git(d, "config", "user.email", "t@t")
    git(d, "config", "user.name", "t")
    block = "event_store:\n  path: seldon_events.jsonl\n" + (f"  placement: {placement}\n" if placement else "")
    (d / "seldon.yaml").write_text(block)
    if placement is None:
        if seed:
            shutil.copyfile(seed, d / "seldon_events.jsonl")
        else:
            (d / "seldon_events.jsonl").write_text("")
    subprocess.run([sys.executable, "-c", "import sys; from pathlib import Path; from seldon.core.hooks import install; "
                    f"install(Path({str(d)!r}), python=sys.executable, commit=False)"], env=env, check=True)
    git(d, "add", "-A")
    git(d, "commit", "-q", "-m", "init")
    if placement == "common_dir":
        store = EV.store_path(d)
        if seed:
            shutil.copyfile(seed, store)
        ER.seal(d)   # the cut-over's first seal; not timed
    return d


tracked, shared = make("tracked", None), make("shared", "common_dir")
size = (tracked / "seldon_events.jsonl").stat().st_size
load_before = os.getloadavg()[0]
commit_s, addcommit_s, seal_s, cold_s = [], [], [], []
cold = ("import sys, time; sys.path.insert(0, {t!r}); t0 = time.monotonic(); "
        "from pathlib import Path; from seldon.core import event_ref as ER; ER.seal(Path({d!r})); "
        "print(time.monotonic() - t0)")
for i in range(n):
    with open(tracked / "seldon_events.jsonl", "a") as fh:
        fh.write(f'{{"event_id": "commit{i}"}}\n')
    t_add = time.monotonic()
    git(tracked, "add", "seldon_events.jsonl")
    t0 = time.monotonic()
    subprocess.run(["git", "commit", "-q", "-m", f"record: {i}"], cwd=tracked, env=env, check=True,
                   capture_output=True)
    commit_s.append(time.monotonic() - t0)
    # SEL-079 timed the commit alone; `git add` is where the store's blob is hashed and written, which the seal does
    # inside its own time. Both are printed.
    addcommit_s.append(time.monotonic() - t_add)

    EV.append_text(EV.store_path(shared), f'{{"event_id": "seal{i}"}}\n')
    t0 = time.monotonic()
    out = ER.seal(shared)
    seal_s.append(time.monotonic() - t0)
    assert out["sealed"] and out["lines"] == 1, out

    EV.append_text(EV.store_path(shared), f'{{"event_id": "cold{i}"}}\n')
    t0 = time.monotonic()
    subprocess.run([sys.executable, "-c", cold.format(t=str(tree), d=str(shared))], env=env, check=True,
                   capture_output=True)
    cold_s.append(time.monotonic() - t0)

print(f"tree {tree} n {n} store bytes at start {size} load1 before {load_before:.1f} after {os.getloadavg()[0]:.1f}")
for name, xs in (("hooked record commit", commit_s), ("add + hooked commit", addcommit_s),
                 ("seal in-process", seal_s), ("seal cold process", cold_s)):
    print(f"{name:22s} median {statistics.median(xs):.3f} s  p90 {sorted(xs)[int(0.9 * (len(xs) - 1))]:.3f} s  "
          f"max {max(xs):.3f} s  {[round(x, 3) for x in xs]}")
shutil.rmtree(root)
