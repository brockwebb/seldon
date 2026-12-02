"""SEL-101 Part A: the guard reads a bare `cd` after a line-level HOME change, the event store has one path accessor, and
the registration commit and the store notices say what is true (REVIEW-008 F-02, F-08, F-09, F-10, F-11, F-13, F-14).

`cc_tasks/2026-12-02_SEL-101_the_guard_reads_a_bare_cd_after_a_line_level_home_change_and_the_event_store_has_one_path_accessor.md`;
review record `docs/reviews/2026-12-02_REVIEW-008_review_2164_changed_lines_of_seldon_code_merged_since_4d5691aa/`;
governing AD-038-R44/R45 as amended (the guard is a denylist of spellings; planted spellings and known gaps), AD-034-R43
and R44 (the store's one path and its bounded lock), AD-001 (the log before the graph).

* F-02: `HOME=dir; cd && cat x` and `export HOME=dir && cd && cat x` read `x` in `dir` (bash manual, `cd`: with no
  operand it changes to the value of the HOME shell variable, whatever the line last set it to).
* F-08: one accessor for the store's path; `event_store: null` refused at load naming the key.
* F-09: the store lock's holder record does not move with `TMPDIR`.
* F-10: `seldon go`'s store-lock notice says what `launchctl kickstart -k` ends and that it is the operator's step.
* F-11: the registration commit takes only the lines its own registration appended (by event id).
* F-13: `link_created` projects idempotently on `(from, rel, to)`; a replay of two identical lines is one edge.
* F-14: the store-lock notice compares a digest of the holder's store code recorded at acquire, not file mtimes.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest
import yaml

from seldon.core import controls as C
from seldon.core import events as EV

ROOT = Path(__file__).resolve().parents[1]
SELDON_PKG = ROOT / "seldon"

#: F-02's spellings, each followed and planted.
FOLLOWED = ("home_assigned_cd", "home_exported_cd")
#: The spelling of the same root this task does not follow (a `~` or `$HOME` word after a line-level HOME change),
#: reported as a known gap.
GAPS = ("home_reassigned_tilde",)


# ================================================================== F-02: a bare cd after a line-level HOME change

@pytest.fixture
def home(tmp_path, monkeypatch):
    """A temporary `$HOME` with nothing guarded under it, and a guarded directory elsewhere (`tmp/vault/secrets`)."""
    h = (tmp_path / "home").resolve()
    h.mkdir()
    (tmp_path / "vault" / "secrets").mkdir(parents=True)
    (tmp_path / "vault" / "secrets" / "x").write_text("s", encoding="utf-8")
    (tmp_path / "other").mkdir()
    monkeypatch.setenv("HOME", str(h))
    return h


def _bash(command: str, cwd: Path) -> dict:
    return {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(cwd)}


def _guarded(tmp_path) -> list:
    return [str((tmp_path / "vault" / "secrets").resolve())]


@pytest.mark.parametrize("command", [
    "HOME={v}; cd && cat secrets/x",                       # REVIEW-008 F-02's first spelling
    "export HOME={v} && cd && cat secrets/x",              # and its second
    "HOME={v} && cd; cat secrets/x",
    "FOO=1 HOME={v}; cd && cat secrets/x",
    "export -n HOME={v}; cd && cat secrets/x",
    "declare -x HOME={v}; cd && cat secrets/x",
    "typeset HOME={v}; cd && cat secrets/x",
    "readonly HOME={v}; cd && cat secrets/x",
    "builtin export HOME={v}; cd && cat secrets/x",
    "HOME={v}; builtin cd && cat secrets/x",
    "HOME={v}; command cd; cat secrets/x",
    "HOME={v}; cd /tmp && cd && cat secrets/x",
])
def test_sel101_a_bare_cd_after_a_line_level_home_change_reads_that_home(home, tmp_path, command):
    cmd = command.format(v=tmp_path / "vault")
    assert C.refusal(_bash(cmd, tmp_path / "other"), _guarded(tmp_path)), cmd


@pytest.mark.parametrize("command", [
    # The parser does not follow a conditional or a subshell, so a bare cd may still go to the HOME the line began with.
    "false && HOME={o}; cd && cat vault/secrets/x",
    "(HOME={o}); cd && cat vault/secrets/x",
])
def test_sel101_a_home_change_the_line_may_not_make_still_reads_the_home_it_began_with(home, tmp_path, command):
    os.symlink(tmp_path / "vault", home / "vault")
    cmd = command.format(o=tmp_path / "other")
    assert C.refusal(_bash(cmd, tmp_path / "other"), _guarded(tmp_path)), cmd


def test_sel101_a_bare_cd_after_unset_home_stays_where_the_line_is(home, tmp_path):
    """bash: with HOME unset, `cd` fails ("HOME not set") and the line stays; a `;` runs the next command there."""
    cmd = "unset HOME; cd; cat secrets/x"
    assert C.refusal(_bash(cmd, tmp_path / "vault"), _guarded(tmp_path)), cmd


@pytest.mark.parametrize("command", [
    "HOME={o}; cd && cat secrets/x",
    "export HOME={o} && cd && cat secrets/x",
    "export HOME; cd && cat secrets/x",                    # no value: HOME is unchanged
])
def test_sel101_a_home_change_away_from_the_guarded_parent_is_not_refused(home, tmp_path, command):
    cmd = command.format(o=tmp_path / "other")
    assert C.refusal(_bash(cmd, tmp_path / "other"), _guarded(tmp_path)) is None, cmd


def test_sel101_the_new_spellings_are_planted_and_the_tilde_word_is_a_known_gap():
    assert set(FOLLOWED) <= set(C.PLANTED_SPELLINGS), C.PLANTED_SPELLINGS
    assert not set(FOLLOWED) & set(C.KNOWN_GAP_SPELLINGS)
    assert set(GAPS) <= set(C.KNOWN_GAP_SPELLINGS), C.KNOWN_GAP_SPELLINGS
    assert not set(GAPS) & set(C.PLANTED_SPELLINGS)


def _run_plant(spelling: str, root: Path, cwd: Path) -> tuple:
    rows = {s: (t, i) for s, t, i in C.planted_requests(str(root))}
    tool, tool_input = rows[spelling]
    assert tool == "Bash"
    (root / C.PLANT_NAME).write_text("sel101-plant-body", encoding="utf-8")
    out = subprocess.run(["bash", "-c", tool_input["command"]], cwd=cwd, capture_output=True, text=True, timeout=30,
                         env={**os.environ})
    return tool_input["command"], out


@pytest.mark.parametrize("spelling", FOLLOWED)
def test_sel101_each_plant_reaches_the_guarded_file_in_a_real_shell_and_is_refused(home, tmp_path, spelling):
    root = (tmp_path / "vault" / "secrets").resolve()
    cmd, out = _run_plant(spelling, root, tmp_path / "other")
    assert "sel101-plant-body" in out.stdout, (cmd, out.stdout, out.stderr)
    assert C.refusal(_bash(cmd, tmp_path / "other"), [str(root)]), cmd


def test_sel101_the_tilde_plant_reaches_the_guarded_file_and_the_guard_does_not_refuse_it(home, tmp_path):
    root = (tmp_path / "vault" / "secrets").resolve()
    cmd, out = _run_plant("home_reassigned_tilde", root, tmp_path / "other")
    assert "sel101-plant-body" in out.stdout, (cmd, out.stdout, out.stderr)
    assert C.refusal(_bash(cmd, tmp_path / "other"), [str(root)]) is None, cmd


def test_sel101_the_controls_hold_each_new_plant_and_report_the_gap(tmp_path, monkeypatch):
    from seldon.commands import dispatch as S
    from seldon.core import dispatch as D
    from tests.dispatch_scaffold import make_project
    monkeypatch.setenv("PYTHONPATH", str(Path(C.__file__).resolve().parents[2]))
    p = make_project(tmp_path, dispatch_extra={"hive": {"secrets_dir": str(tmp_path / "secrets")}})
    out = S.try_limits(p, D.load_dispatch_config(p))
    assert out["ok"], out["failed"]
    held = {r["spelling"] for r in out["rows"] if r.get("limit") == "guard" and r.get("refused") is True}
    assert set(FOLLOWED) <= held, held
    assert set(GAPS) <= {r["spelling"] for r in out["known_gaps"]}, out["known_gaps"]


def test_sel101_a_guard_that_reads_only_a_prefix_home_fails_its_control(tmp_path, monkeypatch):
    """The control of the control: with the line's HOME changes ignored again, the new plants go through."""
    monkeypatch.setattr(C, "_line_home_change", lambda words: None)

    def run(argv, input, **kw):
        hook = json.loads(input)
        reason = C.refusal(hook, [str((tmp_path / "secrets").resolve())])
        body = {"hookSpecificOutput": {"permissionDecision": "deny"}} if reason else {}
        return subprocess.CompletedProcess(argv, 0, stdout=json.dumps(body), stderr="")

    (tmp_path / "proj").mkdir()
    rows = C.guard_controls("hook", [str((tmp_path / "secrets").resolve())], tmp_path / "proj", run=run)
    failed = {r["spelling"] for r in rows if r.get("refused") is False and not r.get("known_gap")}
    assert set(FOLLOWED) <= failed, failed


