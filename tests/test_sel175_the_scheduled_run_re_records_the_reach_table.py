"""SEL-175 (AD-034 ADDENDUM 33): R38's scheduled run on main re-records the reach table, so the merge gate's selection
stays current without a second whole run.

`cc_tasks/2026-12-06_SEL-175_r38s_scheduled_run_on_main_re_records_the_reach_table_so_the_merge_gates_selection_stays_current.md`.
The recorder is SEL-169's (`docs/evidence/sel163/tools/reach_run.py`, `reads_rebuild.py`, `hook/sitecustomize.py`),
moved into `seldon.core.gate_reach` and `seldon/core/gate_reach_hook/`. These tests run it for real on a small
scaffold project (pytest processes under coverage.py, a child process, a file read) and need no Neo4j:

- the `record` block of `coverage_map` loads, and each of its keys is required;
- a row records the functions a test file ran in its own process and in a child, and the files it read;
- CLAUDE.md section 15: a SIGKILLed recording resumes by the same command, runs no landed unit again, and ends equal
  to an uninterrupted one; a failed unit is a row, retried a bounded number of times; the wall ceiling stops new
  units and keeps the rows; a table is written only from a whole checkpoint, without its refused rows (SEL-289);
- the scheduled run re-records after a passing gate and commits the table on main as its own commit; a red run writes
  no table; a run whose main holds nothing new since the table records nothing;
- seldon declares the block and forces the recorder's new paths.
"""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest
import yaml

from seldon.commands import dispatch_gate as GATE
from seldon.core import gate_plan as GP
from seldon.core import gate_reach as GR
from seldon.core.events import read_events

ROOT = Path(__file__).resolve().parents[1]
TABLE = "reach/table.json.gz"
RAN_LOG_ENV = "SEL175_TEST_RAN_LOG"
#: The unit timeout test_c alone is given in the test that makes it time out (the scheduled run's), with test_c sleeping
#: 120 s. The other units keep the scaffold's 60 s, so a loaded machine does not time them out too (SEL-221, SEL-289).
SLOW_S = 5

#: The scaffold's recorder settings. One worker so the kill lands between units; a short progress interval so the
#: progress line is seen.
RECORD = {"code_roots": ["pkg", "tests"], "copy_roots": [], "test_roots": ["tests"], "unit_glob": "test_*.py",
          "unit_command": "{python} -m pytest {unit} -q -p no:cacheprovider -p no:randomly --junitxml={junit}",
          "workers": 1, "pilot": 1, "progress_s": 1, "unit_timeout_s": 60, "wall_ceiling_s": 600, "retries": 1,
          "exclude": [".git", ".seldon"], "scratch": ".seldon/reach_record"}

#: A test file appends its own name to the file `SEL175_TEST_RAN_LOG` names, so a test can count how often each unit's
#: tests actually ran (the kill-and-resume check: no landed unit runs twice).
_RAN = ("import os\n"
        "def _ran(name):\n"
        "    p = os.environ.get('" + RAN_LOG_ENV + "')\n"
        "    if p:\n"
        "        with open(p, 'a') as fh:\n"
        "            fh.write(name + '\\n')\n")

FILES = {
    "pkg/__init__.py": "",
    "pkg/core.py": ("CONST = 5\n\n\ndef used():\n    return CONST - 4\n\n\ndef child_only():\n    return 2\n\n\n"
                    "def unused():\n    return 3\n"),
    "pkg/child.py": "from pkg.core import child_only\n\nif __name__ == '__main__':\n    print(child_only())\n",
    "data/info.txt": "info\n",
    "tests/test_a.py": (_RAN + "from pathlib import Path\nfrom pkg.core import used\n\n\ndef test_a():\n"
                        "    _ran('tests/test_a.py')\n    assert used() == 1\n"
                        "    assert Path('data/info.txt').read_text() == 'info\\n'\n"),
    # The child is started with an explicit environment that lacks the recorder: the hook gives it back (inject).
    "tests/test_b.py": (_RAN + "import subprocess, sys\n\n\ndef test_b():\n    _ran('tests/test_b.py')\n"
                        "    env = {'PATH': os.environ['PATH']}\n"
                        "    out = subprocess.run([sys.executable, '-m', 'pkg.child'], env=env, capture_output=True,\n"
                        "                         text=True, check=True)\n    assert out.stdout.strip() == '2'\n"),
    # SEL175_TEST_SLEEP makes it slow; SEL175_TEST_FAIL=always fails it; SEL175_TEST_FAIL=<path> fails it once (the
    # first run creates the file).
    "tests/test_c.py": (_RAN + "import time\n\n\ndef test_c():\n    _ran('tests/test_c.py')\n"
                        "    time.sleep(float(os.environ.get('SEL175_TEST_SLEEP', '0')))\n"
                        "    fail = os.environ.get('SEL175_TEST_FAIL', '')\n"
                        "    if fail == 'always':\n        raise AssertionError('always')\n"
                        "    if fail and not os.path.exists(fail):\n        open(fail, 'w').close()\n"
                        "        raise AssertionError('once')\n"),
}


