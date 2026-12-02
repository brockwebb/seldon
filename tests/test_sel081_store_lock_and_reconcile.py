"""SEL-081: one store lock with a bounded wait, the reconciler's own record, and the smaller REVIEW-005 findings.

`cc_tasks/2026-12-01_sel_081_the_store_lock_is_one_lock_with_a_bounded_wait_a_desktop_task.md`; review record
`docs/reviews/2026-11-30_REVIEW-005_review_561_changed_lines_of_seldon_code_merged_since_2869fb88/`; governing
AD-034-R43 (ADDENDUM 19) and AD-034-R44 (ADDENDUM 20, made by this task), AD-038-R20 and R50.

* F-03 (Issue 40e4d874): the merge round locked `event_store.path`, every appender `EVENTS_FILENAME`. A path other
  than `EVENTS_FILENAME` is refused at load, so the two are one path.
* F-04 (Issue b15c0484): the store's lock was a bare `flock(LOCK_EX)`. An appender now waits `event_store.lock_wait_s`
  and then raises `StoreLockTimeout`, naming the holder the merge round recorded.
* F-05 (Issue 17ef680f): `seldon go` says when the lease holder started before the store's write path changed, with
  the command that ends it.
* F-06 (Issue 700caca3): the reconciler registers a Desktop task file as `dispatcher` on behalf of `desktop`.
* F-07 (Issue 80898845): one reconcile of a quiet Desktop task file leaves the tree clean.
* F-08 (Issue 5ff4c1e4): the README names pyflakes among the `dev` extras.
* F-09 (Issue c437c223): no pyflakes message in `seldon/` (a line marked `# noqa: <code>` is excused, as flake8 does).
"""
from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml

from seldon.core import events as EV

ROOT = Path(__file__).resolve().parents[1]
SELDON_PKG = ROOT / "seldon"
STORE = EV.EVENTS_FILENAME


def _git(p: Path, *a, check=True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *a], cwd=p, check=check, capture_output=True, text=True)


def _write_yaml(p: Path, block: dict) -> None:
    (p / "seldon.yaml").write_text(yaml.safe_dump({"project": {"name": "t"}, "event_store": block}), encoding="utf-8")


# ================================================================== F-03: one store path for the lock and the writers

def test_sel081_a_store_path_other_than_the_writers_is_refused_at_load(tmp_path):
    from seldon.config import load_project_config
    _write_yaml(tmp_path, {"path": "elsewhere.jsonl"})
    with pytest.raises(EV.EventStoreConfigError, match=r"event_store\.path is 'elsewhere\.jsonl'"):
        load_project_config(tmp_path)


def test_sel081_the_merge_rounds_lock_and_every_append_name_one_file(tmp_path):
    from seldon.commands import dispatch as S
    from seldon.config import load_project_config
    _write_yaml(tmp_path, {"path": STORE})
    config = load_project_config(tmp_path)
    assert tmp_path / S._store_rel(config) == EV._events_path(tmp_path)


@pytest.mark.parametrize("block, needle", [
    ({"path": STORE, "lock_wait": 5}, "unknown key"),
    ({"path": STORE, "lock_wait_s": 0}, "lock_wait_s"),
    ({"path": STORE, "lock_wait_s": float("nan")}, "lock_wait_s"),
    ({"path": STORE, "lock_wait_s": "5"}, "lock_wait_s"),
    ({"path": STORE, "lock_wait_s": True}, "lock_wait_s"),
], ids=["unknown", "zero", "nan", "string", "bool"])
def test_sel081_a_malformed_event_store_block_is_refused_at_load(tmp_path, block, needle):
    from seldon.config import load_project_config
    _write_yaml(tmp_path, block)
    with pytest.raises(EV.EventStoreConfigError, match=needle):
        load_project_config(tmp_path)


def test_sel081_a_configured_wait_is_read_and_the_default_stands_without_one(tmp_path):
    _write_yaml(tmp_path, {"path": STORE, "lock_wait_s": 2.5})
    assert EV.lock_wait_s(tmp_path / STORE) == 2.5
    _write_yaml(tmp_path, {"path": STORE})
    assert EV.lock_wait_s(tmp_path / STORE) == EV.LOCK_WAIT_S_DEFAULT
    assert EV.lock_wait_s(tmp_path / "nowhere" / STORE) == EV.LOCK_WAIT_S_DEFAULT