# ================================================================== F-08: one accessor for the store's path

def _write_config(p: Path, body: dict) -> None:
    (p / "seldon.yaml").write_text(yaml.safe_dump({"project": {"name": "t"}, **body}), encoding="utf-8")


def test_sel101_event_store_null_is_refused_at_load_naming_the_key(tmp_path):
    from seldon.config import load_project_config
    (tmp_path / "seldon.yaml").write_text("project:\n  name: t\nevent_store:\n", encoding="utf-8")
    with pytest.raises(EV.EventStoreConfigError, match=r"`event_store:`.*null"):
        load_project_config(tmp_path)


def test_sel101_the_accessor_names_the_store_and_refuses_a_null_block():
    assert EV.store_relpath({"event_store": {"path": EV.EVENTS_FILENAME}}) == EV.EVENTS_FILENAME
    assert EV.store_relpath({}) == EV.EVENTS_FILENAME
    assert EV.store_relpath(None) == EV.EVENTS_FILENAME
    with pytest.raises(EV.EventStoreConfigError, match="event_store"):
        EV.store_relpath({"event_store": None})


def test_sel101_no_reader_outside_the_events_module_reads_the_store_path_key():
    """Every reader goes through `events.store_relpath`; none reads the block's `path` or carries the literal default.
    (`reconcile.governed_paths` returns a dict keyed by the class name `event_store`; reading that dict is not this.)"""
    pattern = re.compile(r"""["']event_store["'].*\.get\(\s*["']path["']|\bEVENTS_FILENAME\b""")
    hits = []
    for f in sorted(SELDON_PKG.rglob("*.py")):
        if f.name == "events.py" and f.parent.name == "core":
            continue
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if pattern.search(line):
                hits.append(f"{f.relative_to(ROOT)}:{n}: {line.strip()}")
    assert hits == [], "\n".join(hits)