def git(cwd: Path, *args: str) -> str:
    r = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", *args], cwd=cwd, capture_output=True, text=True)
    assert r.returncode == 0, (args, r.stderr)
    return r.stdout.strip()


def make_repo(tmp_path: Path, record: dict | None = None, name: str = "proj") -> Path:
    r = tmp_path / name
    for rel, text in FILES.items():
        (r / rel).parent.mkdir(parents=True, exist_ok=True)
        (r / rel).write_text(text, encoding="utf-8")
    (r / ".gitignore").write_text(".seldon/\nlogs/\n__pycache__/\n", encoding="utf-8")
    cmap = {"table": TABLE, "copies": {}, "forced": [], "source_readers": {}, "max_age_s": 86400,
            "record": dict(record or RECORD)}
    (r / "seldon.yaml").write_text(yaml.safe_dump({"dispatch": {"gate_command": "true", "gate": {
        "slices": [{"name": "docs", "paths": ["docs/**"], "tests": "none"}], "test_command": "true {tests}",
        "coverage_map": cmap}}}), encoding="utf-8")
    git(r, "init", "-q", "-b", "main")
    git(r, "config", "user.email", "t@t")
    git(r, "config", "user.name", "t")
    git(r, "add", "-A")
    git(r, "commit", "-q", "-m", "init")
    return r


