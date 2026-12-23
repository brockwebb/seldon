"""SEL-142 Part B (factory filing 4584424b items 2 and 3; ADDENDUM 01): a replay says what it lands, and its held notice
names it.

A `**Lands:** <task number, 8-hex id or stem>` header (and nothing else since SEL-274, REVIEW-016 F-20)
becomes a `lands` edge to the blocked task, carrying its kept branch, at registration; a lands header naming no blocked
task is refused by name before anything is created (`lands_not_blocked`). `Lands` is one of SEL-138's work keys, so a
second open task landing the same blocked task is refused `work_taken` as a second replay is. A `dispatch_held` ring for
a blocked task that an open task lands names that task, is the coordinator's, is not sent to the operator, and its
remedy names the replay, not a redrive.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml

from seldon.commands import cc
from seldon.commands import dispatch as S
from seldon.core import dispatch as D
from seldon.core import filing as F
from seldon.core.artifacts import update_artifact
from seldon.core.events import append_event, make_event
from tests.test_num001r_task_numbers_allocated import DOMAIN, repo  # noqa: F401  (fixture)
from tests.testdb import TEST_DATABASE

BRANCH = "worktree-velvety-wondering-sunrise"
STEM = "2026-12-01_SEL-076_merge_evidence"


def _text(token: str, header: str = "", body: str = "") -> str:
    head = f"# {token}: a piece of work\n\n**Date:** 2026-12-04\n"
    if header:
        head += f"{header}\n"
    return head + f"\n## Steps\n\n{body or 'Do the thing.'}\n"


# ================================================================================================ the readers (no graph)

def test_a_lands_header_is_read_as_its_task_refs():
    assert F.lands_refs(_text("SEL-090", "**Lands:** `SEL-076` (9b6db42b)")) == ["SEL-076", "9b6db42b"]


def test_lands_is_a_work_key_even_where_the_supersedes_labels_are_configured():
    config = {F.CONFIG_BLOCK: {"supersedes_headers": ["Supersedes"]}}
    assert F.superseded_refs(_text("SEL-090", "**Lands:** SEL-076"), config) == ["SEL-076"]
    assert "Lands" in F.SUPERSEDES_HEADERS_DEFAULT


def test_the_landed_remedy_names_the_replay_and_no_redrive():
    remedy = D.landed_remedy([{"task_id": "c3c99330aaaa", "name": "REVIEW-006-F1R"}])
    assert "REVIEW-006-F1R (c3c99330)" in remedy and "redrive" in remedy and "do not redrive" in remedy


# ================================================================================================ registration

neo4j = pytest.mark.usefixtures("neo4j_available", "clean_test_db")


def _register(repo: Path, driver, name: str, text: str) -> dict:
    p = repo / "cc_tasks" / name
    p.write_text(text, encoding="utf-8")
    config = yaml.safe_load((repo / "seldon.yaml").read_text(encoding="utf-8"))
    return cc.register_task_file(project_dir=repo, config=config, driver=driver, database=TEST_DATABASE,
                                 domain_config=DOMAIN, session_id=None, task_path=p, allow_untracked=True)


def _set_state(repo: Path, driver, artifact_id: str, state: str) -> None:
    update_artifact(project_dir=repo, driver=driver, database=TEST_DATABASE, artifact_id=artifact_id,
                    properties={"state": state}, actor="dispatcher", authority="accepted")


def _blocked_with_kept_branch(repo: Path, driver) -> dict:
    root = _register(repo, driver, f"{STEM}.md", _text("SEL-076"))
    append_event(repo, make_event("worktree_kept", "dispatcher", "accepted",
                                  {"task_id": root["artifact_id"], "branch": BRANCH, "outcome": "kept"}))
    _set_state(repo, driver, root["artifact_id"], "blocked")
    return root


def _edges(driver) -> list:
    with driver.session(database=TEST_DATABASE) as s:
        return s.run("MATCH (r:ResearchTask)-[e:LANDS]->(b:ResearchTask) RETURN r.artifact_id AS src, "
                     "b.artifact_id AS dst, e.branch AS branch, e.via AS via").data()


def _count(driver, suffix: str) -> int:
    with driver.session(database=TEST_DATABASE) as s:
        return s.run("MATCH (t:ResearchTask) WHERE t.source_file ENDS WITH $s RETURN count(t) AS n",
                     s=suffix).single()["n"]


@neo4j
def test_a_lands_header_writes_an_edge_to_the_blocked_task_and_its_kept_branch(repo, neo4j_driver):
    root = _blocked_with_kept_branch(repo, neo4j_driver)
    replay = _register(repo, neo4j_driver, "2026-12-02_SEL-076R_replay.md", _text("SEL-076R", "**Lands:** SEL-076"))
    assert replay["lands"] == [root["artifact_id"]]
    assert _edges(neo4j_driver) == [{"src": replay["artifact_id"], "dst": root["artifact_id"], "branch": BRANCH,
                                     "via": "header"}]
    assert F.landing_tasks(neo4j_driver, TEST_DATABASE) == {replay["artifact_id"]}
    landed = F.landed_by(neo4j_driver, TEST_DATABASE, [root["artifact_id"]])
    assert [x["task_id"] for x in landed[root["artifact_id"]]] == [replay["artifact_id"]]


@neo4j
def test_naming_the_blocked_tasks_kept_branch_writes_no_edge_without_a_header(repo, neo4j_driver):
    # SEL-274 (REVIEW-016 F-20) changed this pin: SEL-142 wrote an edge here, so a diagnosis quoting the branch was
    # ordered as finished work. No reading of prose tells "land X" from "do not land X"; the header does.
    _blocked_with_kept_branch(repo, neo4j_driver)
    _register(repo, neo4j_driver, "2026-12-02_SEL-090_replay.md",
              _text("SEL-090", body=f"Land the kept branch `{BRANCH}`."))
    assert _edges(neo4j_driver) == []


@neo4j
def test_a_branch_whose_own_task_is_not_blocked_writes_no_edge(repo, neo4j_driver):
    root = _register(repo, neo4j_driver, f"{STEM}.md", _text("SEL-076"))
    append_event(repo, make_event("worktree_kept", "dispatcher", "accepted",
                                  {"task_id": root["artifact_id"], "branch": BRANCH, "outcome": "kept"}))
    _register(repo, neo4j_driver, "2026-12-02_SEL-090_replay.md", _text("SEL-090", body=f"Land `{BRANCH}`."))
    assert _edges(neo4j_driver) == []


@neo4j
@pytest.mark.parametrize("state", [None, "accepted"])
def test_a_lands_header_naming_no_blocked_task_is_refused_by_name_and_writes_nothing(repo, neo4j_driver, state):
    if state:
        root = _register(repo, neo4j_driver, f"{STEM}.md", _text("SEL-076"))
        _set_state(repo, neo4j_driver, root["artifact_id"], state)
    with pytest.raises(ValueError, match=rf"{F.LANDS_NOT_BLOCKED}: .*SEL-076"):
        _register(repo, neo4j_driver, "2026-12-02_SEL-090_replay.md", _text("SEL-090", "**Lands:** SEL-076"))
    assert _count(neo4j_driver, "SEL-090_replay.md") == 0
    assert _edges(neo4j_driver) == []


@neo4j
@pytest.mark.parametrize("form", ["number", "id", "stem"])
def test_a_second_open_task_landing_the_same_blocked_task_is_refused_work_taken(repo, neo4j_driver, form):
    root = _blocked_with_kept_branch(repo, neo4j_driver)
    first = _register(repo, neo4j_driver, "2026-12-02_SEL-090_replay.md", _text("SEL-090", "**Lands:** SEL-076"))
    ref = {"number": "SEL-076", "id": root["artifact_id"][:8], "stem": STEM}[form]
    with pytest.raises(ValueError, match=rf"{F.WORK_TAKEN}: .*SEL-090 {first['artifact_id'][:8]}"):
        _register(repo, neo4j_driver, "2026-12-02_SEL-091_replay_again.md", _text("SEL-091", f"**Lands:** {ref}"))
    assert _count(neo4j_driver, "SEL-091_replay_again.md") == 0


@neo4j
def test_a_landing_task_that_ended_no_longer_lands(repo, neo4j_driver):
    root = _blocked_with_kept_branch(repo, neo4j_driver)
    replay = _register(repo, neo4j_driver, "2026-12-02_SEL-090_replay.md", _text("SEL-090", "**Lands:** SEL-076"))
    _set_state(repo, neo4j_driver, replay["artifact_id"], "withdrawn")
    assert F.landing_tasks(neo4j_driver, TEST_DATABASE) == set()
    assert F.landed_by(neo4j_driver, TEST_DATABASE, [root["artifact_id"]]) == {}


# ================================================================================================ the held notice

T0 = datetime(2026, 12, 2, 7, 22, 53, tzinfo=timezone.utc)


def _ring(monkeypatch, tmp_path, project_dir, driver, blocked: dict) -> tuple[list, list]:
    monkeypatch.setenv(D.HELD_STATE_ENV, str(tmp_path / "held.json"))
    monkeypatch.setattr(S, "_blocked_tasks", lambda *_a: blocked)
    events, notified = [], []
    monkeypatch.setattr(S, "_emit", lambda _p, _s, kind, payload: events.append((kind, payload)))
    monkeypatch.setattr(S, "_run_notifier", lambda *a, **k: notified.append(k.get("label")))
    for minutes in (0, 20):
        monkeypatch.setattr(S, "_utcnow", lambda m=minutes: T0 + timedelta(minutes=m))
        S._held(project_dir, "s1", {"branch": "main"}, driver, TEST_DATABASE, False)
    return [p for k, p in events if k == D.EVENT_HELD], notified


@neo4j
def test_a_held_ring_for_a_landed_task_names_the_replay_and_is_the_coordinators(repo, neo4j_driver, monkeypatch,
                                                                               tmp_path):
    root = _blocked_with_kept_branch(repo, neo4j_driver)
    replay = _register(repo, neo4j_driver, "2026-12-02_SEL-076R_replay.md", _text("SEL-076R", "**Lands:** SEL-076"))
    blocked = {root["artifact_id"]: {"blocked_at": T0.isoformat(), "name": "SEL-076", "source_file": f"{STEM}.md",
                                     "reason": "dispatcher: merge_blocked (exit 0)"}}
    rings, notified = _ring(monkeypatch, tmp_path, repo, neo4j_driver, blocked)
    assert len(rings) == 1
    ring = rings[0]
    assert ring["owner"] == D.HELD_OWNER_COORDINATOR
    assert [x["task_id"] for x in ring["landed_by"]] == [replay["artifact_id"]]
    assert replay["artifact_id"][:8] in ring["remedy"] and "do not redrive" in ring["remedy"]
    assert ring["escalated"] is False
    assert notified == []


@neo4j
def test_a_held_ring_with_no_lander_is_still_a_persons(repo, neo4j_driver, monkeypatch, tmp_path):
    root = _blocked_with_kept_branch(repo, neo4j_driver)
    blocked = {root["artifact_id"]: {"blocked_at": T0.isoformat(), "name": "SEL-076", "source_file": f"{STEM}.md",
                                     "reason": "dispatcher: merge_blocked (exit 0)"}}
    rings, notified = _ring(monkeypatch, tmp_path, repo, neo4j_driver, blocked)
    assert rings[0]["owner"] == D.HELD_OWNER_PERSON and "landed_by" not in rings[0]
    assert "redrive" in rings[0]["remedy"]
    assert notified == ["held"]