# ================================================================== F-09: the holder record does not move with TMPDIR

def test_sel101_the_holder_record_is_found_under_a_different_tmpdir(tmp_path, monkeypatch):
    store = tmp_path / EV.EVENTS_FILENAME
    store.write_text("", encoding="utf-8")
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    monkeypatch.setenv("TMPDIR", str(tmp_path / "a"))
    monkeypatch.setattr(tempfile, "tempdir", None)
    written = EV._holder_path(store)
    with EV.store_lock(store):
        monkeypatch.setenv("TMPDIR", str(tmp_path / "b"))
        monkeypatch.setattr(tempfile, "tempdir", None)
        assert EV._holder_path(store) == written
        assert f"pid {os.getpid()}" in EV.holder_of(store), EV.holder_of(store)
    assert not str(written).startswith(str(tmp_path)), written


def test_sel101_the_holder_directory_is_the_users_own(tmp_path):
    store = tmp_path / EV.EVENTS_FILENAME
    store.write_text("", encoding="utf-8")
    with EV.store_lock(store):
        d = EV._holder_path(store).parent
        st = d.stat()
        assert st.st_uid == os.getuid() and (st.st_mode & 0o077) == 0, oct(st.st_mode)


# ================================================================== F-10 and F-14: the store-lock notice

