"""SEL-094 Part A and ADDENDUM 01: each gate run keeps every test's duration, the machine's
load, a run boundary, the random-order seed and which worker ran each test in what order.

`cc_tasks/2026-12-01_sel_094_each_gate_run_keeps_every_test_s_duration_the_machine_s_load_a.md` Part A step 4 and
ADDENDUM 01 step 4a. Every gate here is a real `gate_plan.run` of a real pytest in a scratch git repository; no Neo4j.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from seldon.core import gate_plan as GP
from seldon.core import stations as Q

PY = sys.executable
#: The scratch project's pytest, with nothing of seldon's own configuration (`-o addopts=`), and xdist and randomly
#: left as each test says.
PYTEST = f"{PY} -m pytest -q -p no:cacheprovider -o addopts="

TESTS = {f"tests/test_m{i}.py": (f"def test_a{i}():\n    pass\n\n"
                                 f"def test_b{i}():\n"
                                 f"    import os\n"
                                 # A pytest a test starts must not load the recorder or write into the gate's record.
                                 f"    assert 'seldon_gate_recorder' not in os.environ.get('PYTEST_ADDOPTS', '')\n"
                                 f"    assert 'SELDON_GATE_RECORD_PREFIX' not in os.environ\n")
         for i in range(1, 5)}


def git(cwd: Path, *args: str) -> None:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    assert r.returncode == 0, (args, r.stderr)


@pytest.fixture
def repo(tmp_path) -> Path:
    r = tmp_path / "repo"
    r.mkdir()
    git(r, "init", "-q", "-b", "main")
    git(r, "config", "user.email", "t@t")
    git(r, "config", "user.name", "t")
    for rel, text in {**TESTS, ".gitignore": "__pycache__/\n"}.items():
        (r / rel).parent.mkdir(parents=True, exist_ok=True)
        (r / rel).write_text(text, encoding="utf-8")
    git(r, "add", "-A")
    git(r, "commit", "-q", "-m", "init")
    return r


def _gate(repo: Path, tmp_path: Path, command: str, log_name: str = "t.gate.log"):
    gcfg = GP.load_gate_config(None, command)
    plan = GP.unplanned(repo, "main", "test: full by construction")
    log = tmp_path / "logs" / log_name
    res = GP.run(repo, plan, gcfg, gate_command=command, timeout_s=300, log_path=log, primary=repo)
    rec = GP.record_payload(plan, res, call_site="cli", events=[], task_id="t", branch="main",
                            log_rel=f"logs/{log_name}")
    return plan, res, rec, log


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _file(tmp_path: Path, rel: str) -> Path:
    """A recorded path (relative to the primary, like `log_rel`) as a file under the test's primary."""
    return tmp_path / rel


def _order(tmp_path: Path, rec: dict) -> list:
    proc = rec["per_test"]["processes"][0]
    return [json.loads(x) for x in _file(tmp_path, proc["order"]["path"]).read_text().splitlines()]


# ============================================================================ Part A step 1: the JUnit XML per run

def test_a_full_gate_writes_junit_with_one_row_per_test_and_gate_run_names_it_and_its_sha256(repo, tmp_path):
    _, res, rec, _ = _gate(repo, tmp_path, f"{PYTEST} -p no:randomly tests")
    assert res["ok"], res["tail"]
    pt = rec["per_test"]
    assert pt["status"] == "recorded", pt
    [proc] = pt["processes"]
    junit = _file(tmp_path, proc["junit"]["path"])
    assert junit.is_file() and proc["junit"]["sha256"] == _sha(junit)
    assert proc["junit"]["set_by"] == "runner"
    cases = ET.parse(junit).getroot().iter("testcase")
    names = sorted(f"{c.get('classname')}.{c.get('name')}" for c in cases)
    assert len(names) == 8 and len(set(names)) == 8, names
    assert all(float(c.get("time")) >= 0 for c in ET.parse(junit).getroot().iter("testcase"))
    assert proc["order"]["sha256"] == _sha(_file(tmp_path, proc["order"]["path"])) and proc["order"]["rows"] == 8
    # Beside the gate log, never in the repository.
    assert junit.parent == tmp_path / "logs" and not list(repo.rglob("*.junit.xml"))


def test_a_gate_commands_own_junitxml_is_kept_and_named_per_test(repo, tmp_path):
    own = tmp_path / "own.xml"
    _, res, rec, _ = _gate(repo, tmp_path, f"{PYTEST} -p no:randomly --junitxml={own} tests")
    assert res["ok"], res["tail"]
    [proc] = rec["per_test"]["processes"]
    assert proc["junit"]["set_by"] == "gate_command" and proc["junit"]["sha256"] == _sha(own)


def test_a_gate_that_runs_no_pytest_records_per_test_unavailable_with_the_reason(repo, tmp_path):
    _, res, rec, _ = _gate(repo, tmp_path, "true")
    assert res["ok"]
    assert rec["per_test"]["status"] == "unavailable" and "no pytest" in rec["per_test"]["reason"], rec["per_test"]
    assert rec["per_test"]["processes"] == []


