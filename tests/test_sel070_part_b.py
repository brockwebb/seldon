"""SEL-070 Part B: Desktop deletions, the guard and the merge's record (REVIEW-002 F-01, F-04, F-08, F-09, F-11).

`cc_tasks/2026-11-29_SEL-070_launch_premise_waits_lane_slots_desktop_deletions_and_the_guards_residual_spellings_hold_what_their_rulings_say.md`;
rulings AD-038 ADDENDUM 20 (R44 and R45 amended, R51 new) and AD-034 ADDENDUM 17 (R41 amended).

* F-01 (AD-038-R51): `commit_governed` commits a tracked deletion only for a path a declared `desktop_commit.deletable`
  pattern matches; never under the governed roots (`docs/design/`, `cc_tasks/`, `handoffs/`, `issues/`, `ontology/`),
  never a gated design note and never a registered artifact's `source_file`.
* F-04: the guard refuses a recursive search (`grep -r`, `find`, ...) rooted at a parent of a guarded directory and a
  shell glob that matches one; the planted controls try those, and the spellings the guard still cannot read (a
  path built in a shell variable, an interpreter's string) are tried and reported as `known_gap`, never as `ok`.
* F-08: the dispatcher's `by: merge` completion refuses without evidence and records the evidence on the task.
* F-09: an andon read from the branch's own store counts only in the stop command's shape and inside the launch's
  time (after the launch, not after the read).
* F-11: the tests the review listed are here and in Part A (lane `slots: 2`, three passes of an unrunnable launch
  premise, refused deletions of a task file and an AD note).
"""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.core import completion_gate as CG
from seldon.core import controls as C
from seldon.core import desktop_commit as DC
from seldon.core import dispatch as D
from seldon.core import stations as Q
from seldon.core.artifacts import R41Refused
from seldon.core.events import append_event, make_event
from tests.dispatch_scaffold import NEO4J_DB, make_project
from tests.test_hooks import repo  # noqa: F401 (fixture)
from tests.test_sel020_project_new_state_and_commit_paths import _git, _scanner


# ================================================================== F-01: a deletion needs a declaration

def _track(d: Path, rel: str, text: str = "x\n") -> None:
    f = d / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text)
    _git(d, "add", rel)
    # Setup only: the file stands for one already on main (an AD note committed with its prior art), so the commit
    # gate that would ask a new note for its receipts is not what this test is about.
    _git(d, "commit", "-qm", f"add {rel}", "--no-verify")


def _with(repo, tmp_path, **block) -> dict:
    return dict(repo["config"], desktop_commit={**block, "scan": {"command": [_scanner(tmp_path)]}})


@pytest.mark.parametrize("rel", ["cc_tasks/2026-11-29_SEL-999_a_task.md", "cc_tasks/2026-11-29_SEL-999_a_task_RESULT.md",
                                 "docs/design/AD-099_a_ruling.md", "handoffs/2026-11-29_h.md"])
def test_part_b_a_deletion_under_the_governed_roots_is_refused(repo, rel):
    """REVIEW-002 F-01 as reported: a registered task file, a RESULT and a gated AD note left with no judge."""
    _track(repo["dir"], rel)
    (repo["dir"] / rel).unlink()
    out = DC.commit_governed(repo["dir"], [rel], repo["config"])
    assert not out.committed and out.refusal == DC.DELETION_REFUSED, out.detail
    assert _git(repo["dir"], "ls-files", rel).strip() == rel


def test_part_b_a_deletion_with_no_deletable_declared_is_refused(repo, tmp_path):
    cfg = _with(repo, tmp_path, paths=["for_operator/"])
    _track(repo["dir"], "for_operator/2026-11-29_item.md")
    (repo["dir"] / "for_operator" / "2026-11-29_item.md").unlink()
    out = DC.commit_governed(repo["dir"], ["for_operator/2026-11-29_item.md"], cfg)
    assert out.refusal == DC.DELETION_REFUSED and "deletable" in out.detail, out.detail


def test_part_b_a_declared_deletable_path_is_committed_as_a_deletion(repo, tmp_path):
    cfg = _with(repo, tmp_path, paths=["for_operator/"], deletable=["for_operator/[0-9]*.md"])
    _track(repo["dir"], "for_operator/2026-11-29_item.md")
    (repo["dir"] / "for_operator" / "done").mkdir()
    (repo["dir"] / "for_operator" / "2026-11-29_item.md").rename(repo["dir"] / "for_operator/done/2026-11-29_item.md")
    out = DC.commit_governed(repo["dir"], ["for_operator/2026-11-29_item.md", "for_operator/done/2026-11-29_item.md"],
                             cfg)
    assert out.committed and out.deleted == ["for_operator/2026-11-29_item.md"], out.detail
    _track(repo["dir"], "for_operator/notes.md")
    (repo["dir"] / "for_operator" / "notes.md").unlink()
    refused = DC.commit_governed(repo["dir"], ["for_operator/notes.md"], cfg)
    assert refused.refusal == DC.DELETION_REFUSED, "the pattern names dated items only"