# ================================================================== F-04: a bounded wait that names the holder

APPENDER = """\
import sys, time
from pathlib import Path
from seldon.core import events as EV
t0 = time.monotonic()
try:
    EV.append_event(Path(sys.argv[1]), EV.make_event("artifact_updated", "dispatcher", "accepted", {"artifact_id": "a"}))
finally:
    sys.stderr.write(f"\\nELAPSED={time.monotonic() - t0:.3f}\\n")
"""

#: The seconds a test allows an appender child to start, wait and exit. Generous for the gate's `-n 6` load; a base
#: whose wait is unbounded is stopped here and fails the test instead of hanging the suite.
CHILD_TIMEOUT_S = 60


def _appender(project: Path, tmp_path: Path) -> subprocess.Popen:
    script = tmp_path / "appender.py"
    script.write_text(APPENDER, encoding="utf-8")
    env = {**os.environ, "PYTHONPATH": str(ROOT)}
    return subprocess.Popen([sys.executable, str(script), str(project)], env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True)


def _finish(proc: subprocess.Popen) -> tuple:
    try:
        out, err = proc.communicate(timeout=CHILD_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        proc.kill()
        out, err = proc.communicate()
        pytest.fail(f"the appender waited on the held lock for {CHILD_TIMEOUT_S} s without a deadline: {err[-500:]}")
    return proc.returncode, out, err


def test_sel081_an_appender_waiting_on_a_held_lock_gets_the_named_error_at_the_deadline(tmp_path):
    project = tmp_path / "proj"
    project.mkdir()
    _write_yaml(project, {"path": STORE, "lock_wait_s": 0.5})
    store = project / STORE
    store.write_text("", encoding="utf-8")
    with EV.store_lock(store):
        rc, _out, err = _finish(_appender(project, tmp_path))
    assert rc != 0, err
    assert "StoreLockTimeout" in err, err
    assert "not granted in 0.5 s (event_store.lock_wait_s)" in err, err
    assert f"pid {os.getpid()}" in err and "running" in err, err   # the holder the merge round recorded
    elapsed = float(err.rsplit("ELAPSED=", 1)[1].split()[0])
    assert elapsed >= 0.5, err
    assert store.read_text(encoding="utf-8") == "", "nothing is written when the wait runs out"


def test_sel081_an_appender_whose_holder_releases_before_the_deadline_writes(tmp_path):
    """The control: a wait is a wait, not a refusal."""
    project = tmp_path / "proj"
    project.mkdir()
    _write_yaml(project, {"path": STORE, "lock_wait_s": 30})
    store = project / STORE
    store.write_text("", encoding="utf-8")
    with EV.store_lock(store):
        proc = _appender(project, tmp_path)
        time.sleep(0.5)
        assert proc.poll() is None, "the appender waits while the lock is held"
    rc, _out, err = _finish(proc)
    assert rc == 0, err
    assert len(store.read_text(encoding="utf-8").splitlines()) == 1


def test_sel081_the_holder_record_is_removed_when_the_merge_round_releases(tmp_path):
    store = tmp_path / STORE
    store.write_text("", encoding="utf-8")
    with EV.store_lock(store) as release:
        record = json.loads(EV._holder_path(store).read_text(encoding="utf-8"))
        assert record["pid"] == os.getpid() and record["store"] == os.path.realpath(store)
        release()
        assert not EV._holder_path(store).exists()
    assert "no holder is recorded" in EV.holder_of(store)


def test_sel081_a_stale_holder_record_says_its_process_is_not_running(tmp_path):
    store = tmp_path / STORE
    store.write_text("", encoding="utf-8")
    dead = subprocess.run([sys.executable, "-c", "import os; print(os.getpid())"], capture_output=True, text=True)
    target = EV._holder_path(store)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps({"pid": int(dead.stdout), "argv": ["x"], "since": "then"}), encoding="utf-8")
    try:
        assert "NOT running" in EV.holder_of(store)
    finally:
        target.unlink()


# ================================================================== F-05: `seldon go` names a holder on older code

