"""SEL-089: scripts/sel089/verify_all.py is checkpointed (CLAUDE.md section 15, rule 8).

A run SIGKILLed mid-loop and restarted ends with the same checkpoint as an uninterrupted run, and no unit completed
before the kill is verified again. `prior-art verify` is stubbed: the stub records each call, so a repeat is visible.
Also: the refusals ADDENDUM 01 requires (a missing checkout, a census that saw no gated repository) and the wall-clock
ceiling's clean stop.
"""
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import yaml

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "sel089" / "verify_all.py"

STUB = r'''
import hashlib, json, os, sys, time
from pathlib import Path
note = sys.argv[-1]
repo = Path.cwd().name
log = Path(os.environ["SEL089_STUB_LOG"])
with log.open("a") as fh:
    fh.write(f"{repo} {note}\n"); fh.flush(); os.fsync(fh.fileno())
time.sleep(float(os.environ.get("SEL089_STUB_SLEEP", "0.3")))
if "flaky" in note:
    marker = Path(os.environ["SEL089_STUB_LOG"] + ".flaky")
    if not marker.exists():
        marker.write_text("x")
        print("release unavailable", file=sys.stderr)
        sys.exit(1)
sha = hashlib.sha256(Path(note).read_bytes()).hexdigest()
verdict = "fail" if "fail" in note else "pass"
problems = ["External: no receipt"] if verdict == "fail" else []
print(json.dumps({"note": note, "sha256": sha, "addenda": [], "verdict": verdict, "problems": problems,
                  "receipts": [], "recorded": "ev-" + sha[:8], "commit": {"committed": True}}))
sys.exit(0 if verdict == "pass" else 2)
'''

NOTES = {"alpha": ["AD-001_ADDENDUM_01_a.md", "AD-001_ADDENDUM_02_fail_b.md", "AD-002_ADDENDUM_01_c.md",
                   "AD-002_ADDENDUM_02_d.md"],
         "beta": ["DN-001_ADDENDUM_01_e.md", "DN-001_ADDENDUM_02_flaky_f.md"]}


def scratch(tmp: Path, **over) -> dict:
    checkouts = tmp / "checkouts"
    rows = {}
    for repo, names in NOTES.items():
        d = checkouts / repo / "docs" / "design"
        d.mkdir(parents=True)
        rows[repo] = {"count": len(names), "rows": []}
        for n in names:
            (d / n).write_text(f"# {n}\n", encoding="utf-8")
            rows[repo]["rows"].append({"note": f"docs/design/{n}"})
    census = tmp / "census.json"
    census.write_text(json.dumps({"refusals": [], "unverified": rows, "no_gate": []}), encoding="utf-8")
    stub = tmp / "stub.py"
    stub.write_text(STUB, encoding="utf-8")
    cfg = {"verify_argv": [sys.executable, str(stub)], "checkpoint": str(tmp / "ckpt.jsonl"),
           "progress_log": str(tmp / "progress.log"), "pilot_units": 2, "progress_every_s": 1,
           "wall_clock_ceiling_s": 600, "model_call_ceiling": 0, "unit_timeout_s": 30, "attempts": 2, "lanes": 1}
    cfg.update(over)
    (tmp / "cfg.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
    env = {**os.environ, "SEL089_STUB_LOG": str(tmp / "calls.log")}
    return {"checkouts": checkouts, "census": census, "cfg": tmp / "cfg.yaml", "ckpt": tmp / "ckpt.jsonl",
            "calls": tmp / "calls.log", "env": env}


def argv(s: dict) -> list:
    return [sys.executable, str(SCRIPT), str(s["checkouts"]), "--census", str(s["census"]), "--config", str(s["cfg"])]


def rows(path: Path) -> list:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def normal(rs: list) -> list:
    """A checkpoint less what differs between two honest runs (times, seconds, stderr)."""
    keep = ("key", "status", "attempt", "verdict", "problems", "event_id", "error")
    return sorted((json.dumps({k: r.get(k) for k in keep}, sort_keys=True) for r in rs))


def test_sigkill_mid_loop_then_resume_equals_an_uninterrupted_run(tmp_path):
    whole = scratch(tmp_path / "whole")
    r = subprocess.run(argv(whole), env=whole["env"], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "pilot: 2 unit(s)" in r.stdout
    expected = rows(whole["ckpt"])
    assert len([x for x in expected if x["status"] == "verdict"]) == 6

    cut = scratch(tmp_path / "cut", )
    p = subprocess.Popen(argv(cut), env=cut["env"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        if cut["ckpt"].is_file() and len(rows(cut["ckpt"])) >= 2:
            break
        time.sleep(0.05)
    os.killpg(p.pid, signal.SIGKILL)
    p.wait()
    before = rows(cut["ckpt"])
    assert 2 <= len(before) < len(expected), "the kill must land mid-loop"
    completed = {(x["repo"], x["note"]) for x in before if x["status"] == "verdict"}

    r = subprocess.run(argv(cut), env=cut["env"], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    assert f"{len(completed)} already in the checkpoint" in r.stdout
    assert normal(rows(cut["ckpt"])) == normal(expected)

    calls = [tuple(ln.split(" ", 1)) for ln in cut["calls"].read_text().splitlines()]
    for unit in completed:
        assert calls.count(unit) == 1, f"{unit} completed before the kill and was verified again"


def test_a_missing_checkout_is_refused_and_named(tmp_path):
    s = scratch(tmp_path)
    (s["checkouts"] / "beta").rename(s["checkouts"] / "gone")
    r = subprocess.run(argv(s), env=s["env"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 2
    assert "repository 'beta'" in r.stderr and str(s["checkouts"] / "beta") in r.stderr
    assert not s["ckpt"].exists()


def test_a_census_that_saw_no_gated_repository_is_refused(tmp_path):
    s = scratch(tmp_path)
    s["census"].write_text(json.dumps({"refusals": [], "unverified": {}, "no_gate": list(NOTES)}), encoding="utf-8")
    r = subprocess.run(argv(s), env=s["env"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 2
    assert "wrong directory" in r.stderr


def test_the_wall_clock_ceiling_stops_new_units_and_exits_3(tmp_path):
    s = scratch(tmp_path, wall_clock_ceiling_s=0)
    r = subprocess.run(argv(s), env=s["env"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 3
    assert "wall_clock_ceiling_s" in r.stdout
    assert not s["calls"].exists()


def test_an_erroring_unit_is_a_row_and_retried_once(tmp_path):
    s = scratch(tmp_path)
    r = subprocess.run(argv(s), env=s["env"], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    flaky = [x for x in rows(s["ckpt"]) if "flaky" in x["note"]]
    assert [(x["attempt"], x["status"]) for x in flaky] == [(1, "error"), (2, "verdict")]
    assert "release unavailable" in flaky[0]["error"]
