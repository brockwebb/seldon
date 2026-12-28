"""SEL-349 (arnold's filing 78169979): a kept branch whose diff is not UTF-8 is read, and a candidate that cannot be read
stops only itself.

The dispatcher hashes a kept branch's diff to know whether the branch changed since its last failed re-gate. It read the
diff as strict UTF-8, so one PDF with no NUL in its first bytes raised out of `regates_awaited` and `regate`, and no
blocked task of arnold was redriven or re-gated for 21 passes. Real git throughout; only the graph's half of
`regate_candidates` is given by hand, except in the end-to-end test, which runs the pass.
"""
from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

import pytest

from seldon.commands import dispatch_worktree as W
from seldon.commands.dispatch import _auto_redrive, dispatch_group
from seldon.core import dispatch as D
from seldon.core import gate_reach as REACH
from seldon.core import redrive as RD
from seldon.core import worktree as WT
from seldon.core.events import read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import NEO4J_DB, RESEARCH_YAML, add_task, git, make_project, register, run_cli, write_stub

#: The head of arnold's `JP285675.pdf`: no NUL, so git takes the file for text, and its second line is not UTF-8.
PDF_HEAD = b"%PDF-1.4\n%\xf6\xe4\xfc\xdf\n"
PARTS = "**Parts:** A 1.0.\n\n## Part A: the work\n\nAcceptance:\n- `check: test -f fix/landed.txt`\n"


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


def _payloads(p, kind):
    return [e["payload"] for e in read_events(p) if e["event_type"] == kind]


def _kept(p: Path, name: str, files: dict) -> dict:
    """A kept worktree whose branch adds `files` (`{path: bytes}`), and the finish that left it."""
    rel = f".claude/worktrees/{name}"
    git(p, "worktree", "add", "-q", "-b", f"worktree-{name}", rel, "main")
    for path, data in files.items():
        dest = p / rel / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    git(p / rel, "add", "-A")
    git(p / rel, "commit", "-q", "-m", f"work of {name}")
    return {"task_id": f"{name}-0000-task", "worktree": rel, "branch": f"worktree-{name}", "mode": "worktree",
            "outcome": "stop_gate_unpassed", "child_session_id": f"session-{name}", "source_file": "cc_tasks/kept.md"}


@pytest.fixture
def project(tmp_path):
    p = make_project(tmp_path)
    add_task(p, "kept", PARTS)
    return p


def _candidates(monkeypatch, *fins):
    monkeypatch.setattr(W, "regate_candidates", lambda *_a, **_k: list(fins))


def _awaited(p):
    return W.regates_awaited(p, D.load_dispatch_config(p), None, "")


def _regate(p, **kw):
    return W.regate(p, {}, None, "", None, "s1", D.load_dispatch_config(p), run_record=True, **kw)


def _unreadable(monkeypatch, name: str, message: str = "planted"):
    """Reading `name`'s worktree raises; every other one is read as it is."""
    real = WT.dirty_paths

    def dirty(repo, *a, **k):
        if Path(repo).name == name:
            raise OSError(message)
        return real(repo, *a, **k)
    monkeypatch.setattr(WT, "dirty_paths", dirty)


# ------------------------------------------------------------------------------------------------ the key

def test_a_branch_with_a_byte_that_is_not_utf8_has_a_key_and_is_read_by_both_steps(project, monkeypatch):
    fin = _kept(project, "pdf", {"a.pdf": PDF_HEAD})
    assert len(W._branch_diff_key(project / fin["worktree"], "main")) == 64
    _candidates(monkeypatch, fin)
    assert _awaited(project) == {fin["task_id"]}
    (rec,) = _regate(project)
    assert (rec["outcome"], rec["reason"]) == ("fail", "check_failed"), rec
    # The reading stands, so neither step takes the branch again.
    assert _awaited(project) == set() and _regate(project) == []


@pytest.mark.parametrize("one, other", [(b"caf\xe9\n", b"caf\xe8\n"), (b"a\r\n", b"a\n")])
def test_two_branches_that_differ_in_one_byte_have_different_keys(project, one, other):
    keys = []
    for name, data in (("one", one), ("other", other)):
        fin = _kept(project, name, {"f.txt": data})
        out = subprocess.run(["git", "diff", "--binary", "main", "HEAD"], cwd=project / fin["worktree"],
                             capture_output=True, check=True).stdout
        keys.append(W._branch_diff_key(project / fin["worktree"], "main"))
        assert keys[-1] == hashlib.sha256(out).hexdigest(), "the key is the hash of the bytes git printed"
    assert keys[0] != keys[1]