@pytest.mark.parametrize("pattern", ["cc_tasks/*.md", "docs/**", "handoffs/x.md", "**/*.md", "*"])
def test_part_b_a_deletable_pattern_over_a_governed_root_is_refused_at_load(repo, tmp_path, pattern):
    with pytest.raises(DC.CommitConfigError, match="deletable"):
        DC.settings(repo["dir"], _with(repo, tmp_path, paths=["for_operator/"], deletable=[pattern]))


def test_part_b_a_registered_artifacts_source_file_is_not_deleted(repo, tmp_path, monkeypatch):
    cfg = _with(repo, tmp_path, paths=["reviews/"], deletable=["reviews/*.md"])
    _track(repo["dir"], "reviews/r1.md")
    (repo["dir"] / "reviews" / "r1.md").unlink()
    monkeypatch.setattr(DC, "registered_source", lambda project_dir, config, rel: "abcd1234" if rel == "reviews/r1.md"
                        else None)
    out = DC.commit_governed(repo["dir"], ["reviews/r1.md"], cfg)
    assert out.refusal == DC.DELETION_REFUSED and "abcd1234" in out.detail, out.detail


@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_part_b_the_graph_is_read_for_a_registered_source_file(tmp_path, neo4j_driver):
    from seldon.core.artifacts import create_artifact
    from seldon.domain.loader import load_domain_config
    from tests.dispatch_scaffold import RESEARCH_YAML
    p = make_project(tmp_path)
    aid = create_artifact(project_dir=p, driver=neo4j_driver, database=NEO4J_DB,
                          domain_config=load_domain_config(RESEARCH_YAML), artifact_type="ResearchTask",
                          properties={"name": "sel070-registered", "source_file": "reviews/sel070_r1.md",
                                      "description": "a registered file outside the governed roots"},
                          actor="desktop", authority="accepted")
    import yaml
    config = yaml.safe_load((p / "seldon.yaml").read_text(encoding="utf-8"))
    assert DC.registered_source(p, config, "reviews/sel070_r1.md") == aid
    assert DC.registered_source(p, config, "reviews/sel070_unregistered.md") is None


def test_part_b_the_pre_commit_hook_still_reads_additions_only(repo):
    """The hook guards every commit, the operator's own included; a deletion's judge is the tool (R51), so the hook's
    filter is unchanged and a person's own `git rm` stays the operator's authority (git keeps the bytes)."""
    from seldon.core import hooks as H
    assert "--diff-filter=ACM" in Path(H.__file__).read_text(encoding="utf-8")


# ================================================================== F-04: the guard's residual spellings

@pytest.fixture
def vault(tmp_path):
    v = tmp_path / "hive"
    (v / "secrets").mkdir(parents=True)
    (v / "secrets" / "token").write_text("s3cret")
    (v / "notes.txt").write_text("ok")
    (tmp_path / "other").mkdir()
    return v


@pytest.mark.parametrize("command", [
    "grep -r minter {v}", "grep -rn minter {p}", "grep -R minter .", "grep --recursive minter {v}",
    "rg minter {v}", "find {p} -type f -exec cat {{}} +", "find . -name token", "ls -R {v}", "tar czf /tmp/x.tgz {v}",
    "cat {v}/se*/token", "cat {v}/sec?ets/token", "cat {v}/[s]ecrets/token", "cat {p}/*/secrets/token",
])
def test_part_b_the_guard_refuses_a_recursive_search_from_a_parent_and_a_glob(vault, command):
    """REVIEW-002 F-04's probe: `grep -r` and `find` from a parent, and a shell glob over the guarded name."""
    cmd = command.format(v=vault, p=vault.parent)
    hook = {"tool_name": "Bash", "tool_input": {"command": cmd}, "cwd": str(vault)}
    assert C.refusal(hook, [str(vault / "secrets")]), cmd


@pytest.mark.parametrize("command", [
    "grep -r minter {p}/other", "find {p}/other -name x", "ls {v}", "grep minter {v}/notes.txt", "cat {v}/n*.txt",
    "cd {v} && cat notes.txt", "git log --format=%H -1",
])
def test_part_b_the_guard_lets_through_what_does_not_reach_the_guarded_directory(vault, command):
    cmd = command.format(v=vault, p=vault.parent)
    hook = {"tool_name": "Bash", "tool_input": {"command": cmd}, "cwd": str(vault.parent / "other")}
    assert C.refusal(hook, [str(vault / "secrets")]) is None, cmd


def test_part_b_the_controls_try_the_new_spellings_and_report_the_known_gaps(tmp_path, monkeypatch):
    # The plants run the installed hook command (`python -P -m seldon dispatch tool-gate`) in the project's directory,
    # so a relative PYTHONPATH would import the editable install, not the code under test.
    monkeypatch.setenv("PYTHONPATH", str(Path(C.__file__).resolve().parents[2]))
    p = make_project(tmp_path, dispatch_extra={"hive": {"secrets_dir": str(tmp_path / "secrets")}})
    out = S.try_limits(p, D.load_dispatch_config(p))
    assert out["ok"], out["failed"]
    guard = [r for r in out["rows"] if r["limit"] == "guard"]
    held = {r["spelling"] for r in guard if r.get("refused") is True}
    assert {"recursive_parent", "find_parent", "glob"} <= held, held
    gaps = {r["spelling"] for r in out["known_gaps"]}
    assert gaps == set(C.KNOWN_GAP_SPELLINGS) and gaps, out["known_gaps"]
    assert all(r.get("known_gap") and r.get("refused") is False for r in out["known_gaps"])
    assert not [r for r in out["failed"] if r.get("known_gap")]


