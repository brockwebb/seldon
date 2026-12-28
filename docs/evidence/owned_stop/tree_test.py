"""What the dispatcher's own stop reaches, tried on a small tree this script starts (and nothing else).

The stand-in session is started as `_run` starts a real one (its own session and group).  It starts
three runs: a plain child with a child of its own; one in its own group, as the Claude CLI starts each
Bash call; and one by the start line sessions are told to use (`setsid`, seldon/core/controls.py).
Case 1: the session ends by itself.  Case 2: seldon's `_reap_group` stops it.  Every process still
alive afterwards is killed here by its own recorded pid.  Usage: PYTHONPATH=<seldon> python tree_test.py
"""
import json, os, signal, subprocess, sys, tempfile, time
from seldon.commands.dispatch import _reap_group

MARK = "SELDON_TREE_TEST"
SESSION = r'''
import json, os, subprocess, sys, time
out, stay = sys.argv[1], sys.argv[2] == "stay"
S = "import time; time.sleep(90)"
P = "import subprocess, sys, time; p = subprocess.Popen([sys.executable, '-c', %r]); print(p.pid, flush=True); time.sleep(90)" % S
plain = subprocess.Popen([sys.executable, "-c", P], stdout=subprocess.PIPE, text=True)
pids = {"plain child": plain.pid, "its grandchild": int(plain.stdout.readline())}
pids["child in its own group"] = subprocess.Popen([sys.executable, "-c", S], preexec_fn=os.setpgrp).pid
pids["child by the start line (setsid)"] = subprocess.Popen(
    ["perl", "-MPOSIX", "-e", "setsid; exec @ARGV", sys.executable, "-c", S]).pid
json.dump(pids, open(out + ".part", "w")); os.rename(out + ".part", out)
time.sleep(90 if stay else 1)
'''


def alive(pid):
    s = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
    return bool(s) and not s.startswith("Z")


def field(pid, f):
    return subprocess.run(["ps", "-o", f + "=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()


def marked(value):
    """Pids whose environment carries this test's mark: how a process with no parent left can still be named."""
    r = subprocess.run(["ps", "-Eww", "-axo", "pid=,command="], capture_output=True, text=True, errors="replace").stdout
    return {int(l.split(None, 1)[0]) for l in r.splitlines() if f"{MARK}={value}" in l}


def case(name, stay):
    out = os.path.join(tempfile.mkdtemp(prefix="sel362_tree_"), "pids.json")
    value = f"{os.getpid()}_{name}"
    s = subprocess.Popen([sys.executable, "-c", SESSION, out, "stay" if stay else "end"],
                         start_new_session=True, env={**os.environ, MARK: value})
    while not os.path.exists(out):
        time.sleep(0.05)
    pids = json.load(open(out))
    time.sleep(0.5)
    before = {k: (field(p, "pgid"), field(p, "ppid")) for k, p in pids.items()}
    print(f"\n{name}: session pid {s.pid}, group {s.pid}")
    if stay:
        _reap_group(s)
    s.wait()
    time.sleep(1)
    m = marked(value)
    for k, p in pids.items():
        a = alive(p)
        print(f"  {k:34} pid {p} group {before[k][0]:>6} | {'STILL RUNS, parent ' + field(p, 'ppid') if a else 'gone':24}"
              f"{' | found by the mark in its environment' if a and p in m else ''}")
    for p in pids.values():
        if alive(p):
            os.kill(p, signal.SIGTERM)
    time.sleep(0.5)
    print("  left by this test after its own cleanup:", sum(alive(p) for p in pids.values()))


case("1 the session ends by itself", False)
case("2 the dispatcher stops it (_reap_group)", True)