def rcfg(**over) -> dict:
    return GR.load_record_config({**RECORD, **over})


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch, tmp_path):
    # The units are real pytest processes: the gate's own recorder plugin (PYTEST_ADDOPTS) and an outer xdist worker's
    # names must not reach them, and each test counts its own runs.
    for k in ("PYTEST_ADDOPTS", "PYTEST_XDIST_WORKER", "PYTEST_XDIST_TESTRUNUID", "PYTEST_CURRENT_TEST"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv(RAN_LOG_ENV, str(tmp_path / "ran.log"))
    monkeypatch.setenv("SEL175_TEST_SLEEP", "0")


def ran(tmp_path: Path, log: str = "ran.log") -> list:
    p = tmp_path / log
    return p.read_text().splitlines() if p.exists() else []


def rows(out: Path) -> list:
    p = out / GR.CHECKPOINT
    return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []


# ============================================================================================ the configuration

def test_the_record_block_loads_and_each_key_is_required():
    got = rcfg()
    assert got["workers"] == 1 and got["test_roots"] == ["tests"]
    for k in GR.RECORD_KEYS:
        with pytest.raises(GR.ReachConfigError, match=k):
            GR.load_record_config({x: v for x, v in RECORD.items() if x != k})
    with pytest.raises(GR.ReachConfigError, match="unknown"):
        GR.load_record_config({**RECORD, "extra": 1})
    with pytest.raises(GR.ReachConfigError, match="unit_command"):
        GR.load_record_config({**RECORD, "unit_command": "pytest {unit}"})
    with pytest.raises(GR.ReachConfigError, match="workers"):
        GR.load_record_config({**RECORD, "workers": 0})
    with pytest.raises(GR.ReachConfigError, match="scratch"):
        GR.load_record_config({**RECORD, "scratch": "/tmp/x"})


def test_a_map_without_record_still_loads_and_with_it_carries_the_checked_block():
    base = {"table": TABLE, "copies": {}, "forced": [], "source_readers": {}, "max_age_s": 10}
    assert "record" not in GR.load_map_config(base)
    assert GR.load_map_config({**base, "record": RECORD})["record"] == rcfg()
    with pytest.raises(GR.ReachConfigError, match="record"):
        GR.load_map_config({**base, "record": {"workers": 1}})


# ============================================================================================ what a row records

def test_a_row_records_the_functions_run_in_the_test_process_and_in_a_child_and_the_files_read(tmp_path):
    repo = make_repo(tmp_path)
    out = tmp_path / "out"
    got = GR.record(repo, out, rcfg(), {}, primary=None, env_primary=repo, say=lambda s: None)
    assert (got["ran"], got["failures"], got["ceiling"]) == (3, 0, False)
    assert got["commit"] == git(repo, "rev-parse", "HEAD")
    by = {r["unit"]: r for r in rows(out)}
    assert all(r["exit"] == 0 and r["error"] is None for r in by.values()), by
    assert "used" in by["tests/test_a.py"]["reach"]["pkg/core.py"]
    assert "child_only" not in by["tests/test_a.py"]["reach"]["pkg/core.py"]
    # The child ran with an environment that had no recorder in it: the hook gave the variables back.
    assert "child_only" in by["tests/test_b.py"]["reach"]["pkg/core.py"]
    assert by["tests/test_b.py"]["injects"] >= 1 and by["tests/test_b.py"]["n_proc"] >= 2
    assert not any("unused" in q for r in by.values() for q in r["reach"].get("pkg/core.py", []))
    assert "data/info.txt" in by["tests/test_a.py"]["reads"]
    assert "data/info.txt" not in by["tests/test_c.py"]["reads"]
    # The test file itself is not measured (the unit is its own row's key).
    assert not any(f.startswith("tests/test_") for r in by.values() for f in r["reach"])
    table = GR.table_from_checkpoint(out / GR.CHECKPOINT, tmp_path / "t.json.gz", units=got["units"],
                                     commit=got["commit"], rcfg=rcfg(), copies={}, source="test")
    assert table.commit == got["commit"] and table.recorder == GR.recorder_version()
    assert table.by_func[("pkg/core.py", "child_only")] == {"tests/test_b.py"}
    assert table.readers("data/info.txt") == {"tests/test_a.py"}
    assert sorted(table.code_roots) == ["pkg", "tests"] and table.test_roots == ["tests"]
    assert "pilot: 1 units" in (out / "progress.log").read_text()


def test_the_same_call_resumes_and_runs_nothing_that_landed(tmp_path):
    repo = make_repo(tmp_path)
    out = tmp_path / "out"
    GR.record(repo, out, rcfg(), {}, primary=None, env_primary=repo, only=["tests/test_a.py"], say=lambda s: None)
    again = GR.record(repo, out, rcfg(), {}, primary=None, env_primary=repo, say=lambda s: None)
    assert (again["done_before"], again["ran"]) == (1, 2)
    assert sorted(ran(tmp_path)) == ["tests/test_a.py", "tests/test_b.py", "tests/test_c.py"]
    # A new commit is a new key: nothing of the old commit's is reused.
    (repo / "pkg" / "core.py").write_text(FILES["pkg/core.py"] + "\n\ndef more():\n    return 4\n")
    git(repo, "commit", "-qam", "more")
    third = GR.record(repo, out, rcfg(), {}, primary=None, env_primary=repo, say=lambda s: None)
    # A fourth run is a retry; say what the recorder retried and why (seen once under load, SEL-274).
    retried = [(r["unit"], r.get("exit"), r.get("error"), GR.unmeasured(r), r.get("seconds")) for r in rows(out)
               if GR.needs_retry(r)]
    assert (third["done_before"], third["ran"]) == (0, 3), f"retried: {retried}"


def test_a_unit_that_errors_is_a_row_retried_in_the_same_call_a_bounded_number_of_times_and_is_left_out(
        tmp_path, monkeypatch):
    # SEL-221 (AD-034 ADDENDUM 39 draft D3): test_c errors by a crash the test raises, not by a timeout. The timeout
    # this test used to share among all three units failed it when test_a and test_b, meant to pass, missed it on a
    # slow machine (`ran 6`, factory DIAG-021). A crash in a unit's run is the recorder's other error path (`record`'s
    # run_batch writes it as an `error` row); the timeout path keeps its own test below (the scheduled-run one).
    repo = make_repo(tmp_path)
    out = tmp_path / "out"
    real = GR._run_unit

    def run_unit(unit, *a, **k):
        if unit == "tests/test_c.py":
            raise RuntimeError("test_c crashed")
        return real(unit, *a, **k)

    monkeypatch.setattr(GR, "_run_unit", run_unit)
    cfg = rcfg()
    first = GR.record(repo, out, cfg, {}, primary=None, env_primary=repo, say=lambda s: None)
    got = [r for r in rows(out) if r["unit"] == "tests/test_c.py"]
    assert [(r["error"], r["attempt"]) for r in got] == [("RuntimeError: test_c crashed", 1),
                                                          ("RuntimeError: test_c crashed", 2)]
    assert first["ran"] == 4 and first["failures"] == 2, "a failed unit does not take the others down"
    assert first["failing_tests"] == [], "a unit in error is not a failing-tests row: its row is refused"
    second = GR.record(repo, out, cfg, {}, primary=None, env_primary=repo, say=lambda s: None)
    assert second["ran"] == 0, "retries: 1 is two attempts, then the row stands"
    t = GR.table_from_checkpoint(out / GR.CHECKPOINT, tmp_path / "t.json.gz", units=second["units"],
                                 commit=second["commit"], rcfg=cfg, copies={}, source="test")
    assert t.refused_rows == {"tests/test_c.py": "RuntimeError: test_c crashed"}
    assert sorted(t.units) == ["tests/test_a.py", "tests/test_b.py"]


def test_a_unit_whose_test_failed_once_is_run_again_and_its_passing_row_is_kept(tmp_path, monkeypatch):
    # A failing test stops early, so its row is short (SEL-175's recording lost 18 functions of test_dispatch_disk to a
    # load-sensitive failure): the unit is run again in the same call.
    repo = make_repo(tmp_path)
    out = tmp_path / "out"
    monkeypatch.setenv("SEL175_TEST_FAIL", str(tmp_path / "failed_once"))
    got = GR.record(repo, out, rcfg(), {}, primary=None, env_primary=repo, say=lambda s: None)
    c = [r for r in rows(out) if r["unit"] == "tests/test_c.py"]
    assert [(r["exit"], r["attempt"]) for r in c] == [(1, 1), (0, 2)]
    assert got["failing_tests"] == [] and got["failures"] == 0
    GR.table_from_checkpoint(out / GR.CHECKPOINT, tmp_path / "t.json.gz", units=got["units"], commit=got["commit"],
                             rcfg=rcfg(), copies={}, source="test")


def test_a_unit_whose_tests_still_fail_keeps_its_row_is_named_and_does_not_block_the_table(tmp_path, monkeypatch):
    repo = make_repo(tmp_path)
    out = tmp_path / "out"
    monkeypatch.setenv("SEL175_TEST_FAIL", "always")
    got = GR.record(repo, out, rcfg(), {}, primary=None, env_primary=repo, say=lambda s: None)
    assert [r["attempt"] for r in rows(out) if r["unit"] == "tests/test_c.py"] == [1, 2]
    assert got["failing_tests"] == ["tests/test_c.py"]
    t = GR.table_from_checkpoint(out / GR.CHECKPOINT, tmp_path / "t.json.gz", units=got["units"],
                                 commit=got["commit"], rcfg=rcfg(), copies={}, source="test")
    assert "tests/test_c.py" in t.units


def test_a_unit_with_no_row_blocks_the_table(tmp_path):
    repo = make_repo(tmp_path)
    out = tmp_path / "out"
    got = GR.record(repo, out, rcfg(), {}, primary=None, env_primary=repo, only=["tests/test_a.py"],
                    say=lambda s: None)
    with pytest.raises(GR.RecordError, match="no row"):
        GR.table_from_checkpoint(out / GR.CHECKPOINT, tmp_path / "t.json.gz", units=GR.units_of(repo, rcfg()),
                                 commit=got["commit"], rcfg=rcfg(), copies={}, source="test")


class _Clock:
    """`gate_reach`'s `time` module with `monotonic` the test's (SEL-221, draft D3): the recorder's clock moves only
    when the test moves it, so its ceiling is crossed by a condition the test sees, not by wall time spent."""

    def __init__(self):
        self.now = 0.0

    def monotonic(self) -> float:
        return self.now

    def __getattr__(self, name):
        return getattr(time, name)


def test_the_wall_ceiling_starts_no_new_unit_and_keeps_the_rows(tmp_path, monkeypatch):
    # The ceiling is crossed once the first unit has run, by the injected clock. Read off wall time, any 0.1 s spent
    # before the first unit started (a loaded machine) gave `ran 0` (factory DIAG-021).
    repo = make_repo(tmp_path)
    out = tmp_path / "out"
    clock, real = _Clock(), GR._run_unit

    def run_unit(*a, **k):
        row = real(*a, **k)
        clock.now += 1.0   # past the 0.1 s ceiling: no unit starts after this one
        return row

    monkeypatch.setattr(GR, "time", clock)
    monkeypatch.setattr(GR, "_run_unit", run_unit)
    got = GR.record(repo, out, rcfg(wall_ceiling_s=0.1, pilot=0), {}, primary=None, env_primary=repo,
                    say=lambda s: None)
    assert got["ceiling"] and got["ran"] == 1 and len(rows(out)) == 1
    assert "ceiling HIT (wall_ceiling_s 0.1)" in (out / "progress.log").read_text()


def _driver(repo: Path, out: Path) -> list:
    return [sys.executable, "-m", "seldon.core.gate_reach", "record", str(repo), str(out)]


def test_a_sigkilled_recording_resumes_runs_no_landed_unit_twice_and_equals_an_uninterrupted_one(tmp_path):
    # CLAUDE.md s15.8, SEL-169's check_resume.py made a test: SIGKILL the driver once its first unit has landed (its
    # running unit is in its own session and is left orphaned, as a real kill leaves it), re-run the same command,
    # and compare with an uninterrupted run.
    repo = make_repo(tmp_path)
    env = {**os.environ, "PYTHONPATH": str(ROOT), "SEL175_TEST_SLEEP": "3"}
    killed, ref = tmp_path / "killed", tmp_path / "ref"
    env_k = {**env, RAN_LOG_ENV: str(tmp_path / "ran_killed.log")}
    proc = subprocess.Popen(_driver(repo, killed), env=env_k, cwd=tmp_path, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, start_new_session=True)
    deadline = time.monotonic() + 120
    while not rows(killed):
        assert proc.poll() is None, "the driver ended before its first unit landed: nothing was killed"
        assert time.monotonic() < deadline
        time.sleep(0.2)
    os.killpg(proc.pid, signal.SIGKILL)
    proc.wait()
    before = {r["unit"] for r in rows(killed)}
    assert before and len(before) < 3, before
    subprocess.run(_driver(repo, killed), env=env_k, cwd=tmp_path, check=True, capture_output=True)
    env_r = {**env, RAN_LOG_ENV: str(tmp_path / "ran_ref.log")}
    subprocess.run(_driver(repo, ref), env=env_r, cwd=tmp_path, check=True, capture_output=True)
    after, reference = rows(killed), {r["unit"]: r for r in rows(ref)}
    per_unit: dict = {}
    for r in after:
        per_unit.setdefault(r["unit"], []).append(r)
    assert sorted(per_unit) == sorted(reference) == ["tests/test_a.py", "tests/test_b.py", "tests/test_c.py"]
    for u, got in per_unit.items():
        assert len(got) == 1, (u, len(got))
        assert got[0]["reach"] == reference[u]["reach"], u
        assert got[0]["reads"] == reference[u]["reads"], u
    runs = ran(tmp_path, "ran_killed.log")
    for u in before:
        assert runs.count(u) == 1, f"{u} landed before the kill and ran again"


# ============================================================================================ R38's scheduled run

def _cfg(repo: Path, gate_command: str) -> dict:
    doc = yaml.safe_load((repo / "seldon.yaml").read_text())["dispatch"]
    return {"branch": "main", "gate_command": gate_command, "log_dir": "logs/dispatch", "gate_timeout_s": 120,
            "worktree_links": [], "lease_file": None, "notify_timeout_s": 30,
            "notify": f"echo \"$SELDON_NOTIFY_OUTCOME\" >> {repo.parent / 'notes.txt'}",
            "gate": GP.load_gate_config(doc["gate"], gate_command)}


def _reach_events(repo: Path) -> list:
    return [e["payload"] for e in read_events(repo) if e["event_type"] == GATE.EVENT_REACH_RECORDED]


def test_a_passing_scheduled_run_re_records_the_table_and_commits_it_on_main_as_its_own_commit(tmp_path):
    repo = make_repo(tmp_path)
    main_sha = git(repo, "rev-parse", "main")
    out = GATE.run_scheduled(repo, _cfg(repo, "true"), "due: test")
    assert out["ok"] and out["reach"]["outcome"] == GATE.REACH_RECORDED and out["reach"]["committed"]
    head = git(repo, "rev-parse", "main")
    assert out["reach"]["table_commit"] == head != main_sha
    assert git(repo, "rev-parse", "main^") == main_sha
    assert git(repo, "show", "--name-only", "--format=%s", "main").splitlines() == [
        f"record: reach table re-recorded on {main_sha[:12]} by the scheduled run, 3 test files (AD-034-R38, "
        f"AD-034 ADDENDUM 33)", "", TABLE]
    table = GR.read_table(repo / TABLE)
    assert table.commit == main_sha and len(table.units) == 3
    assert table.by_func[("pkg/core.py", "child_only")] == {"tests/test_b.py"}
    (ev,) = _reach_events(repo)
    assert ev["outcome"] == "recorded" and ev["gate_run"] == out["gate_run"] and ev["units"] == 3
    # The scheduled checkout is gone and the primary is clean but for its untracked event store.
    assert not (repo / ".seldon" / "gate_main").exists()
    assert git(repo, "status", "--porcelain") == "?? seldon_events.jsonl"
    # The next run's main holds nothing new but the table: nothing is recorded or committed.
    again = GATE.run_scheduled(repo, _cfg(repo, "true"), "due: again")
    assert again["reach"]["outcome"] == GATE.REACH_CURRENT and again["reach"]["recorded_on"] == main_sha
    assert git(repo, "rev-parse", "main") == head


def test_the_planner_trusts_the_table_the_scheduled_run_committed(tmp_path):
    repo = make_repo(tmp_path)
    GATE.run_scheduled(repo, _cfg(repo, "true"), "due: test")
    git(repo, "checkout", "-q", "-b", "task")
    (repo / "pkg" / "core.py").write_text(FILES["pkg/core.py"].replace("return 2", "return 2  # changed"))
    git(repo, "commit", "-qam", "change child_only")
    gcfg = _cfg(repo, "true")["gate"]
    # SEL-266 Part A: the scheduled run's store, uncommitted in this fixture's primary, would be an untracked new
    # top-level entry (planned full); a project's store is tracked on main or kept in the common dir.
    p = GP.plan(repo, gcfg, base="main", gate_command="true", events=[], branch="task",
                exclude=("seldon_events.jsonl",))
    assert p["tier"] == GP.TIER_SCOPED and p["tests"] == ["tests/test_b.py"], p["reasons"]


def test_a_red_scheduled_run_writes_no_table(tmp_path):
    repo = make_repo(tmp_path)
    before = git(repo, "rev-parse", "main")
    out = GATE.run_scheduled(repo, _cfg(repo, "echo 'FAILED tests/test_a.py::test_a - x'; exit 1"), "due: red")
    assert not out["ok"] and out["reach"] is None
    assert not (repo / TABLE).exists() and git(repo, "rev-parse", "main") == before
    assert _reach_events(repo) == []
    assert not (repo / ".seldon" / "reach_record").exists()


def test_a_recording_with_a_unit_that_timed_out_commits_a_table_without_it_and_says_why(tmp_path, monkeypatch):
    repo = make_repo(tmp_path)
    monkeypatch.setenv("SEL175_TEST_SLEEP", "120")
    real = GR._run_unit

    def run_unit(unit, tree, out, cfg, *a, **k):
        return real(unit, tree, out, {**cfg, "unit_timeout_s": SLOW_S} if unit == "tests/test_c.py" else cfg, *a, **k)

    monkeypatch.setattr(GR, "_run_unit", run_unit)
    before = git(repo, "rev-parse", "main")
    out = GATE.run_scheduled(repo, _cfg(repo, "true"), "due: test")
    assert out["ok"], "the gate's own outcome stands"
    refused = {"tests/test_c.py": f"timeout after {SLOW_S} s"}
    assert out["reach"]["outcome"] == GATE.REACH_RECORDED and out["reach"]["refused_rows"] == refused
    assert git(repo, "rev-parse", "main^") == before
    t = GR.read_table(repo / TABLE)
    assert sorted(t.units) == ["tests/test_a.py", "tests/test_b.py"] and t.refused_rows == refused
    (ev,) = _reach_events(repo)
    assert ev["outcome"] == "recorded" and ev["refused_rows"] == refused
    # The scratch is kept until the next recording of another commit.
    assert (repo / ".seldon" / "reach_record" / before[:12] / GR.CHECKPOINT).is_file()


def test_a_project_whose_map_declares_no_record_is_not_re_recorded(tmp_path):
    repo = make_repo(tmp_path)
    doc = yaml.safe_load((repo / "seldon.yaml").read_text())
    del doc["dispatch"]["gate"]["coverage_map"]["record"]
    (repo / "seldon.yaml").write_text(yaml.safe_dump(doc))
    git(repo, "commit", "-qam", "no record")
    out = GATE.run_scheduled(repo, _cfg(repo, "true"), "due: test")
    assert out["ok"] and out["reach"] is None and _reach_events(repo) == []


# ============================================================================================ seldon's own declaration

def _seldon_map() -> dict:
    d = yaml.safe_load((ROOT / "seldon.yaml").read_text(encoding="utf-8"))["dispatch"]
    return GP.load_gate_config(d["gate"], d["gate_command"])["coverage_map"]


def test_seldon_declares_the_record_block_with_sel169s_recorder_settings():
    m = _seldon_map()
    r = m["record"]
    assert sorted(r["code_roots"]) == ["scripts", "seldon", "tests"] and r["copy_roots"] == ["seldon"]
    assert (r["test_roots"], r["unit_glob"]) == (["tests"], "test_*.py")
    assert (r["workers"], r["pilot"], r["progress_s"], r["unit_timeout_s"], r["wall_ceiling_s"], r["retries"]) == (
        5, 20, 60, 3600, 14400, 1)
    assert "-p no:randomly" in r["unit_command"] and " -n " not in r["unit_command"]
    # The table seldon names was recorded with these roots, and the copies it declares.
    t = GR.read_table(ROOT / m["table"])
    assert sorted(t.code_roots) == sorted(r["code_roots"]) and t.test_roots == r["test_roots"]
    assert t.copies == m["copies"]


def test_seldon_forces_the_recorders_new_paths_and_not_its_old_ones():
    forced = _seldon_map()["forced"]
    assert "seldon/core/gate_reach_hook/**" in forced and "seldon/core/gate_reach.py" in forced
    assert not [f for f in forced if f.startswith(("docs/evidence/sel163/tools/", "docs/evidence/sel171/tools/"))]
    for p in ("seldon/core/gate_reach_hook/sitecustomize.py", "seldon/core/gate_reach.py"):
        assert any(GP.glob_match(p, g) for g in forced), p


def test_the_hook_ships_with_the_package_and_reads_the_names_the_driver_sets():
    assert (GR.HOOK_DIR / "sitecustomize.py").is_file()
    # setuptools' packages.find ships only directories with an __init__.py.
    assert (GR.HOOK_DIR / "__init__.py").is_file()
    src = (GR.HOOK_DIR / "sitecustomize.py").read_text(encoding="utf-8")
    for name in (GR.ENV_LOG, GR.ENV_ROOT, GR.ENV_PRIMARY, GR.ENV_EXCLUDE, "COVERAGE_PROCESS_START"):
        assert name in src, name
    assert "environ.get(\"SEL169_" not in src