def test_a_scoped_gate_that_selects_nothing_records_per_test_unavailable(repo, tmp_path):
    gcfg = GP.load_gate_config({"slices": [{"name": "d", "paths": ["docs/**"], "tests": "none"}],
                                "test_command": f"{PYTEST} {{tests}}"}, "true")
    plan = {**GP.unplanned(repo, "main", "x"), "tier": GP.TIER_SCOPED, "reason": "declared_none", "tests": [],
            "markers": [], "commands": []}
    res = GP.run(repo, plan, gcfg, gate_command="true", timeout_s=60, log_path=tmp_path / "g.log", primary=repo)
    rec = GP.record_payload(plan, res, call_site="cli", events=[])
    assert res["ok"] and rec["per_test"]["status"] == "unavailable" and "no step" in rec["per_test"]["reason"]


def test_a_gate_killed_at_its_deadline_keeps_the_per_test_rows_of_finished_tests(repo, tmp_path):
    (repo / "tests" / "test_z_slow.py").write_text("import time\n\ndef test_z():\n    time.sleep(60)\n",
                                                   encoding="utf-8")
    gcfg = GP.load_gate_config(None, "x")
    plan = GP.unplanned(repo, "main", "x")
    cmd = f"{PYTEST} -p no:randomly -p no:xdist tests"
    res = GP.run(repo, plan, gcfg, gate_command=cmd, timeout_s=8, log_path=tmp_path / "logs" / "k.gate.log",
                 primary=repo)
    assert res["outcome"] == GP.OUTCOME_TIMEOUT
    pt = res["per_test"]
    assert pt["status"] == "partial" and "killed" in pt["reason"], pt
    [proc] = pt["processes"]
    assert proc["junit"]["sha256"] is None and proc["order"]["rows"] == 8, proc


def test_the_recorders_environment_names_are_the_runners_per_test():
    from seldon.core import gate_recorder_plugin as REC
    assert (REC.PREFIX_ENV, REC.SEED_ENV, REC.ORIG_ADDOPTS_ENV, REC.ORIG_PYTHONPATH_ENV, REC.UNSET) == \
        (GP.REC_PREFIX_ENV, GP.REC_SEED_ENV, GP.REC_ORIG_ADDOPTS_ENV, GP.REC_ORIG_PYTHONPATH_ENV, GP.REC_UNSET)
    assert GP.RECORDER_SOURCE.is_file() and GP.RECORDER_SOURCE.read_text() == Path(REC.__file__).read_text()


# ===================================================================================== Part A step 3: a boundary

def test_two_runs_of_one_tasks_gate_share_its_log_and_are_told_apart_by_run_boundary(repo, tmp_path):
    _, r1, rec1, log = _gate(repo, tmp_path, f"{PYTEST} -p no:randomly tests")
    (repo / "tests" / "test_m1.py").write_text("def test_a1():\n    assert False\n", encoding="utf-8")
    _, r2, rec2, log2 = _gate(repo, tmp_path, f"{PYTEST} -p no:randomly tests")
    assert log == log2 and r1["ok"] and not r2["ok"]
    assert rec1["run_id"] and rec2["run_id"] and rec1["run_id"] != rec2["run_id"]
    data = log.read_bytes()
    # Each record's offset is its run's first header; the run id line follows it, and the second run starts after the
    # first run's EXIT line, so a reader keyed on either never reads one run's failure into the other.
    assert rec1["log_offset"] == 0 and rec2["log_offset"] > 0
    first = data[:rec2["log_offset"]].decode()
    second = data[rec2["log_offset"]:].decode()
    assert f"| gate run | {rec1['run_id']}" in first and rec2["run_id"] not in first
    assert f"| gate run | {rec2['run_id']}" in second.splitlines()[1] and "FAILED" in second
    assert "FAILED" not in first and first.rstrip().endswith("EXIT=0")
    assert rec1["per_test"]["processes"][0]["junit"]["path"] != rec2["per_test"]["processes"][0]["junit"]["path"]
    assert rec2["run_id"] in rec2["per_test"]["processes"][0]["junit"]["path"]


# ======================================================================================= Part A step 2: the load

def test_load1_and_cpu_count_are_on_each_gate_run(repo, tmp_path):
    _, res, rec, _ = _gate(repo, tmp_path, "true")
    for k in ("load1_start", "load1_end"):
        assert isinstance(rec[k], float) and rec[k] >= 0, rec
    assert rec["cpu_count"] == os.cpu_count()


def test_load1_and_cpu_count_are_on_each_stop_gate_check_row(tmp_path):
    row = Q.run_check("true", tmp_path, 30)
    assert row["outcome"] == "pass"
    assert isinstance(row["load1_start"], float) and isinstance(row["load1_end"], float)
    assert row["cpu_count"] == os.cpu_count()


