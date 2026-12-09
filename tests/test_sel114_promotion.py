"""SEL-114 Part B: `current` moves only after a candidate is built and smoked in every registered repository, and
seldon's own pass ends after a merge that changed the code or configuration it runs.

The fixture is a stand-in seldon checkout (a git repository holding a `seldon` package whose `__main__` answers
`dispatch status`, exiting 1 in a repository named `bad`) and a portfolio file listing the repositories, reached the
way the real one is: `seldon.yaml` `prior_art.internal_roots_from`. The 11-29 reproduction is the real `seldon.yaml`
shape: a `dispatch.stations` key only the merged code knows, which the code the pass started with refuses.
"""
from __future__ import annotations

import json
import os
import stat
import subprocess
from pathlib import Path

import pytest
import yaml

GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@t"}

FAKE_MAIN = (
    "import os, sys\n"
    "if sys.argv[1:3] == ['dispatch', 'status']:\n"
    "    if os.path.basename(os.getcwd()) == 'bad':\n"
    "        print('reading the queue')\n"
    "        print('DispatchConfigError: unknown key')\n"
    "        sys.exit(1)\n"
    "    print('status ok')\n"
    "    sys.exit(0)\n"
    "sys.exit(3)\n")


def _git(repo: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                       env={**os.environ, **GIT_ENV})
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def _commit(repo: Path, files: dict, message: str) -> str:
    for rel, text in files.items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", message)
    return _git(repo, "rev-parse", "HEAD")


def _writable(path: Path) -> None:
    for root, dirs, files in os.walk(path):
        os.chmod(root, os.stat(root).st_mode | stat.S_IWUSR)
        for name in files:
            p = os.path.join(root, name)
            if not os.path.islink(p):
                os.chmod(p, os.stat(p).st_mode | stat.S_IWUSR)


@pytest.fixture
def home(tmp_path, monkeypatch):
    h = tmp_path / "releases"
    monkeypatch.setenv("SELDON_RELEASES_HOME", str(h))
    yield h
    if h.exists():
        _writable(h)


def _world(tmp_path: Path, repos: dict) -> tuple:
    """A stand-in seldon checkout and the registered repositories (`name -> has a dispatch block`)."""
    src = tmp_path / "seldon"
    src.mkdir()
    _git(src, "init", "-q", "-b", "main")
    (tmp_path / "portfolio.yaml").write_text(yaml.safe_dump(
        {"portfolio": {"repositories": {n: f"repos/{n}" for n in repos}}}), encoding="utf-8")
    for name, dispatching in repos.items():
        d = tmp_path / "repos" / name
        d.mkdir(parents=True)
        (d / "seldon.yaml").write_text(yaml.safe_dump({"dispatch": {"enabled": False}} if dispatching
                                                      else {"project": {"name": name}}), encoding="utf-8")
    sha = _commit(src, {"seldon/__init__.py": "", "seldon/__main__.py": FAKE_MAIN, "seldon/mod.py": "X = 1\n",
                        "seldon.yaml": yaml.safe_dump(
                            {"prior_art": {"internal_roots_from": "../portfolio.yaml#portfolio.repositories"}})},
                  "the package")
    return src, sha


class Recorder:
    def __init__(self):
        self.events, self.notified = [], []

    def record(self, event_type, payload):
        self.events.append((event_type, payload))

    def notify(self, payload):
        self.notified.append(payload)

    def held(self, sha):
        return any(t == "release_held" and p["sha"] == sha for t, p in self.events)


def _cycle(src, home, rec):
    from seldon.commands import release as RC
    return RC.promote_if_due(src, "main", home, rec.record, rec.notify, rec.held)


def test_registered_repositories_come_from_the_one_list(tmp_path):
    from seldon.commands import release as RC
    src, _ = _world(tmp_path, {"a": True, "b": False})
    got = RC.registered_repositories(src)
    assert got == {"a": (tmp_path / "repos" / "a").resolve(), "b": (tmp_path / "repos" / "b").resolve()}


