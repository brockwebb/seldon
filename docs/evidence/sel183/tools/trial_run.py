"""SEL-183 Part B step 4: run the three trial tests (green, then each against its rule broken by hand), and the
three scaffold tests they stand for (green, three times; then against the same breaks).

Usage: python trial_run.py <worktree> [phase]   phase: green | broken
"""
import os
import re
import shutil
import subprocess
import sys
import time

tree_src = sys.argv[1]
phase = sys.argv[2]
COPY = "/tmp/sel183/tree"
DOTENV = os.path.join(tree_src, ".env")
TRIAL = ["tests/test_sel183_trial.py"]
SCAFFOLD = ["tests/test_dispatch_launch.py::test_an_allowlist_task_is_launched_with_its_hosts",
            "tests/test_dispatch_launch.py::test_ten_passes_over_a_dirty_tree_write_one_line_and_then_nothing",
            "tests/test_dispatch_launch.py::test_status_renders_a_non_candidate_without_a_criteria_vector"]
DISP = os.path.join(COPY, "seldon/core/dispatch.py")

#: One hand-made break per rule. Each is a literal replacement that must match exactly once.
BREAKS = {
    "parse_network keeps the case of a host": ("hosts = list(dict.fromkeys(h.lower() for h in items))",
                                               "hosts = list(dict.fromkeys(h for h in items))"),
    "advance_stuck re-alarms every pass": ("if passes >= need and not notified:", "if passes >= need:"),
    "evaluate gives a non-candidate a criteria vector": ('        out["criteria"] = {}\n        out["eligible"] = False',
                                                         '        out["criteria"] = {"c0": {"ok": False}}\n'
                                                         '        out["eligible"] = False'),
}


def pytest(args, label, junit):
    env = dict(os.environ)
    env["PYTHONPATH"] = COPY
    t0 = time.time()
    r = subprocess.run([sys.executable, "-m", "dotenv", "-f", DOTENV, "run", "--", sys.executable, "-m", "pytest",
                        *args, "-p", "no:randomly", "-p", "no:cacheprovider", "-q", f"--junitxml={junit}"],
                       cwd=COPY, env=env, capture_output=True, text=True)
    tail = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-300:]
    print(f"{label}: rc={r.returncode} wall={time.time()-t0:.1f}s :: {tail}", flush=True)
    return r


if phase == "green":
    for n in (1, 2, 3):
        pytest(TRIAL, f"trial green run {n}", f"/tmp/sel183/trial_green{n}.xml")
    for n in (1, 2, 3):
        pytest(SCAFFOLD, f"scaffold green run {n}", f"/tmp/sel183/scaffold_green{n}.xml")
elif phase == "broken":
    orig = open(DISP, encoding="utf-8").read()
    shutil.copy(DISP, DISP + ".orig")
    try:
        for i, (name, (old, new)) in enumerate(BREAKS.items()):
            assert orig.count(old) == 1, f"break {name!r}: {orig.count(old)} matches"
            open(DISP, "w", encoding="utf-8").write(orig.replace(old, new))
            print(f"--- break: {name}", flush=True)
            pytest(TRIAL[:1] + ["-k", ["allowlist", "dirty_tree", "no_headers"][i]], "  trial", f"/tmp/sel183/tb{i}.xml")
            pytest([SCAFFOLD[i]], "  scaffold", f"/tmp/sel183/sb{i}.xml")
    finally:
        shutil.copy(DISP + ".orig", DISP)
        assert open(DISP, encoding="utf-8").read() == orig
        print("restored", flush=True)
