"""REVIEW-027: the tests that show the queued findings, red on 938c4a82. SEL-368 moves them into its own test file.

Run from the repository root (they sit outside `tests/`, so its fixtures are named):
`python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest -p tests.conftest -p no:cacheprovider <this file>`
"""
from __future__ import annotations

import subprocess

import pytest

from seldon.commands import dispatch_worktree as W
from seldon.core import dispatch as D
from seldon.core import gate_plan as GP
from seldon.core import redrive as RD
from seldon.core import worktree as WT
from seldon.core.events import read_events
from tests.dispatch_scaffold import NEO4J_DB, git, task_states
from tests.test_a_hold_a_person_set_is_lifted_by_no_pass import _hold, _no_api_key, _two_blocked, dc  # noqa: F401
from tests.test_a_kept_branch_with_bytes_that_are_not_utf8_is_read import (  # noqa: F401
    _candidates, _kept, _payloads, _regate, project)
from tests.test_a_merge_gate_runs_under_mains_settings_now import _commit_yaml, _project, _settings_text


def test_f01_a_cadence_on_main_that_does_not_load_keeps_the_sessions_settings(tmp_path):
    p = _project(tmp_path)
    started = D.load_dispatch_config(p)
    sha = _commit_yaml(p, (p / "seldon.yaml").read_text(encoding="utf-8") + _settings_text(p, cadence=5))
    now = W.gate_settings_at(p, started, sha)
    said = now.pop(GP.SETTINGS_KEY)
    assert now == started and said["read_from"] == "session" and "cadence" in said["why"], said


def test_f01_a_cadence_that_does_not_load_is_the_loaders_own_error(tmp_path):
    p = _project(tmp_path)
    (p / "seldon.yaml").write_text((p / "seldon.yaml").read_text(encoding="utf-8") + _settings_text(p, cadence=5),
                                   encoding="utf-8")
    with pytest.raises(D.DispatchConfigError, match="cadence"):
        D.load_dispatch_config(p)


def test_f02_a_dirty_path_that_is_not_utf8_stops_only_its_own_candidate(project, monkeypatch):  # noqa: F811
    bad, good = _kept(project, "bad", {"b.txt": b"b\n"}), _kept(project, "good", {"g.txt": b"g\n"})
    wt = project / bad["worktree"]
    # Staged, and absent from the disk: how a file system that takes only UTF-8 names shows such a path.
    blob = git(wt, "rev-parse", "HEAD:b.txt").stdout.strip()
    entry = b"100644 " + blob.encode() + b"\tcaf\xe9.txt\0"
    subprocess.run(["git", "update-index", "-z", "--index-info"], cwd=wt, input=entry, check=True)
    assert [p.encode("utf-8", "surrogateescape") for p in WT.dirty_paths(wt)] == [b"caf\xe9.txt"]
    _candidates(monkeypatch, bad, good)
    raised = None
    try:
        _regate(project)
    except UnicodeEncodeError as exc:
        raised = exc.reason             # not re-raised: its message holds a surrogate, which ends an xdist run
    assert raised is None, "the path ended the step"
    recs = {r["task_id"]: r for r in _payloads(project, W.EVENT_REGATED)}
    assert recs[good["task_id"]]["reason"] == "check_failed"
    assert recs[bad["task_id"]]["reason"] == "uncommitted_changes"
    assert recs[bad["task_id"]]["files"] == ["caf\\xe9.txt"]


@pytest.mark.usefixtures("neo4j_available")
def test_f05_one_task_held_during_its_probe_does_not_end_the_redrive_of_the_next(tmp_path, neo4j_driver, dc,  # noqa: F811
                                                                                 monkeypatch):
    w = _two_blocked(tmp_path, neo4j_driver, dc, monkeypatch, "interrupted")
    lifted, probed = [], []
    monkeypatch.setattr(RD, "lift_satisfied_waits", lambda *a, **k: lifted.append(1) or [])

    def probe():
        if not probed:
            _hold(w.p, w.ids["a"])
        probed.append(1)
        return {"ok": True}
    refused = None
    try:
        RD.auto_redrive(w.p, neo4j_driver, NEO4J_DB, dc, probe=probe)
    except RD.RedriveRefused as exc:
        refused = str(exc)
    assert refused is None, refused
    assert task_states(neo4j_driver) == {"a": "blocked", "b": "accepted"}
    assert lifted, "the declared blocks are read after it"
    assert [e["payload"]["task_id"] for e in read_events(w.p) if e["event_type"] == RD.EVENT_REDRIVE] == [w.ids["b"]]
