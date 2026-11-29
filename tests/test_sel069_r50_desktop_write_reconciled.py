"""SEL-069 (AD-038-R50): the reconciler commits a Desktop session's untracked governed write once it has been quiet.

`docs/design/AD-038_ADDENDUM_19_a_renumbered_task_carries_its_own_references_and_a_desktop_write_left_uncommitted_is_reconciled.md`
§1 item 2: six `stuck:dirty_tree` episodes of a Desktop session's governed write left uncommitted (hazbrief HB-91,
HB-148, HB-230 among them). `seldon commit-governed` as each session's rule did not change the rate, because it
depends on each session remembering a command. R50: the lease holder commits an untracked file under the project's
`desktop_commit` allowlist whose modification time is older than `reconcile.desktop_quiet_s`, one commit per file,
through `commit_governed` with its refusals unchanged; a refusal stays on c7 with its reason. A tracked file edited
in place stays c7's.

The unit tests need no Neo4j (the reconciler's `registered` set is passed in). The last test is the pass end to end:
the next candidate launches instead of being refused on c7.
"""
from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

import pytest
import yaml

from seldon.core import desktop_commit as DC

STORE = "seldon_events.jsonl"
ADDENDUM = "docs/design/AD-001_ADDENDUM_01_a_desktop_note.md"
OLD = 3600 * 24            # a day: past any quiet period the tests configure
QUIET_S = 300


def _git(p: Path, *a, check=True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *a], cwd=p, check=check, capture_output=True, text=True)


def _subjects(p: Path, n: int = 5) -> list:
    return _git(p, "log", f"-{n}", "--pretty=%s").stdout.splitlines()


def _age(p: Path, rel: str, seconds: float) -> None:
    """Set `rel`'s mtime `seconds` in the past: the file has been quiet that long."""
    t = time.time() - seconds
    os.utime(p / rel, (t, t))


def _config(scan_command=None, quiet=QUIET_S) -> dict:
    block = {"paths": ["docs/design/", "handoffs/"],
             "scan": {"command": scan_command or ["true"]}}
    cfg = {"event_store": {"path": STORE}, "desktop_commit": block}
    if quiet is not None:
        cfg["reconcile"] = {"desktop_quiet_s": quiet}
    return cfg


@pytest.fixture
def repo(tmp_path):
    """HB-230's shape: a project whose `desktop_commit` allowlist covers `docs/design/`, with a tracked note."""
    p = tmp_path / "proj"
    (p / "docs" / "design").mkdir(parents=True)
    (p / "cc_tasks").mkdir()
    _git(p, "init", "-q", "-b", "main")
    _git(p, "config", "user.email", "t@t")
    _git(p, "config", "user.name", "t")
    (p / "seldon.yaml").write_text(yaml.safe_dump(_config()), encoding="utf-8")
    (p / STORE).write_text("", encoding="utf-8")
    (p / "docs" / "design" / "AD-001_a_note.md").write_text("# AD-001\n", encoding="utf-8")
    (p / "src.py").write_text("x = 1\n", encoding="utf-8")
    _git(p, "add", "-A")
    _git(p, "commit", "-q", "-m", "init")
    return p


def _write(p: Path, rel: str, text: str = "# a Desktop session's addendum\n", age: float = OLD) -> None:
    (p / rel).parent.mkdir(parents=True, exist_ok=True)
    (p / rel).write_text(text, encoding="utf-8")
    _age(p, rel, age)


# ======================================================================== the task's tests

def test_a_quiet_untracked_design_addendum_is_committed_alone_through_commit_governed(repo, monkeypatch):
    """HB-230's shape: committed in one commit of its own, through `commit_governed`, and the next pass sees a
    clean tree (nothing left for c7)."""
    from seldon.core import reconcile as R
    calls = []
    real = DC.commit_governed

    def spy(project_dir, paths, config=None, **kw):
        calls.append(list(paths))
        return real(project_dir, paths, config, **kw)
    monkeypatch.setattr(DC, "commit_governed", spy)
    _write(repo, ADDENDUM)
    head = _git(repo, "rev-parse", "HEAD").stdout.strip()

    out = R.reconcile(repo, _config(), set())

    assert calls == [[ADDENDUM]], calls
    assert [c["class"] for c in out["commits"]] == ["desktop_write"], out
    assert out["commits"][0]["committed"] is True, out
    assert out["unreconciled"] == [], out
    assert _git(repo, "rev-parse", "HEAD~1").stdout.strip() == head      # exactly one commit
    assert _git(repo, "show", "--name-only", "--pretty=", "HEAD").stdout.split() == [ADDENDUM]
    assert _subjects(repo, 1) == ["desktop: design: AD-001_ADDENDUM_01_a_desktop_note.md"]
    assert out["commits"][0]["commit"] == _git(repo, "rev-parse", "HEAD").stdout.strip()
    # The next pass: nothing for c7.
    assert R.classify(repo, _config(), set()) == {"classes": {}, "unreconciled": []}