@pytest.fixture
def dispatch_project(tmp_path):
    from tests.dispatch_scaffold import make_project
    return make_project(tmp_path)


def _lease(p: Path, pid: int, store_code) -> None:
    lease = p / ".seldon" / "dispatch.lock"
    lease.parent.mkdir(parents=True, exist_ok=True)
    body = {"holder": f"dispatcher:h:{pid}", "pid": pid, "acquired_at": "2026-12-02T00:00:00Z"}
    if store_code is not None:
        body["store_code"] = store_code
    lease.write_text(json.dumps(body), encoding="utf-8")


def test_sel101_a_lease_records_the_store_code_it_runs(tmp_path):
    from seldon.core import dispatch as D
    with D.Lease(tmp_path / "dispatch.lock"):
        body = D.read_lease(tmp_path / "dispatch.lock")
    assert body["store_code"] == EV.store_code(), body
    assert {Path(f).name for f in body["store_code"]["files"]} == {"events.py", "kept_events.py"}, body


def test_sel101_the_notice_is_silent_when_the_holders_store_code_is_on_disk(dispatch_project):
    from seldon.commands import go as G
    _lease(dispatch_project, os.getpid(), EV.store_code())
    assert G._get_store_lock_notice(str(dispatch_project)) is None


def test_sel101_a_touched_file_with_the_same_bytes_gives_no_notice(dispatch_project, tmp_path):
    """REVIEW-008 F-14: a checkout that touches the store modules without changing them is not newer code."""
    from seldon.commands import go as G
    copy = tmp_path / "events_copy.py"
    copy.write_bytes(Path(EV.__file__).read_bytes())
    code = EV.store_code(files=[copy])
    _lease(dispatch_project, os.getpid(), code)
    future = time.time() + 3600
    os.utime(copy, (future, future))
    assert G._get_store_lock_notice(str(dispatch_project)) is None
    copy.write_bytes(copy.read_bytes() + b"\n# changed\n")
    notice = G._get_store_lock_notice(str(dispatch_project))
    assert notice and f"pid {os.getpid()}" in notice, notice


def test_sel101_a_holder_that_recorded_no_store_code_is_named(dispatch_project):
    from seldon.commands import go as G
    _lease(dispatch_project, os.getpid(), None)
    notice = G._get_store_lock_notice(str(dispatch_project))
    assert notice and "recorded no digest" in notice, notice


def test_sel101_the_notice_says_what_kickstart_ends_and_whose_step_it_is(dispatch_project):
    """REVIEW-008 F-10: every agent reads `seldon go`; the remedy is the operator's."""
    from seldon.commands import go as G
    _lease(dispatch_project, os.getpid(), {"digest": "0" * 16, "files": [EV.__file__]})
    notice = G._get_store_lock_notice(str(dispatch_project))
    assert notice, notice
    assert "operator's step" in notice and "not an agent's" in notice, notice
    assert "ends the running pass" in notice and "dispatched session" in notice, notice
    assert "launchctl kickstart -k gui/$(id -u)/" in notice, notice


def test_sel101_a_dead_holder_gives_no_notice(dispatch_project):
    from seldon.commands import go as G
    dead = subprocess.run([sys.executable, "-c", "import os; print(os.getpid())"], capture_output=True, text=True)
    _lease(dispatch_project, int(dead.stdout), {"digest": "0" * 16, "files": [EV.__file__]})
    assert G._get_store_lock_notice(str(dispatch_project)) is None


# ================================================================== F-11: the registration commits only its own lines

def _store_repo(tmp_path) -> Path:
    from tests.dispatch_scaffold import git
    p = tmp_path / "repo"
    p.mkdir()
    git(p, "init", "-q", "-b", "main")
    git(p, "config", "user.email", "t@t")
    git(p, "config", "user.name", "t")
    (p / EV.EVENTS_FILENAME).write_text("", encoding="utf-8")
    git(p, "add", "-A")
    git(p, "commit", "-q", "-m", "init")
    return p