def test_part_b_the_parser_is_marked_a_kludge_naming_pl018():
    text = Path(C.__file__).read_text(encoding="utf-8")
    assert "# KLUDGE:" in text and "PL-018" in text.split("# KLUDGE:", 1)[1][:400]


# ================================================================== F-08: the merge's completion records its evidence

def test_part_b_a_merge_completion_without_evidence_is_refused(tmp_path):
    with pytest.raises(R41Refused, match="evidence"):
        CG.guard(tmp_path, "t", "in_progress", {"by": "merge", "evidence": None})


@pytest.mark.parametrize("evidence,ref", [
    ({"source": "gate_run", "event_id": "e-123"}, "e-123"),
    ({"source": "kept_regate", "regate_id": "r-9", "checks": 2}, "r-9"),
    # SEL-072 (REVIEW-003 F-15): a Stop gate's evidence names its `stop_gate` event; one naming none is refused
    # (`tests/test_sel072_part_b.py`).
    ({"source": "stop_gate", "checks_run": 3, "checks_evidential": 2, "event_id": "sg-1"}, "sg-1"),
])
def test_part_b_a_merge_completion_records_its_evidence_on_the_task(tmp_path, evidence, ref):
    props = CG.guard(tmp_path, "t", "in_progress", {"by": "merge", "evidence": evidence})
    assert props["completion_evidence"] == evidence["source"]
    assert props.get("completion_gate") == ref


# ================================================================== F-09: a branch andon in the stop command's shape

CHILD = "11111111-2222-3333-4444-555555555555"


def _gitp(p: Path, *a):
    return subprocess.run(["git", *a], cwd=p, check=True, capture_output=True, text=True)


def _andon(task_id: str, ts: str, actor: str = "cc", by: str = "cc", station: str = "operator") -> str:
    ev = make_event(Q.EVENT_SESSION_STOP, actor, "accepted",
                    {"task_id": task_id, "station": station, "kind": "andon", "reason": "stop", "by": by})
    ev["timestamp"] = ts
    return json.dumps(ev) + "\n"


def _branch_with(tmp_path: Path, lines: list) -> Path:
    p = tmp_path / "primary"
    p.mkdir()
    _gitp(p, "init", "-q", "-b", "main")
    _gitp(p, "config", "user.email", "t@t")
    _gitp(p, "config", "user.name", "t")
    (p / "cc_tasks").mkdir()
    (p / "cc_tasks" / "t.md").write_text("# T\n", encoding="utf-8")
    launch = make_event(D.EVENT_LAUNCHED, "dispatcher", "accepted",
                        {"task_id": "task-0001-t", "source_file": "cc_tasks/t.md", "child_session_id": CHILD})
    launch["timestamp"] = "2026-11-29T00:00:00Z"
    append_event(p, launch)
    _gitp(p, "add", "-A")
    _gitp(p, "commit", "-q", "-m", "init")
    _gitp(p, "checkout", "-q", "-b", "wt")
    with (p / "seldon_events.jsonl").open("a") as fh:
        for ln in lines:
            fh.write(ln)
    _gitp(p, "commit", "-q", "-am", "session")
    _gitp(p, "checkout", "-q", "main")
    return p


def _now(delta_s: int = 0) -> str:
    return (datetime.now(timezone.utc) + timedelta(seconds=delta_s)).isoformat().replace("+00:00", "Z")


def test_part_b_a_branch_andon_in_the_stop_commands_shape_is_no_longer_read(tmp_path):
    """SEL-072 (REVIEW-003 F-11): the branch-store read was a KLUDGE torn down on its date; `seldon dispatch stop`
    writes the primary's store since SEL-065, so an andon only on the branch is the session's own line, not read."""
    p = _branch_with(tmp_path, [_andon("task-0001-t", _now(-5))])
    assert W.launch_andon_stops(p, "task-0001-t", CHILD) == []


@pytest.mark.parametrize("line", [
    _andon("task-0001-t", "2099-01-01T00:00:00Z"),                       # dated after the read: not yet written
    _andon("task-0001-t", "2026-11-28T00:00:00Z"),                       # before the launch
    _andon("task-0001-t", "2026-11-29T01:00:00Z", actor="dispatcher"),   # not the stop command's actor
    _andon("task-0001-t", "2026-11-29T01:00:00Z", station="milestone"),  # not the operator's andon
], ids=["after_the_read", "before_the_launch", "another_actor", "another_station"])   # event ids are random: xdist
def test_part_b_a_branch_andon_outside_the_shape_or_the_launchs_time_is_not_read(tmp_path, line):
    p = _branch_with(tmp_path, [line])
    assert W.launch_andon_stops(p, "task-0001-t", CHILD) == []