def test_the_first_pass_builds_smokes_and_promotes_the_newest_package_commit(tmp_path, home):
    from seldon import release as REL
    src, sha = _world(tmp_path, {"good": True, "quiet": False})
    rec = Recorder()
    out = _cycle(src, home, rec)
    assert out["outcome"] == "promoted"
    assert [t for t, _ in rec.events] == ["release_built", "release_promoted"]
    promoted = rec.events[1][1]
    assert promoted["from"] is None and promoted["to"] == sha
    assert promoted["smoke"]["ran"] == ["good"] and [s["repository"] for s in promoted["smoke"]["skipped"]] == ["quiet"]
    assert REL.current(home).name == sha
    # Nothing new under the package: the next pass does nothing and writes nothing.
    _commit(src, {"docs/note.md": "x\n"}, "a ledger line")
    assert _cycle(src, home, rec)["outcome"] == "current"
    assert len(rec.events) == 2


def test_a_candidate_that_fails_its_smoke_is_held_and_current_stays_where_it_was(tmp_path, home):
    from seldon import release as REL
    src, sha0 = _world(tmp_path, {"good": True})
    rec = Recorder()
    _cycle(src, home, rec)
    # A repository that the next candidate's `dispatch status` fails in joins the list.
    bad = tmp_path / "repos" / "bad"
    bad.mkdir(parents=True)
    (bad / "seldon.yaml").write_text(yaml.safe_dump({"dispatch": {"enabled": False}}), encoding="utf-8")
    (tmp_path / "portfolio.yaml").write_text(yaml.safe_dump(
        {"portfolio": {"repositories": {"good": "repos/good", "bad": "repos/bad"}}}), encoding="utf-8")
    sha1 = _commit(src, {"seldon/mod.py": "X = 2\n"}, "a package change")
    out = _cycle(src, home, rec)
    assert out["outcome"] == "held"
    held = [p for t, p in rec.events if t == "release_held"]
    assert held == [{"sha": sha1, "repository": "bad", "last_line": "DispatchConfigError: unknown key",
                     "exit_code": 1, "current": sha0}]
    assert REL.current(home).name == sha0
    assert len(rec.notified) == 1
    # Once per candidate: the next pass neither smokes it again nor notifies again.
    assert _cycle(src, home, rec)["outcome"] == "held_before"
    assert len(rec.notified) == 1 and len([1 for t, _ in rec.events if t == "release_held"]) == 1


def test_the_smoke_imports_every_module_of_the_candidate(tmp_path, home):
    from seldon.commands import release as RC
    src, _ = _world(tmp_path, {"good": True})
    sha = _commit(src, {"seldon/broken.py": "import does_not_exist_sel114\n"}, "a module that cannot import")
    rec = Recorder()
    out = _cycle(src, home, rec)
    assert out["outcome"] == "held"
    held = [p for t, p in rec.events if t == "release_held"][0]
    assert held["sha"] == sha and held["repository"] == RC.IMPORT_STEP
    assert "does_not_exist_sel114" in held["last_line"]


def test_status_build_promote_and_rollback_by_command(tmp_path, home, monkeypatch):
    from click.testing import CliRunner
    from seldon import release as REL
    from seldon.cli import main
    src, sha0 = _world(tmp_path, {"good": True})
    sha1 = _commit(src, {"seldon/mod.py": "X = 2\n"}, "b")
    runner = CliRunner()
    r = runner.invoke(main, ["release", "build", sha0, "--checkout", str(src), "--branch", "main"])
    assert r.exit_code == 0, r.output
    r = runner.invoke(main, ["release", "promote", sha0, "--checkout", str(src), "--branch", "main"])
    assert r.exit_code == 0, r.output
    r = runner.invoke(main, ["release", "promote", sha1, "--checkout", str(src), "--branch", "main"])
    assert r.exit_code == 0, r.output
    assert REL.current(home).name == sha1
    r = runner.invoke(main, ["release", "status", "--checkout", str(src), "--branch", "main", "--json"])
    assert r.exit_code == 0, r.output
    got = json.loads(r.output)
    assert got["current"] == sha1 and got["previous"] == sha0 and got["newest_package_commit"] == sha1
    assert "good" in got["repositories"]
    # SEL-161: `--checkout` is named. Without it the command records into the checkout running the tests: that was
    # every one of the 114 `release_rolled_back` records in seldon's real store (docs/evidence/sel161/observed.md).
    r = runner.invoke(main, ["release", "rollback", "--checkout", str(src), "--branch", "main"])
    assert r.exit_code == 0, r.output
    assert REL.current(home).name == sha0
    from seldon.core.events import read_events
    assert [e["payload"]["to"] for e in read_events(src) if e["event_type"] == "release_rolled_back"] == [sha0]


# ============================================================================= seldon's own pass after its own merge

