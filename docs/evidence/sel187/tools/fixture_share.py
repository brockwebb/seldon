"""SEL-187 step 4: the fixture's share of a file, before and after, measured with `sel187_fixture_timer`.

Runs each named file alone in the before tree and the after tree that `before_after.py` extracted (side by side, so
both see the same load), with the timing plugin on, and writes `<out>/share_<label>_<stem>.log` (one line per
`make_project` call) and `<out>/share_<label>_<stem>.xml`. Prints each file's rc and wall as it ends, and `SHARE DONE`.

Usage: python fixture_share.py <out dir> <file>...
"""
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

out, files = Path(sys.argv[1]), sys.argv[2:]
plugin_dir = out / "plugin"
plugin_dir.mkdir(exist_ok=True)
shutil.copy(Path(__file__).with_name("sel187_fixture_timer.py"), plugin_dir)


def run(label):
    clone = out / label / "tree"
    for tf in files:
        stem = os.path.basename(tf)[:-3]
        log = out / f"share_{label}_{stem}.log"
        if log.exists():
            log.unlink()
        env = dict(os.environ, PYTHONPATH=f"{plugin_dir}:{clone}", SELDON_PRIMARY_CHECKOUT=str(clone),
                   SEL187_FIXTURE_LOG=str(log))
        t0 = time.time()
        rc = subprocess.call([sys.executable, "-m", "dotenv", "-f", ".env", "run", "--", sys.executable, "-m", "pytest",
                              tf, "-q", "-p", "no:randomly", "-p", "no:cacheprovider", "-p", "sel187_fixture_timer",
                              f"--junitxml={out}/share_{label}_{stem}.xml"], cwd=clone, env=env,
                             stdout=open(out / f"share_{label}_{stem}.out", "w"), stderr=subprocess.STDOUT)
        print(f"{label} {stem} rc={rc} wall={time.time() - t0:.1f}s", flush=True)


import threading  # noqa: E402

threads = [threading.Thread(target=run, args=(label,)) for label in ("before", "after")]
for t in threads:
    t.start()
for t in threads:
    t.join()
print("SHARE DONE", flush=True)