def test_an_ordinary_utf8_diff_keeps_the_key_an_earlier_release_recorded(project):
    fin = _kept(project, "plain", {"f.txt": "naïve café\n".encode()})
    wt = project / fin["worktree"]
    before = subprocess.run(["git", "diff", "--binary", "main", "HEAD"], cwd=wt, capture_output=True, text=True,
                            check=True).stdout
    assert W._branch_diff_key(wt, "main") == hashlib.sha256(before.encode("utf-8", "surrogateescape")).hexdigest()


def test_a_diff_git_cannot_print_is_an_error_and_not_the_key_of_nothing(project):
    fin = _kept(project, "plain", {"f.txt": b"x\n"})
    with pytest.raises(WT.WorktreeError, match="merge-base"):
        W._branch_diff_key(project / fin["worktree"], "no-such-branch")


# ------------------------------------------------------------------------------------------------ one bad candidate

def test_a_candidate_that_cannot_be_read_is_named_and_the_others_are_read(project, monkeypatch, capsys):
    bad, good = _kept(project, "bad", {"b.txt": b"b\n"}), _kept(project, "good", {"g.txt": b"g\n"})
    _candidates(monkeypatch, bad, good)
    _unreadable(monkeypatch, "bad")

    assert _awaited(project) == {good["task_id"]}, "the unread one is not left to a re-gate that will not come"
    said = capsys.readouterr().err
    assert bad["task_id"][:8] in said and "OSError: planted" in said, said

    recs = {r["task_id"]: r for r in _regate(project)}
    assert recs[good["task_id"]]["reason"] == "check_failed"
    assert (recs[bad["task_id"]]["outcome"], recs[bad["task_id"]]["reason"]) == ("fail", W.REGATE_UNREADABLE)
    assert recs[bad["task_id"]]["error"] == "OSError: planted"
    said = capsys.readouterr().err
    assert bad["task_id"][:8] in said and "OSError: planted" in said, said

    # Said at every pass, written once.
    assert _regate(project) == []
    assert bad["task_id"][:8] in capsys.readouterr().err
    assert [r["task_id"] for r in _payloads(project, W.EVENT_REGATED)].count(bad["task_id"]) == 1


def test_an_error_after_the_rebase_stops_only_its_own_candidate_and_frees_the_redrive(project, monkeypatch):
    bad, good = _kept(project, "bad", {"b.txt": b"b\n"}), _kept(project, "good", {"g.txt": b"g\n"})
    bad["source_file"] = "cc_tasks/no_such_task.md"
    _candidates(monkeypatch, bad, good)
    assert _awaited(project) == {bad["task_id"], good["task_id"]}
    recs = {r["task_id"]: r["reason"] for r in _regate(project)}
    assert recs == {bad["task_id"]: W.REGATE_UNREADABLE, good["task_id"]: "check_failed"}
    assert bad["task_id"] not in _awaited(project), "as after a failed check, the next pass may redrive it"


def test_an_unreadable_pass_does_not_erase_the_failed_reading_before_it(project, monkeypatch):
    fin = _kept(project, "kept", {"k.txt": b"k\n"})
    _candidates(monkeypatch, fin)
    assert _regate(project)[0]["reason"] == "check_failed"
    with monkeypatch.context() as m:
        _unreadable(m, "kept")
        assert _regate(project)[0]["reason"] == W.REGATE_UNREADABLE
    assert _regate(project) == [], "the branch and main are as they were when its checks failed"


def test_an_explicit_regate_of_an_unreadable_candidate_records_it_each_time(project, monkeypatch):
    fin = _kept(project, "bad", {"b.txt": b"b\n"})
    _candidates(monkeypatch, fin)
    _unreadable(monkeypatch, "bad", "not utf-8: \udcf6")     # a path git printed as bytes; the store is strict UTF-8
    for _ in range(2):
        try:
            out = _regate(project, task_id=fin["task_id"])
        except OSError:
            out = None      # not raised on: its message holds a surrogate, which ends a whole xdist run, not one test
        assert out is not None, "the error left regate"
        (rec,) = out
        assert rec["reason"] == W.REGATE_UNREADABLE and rec["error"] == "OSError: not utf-8: \\udcf6"
    assert len(_payloads(project, W.EVENT_REGATED)) == 2