@pytest.fixture
def merged_config(tmp_path, monkeypatch):
    """11-29: the merge brought `seldon.yaml` a `dispatch.stations` key only the merged code knows."""
    from seldon import release as REL
    from tests.dispatch_scaffold import make_project
    p = make_project(tmp_path / "seldon")
    cfg = yaml.safe_load((p / "seldon.yaml").read_text(encoding="utf-8"))
    cfg["dispatch"].setdefault("stations", {})["sel114_a_key_only_the_merged_code_knows"] = 600
    (p / "seldon.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
    monkeypatch.setattr(REL, "source_checkout", lambda root=None: p)
    return p


def test_planted_control_a_sweep_after_the_merge_loads_the_merged_configuration_with_the_old_code(merged_config):
    from seldon.commands import dispatch_worktree as W
    from seldon.core.dispatch import DispatchConfigError
    with pytest.raises(DispatchConfigError, match="sel114_a_key_only_the_merged_code_knows"):
        W.sweep_after_merge(merged_config, None, {"writes": ["docs/design/x.md"]})


def test_seldons_own_pass_ends_after_a_merge_that_changed_its_code_or_configuration(merged_config, capsys):
    from seldon.commands import dispatch_worktree as W
    assert W.sweep_after_merge(merged_config, None, {"writes": ["seldon.yaml", "seldon/core/stations.py"]}) == []
    assert "the sweep is the next pass's" in capsys.readouterr().out


def test_another_projects_merge_of_its_own_seldon_yaml_still_sweeps(tmp_path, monkeypatch):
    """The rule is about the checkout this process's code comes from; a consumer's seldon.yaml is read by the release."""
    from seldon import release as REL
    from seldon.commands import dispatch_worktree as W
    from tests.dispatch_scaffold import make_project
    p = make_project(tmp_path / "consumer")
    monkeypatch.setattr(REL, "source_checkout", lambda root=None: tmp_path / "elsewhere")
    assert W.own_code_moved(p, ["seldon.yaml", "seldon/x.py"]) == []
    monkeypatch.setattr(REL, "source_checkout", lambda root=None: p)
    assert W.own_code_moved(p, ["seldon.yaml", "seldon/x.py", "docs/y.md"]) == ["seldon.yaml", "seldon/x.py"]


# ================================================================================================ the pass's step

def test_a_pass_on_the_live_checkout_records_release_unpinned_once_per_condition(tmp_path, monkeypatch):
    from seldon import release as REL
    from seldon.commands import dispatch as S
    from seldon.commands import release as RC
    from seldon.core import dispatch as D
    from seldon.core.events import read_events
    from tests.dispatch_scaffold import make_project
    p = make_project(tmp_path / "consumer")
    cfg = D.load_dispatch_config(p)
    monkeypatch.setattr(REL, "source_checkout", lambda root=None: tmp_path / "seldon-elsewhere")
    monkeypatch.setattr(RC, "promote_if_due", lambda *a, **k: pytest.fail("only seldon's own pass promotes"))
    monkeypatch.setenv(REL.UNPINNED_ENV, "no release promoted under /r")
    S._release_step(p, None, cfg)
    S._release_step(p, None, cfg)
    monkeypatch.setenv(REL.UNPINNED_ENV, "SELDON_RELEASE=live")
    S._release_step(p, None, cfg)
    got = [e["payload"]["why"] for e in read_events(p) if e["event_type"] == REL.EVENT_RELEASE_UNPINNED]
    assert got == ["no release promoted under /r", "SELDON_RELEASE=live"]


def test_seldons_own_pass_runs_the_promotion_step(tmp_path, monkeypatch):
    from seldon import release as REL
    from seldon.commands import dispatch as S
    from seldon.commands import release as RC
    from seldon.core import dispatch as D
    from tests.dispatch_scaffold import make_project
    p = make_project(tmp_path / "seldon")
    cfg = D.load_dispatch_config(p)
    monkeypatch.delenv(REL.UNPINNED_ENV, raising=False)
    monkeypatch.setattr(REL, "source_checkout", lambda root=None: p)
    calls = []
    monkeypatch.setattr(RC, "promote_if_due", lambda *a, **k: calls.append(a) or {"outcome": "current", "sha": "x"})
    S._release_step(p, None, cfg)
    assert len(calls) == 1 and calls[0][0] == p and calls[0][1] == cfg["branch"]