def test_two_quiet_writes_are_two_commits(repo):
    from seldon.core import reconcile as R
    _write(repo, ADDENDUM)
    _write(repo, "handoffs/2026-11-29_h.md", "# handoff\n")
    out = R.reconcile(repo, _config(), set())
    assert [(c["class"], c["paths"]) for c in out["commits"]] == [
        ("desktop_write", [ADDENDUM]), ("desktop_write", ["handoffs/2026-11-29_h.md"])], out
    assert all(c["committed"] for c in out["commits"]), out
    assert _subjects(repo, 2) == ["desktop: handoff: 2026-11-29_h.md",
                                  "desktop: design: AD-001_ADDENDUM_01_a_desktop_note.md"]


def test_a_write_inside_the_quiet_period_is_left_and_c7_names_its_reason(repo):
    from seldon.core import reconcile as R
    _write(repo, ADDENDUM, age=QUIET_S / 10)
    head = _git(repo, "rev-parse", "HEAD").stdout.strip()

    out = R.reconcile(repo, _config(), set())

    assert out["commits"] == [], out
    assert _git(repo, "rev-parse", "HEAD").stdout.strip() == head
    [u] = out["unreconciled"]
    assert u["path"] == ADDENDUM
    assert "quiet period" in u["why"] and "reconcile.desktop_quiet_s" in u["why"] and "AD-038-R50" in u["why"], u


def test_a_refused_write_stays_on_c7_with_the_refusals_reason(repo, tmp_path):
    """`commit_governed`'s refusals are unchanged: the secret scan flags the file, nothing is committed or left
    staged, and c7 names the path with the refusal."""
    from seldon.core import reconcile as R
    scanner = tmp_path / "scan.sh"
    scanner.write_text("#!/bin/sh\necho \"$1:1 aws_key\"\necho \"scanned 1 file(s); exit 1\"\nexit 1\n")
    scanner.chmod(0o755)
    cfg = _config(scan_command=[str(scanner)])
    _write(repo, ADDENDUM, "AKIA-looking text\n")
    head = _git(repo, "rev-parse", "HEAD").stdout.strip()

    out = R.reconcile(repo, cfg, set())

    assert _git(repo, "rev-parse", "HEAD").stdout.strip() == head
    assert [c["committed"] for c in out["commits"]] == [False], out
    [u] = out["unreconciled"]
    assert u["path"] == ADDENDUM and DC.SECRET_FOUND in u["why"] and "aws_key" in u["why"], u
    assert _git(repo, "status", "--porcelain", "--", ADDENDUM).stdout.startswith("??")


def test_a_tracked_file_edited_in_place_is_not_committed(repo):
    """R50 is untracked files only: an edit may be half a session's work, and the tool that wrote it commits it."""
    from seldon.core import reconcile as R
    rel = "docs/design/AD-001_a_note.md"
    _write(repo, rel, "# AD-001, edited\n")
    out = R.reconcile(repo, _config(), set())
    assert out["commits"] == [], out
    assert [u["path"] for u in out["unreconciled"]] == [rel]
    assert "AD-038-R50" not in out["unreconciled"][0]["why"]
    assert _git(repo, "status", "--porcelain", "--", rel).stdout.startswith(" M")


def test_an_untracked_file_outside_the_allowlist_is_not_committed(repo):
    from seldon.core import reconcile as R
    _write(repo, "notes/scratch.md")
    _write(repo, "cc_tasks/scratch.md")              # the declared list replaces the default roots
    out = R.reconcile(repo, _config(), set())
    assert out["commits"] == [], out
    assert sorted(u["path"] for u in out["unreconciled"]) == ["cc_tasks/scratch.md", "notes/scratch.md"]
    assert all(u["why"] == "not machine-written governed state (untracked)" for u in out["unreconciled"]), out


