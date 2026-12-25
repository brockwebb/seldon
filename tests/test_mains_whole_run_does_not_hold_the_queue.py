"""SEL-294 (AD-034 ADDENDUM 53, AD-034-R72): main's whole run, its recording and the release trial do not hold the queue.

`cc_tasks/2026-12-24_SEL-294_mains_whole_run_the_recording_and_the_release_trial_stop_holding_the_queue.md` and its
ADDENDUM 01.

The first part drives real passes on a scaffold project, with the child as its own process: a due run and an eligible
task (before, the task waited), a run whose process is killed, a dispatcher that restarts. The second part is in
process on small git repositories: the machine's slot, the stop file, what the child leaves for a pass, the status. The
third is lists of records: which changes a run covers, once changes land while it is on.
"""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_gate as GATE
from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core import gate_budget as GB
from seldon.core import gate_plan as GP
from seldon.core.events import append_event, make_event, read_events
from seldon.domain.loader import load_domain_config
from tests import test_sel175_the_scheduled_run_re_records_the_reach_table as S175
from tests import test_sel266_a_gate_record_project_runs_the_scoped_gate_at_merge as S266
from tests.dispatch_scaffold import RESEARCH_YAML, SELDON_REPO, add_task, git, make_project, register, run_cli, write_stub

NOW = datetime(2026, 12, 24, 12, 0, tzinfo=timezone.utc)
H = timedelta(hours=1)
#: How long a test waits for another process before it fails.
WAIT_S = 90


def main_module():
    from seldon.commands import dispatch_main_run
    return dispatch_main_run


def until(what: str, true, wait_s: float = WAIT_S):
    end = time.monotonic() + wait_s
    while time.monotonic() < end:
        got = true()
        if got:
            return got
        time.sleep(0.05)
    raise AssertionError(f"not within {wait_s} s: {what}")


def runs(p: Path, site: str = "scheduled") -> list:
    return [e["payload"] for e in read_events(p)
            if e["event_type"] == GP.EVENT_GATE_RUN and e["payload"]["call_site"] == site]


def kinds(p: Path, kind: str) -> list:
    return [e["payload"] for e in read_events(p) if e["event_type"] == kind]


# ================================================================================ a pass, a session and the child

SLICES = {"slices": [{"name": "records", "paths": ["cc_tasks/**", "seldon_events.jsonl", "docs/**"], "tests": "none"},
                     {"name": "src", "paths": ["src/**"], "tests": ["tests/test_s.py"]}],
          "test_command": "test -f {tests}"}


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture
def real_child(request, monkeypatch, _mains_child_is_inline):
    """The child as its own process, as in production; the suite's conftest otherwise runs it inside the pass."""
    monkeypatch.setattr(main_module(), "_spawn", _mains_child_is_inline)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