@pytest.fixture
def dispatch_project(tmp_path):
    from tests.dispatch_scaffold import make_project
    return make_project(tmp_path)


def _lease(p: Path, pid: int, acquired: datetime, store_code: dict | None = None) -> None:
    """SEL-101 (REVIEW-008 F-14): "current" is the store code digest the lease recorded at acquire, not its time; a
    lease with no `store_code` is a holder from before SEL-101, so older."""
    lease = p / ".seldon" / "dispatch.lock"
    lease.parent.mkdir(parents=True, exist_ok=True)
    lease.write_text(json.dumps({"holder": f"dispatcher:h:{pid}", "pid": pid,
                                 "acquired_at": acquired.isoformat().replace("+00:00", "Z"),
                                 **({"store_code": store_code} if store_code else {})}), encoding="utf-8")


def test_sel081_go_names_a_lease_holder_that_started_before_the_store_code_changed(dispatch_project):
    from seldon.commands import go as G
    _lease(dispatch_project, os.getpid(), datetime(2020, 1, 1, tzinfo=timezone.utc))
    notice = G._get_store_lock_notice(str(dispatch_project))
    assert notice and f"pid {os.getpid()}" in notice, notice
    assert "launchctl kickstart -k gui/$(id -u)/" in notice and "AD-034-R43" in notice, notice
    assert notice in G.assemble_go_context(project_dir=str(dispatch_project))


def test_sel081_go_is_silent_for_a_current_or_dead_holder(dispatch_project):
    from seldon.commands import go as G
    _lease(dispatch_project, os.getpid(), datetime.now(timezone.utc) + timedelta(hours=1), EV.store_code())
    assert G._get_store_lock_notice(str(dispatch_project)) is None
    dead = subprocess.run([sys.executable, "-c", "import os; print(os.getpid())"], capture_output=True, text=True)
    _lease(dispatch_project, int(dead.stdout), datetime(2020, 1, 1, tzinfo=timezone.utc))
    assert G._get_store_lock_notice(str(dispatch_project)) is None


# ================================================================== F-06 and F-07: the reconciler's Desktop task file

TASK = """# CC Task — {stem}

**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Spend:** zero model calls.
**Network:** none.
**Dispatch:** hand (the operator, from the primary checkout)
**Parts:** A 1.00.

## 1. Do the thing.
"""