def test_the_automatic_redrive_runs_and_is_not_told_to_leave_the_unread_task(project, monkeypatch):
    bad, good = _kept(project, "bad", {"b.txt": b"b\n"}), _kept(project, "good", {"g.txt": b"g\n"})
    _candidates(monkeypatch, bad, good)
    _unreadable(monkeypatch, "bad")
    left = []
    monkeypatch.setattr(RD, "auto_redrive", lambda *a, leave, **k: left.append(leave) or [])
    _auto_redrive(project, None, "", None, "s1", D.load_dispatch_config(project))
    assert left == [{good["task_id"]}]


# ------------------------------------------------------------------------------------------------ the shared git reader

def test_the_shared_git_reader_carries_any_byte_and_its_messages_can_be_recorded(project):
    fin = _kept(project, "latin", {"m.py": b"# caf\xe9\ndef f():\n    return 1\n"})
    wt = project / fin["worktree"]
    out = WT.git(wt, "diff", "main", "HEAD").stdout
    assert b"caf\xe9" in out.encode("utf-8", "surrogateescape")
    assert WT.git(wt, "show", "HEAD:m.py").stdout.count("\n") == 3
    said = subprocess.run(["git", "config", "alias.moan", r"!printf 'caf\351\n' >&2; exit 1"], cwd=wt)
    assert said.returncode == 0
    r = WT.git(wt, "moan")
    assert (r.returncode, r.stderr) == (1, "caf\\xe9\n")
    r.stderr.encode("utf-8")


def test_changed_lines_of_a_latin1_source_file_are_read(project):
    src = "# -*- coding: latin-1 -*-\ndef f():\n    return '{}'\n"
    (project / "m.py").write_bytes(src.format("é").encode("latin-1"))
    git(project, "add", "m.py")
    git(project, "commit", "-q", "-m", "latin-1 source")
    fork = git(project, "rev-parse", "HEAD").stdout.strip()
    (project / "m.py").write_bytes(src.format("è").encode("latin-1"))
    assert REACH.changed_lines(project, fork, "m.py")["quals"] == {"f"}


# ------------------------------------------------------------------------------------------------ the pass itself

@pytest.mark.usefixtures("neo4j_available")
def test_a_pass_regates_and_merges_a_kept_branch_that_holds_such_a_file(tmp_path, neo4j_driver):
    p = make_project(tmp_path)
    stem = "sel349_not_utf8"
    add_task(p, stem, PARTS)
    tid = register(p, neo4j_driver, load_domain_config(RESEARCH_YAML), stem, "2026-12-27T00:00:00Z")
    write_stub(p, {stem: {"write": {"out/work.txt": "work\n"}, "part_complete": ["A"], "stop_hook": True, "exit": 0}})
    res = run_cli(p, dispatch_group, ["once"])
    fin = _payloads(p, D.EVENT_FINISHED)[-1]
    assert fin["outcome"] == "stop_gate_unpassed", res.output
    wt = p / fin["worktree"]
    (wt / "a.pdf").write_bytes(PDF_HEAD)
    git(wt, "add", "a.pdf")
    git(wt, "commit", "-q", "-m", "a PDF git takes for text")
    (p / "fix").mkdir()
    (p / "fix" / "landed.txt").write_text("fixed\n")
    git(p, "add", "fix/landed.txt")
    git(p, "commit", "-q", "-m", "fix lands on main", "--", "fix/landed.txt")

    res = run_cli(p, dispatch_group, ["once"])
    assert "NOT done" not in res.output, res.output
    assert _payloads(p, D.EVENT_FINISHED)[-1]["outcome"] == "merged", res.output
    with neo4j_driver.session(database=NEO4J_DB) as s:
        assert s.run("MATCH (t:ResearchTask {artifact_id: $i}) RETURN t.state AS s", i=tid).single()["s"] == "completed"
    assert (p / "a.pdf").read_bytes() == PDF_HEAD