def project(tmp_path: Path, hold_s: int = 300) -> Path:
    """A sliced project whose whole suite says it started and then waits for `go` (red when nobody says go in time), with
    its newest whole run three days old: overdue, so due on a pass that has work to launch."""
    hold = f"touch {tmp_path}/started; i=0; while [ ! -f {tmp_path}/go ]; do i=$((i+1)); " \
           f"[ $i -gt {hold_s * 10} ] && exit 1; sleep 0.1; done"
    p = make_project(tmp_path, dispatch_extra={"gate_command": hold, "gate": SLICES})
    for rel, text in {"tests/test_s.py": "ok\n", "src/s.txt": "s\n", "docs/guide.md": "# guide\n"}.items():
        (p / rel).parent.mkdir(parents=True, exist_ok=True)
        (p / rel).write_text(text, encoding="utf-8")
    old = make_event(GP.EVENT_GATE_RUN, "t", "accepted", {"call_site": "scheduled", "tier": "full", "outcome": "pass"})
    old["timestamp"] = (datetime.now(timezone.utc) - timedelta(days=3)).isoformat()
    with (p / "seldon_events.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(old) + "\n")
    git(p, "add", "-A")
    git(p, "commit", "-q", "-m", "sources, tests and an old run")
    return p


def lock(p: Path) -> dict:
    return D.read_lease(p / ".seldon" / "main_run.lock")


@pytest.mark.usefixtures("clean_test_db", "real_child")
def test_a_task_launches_and_lands_while_mains_whole_run_is_on(tmp_path, neo4j_driver, dc):
    p = project(tmp_path)
    add_task(p, "a")
    tid = register(p, neo4j_driver, dc, "a", "2026-12-24T00:00:01Z")
    write_stub(p, {"a": {"write": {"src/s.txt": "s2\n"}, "worktree_name": "a"}})
    tested = None
    try:
        res = run_cli(p, dispatch_group, ["once"])
        assert res.exit_code == 0, res.output
        (fin,) = [x for x in kinds(p, D.EVENT_FINISHED) if x["task_id"] == tid]
        assert fin["outcome"] == "merged", fin
        assert runs(p) == [runs(p)[0]], "the whole run is still on: the pass did not wait for it"
        # What is running, on which commit and for how long, is one line of `status`.
        until("the whole suite to start", (tmp_path / "started").exists)
        st = json.loads(run_cli(p, dispatch_group, ["status", "--json"]).output)["main_run"]
        assert st["phase"] == "scheduled" and st["alive"] and st["elapsed_s"] >= 0, st
        tested = st["commit"]
        line = next(x for x in run_cli(p, dispatch_group, ["status"]).output.splitlines() if "main's run" in x)
        assert "the whole suite" in line and tested[:12] in line
        # Another pass, as after a restart of the dispatcher: the same run goes on, and no second one is started.
        pid = lock(p)["pid"]
        assert "not started again" in run_cli(p, dispatch_group, ["once"]).output
        assert lock(p)["pid"] == pid
    finally:
        (tmp_path / "go").touch()
    until("the child to end", lambda: not lock(p)["holder"])
    run = runs(p)[-1]
    assert run["outcome"] == "pass" and run["commit"] == tested and run["slot_wait_s"] >= 0
    head = git(p, "rev-parse", tested).stdout.strip()
    held = git(p, "merge-base", "--is-ancestor", fin["merge"]["commit"], head, check=False).returncode == 0
    ids = [e["event_id"] for e in read_events(p) if e["event_type"] == D.EVENT_FINISHED]
    assert run["landed_during"] == ([] if held else ids), "the record says whether its commit held the change"
    # The child wrote records only; the next pass commits them.
    assert run_cli(p, dispatch_group, ["once"]).exit_code == 0
    assert git(p, "status", "--porcelain").stdout == ""


@pytest.mark.usefixtures("clean_test_db", "real_child")
def test_a_killed_run_is_recorded_once_its_gate_is_stopped_and_it_runs_again(tmp_path):
    p = project(tmp_path)
    env = {**os.environ, "PYTHONPATH": str(SELDON_REPO)}
    # The dispatcher is a process that ends; the run it started outlives it.
    r = subprocess.run([sys.executable, "-m", "seldon", "dispatch", "once"], cwd=p, env=env, capture_output=True,
                       text=True, timeout=WAIT_S)
    assert r.returncode == 0, r.stdout + r.stderr
    until("the whole suite to start", (tmp_path / "started").exists)
    body = lock(p)
    assert body["supervising"] and D.pid_alive(body["pid"])
    os.kill(body["pid"], signal.SIGKILL)
    until("its death", lambda: not D.flock_held(p / ".seldon" / "main_run.lock"))
    (tmp_path / "started").unlink()
    cfg = D.load_dispatch_config(p)
    assert main_module().state(p, cfg)["alive"] is False
    main_module().take_in(p, cfg, None)
    (err,) = kinds(p, GATE.EVENT_SCHEDULED_ERROR)
    assert err["why"] == "main_run_died" and err["phase"] == "scheduled" and len(err["stopped_groups"]) == 1, err
    with pytest.raises(ProcessLookupError):
        until("the gate it left to end", lambda: os.killpg(err["stopped_groups"][0], 0))
    main_module().take_in(p, cfg, None)
    assert len(kinds(p, GATE.EVENT_SCHEDULED_ERROR)) == 1 and main_module().state(p, cfg) is None
    (tmp_path / "go").touch()
    assert main_module().maybe_start(p, cfg, idle=False), "still due: no gate was recorded"
    until("the second run's record", lambda: len(runs(p)) == 2)
    until("the child to end", lambda: not lock(p)["holder"])


@pytest.mark.usefixtures("clean_test_db")
@pytest.mark.parametrize("parallel", [False, True])
def test_a_session_in_flight_stops_neither_pass_from_starting_it(tmp_path, monkeypatch, parallel):
    from seldon.commands import dispatch_lane as LANE
    from seldon.commands import dispatch_worktree as W
    from seldon.core import qc
    p = make_project(tmp_path, dispatch_extra={"max_parallel": 2, "gate_command": "true"} if parallel else {
        "coordination_lane": {"name_pattern": "^OODA-", "slots": 1, "writes": ["cc_tasks/**"], "merge_wait_s": 60}})
    monkeypatch.setattr(qc, "parallel_opted_in", lambda project_dir, config: True)
    running = [{"artifact_id": "t-1", "task_id": "t-1", "name": "OODA-9", "source_file": "cc_tasks/OODA-9.md",
                "lane": not parallel, "concurrency": {"exclusive": False, "paths": [], "resources": []}}]
    monkeypatch.setattr(LANE, "split_claims", lambda *a: (list(running), []))
    monkeypatch.setattr(W, "_classify", lambda *a: (list(running), []))
    monkeypatch.setattr(W, "_reap_stale", lambda *a, **k: list(running))
    asked = []
    monkeypatch.setattr(main_module(), "maybe_start", lambda p, cfg, *, idle: asked.append(idle))
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0 and asked == [True], res.output


# ================================================================================ the child, the slot, the stop file

def small(tmp_path: Path, name: str = "proj", gate: str = "true", **extra) -> tuple:
    """`(repository, dispatch configuration)`: a sliced project with no whole run on record, so one is due when idle."""
    r = tmp_path / name
    r.mkdir()
    (r / ".gitignore").write_text(".seldon/\nlogs/\nseldon_events.jsonl\n", encoding="utf-8")
    for a in (["init", "-q", "-b", "main"], ["config", "user.email", "t@t"], ["config", "user.name", "t"], ["add", "-A"],
              ["commit", "-q", "-m", "init"]):
        git(r, *a)
    cfg = {"branch": "main", "enabled": True, "gate_command": gate, "gate_timeout_s": 60, "log_dir": "logs",
           "stop_file": ".seldon/DISPATCH_STOP", "lease_file": ".seldon/dispatch.lock", "worktree_links": [],
           "notify": "true", "notify_timeout_s": 30, "stuck_after_passes": 12, "stuck_after_passes_by_criterion": {},
           "gate": GP.load_gate_config({**SLICES, **extra}, gate)}
    return r, cfg


def child(repo: Path, cfg: dict) -> threading.Thread:
    t = threading.Thread(target=main_module().run_child, args=(repo, lambda: cfg), kwargs={"idle": True}, daemon=True)
    t.start()
    return t


def test_one_whole_run_at_a_time_on_the_machine_and_a_stop_file_stops_the_one_that_waits(tmp_path):
    M = main_module()
    (a, cfg_a), (b, cfg_b) = small(tmp_path, "a"), small(tmp_path, "b")
    with M.machine_slot(tmp_path / "other") as waited:
        assert waited < 5
        ta, tb = child(a, cfg_a), child(b, cfg_b)
        for r, c in ((a, cfg_a), (b, cfg_b)):
            until("it to wait", lambda: (M.state(r, c) or {}).get("slot_holder"))
        assert M.state(a, cfg_a)["slot_holder"] == str(tmp_path / "other")
        assert "waiting for the machine's slot, held by" in M._line(M.state(a, cfg_a))
        time.sleep(0.3)
        assert runs(a) == runs(b) == []
        (b / ".seldon" / "DISPATCH_STOP").touch()
    ta.join(WAIT_S), tb.join(WAIT_S)
    assert not ta.is_alive() and not tb.is_alive()
    assert [r["outcome"] for r in runs(a)] == ["pass"] and runs(a)[0]["slot_wait_s"] >= 0.3
    assert runs(b) == [], "the stop file appeared while it waited: it did not start"
    assert M.state(a, cfg_a) is None and M.state(b, cfg_b) is None


def test_what_is_due_is_read_again_with_the_slot(tmp_path):
    repo, cfg = small(tmp_path)
    with main_module().machine_slot(tmp_path):
        t = child(repo, cfg)
        until("it to wait", lambda: (main_module().state(repo, cfg) or {}).get("slot_holder"))
        append_event(repo, make_event(GP.EVENT_GATE_RUN, "t", "accepted", {
            "call_site": "scheduled", "tier": "full", "outcome": "pass"}))
    t.join(WAIT_S)
    assert len(runs(repo)) == 1, "somebody ran it by hand meanwhile"


def test_a_child_asleep_for_a_night_is_alive_and_not_started_twice(tmp_path, monkeypatch):
    """A sleeping machine keeps the lock, and nothing here reads how old the child is."""
    M = main_module()
    repo, cfg = small(tmp_path)
    old = (datetime.now(timezone.utc) - timedelta(hours=10)).isoformat()
    monkeypatch.setattr(M, "_spawn", lambda *a: pytest.fail("a second child was started"))
    with D.Lease(GATE.main_run_path(repo, cfg)) as lease:
        lease.write({"holder": "x:1", "pid": 2 ** 22, "supervising": True, "acquired_at": old, "heartbeat_at": old,
                     "run": {"phase": "scheduled", "commit": "c" * 40, "since": old}})
        M.take_in(repo, cfg, None)
        assert not M.maybe_start(repo, cfg, idle=True)
        assert M.state(repo, cfg)["alive"] and M.state(repo, cfg)["elapsed_s"] > 35000
    assert kinds(repo, GATE.EVENT_SCHEDULED_ERROR) == []


def test_the_release_trial_is_the_childs_and_waits_its_turn_too(tmp_path, monkeypatch):
    M = main_module()
    repo, cfg = small(tmp_path)
    append_event(repo, make_event(GP.EVENT_GATE_RUN, "t", "accepted", {
        "call_site": "scheduled", "tier": "full", "outcome": "pass"}))
    started, tried = [], []
    monkeypatch.setattr(S, "release_trial_due", lambda p, now=None: {"slot": "s"})
    monkeypatch.setattr(S, "_release_trial", lambda p, sid, c, extra=None: tried.append((extra, M.slot_holder())))
    monkeypatch.setattr(M, "_spawn", lambda *a: started.append(a))
    assert M.maybe_start(repo, cfg, idle=False) and started and tried == [], "the pass starts it and does not run it"
    M.run_child(repo, lambda: cfg, idle=False)
    ((extra, holder),) = tried
    assert extra["slot_wait_s"] >= 0 and holder == str(repo)
    assert len(runs(repo)) == 1, "the whole run was not due: only the trial ran"


def test_the_runs_limits_protect_against_a_hang_only(tmp_path, monkeypatch):
    repo, cfg = small(tmp_path)
    real, seen = GP.run, []
    monkeypatch.setattr(GP, "run", lambda *a, **k: seen.append(k["timeout_s"]) or real(*a, **k))
    GATE.run_scheduled(repo, cfg, "due: test")
    assert seen == [cfg["gate_timeout_s"] * cfg["gate"]["main_limit_factor"]] == [180]


@pytest.mark.parametrize("key, bad", [("owed_every_s", 0), ("main_nice", 21), ("main_nice", 1.5),
                                      ("main_limit_factor", 0.5), ("main_limit_factor", True)])
def test_a_bad_setting_is_refused_by_name(key, bad):
    with pytest.raises(GP.GateConfigError, match=key):
        GP.load_gate_config({**SLICES, key: bad}, "true")


def test_a_release_the_child_runs_is_never_pruned(tmp_path):
    from seldon.commands import release as RC
    p = make_project(tmp_path)
    cfg = D.load_dispatch_config(p)
    with D.Lease(GATE.main_run_path(p, cfg), extra={"release": "r" * 40}):
        assert {"lease": "main_run", "task": None, "release": "r" * 40} in RC._leases(p)
    assert RC._leases(p) == []


# ================================================================================ what the child leaves for a pass

def left(repo: Path, cfg: dict) -> dict:
    return json.loads(main_module().pending_path(repo, cfg).read_text(encoding="utf-8"))


def test_the_table_waits_for_a_pass_and_the_gates_record_does_not_wait_for_the_table(tmp_path, monkeypatch):
    M, repo = main_module(), S175.make_repo(tmp_path)
    for k in ("PYTEST_ADDOPTS", "PYTEST_XDIST_WORKER", "PYTEST_CURRENT_TEST"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv(S175.RAN_LOG_ENV, str(tmp_path / "ran.log"))
    cfg = {**small(tmp_path, "x")[1], **S175._cfg(repo, "true"), "lease_file": ".seldon/dispatch.lock"}
    main_sha, real, seen = S175.git(repo, "rev-parse", "main"), GATE.record_reach, []
    monkeypatch.setattr(GATE, "record_reach", lambda *a, **k: seen.append(len(runs(repo))) or real(*a, **k))
    M.run_child(repo, lambda: cfg, idle=True)
    assert seen == [1], "the gate's record was written before the recording began"
    assert S175.git(repo, "rev-parse", "main") == main_sha and not (repo / S175.TABLE).exists(), "nothing in the primary"
    assert kinds(repo, GATE.EVENT_REACH_RECORDED) == [] and left(repo, cfg)["table"]
    monkeypatch.setattr(M, "_spawn", lambda *a: pytest.fail("a second run would write over it"))
    git(repo, "checkout", "-q", "-b", "elsewhere")
    M.take_in(repo, cfg, None)
    assert not M.maybe_start(repo, cfg, idle=True) and M.pending_path(repo, cfg).exists(), "main is not checked out"
    git(repo, "checkout", "-q", "main")
    M.take_in(repo, cfg, None)
    (reach,) = kinds(repo, GATE.EVENT_REACH_RECORDED)
    assert reach["outcome"] == "recorded" and reach["committed"] and reach["commit"] == main_sha
    assert reach["table_commit"] == S175.git(repo, "rev-parse", "main")
    assert reach["gate_run"] == [e for e in read_events(repo) if e["event_type"] == GP.EVENT_GATE_RUN][0]["event_id"]
    assert S175.git(repo, "show", "--name-only", "--format=", "main") == S175.TABLE
    assert not M.pending_path(repo, cfg).exists()


def test_a_table_main_replaced_during_the_run_is_not_overwritten(tmp_path):
    repo, _ = small(tmp_path)
    sha = git(repo, "rev-parse", "main").stdout.strip()
    (repo / "t.gz").write_text("another", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "another table landed")
    (tmp_path / "built").write_text("this run's", encoding="utf-8")
    out = GATE.commit_table(repo, "t.gz", tmp_path / "built", sha, "m")
    assert not out["committed"] and out["reason"].startswith("table_moved") and (repo / "t.gz").read_text() == "another"


@pytest.fixture
def ledgered(tmp_path, monkeypatch):
    """SEL-266's project (its whole suite is its record command), after a child's run: `(repo, cfg, tested commit)`."""
    monkeypatch.setenv("SEL266_RAN", str(tmp_path / "ran.log"))
    monkeypatch.delenv("SEL266_FAIL", raising=False)
    repo = S266.make_repo(tmp_path)
    (repo / S266.LEDGER).write_text('{"payload": {"commit": "old", "passed": true}}\n', encoding="utf-8")
    git(repo, "commit", "-qam", "an old line")
    cfg = {**small(tmp_path, "x")[1], **S266.cfg(repo, tmp_path), "lease_file": ".seldon/dispatch.lock"}
    sha = git(repo, "rev-parse", "main").stdout.strip()
    main_module().run_child(repo, lambda: cfg, idle=True)
    assert git(repo, "rev-parse", "main").stdout.strip() == sha and git(repo, "status", "--porcelain").stdout == ""
    assert runs(repo)[0]["gate_record"]["reason"] == GATE.LEDGER_PENDING
    return repo, cfg, sha


def test_the_ledgers_line_goes_after_what_landed_during_the_run(ledgered):
    repo, cfg, sha = ledgered
    with (repo / S266.LEDGER).open("a", encoding="utf-8") as fh:
        fh.write('{"payload": {"commit": "landed", "passed": true}}\n')
    git(repo, "commit", "-qam", "a change landed with its line")
    main_module().take_in(repo, cfg, None)
    lines = git(repo, "show", f"main:{S266.LEDGER}").stdout.splitlines()
    assert [json.loads(x)["payload"]["commit"] for x in lines] == ["old", "landed", sha]
    (rec,) = kinds(repo, GATE.EVENT_LEDGER_RECORDED)
    assert rec["committed"] and rec["ledger_commit"] == git(repo, "rev-parse", "main").stdout.strip()


def test_a_ledger_that_changed_in_any_other_way_is_left_alone(ledgered):
    repo, cfg, _sha = ledgered
    (repo / S266.LEDGER).write_text('{"payload": {"commit": "other", "passed": true}}\n', encoding="utf-8")
    git(repo, "commit", "-qam", "rewritten")
    main_module().take_in(repo, cfg, None)
    (rec,) = kinds(repo, GATE.EVENT_LEDGER_RECORDED)
    assert not rec["committed"] and rec["reason"].startswith("ledger_moved")
    assert git(repo, "status", "--porcelain").stdout == ""


def test_a_run_that_cannot_start_is_counted_by_the_pass(tmp_path, monkeypatch):
    M = main_module()
    repo, cfg = small(tmp_path)
    monkeypatch.setenv(D.STUCK_STATE_ENV, str(tmp_path / "stuck.json"))
    (repo / ".seldon" / "gate_main").mkdir(parents=True)       # nobody's marker: `_clear` refuses it
    for passes in (1, 2):
        M.run_child(repo, lambda: cfg, idle=True)
        assert not kinds(repo, GATE.EVENT_SCHEDULED_ERROR)[passes:]
        M.take_in(repo, cfg, None)
        key = D.standing_key(GATE.REFUSED_SCHEDULED_CHECKOUT)
        assert D.read_stuck_state(repo, cfg)[key]["passes"] == passes
    (repo / ".seldon" / "gate_main").rmdir()
    M.run_child(repo, lambda: cfg, idle=True)
    M.take_in(repo, cfg, None)
    assert key not in D.read_stuck_state(repo, cfg) and len(runs(repo)) == 1


# ================================================================================ which changes a run covers

def ev(kind: str, at: datetime, eid: str, **payload) -> dict:
    return {"event_type": kind, "event_id": eid, "timestamp": at.isoformat(), "payload": payload}


def whole(at: datetime, eid: str, outcome: str = "pass", **kw) -> dict:
    return ev(GP.EVENT_GATE_RUN, at, eid, call_site="scheduled", tier="full", outcome=outcome,
              **{"failed_files": [], "started_at": at.isoformat(), **kw})


def owing(at: datetime, n: int) -> dict:
    return ev(GP.EVENT_GATE_RUN, at, f"g{n}", call_site="merge_gate", tier="scoped", outcome="pass", tests_run=1,
              tests=["tests/test_x.py"], branch=f"b{n}", task_id=f"t{n}", owed=["no_slices: x"],
              budget={"seconds": 250, "left_out": ["tests/test_red.py"]})


def landed(at: datetime, n: int) -> dict:
    return ev(D.EVENT_FINISHED, at, f"f{n}", outcome="merged", task_id=f"t{n}", branch=f"b{n}",
              merge={"commit": f"{n}" * 40, "gate_evidence": {"source": "merge_gate", "gate": {"gate_run": f"g{n}"}}})


CFG = GP.load_gate_config(SLICES, "true")


def test_a_run_records_the_changes_its_commit_did_not_hold(tmp_path):
    """On git: one change that landed before main's head was read, one that landed while the suite ran."""
    repo, cfg = small(tmp_path)

    def land(n: int) -> str:
        git(repo, "commit", "-q", "--allow-empty", "-m", f"change {n}")
        sha = git(repo, "rev-parse", "main").stdout.strip()
        append_event(repo, make_event(D.EVENT_FINISHED, "t", "accepted",
                                      {"outcome": "merged", "task_id": f"t{n}", "merge": {"commit": sha}}))
        return sha
    land(1)
    script = tmp_path / "during.py"
    script.write_text(f"import sys\nsys.path.insert(0, {str(SELDON_REPO)!r})\n"
                      "import subprocess\nfrom pathlib import Path\n"
                      "from seldon.core.events import append_event, make_event\n"
                      f"r = Path({str(repo)!r})\n"
                      "subprocess.run(['git', 'commit', '-q', '--allow-empty', '-m', 'change 2'], cwd=r, check=True)\n"
                      "sha = subprocess.run(['git', 'rev-parse', 'main'], cwd=r, capture_output=True, text=True).stdout.strip()\n"
                      "append_event(r, make_event('dispatch_finished', 't', 'accepted', {'outcome': 'merged', "
                      "'task_id': 't2', 'merge': {'commit': sha}}))\n", encoding="utf-8")
    cfg = {**cfg, "gate_command": f"{sys.executable} {script}"}
    out = GATE.run_scheduled(repo, cfg, "due: test")
    assert out["ok"], out
    second = [e["event_id"] for e in read_events(repo) if e["event_type"] == D.EVENT_FINISHED][1]
    assert runs(repo)[0]["landed_during"] == [second]


def test_a_change_that_landed_before_the_gate_started_but_after_the_checkout_is_still_owed():
    events = [owing(NOW - 5 * H, 1), landed(NOW - 5 * H, 1), owing(NOW - 3 * H, 2), landed(NOW - 3 * H, 2),
              whole(NOW - 2 * H, "s1", started_at=(NOW - 2.9 * H).isoformat(), landed_during=["f2"])]
    assert [x["task_id"] for x in GP.owed_landings(events)] == ["t2"]


def test_a_red_run_does_not_charge_a_change_that_landed_during_it():
    red = whole(NOW - H, "s1", "fail", failed_files=["tests/test_red.py"], landed_during=["f2"])
    events = [owing(NOW - 5 * H, 1), landed(NOW - 5 * H, 1), owing(NOW - 2 * H, 2), landed(NOW - 2 * H, 2), red]
    assert [(x["task_id"], x["attributed"]) for x in GB.escapes(events, red)] == [("t1", True)]


def test_a_change_that_landed_during_a_green_run_is_charged_by_the_next_red_one():
    green = whole(NOW - 3 * H, "s1", landed_during=["f2"])
    red = whole(NOW - H, "s2", "fail", failed_files=["tests/test_red.py"], landed_during=[])
    events = [owing(NOW - 9 * H, 1), landed(NOW - 9 * H, 1), owing(NOW - 5 * H, 2), landed(NOW - 4 * H, 2),
              owing(NOW - 3.5 * H, 3), green, landed(NOW - 2 * H, 3), red]
    assert sorted(x["task_id"] for x in GB.escapes(events, red)) == ["t2", "t3"], "and not the one the green run held"


def test_a_change_that_landed_during_a_red_run_makes_the_next_one_due_at_once():
    red = whole(NOW - H, "s1", "fail", failed_files=["tests/test_red.py"], landed_during=["f2"])
    events = [owing(NOW - 2 * H, 2), landed(NOW - 2 * H, 2), red]
    assert GP.scheduled_due(events, CFG, idle=False, now=NOW).startswith("main_red_merged")
    again = whole(NOW, "s2", "fail", failed_files=["tests/test_red.py"], landed_during=[])
    assert GP.scheduled_due(events + [again], CFG, idle=False, now=NOW) is None, "once: the second run held it"


def test_an_owing_landing_does_not_start_a_run_each_time():
    every = timedelta(seconds=CFG["owed_every_s"])
    events = [whole(NOW - every + H, "s1"), owing(NOW - H, 1), landed(NOW - H, 1)]
    assert GP.scheduled_due(events, CFG, idle=True, now=NOW) is None
    assert GP.scheduled_due(events, CFG, idle=True, now=NOW + 1.1 * H).startswith("owed: 1 change(s)")
    assert GP.scheduled_due(events, CFG, idle=False, now=NOW + 1.1 * H) is None, "work that waits goes first"
