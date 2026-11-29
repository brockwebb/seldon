"""REVIEW-003 F-05 (class data_loss): the worktree lease must stop naming a session's process group once that session
has exited and been reaped.

SEL-068 records the inspected session's group (`session_pgid`, its pid) in the lease at spawn, so a pass that finds the
supervisor dead can end an orphaned session (`dispatch_worktree._terminate_orphaned_session`). The record was never
cleared. After `_run` returns, the child has been waited for, so its pid is free for the kernel to reuse; the
supervisor then runs the finish and merge (a full gate can take an hour) with the stale pid still in the lease. If the
supervisor dies in that window, the next pass `killpg`s that pid: whatever unrelated process group (another dispatched
session, an operator's shell job) has since been given it. Clearing the field when `_run` returns closes the window:
before then the pid is the live or unreaped child and cannot be reused.

Prior art: pid reuse is why Linux added pidfd (pidfd_open(2), 2019): a bare pid names a process only while its parent
has not reaped it. No Neo4j: `_supervise`'s collaborators are replaced; the lease is a real file.
"""
from __future__ import annotations

import json
from pathlib import Path

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.core import dispatch as D


class _Proc:
    pid = 987_654


def _lease(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_the_lease_stops_naming_the_session_group_once_the_session_has_exited(tmp_path, monkeypatch):
    project = tmp_path
    (project / "cc_tasks").mkdir()
    rel = "cc_tasks/2026-11-29_x.md"
    (project / rel).write_text("# x\n**Network:** none\n", encoding="utf-8")
    cfg = {"log_dir": "logs/dispatch", "lease_dir": ".seldon/leases", "poll_interval_s": 5,
           "worktree_links": []}
    (project / "logs" / "dispatch").mkdir(parents=True)
    lease_path = D.worktree_lease_path(project, cfg, "2026-11-29_x")
    lease_path.parent.mkdir(parents=True)
    lease_path.write_text(json.dumps({"holder": 1, "supervising": True, "pgid": 4242}) + "\n", encoding="utf-8")

    seen = {}

    def fake_run(cmd, cwd, log_path, child, **kw):
        kw["on_spawn"](_Proc())
        seen["during"] = _lease(lease_path).get(W.SESSION_PGID_FIELD)
        return 0

    def fake_finish(*args, **kw):
        seen["at_finish"] = _lease(lease_path)

    monkeypatch.setattr(D, "config_path", lambda p, rel_: Path(p) / rel_)
    monkeypatch.setattr(D, "parse_headers", lambda text: {D.HEADER_NETWORK: "none"})
    monkeypatch.setattr(D, "parse_network", lambda value: {"hosts": []})
    monkeypatch.setattr(S, "_launch_cmd", lambda *a, **k: ["claude"])
    monkeypatch.setattr(S, "_session_settings", lambda *a, **k: None)
    monkeypatch.setattr(S, "_worktree_env", lambda *a, **k: {})
    monkeypatch.setattr(S, "_hive_env", lambda *a, **k: {})
    monkeypatch.setattr(S, "_log_offset", lambda *a, **k: 0)
    monkeypatch.setattr(S, "_run", fake_run)
    monkeypatch.setattr(W, "worktree_prompt", lambda *a, **k: "prompt")
    monkeypatch.setattr(W, "resume_prompt", lambda prompt, plan: prompt)
    monkeypatch.setattr(W, "SUPERVISOR_INSPECTOR", lambda *a, **k: None)
    monkeypatch.setattr(W, "finish_session", fake_finish)

    extra = {"stem": "2026-11-29_x", "source_file": rel, "model_spec": {}, "child_session_id": "c",
             "worktree_task": "t"}
    W._supervise(project, {}, None, None, {}, "s", cfg, "t", extra)

    assert seen["during"] == _Proc.pid          # recorded at spawn, while the child is live or unreaped
    body = seen["at_finish"]
    assert W.SESSION_PGID_FIELD not in body, body  # gone before the finish and merge run
    assert body["pgid"] == 4242 and body["supervising"] is True  # the supervisor's own group is untouched