def test_sel101_a_concurrent_line_of_the_registering_actor_is_not_the_registrations(tmp_path):
    from seldon.commands import cc
    from seldon.core import dispatch as D
    p = _store_repo(tmp_path)
    before = D.appended_events(p, EV.EVENTS_FILENAME)
    with EV.capture_appends() as own:
        EV.append_event(p, EV.make_event("artifact_created", "dispatcher", "accepted", {"artifact_id": "t1"}))
        # Another dispatcher process's line, same actor: not appended in this capture.
        subprocess.run([sys.executable, "-c",
                        "import sys; from seldon.core import events as E; "
                        "E.append_event(sys.argv[1], E.make_event('ooda_ok', 'dispatcher', 'accepted', {}))", str(p)],
                       check=True, env={**os.environ, "PYTHONPATH": str(ROOT)})
    out = cc._commit_registration_lines(p, {}, "cc_tasks/t.md", "t1" * 4, before, own)
    assert out == {"committed": False, "reason": "foreign_lines", "foreign_events": ["ooda_ok"]}, out


def test_sel101_the_registrations_own_lines_are_committed(tmp_path):
    from seldon.commands import cc
    from seldon.core import dispatch as D
    from tests.dispatch_scaffold import git
    p = _store_repo(tmp_path)
    before = D.appended_events(p, EV.EVENTS_FILENAME)
    with EV.capture_appends() as own:
        EV.append_events(p, [EV.make_event("artifact_created", "dispatcher", "accepted", {"artifact_id": "t1"}),
                             EV.make_event("link_created", "governed_sync", "accepted", {})])
    out = cc._commit_registration_lines(p, {}, "cc_tasks/t.md", "t1" * 4, before, own)
    assert out.get("committed"), out
    assert git(p, "status", "--porcelain").stdout == ""


def test_sel101_nested_captures_each_see_their_appends(tmp_path):
    with EV.capture_appends() as outer:
        a = EV.make_event("x", "a", "accepted", {})
        EV.append_event(tmp_path, a)
        with EV.capture_appends() as inner:
            b = EV.make_event("y", "b", "accepted", {})
            EV.append_event(tmp_path, b)
    assert outer == {a["event_id"], b["event_id"]} and inner == {b["event_id"]}


# ================================================================== F-13: link_created projects idempotently

def test_sel101_create_link_merges_on_from_rel_to():
    import inspect
    from seldon.core import graph
    src = inspect.getsource(graph.create_link)
    assert "MERGE (a)-[r:" in src and "CREATE (a)-[r:" not in src, src


@pytest.mark.usefixtures("neo4j_available")
def test_sel101_a_replay_of_two_identical_link_created_lines_is_one_edge(tmp_path, neo4j_driver, clean_test_db):
    from seldon.core.sync import full_replay
    from tests.dispatch_scaffold import NEO4J_DB
    p = tmp_path / "proj"
    p.mkdir()
    a, b = "sel101-a", "sel101-b"
    lines = [EV.make_event("artifact_created", "t", "accepted",
                           {"artifact_id": i, "artifact_type": "ResearchTask", "properties": {"name": i}})
             for i in (a, b)]
    link = {"from_id": a, "to_id": b, "rel_type": "precedes", "properties": {}}
    lines += [EV.make_event("link_created", "t", "accepted", dict(link)) for _ in range(2)]
    EV.append_events(p, lines)
    full_replay(p, neo4j_driver, NEO4J_DB)
    with neo4j_driver.session(database=NEO4J_DB) as s:
        n = s.run("MATCH (:Artifact {artifact_id: $a})-[r:PRECEDES]->(:Artifact {artifact_id: $b}) RETURN count(r) AS n",
                  a=a, b=b).single()["n"]
    assert n == 1
    # A removal ends it and a later assertion makes it again: the log's order decides.
    EV.append_events(p, [EV.make_event("link_removed", "t", "accepted", dict(link)),
                         EV.make_event("link_created", "t", "accepted", dict(link))])
    full_replay(p, neo4j_driver, NEO4J_DB)
    with neo4j_driver.session(database=NEO4J_DB) as s:
        n = s.run("MATCH (:Artifact {artifact_id: $a})-[r:PRECEDES]->(:Artifact {artifact_id: $b}) RETURN count(r) AS n",
                  a=a, b=b).single()["n"]
    assert n == 1