def test_load1_at_launch_and_finish_is_on_dispatch_finished(tmp_path):
    from seldon.commands import dispatch as S
    from seldon.core import dispatch as D
    from seldon.core.events import read_events
    (tmp_path / "seldon.yaml").write_text("project:\n  name: t\n", encoding="utf-8")
    S._emit(tmp_path, None, D.EVENT_LAUNCHED, {"task_id": "t1", "child_session_id": "c1"})
    S._emit(tmp_path, None, D.EVENT_LAUNCHED, {"task_id": "t2", "child_session_id": "c2"})
    S._emit(tmp_path, None, D.EVENT_FINISHED, {"task_id": "t1", "child_session_id": "c1", "outcome": "merged"})
    evs = {(e["event_type"], e["payload"]["task_id"]): e["payload"] for e in read_events(tmp_path)}
    launched, finished = evs[(D.EVENT_LAUNCHED, "t1")], evs[(D.EVENT_FINISHED, "t1")]
    assert isinstance(launched["load1"], float) and launched["cpu_count"] == os.cpu_count()
    assert finished["load1_start"] == launched["load1"] and isinstance(finished["load1_end"], float)
    assert finished["cpu_count"] == os.cpu_count()


# ================================================================= ADDENDUM 01 step 1a: the random-order seed

def test_the_runner_chooses_the_randomly_seed_and_the_gate_run_records_it(repo, tmp_path):
    pytest.importorskip("pytest_randomly")
    # `-v` cancels the `-q`, so pytest prints its header, where randomly names its seed.
    _, res, rec, log = _gate(repo, tmp_path, f"{PYTEST} -v -p no:xdist tests")
    assert res["ok"], res["tail"]
    assert rec["randomly_seed"]["source"] == "runner" and isinstance(rec["randomly_seed"]["seed"], int)
    # pytest-randomly's own header names the seed it used: the record is what ran, not what was asked.
    assert f"Using --randomly-seed={rec['randomly_seed']['seed']}" in log.read_text()


def test_a_randomly_seed_the_gate_command_sets_is_recorded_not_replaced(repo, tmp_path):
    pytest.importorskip("pytest_randomly")
    _, res, rec, _ = _gate(repo, tmp_path, f"{PYTEST} -p no:xdist -p randomly --randomly-seed=4242 tests")
    assert res["ok"], res["tail"]
    assert rec["randomly_seed"] == {"seed": 4242, "source": "gate_command"}


def test_a_gate_command_that_disables_randomly_records_that_not_a_randomly_seed(repo, tmp_path):
    _, res, rec, _ = _gate(repo, tmp_path, f"{PYTEST} -p no:xdist -p no:randomly tests")
    assert res["ok"], res["tail"]
    assert rec["randomly_seed"] == {"seed": None, "source": "randomly_not_loaded"}


# ========================================================= ADDENDUM 01 steps 1b and 4a: each worker's order

def test_worker_order_of_a_two_worker_gate_is_recorded_and_replays_in_one_process(repo, tmp_path):
    pytest.importorskip("xdist")
    pytest.importorskip("pytest_randomly")
    _, res, rec, _ = _gate(repo, tmp_path, f"{PYTEST} -n 2 tests")
    assert res["ok"], res["tail"]
    assert isinstance(rec["randomly_seed"]["seed"], int)
    [proc] = rec["per_test"]["processes"]
    assert proc["workers"] == 2 and proc["worker_ids"] == ["gw0", "gw1"]
    rows = _order(tmp_path, rec)
    assert len(rows) == 8 and len({r["nodeid"] for r in rows}) == 8
    by_worker: dict = {}
    for r in rows:
        assert r["worker"] in ("gw0", "gw1") and r["duration"] >= 0 and r["outcome"] == "passed"
        by_worker.setdefault(r["worker"], []).append(r)
    for w, rs in by_worker.items():
        assert [r["ordinal"] for r in rs] == list(range(1, len(rs) + 1)), (w, rs)
    # Replay one worker's recorded order: one pytest process, no randomly, no xdist, the node ids in that order.
    worker = max(by_worker, key=lambda w: len(by_worker[w]))
    ids = [r["nodeid"] for r in sorted(by_worker[worker], key=lambda r: r["ordinal"])]
    replay = tmp_path / "replay.xml"
    out = subprocess.run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "addopts=", "-p", "no:randomly",
                          "-p", "no:xdist", f"--junitxml={replay}", *ids], cwd=repo, capture_output=True, text=True)
    assert out.returncode == 0, out.stdout + out.stderr
    ran = [f"{c.get('file') or c.get('classname').replace('.', '/') + '.py'}::{c.get('name')}"
           for c in ET.parse(replay).getroot().iter("testcase")]
    assert ran == ids, (ran, ids)


def test_worker_order_of_a_gate_without_xdist_records_one_worker(repo, tmp_path):
    _, res, rec, _ = _gate(repo, tmp_path, f"{PYTEST} -p no:xdist -p no:randomly tests")
    assert res["ok"], res["tail"]
    [proc] = rec["per_test"]["processes"]
    assert proc["workers"] == 1 and proc["worker_ids"] == ["main"]
    rows = _order(tmp_path, rec)
    assert [r["ordinal"] for r in rows] == list(range(1, 9)) and {r["worker"] for r in rows} == {"main"}