@pytest.fixture
def proj(tmp_path, monkeypatch, neo4j_available, clean_test_db):
    from seldon.core import dispatch as D
    from tests.dispatch_scaffold import git, make_project
    for var in D.API_KEY_VARS:
        monkeypatch.setenv(var, "x")
        monkeypatch.delenv(var)
    p = make_project(tmp_path)
    cfg = yaml.safe_load((p / "seldon.yaml").read_text(encoding="utf-8"))
    cfg["desktop_commit"] = {"roots": {"cc_tasks/": "task"}}
    cfg["reconcile"] = {"desktop_quiet_s": 60}
    (p / "seldon.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
    git(p, "commit", "-q", "-m", "desktop_commit allowlist", "--", "seldon.yaml")
    return p


def _desktop_task(p: Path, stem: str) -> str:
    rel = f"cc_tasks/2026-12-01_{stem}.md"
    (p / rel).write_text(TASK.format(stem=stem), encoding="utf-8")
    t = time.time() - 3600
    os.utime(p / rel, (t, t))
    return rel


def _foreign_line_at_registration(monkeypatch, p: Path) -> None:
    """What the model lock's refresh does at every registration on this machine (`lock_refresh_deferred`, actor
    `seldon-models`; the reconcile commits 28a95a3 and d1f3518 on main name it): a line from a writer other than the
    registering actor, so `cc._commit_registration_lines` leaves the registration's lines uncommitted."""
    from seldon import models

    def ensure_fresh(_why):
        EV.append_event(p, EV.make_event("lock_refresh_deferred", "seldon-models", "accepted", {"why": "test"}))
        return None
    monkeypatch.setattr(models, "ensure_fresh", ensure_fresh)


def test_sel081_one_reconcile_of_a_quiet_desktop_task_file_leaves_the_tree_clean(proj, monkeypatch):
    from seldon.core import reconcile as R
    rel = _desktop_task(proj, "quiet_desktop_task")
    _foreign_line_at_registration(monkeypatch, proj)
    cfg = yaml.safe_load((proj / "seldon.yaml").read_text(encoding="utf-8"))
    out = R.reconcile(proj, cfg, set())
    rec = [c for c in out["commits"] if c["class"] == "desktop_write"]
    assert rec and rec[0]["committed"] and [r["path"] for r in rec[0]["registered"]] == [rel], out
    assert _git(proj, "status", "--porcelain").stdout == "", out
    assert out["unreconciled"] == [], out


def test_sel081_the_reconciler_registers_a_desktop_task_file_as_itself_on_desktops_behalf(proj, neo4j_driver):
    from seldon.core import reconcile as R
    from tests.dispatch_scaffold import NEO4J_DB
    rel = _desktop_task(proj, "on_behalf")
    cfg = yaml.safe_load((proj / "seldon.yaml").read_text(encoding="utf-8"))
    R.reconcile(proj, cfg, set())
    created = [e for e in EV.read_events(proj) if e["event_type"] == "artifact_created"
               and e["payload"]["properties"].get("source_file") == rel]
    assert len(created) == 1, created
    assert created[0]["actor"] == "dispatcher", created[0]
    assert created[0]["payload"]["properties"]["on_behalf_of"] == "desktop", created[0]
    with neo4j_driver.session(database=NEO4J_DB) as s:
        node = s.run("MATCH (t:Artifact:ResearchTask {source_file: $f}) RETURN t.created_by AS by, "
                     "t.on_behalf_of AS for", f=rel).single()
    assert (node["by"], node["for"]) == ("dispatcher", "desktop")


# ================================================================== F-08: the README names the dev extras

def test_sel081_the_readme_names_every_dev_extra():
    import tomllib
    extras = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["optional-dependencies"]
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    para = readme.split("The `dev` extras carry", 1)[1].split("\n\n", 1)[0]
    import re
    for req in extras["dev"]:
        name = re.split(r"[<>=!~\[; ]", req, maxsplit=1)[0]
        assert name in para, (name, para)


# ================================================================== F-09: no pyflakes message in seldon/

#: flake8's codes for the pyflakes messages (flake8's `plugins/pyflakes.py` FLAKE8_PYFLAKES_CODES), for honouring a
#: `# noqa: <code>` on the reported line as flake8 does. A message class not listed here cannot be excused.
FLAKE8_CODES = {
    "UnusedImport": "F401", "ImportShadowedByLoopVar": "F402", "ImportStarUsed": "F403", "LateFutureImport": "F404",
    "ImportStarUsage": "F405", "ImportStarNotPermitted": "F406", "FutureFeatureNotDefined": "F407",
    "UndefinedName": "F821", "UndefinedExport": "F822", "UndefinedLocal": "F823", "DuplicateArgument": "F831",
    "RedefinedWhileUnused": "F811", "UnusedVariable": "F841", "UnusedAnnotation": "F842",
    "FStringMissingPlaceholders": "F541", "IsLiteral": "F632", "MultiValueRepeatedKeyLiteral": "F601",
}


def _excused(line: str, message) -> bool:
    code = FLAKE8_CODES.get(type(message).__name__)
    if code is None or "# noqa" not in line:
        return False
    tail = line.split("# noqa", 1)[1]
    return not tail.startswith(":") or code in tail


def test_sel081_no_pyflakes_message_in_the_package():
    """Every pyflakes message over `seldon/`, not F811 alone (SEL-077's test): REVIEW-005 F-09 found unused imports,
    an undefined name (`mcp_server.py`'s `Optional`, harmless only because annotations are lazy) and placeholder-less
    f-strings that F811 does not see. Line length is not gated: the project declares no limit (no `[tool.*]` line
    length in pyproject.toml), and the two lines F-09 named were wrapped by hand."""
    from pyflakes import checker

    found = []
    for path in sorted(SELDON_PKG.rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        lines = text.splitlines()
        for m in checker.Checker(ast.parse(text, filename=str(path)), filename=str(path)).messages:
            if _excused(lines[m.lineno - 1], m):
                continue
            found.append(f"{path.relative_to(ROOT)}:{m.lineno}: {m.message % m.message_args}")
    assert found == []