# ======================================================================== the configuration

def test_the_quiet_period_comes_from_configuration(repo):
    """A file 120 s quiet is left under the default and committed under a 60 s period: the value is read, not a
    literal."""
    from seldon.core import reconcile as R
    assert R.desktop_quiet_s({}) == R.DESKTOP_QUIET_S_DEFAULT
    assert R.DESKTOP_QUIET_S_DEFAULT > 120
    _write(repo, ADDENDUM, age=120)
    assert R.classify(repo, _config(quiet=None), set())["classes"] == {}
    got = R.classify(repo, _config(quiet=60), set())
    assert got["classes"]["desktop_write"]["paths"] == [ADDENDUM]


@pytest.mark.parametrize("bad", ["600", -1, True, None, [600]])
def test_a_malformed_quiet_period_fails_loud(repo, bad):
    from seldon.core import reconcile as R
    cfg = _config()
    cfg["reconcile"] = {"desktop_quiet_s": bad}
    with pytest.raises(R.ReconcileConfigError, match="reconcile.desktop_quiet_s"):
        R.desktop_quiet_s(cfg)
    with pytest.raises(R.ReconcileConfigError):
        R.classify(repo, cfg, set())


def test_a_malformed_reconcile_block_fails_loud():
    from seldon.core import reconcile as R
    with pytest.raises(R.ReconcileConfigError, match="reconcile"):
        R.desktop_quiet_s({"reconcile": ["desktop_quiet_s"]})


def test_seldon_yaml_declares_the_quiet_period():
    from seldon.config import load_project_config
    from seldon.core import reconcile as R
    root = Path(__file__).resolve().parents[1]
    assert R.desktop_quiet_s(load_project_config(root)) == R.DESKTOP_QUIET_S_DEFAULT


# ======================================================================== the pass (Neo4j)

@pytest.fixture
def project(tmp_path, neo4j_driver, clean_test_db, monkeypatch):
    from seldon.domain.loader import load_domain_config
    from tests.dispatch_scaffold import RESEARCH_YAML, add_task, git, make_project, register, write_stub
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    p = make_project(tmp_path, dispatch_extra={"stuck_after_passes_by_criterion": {}})
    cfg = yaml.safe_load((p / "seldon.yaml").read_text(encoding="utf-8"))
    cfg["desktop_commit"] = {"roots": {"docs/design/": "design"}}
    cfg["reconcile"] = {"desktop_quiet_s": QUIET_S}
    (p / "seldon.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
    git(p, "commit", "-q", "-m", "desktop_commit allowlist", "--", "seldon.yaml")
    add_task(p, "t1")
    register(p, neo4j_driver, load_domain_config(RESEARCH_YAML), "t1", "2026-11-29T00:00:00Z")
    git(p, "commit", "-q", "-m", "register t1", "--", STORE)
    git(p, "push", "-q")
    write_stub(p, {"t1": {"complete": True}})
    return p


def test_the_pass_commits_a_quiet_desktop_write_and_launches(project):
    from seldon.commands.dispatch import dispatch_group
    from tests.dispatch_scaffold import run_cli
    _write(project, ADDENDUM)
    out = run_cli(project, dispatch_group, ["once"])
    assert out.exit_code == 0, out.output
    assert f"desktop_write_committed: {ADDENDUM}" in out.output, out.output
    assert "dirty_tree" not in out.output, out.output
    assert "launching" in out.output, out.output
    assert "desktop: draft: design: AD-001_ADDENDUM_01_a_desktop_note.md" in _subjects(project, 12) or \
        "desktop: design: AD-001_ADDENDUM_01_a_desktop_note.md" in _subjects(project, 12), _subjects(project, 12)
    assert _git(project, "ls-files", "--error-unmatch", "--", ADDENDUM, check=False).returncode == 0


def test_the_pass_leaves_a_fresh_desktop_write_on_c7_with_its_reason(project):
    from seldon.commands.dispatch import dispatch_group
    from tests.dispatch_scaffold import run_cli
    _write(project, ADDENDUM, age=5)
    out = run_cli(project, dispatch_group, ["once"])
    assert out.exit_code == 0, out.output
    assert "launching" not in out.output, out.output
    assert "dirty_tree" in out.output, out.output
    assert f"unreconciled: {ADDENDUM}: a Desktop write" in out.output, out.output
    assert "desktop_write_committed" not in out.output, out.output
