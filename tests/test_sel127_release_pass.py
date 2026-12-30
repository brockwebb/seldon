"""SEL-127 (REVIEW-011 F-01, F-02, F-03, F-06): seldon's own supervisors run the release, a release-step failure never
kills the pass, a pass-made own-code merge ends the pass, and releases are retained by count.

* F-01. `python -m` puts the current directory first on `sys.path`, ahead of `PYTHONPATH`; `-P` (Python 3.11) removes
  it. A supervisor is started with `cwd` at the project, which in seldon's own project is the seldon checkout, so
  without `-P` it imported the live checkout while its environment named a release (AD-037-R26 did not hold). The test
  captures the argv a real pass builds and runs it, with `-c` in place of the module tail, from a tree that holds its
  own `seldon` package and with the environment `supervisor_env` gives for a release root.
* F-03. Every failure inside the build and the smoke is a held candidate (`release_held`), so the next pass does not
  fail the same way (Nygard, *Release It!*, bulkheads); and the release step runs inside the pass lease's
  `try/finally`, so a failure there neither kills the pass nor leaves the lease held and the branch unpushed.
* F-02. AD-037-R29: a merge the pass makes itself (R30's landing, the breaker's re-merge, the regate) that changes
  `seldon/`, `pyproject.toml` or `seldon.yaml` in seldon's own checkout ends the pass after record-and-push.
* F-06. A promotion keeps `current`, `previous`, every release a live lease names and the newest N (Capistrano's
  `keep_releases`), and removes the rest.
"""
from __future__ import annotations

import errno
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import RESEARCH_YAML, add_task, git, make_project, register, run_cli, write_stub
from tests.test_sel114_promotion import FAKE_MAIN, Recorder, _commit, _world, _writable
from tests.test_sel114_supervisor_lost import DEAD_PID, PARTS, SUPERVISOR_DEATH, SupervisorDied, _payloads, _state

NONEXCL = "**Exclusive:** no\n**Touches:** {touches}\n"
#: The probe the captured supervisor argv runs in place of `seldon dispatch supervise ...`.
PROBE = "import seldon; print(seldon.__file__)"
#: Seconds the smoke's import step may run in the timeout test; the candidate's `import seldon` sleeps far longer.
SHORT_SMOKE_TIMEOUT_S = 2
#: What the timed-out candidate's `seldon/__init__.py` does: outlast SHORT_SMOKE_TIMEOUT_S by a wide margin.
SLOW_INIT = "import time\ntime.sleep(120)\n"


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


@pytest.fixture
def home(tmp_path, monkeypatch):
    h = tmp_path / "releases"
    monkeypatch.setenv("SELDON_RELEASES_HOME", str(h))
    yield h
    if h.exists():
        _writable(h)


# ============================================================================== F-01: the supervisor runs the release

@pytest.mark.usefixtures("neo4j_available")
def test_the_supervisor_argv_imports_seldon_from_the_release_root_and_not_from_its_cwd(tmp_path, neo4j_driver,
                                                                                       clean_test_db, dc, monkeypatch):
    from seldon.core import qc
    monkeypatch.setattr(qc, "parallel_opted_in", lambda project_dir, config: True)
    p = make_project(tmp_path, dispatch_extra={"max_parallel": 2, "resources": {"neo4j": {"paths": []}}})
    add_task(p, "sel127_launch", NONEXCL.format(touches="out/a/"))
    register(p, neo4j_driver, dc, "sel127_launch", "2026-12-04T00:00:00Z")
    captured = []
    real_popen = subprocess.Popen

    class Exited:
        """The supervisor the pass started, already gone: the pass's wait for its `init` ends at once."""
        pid = DEAD_PID

        def poll(self):
            return 0

    def popen(argv, *a, **k):
        if isinstance(argv, (list, tuple)) and "supervise" in argv:
            captured.append((list(argv), k))
            return Exited()
        return real_popen(argv, *a, **k)
    monkeypatch.setattr(W.subprocess, "Popen", popen)
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    (argv, kw), = captured
    assert Path(kw["cwd"]).resolve() == p.resolve()
    # REVIEW-030 F-01: what the supervisor leaves in its group is known by this mark once the supervisor is gone.
    extra = json.loads(argv[argv.index("--extra") + 1])
    assert kw["env"]["SELDON_SUPERVISOR_OF"] == extra["child_session_id"]

    release = tmp_path / "release"
    (release / "seldon").mkdir(parents=True)
    (release / "seldon" / "__init__.py").write_text("", encoding="utf-8")
    (release / "RELEASE.json").write_text(json.dumps({"sha": "a" * 40, "built_at": "x",
                                                      "source": str(tmp_path / "checkout")}), encoding="utf-8")
    # The cwd stands in for seldon's own checkout: a tree holding its own `seldon` package.
    checkout = tmp_path / "checkout"
    (checkout / "seldon").mkdir(parents=True)
    (checkout / "seldon" / "__init__.py").write_text("", encoding="utf-8")
    env = W.supervisor_env(release, os.environ)
    probe = argv[:argv.index("-m")] + ["-c", PROBE]
    r = subprocess.run(probe, cwd=checkout, env=env, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    where = Path(r.stdout.strip().splitlines()[-1]).resolve()
    assert where.is_relative_to(release.resolve()), f"the supervisor imported {where}, not the release at {release}"


# ======================================================================= F-03: a release-step failure is contained

def _own_checkout(tmp_path: Path, monkeypatch, init_text: str, repos: dict) -> tuple:
    """A scaffold project that is seldon's own checkout: it holds a `seldon` package, its `seldon.yaml` names the
    registered list, and `source_checkout()` names it. `repos` maps a name to that repository's `seldon.yaml` text."""
    from seldon import release as REL
    p = make_project(tmp_path / "own")
    portfolio = tmp_path / "portfolio.yaml"
    portfolio.write_text(yaml.safe_dump({"portfolio": {"repositories": {n: f"repos/{n}" for n in repos}}}),
                         encoding="utf-8")
    for name, text in repos.items():
        d = tmp_path / "repos" / name
        d.mkdir(parents=True)
        (d / "seldon.yaml").write_text(text, encoding="utf-8")
    cfg = yaml.safe_load((p / "seldon.yaml").read_text(encoding="utf-8"))
    cfg["prior_art"] = {"internal_roots_from": f"{portfolio}#portfolio.repositories"}
    files = {"seldon/__init__.py": init_text, "seldon/__main__.py": FAKE_MAIN, "seldon.yaml": yaml.safe_dump(cfg)}
    for rel, text in files.items():
        (p / rel).parent.mkdir(parents=True, exist_ok=True)
        (p / rel).write_text(text, encoding="utf-8")
    # Without the commit gate: its hooks run `python -m seldon` in this tree, which now holds a stand-in package.
    git(p, "add", "-A")
    git(p, "-c", "core.hooksPath=/dev/null", "commit", "-q", "-m", "the package")
    sha = git(p, "rev-parse", "HEAD").stdout.strip()
    monkeypatch.setattr(REL, "source_checkout", lambda root=None: p)
    monkeypatch.delenv(REL.UNPINNED_ENV, raising=False)
    return p, sha


def test_a_smoke_whose_import_step_times_out_holds_the_candidate_and_the_step_returns(tmp_path, home, monkeypatch):
    from seldon import release as REL
    from seldon.commands import release as RC
    from seldon.core.events import read_events
    monkeypatch.setattr(RC, "SMOKE_TIMEOUT_S", SHORT_SMOKE_TIMEOUT_S)
    p, sha = _own_checkout(tmp_path, monkeypatch, SLOW_INIT, {"good": yaml.safe_dump({"dispatch": {}})})
    S._release_step(p, None, D.load_dispatch_config(p))
    held = [e["payload"] for e in read_events(p) if e["event_type"] == REL.EVENT_RELEASE_HELD]
    assert len(held) == 1 and held[0]["sha"] == sha and held[0]["repository"] == RC.IMPORT_STEP, held
    assert f"{SHORT_SMOKE_TIMEOUT_S} s" in held[0]["last_line"]
    assert REL.current(home) is None


def test_a_registered_repository_whose_seldon_yaml_does_not_parse_holds_the_candidate(tmp_path, home, monkeypatch):
    from seldon import release as REL
    from seldon.core.events import read_events
    p, sha = _own_checkout(tmp_path, monkeypatch, "", {"good": yaml.safe_dump({"dispatch": {}}),
                                                       "unparsed": "dispatch: [an unclosed list\n"})
    S._release_step(p, None, D.load_dispatch_config(p))
    held = [e["payload"] for e in read_events(p) if e["event_type"] == REL.EVENT_RELEASE_HELD]
    assert len(held) == 1 and held[0]["sha"] == sha and held[0]["repository"] == "unparsed", held
    assert "seldon.yaml" in held[0]["last_line"]
    assert REL.current(home) is None


def test_a_concurrent_build_that_won_the_rename_is_the_release(tmp_path, home, monkeypatch):
    """`os.rename` onto a directory another build has just made fails (ENOTEMPTY); that release is the one asked for."""
    from seldon import release as REL
    src, sha = _world(tmp_path, {})
    real_rename = os.rename

    def lost_the_race(a, b):
        Path(b).mkdir(parents=True)
        (Path(b) / REL.MANIFEST).write_text(json.dumps({"sha": sha, "built_at": "x", "source": str(src)}))
        raise OSError(errno.ENOTEMPTY, "Directory not empty", str(b))
    monkeypatch.setattr(REL.os, "rename", lost_the_race)
    assert REL.build(src, sha, home) == home / sha
    monkeypatch.setattr(REL.os, "rename", real_rename)
    assert [x.name for x in home.iterdir() if x.name.startswith(".building")] == []


def test_a_rename_that_fails_otherwise_is_a_held_candidate(tmp_path, home, monkeypatch):
    from seldon import release as REL
    src, sha = _world(tmp_path, {"good": True})

    def refused(a, b):
        raise OSError(errno.EACCES, "Permission denied", str(b))
    monkeypatch.setattr(REL.os, "rename", refused)
    rec = Recorder()
    from seldon.commands import release as RC
    out = RC.promote_if_due(src, "main", home, rec.record, rec.notify, rec.held)
    assert out["outcome"] == "held" and out["repository"] == "(build)", out
    assert "Permission denied" in out["last_line"]


@pytest.mark.usefixtures("neo4j_available")
def test_a_release_step_that_raises_does_not_kill_the_pass_or_keep_its_lease(tmp_path, neo4j_driver, clean_test_db,
                                                                              monkeypatch):
    p = make_project(tmp_path)

    def broken(*a, **k):
        raise OSError(errno.EIO, "Input/output error", "~/.seldon/releases")
    monkeypatch.setattr(S, "_release_step", broken)
    passes = []
    real_pass = S._pass
    monkeypatch.setattr(S, "_pass", lambda *a, **k: passes.append(1) or real_pass(*a, **k))
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    assert passes == [1], "the pass ran after its release step failed"
    assert "release" in res.output and "Input/output error" in res.output
    assert not D.flock_held(D.config_path(p, D.load_dispatch_config(p)["lease_file"]))


# ===================================================================== F-02: a pass-made own-code merge ends the pass

def _lost_after_writing(tmp_path, neo4j_driver, dc, monkeypatch, stem: str, write: dict) -> dict:
    """`test_sel114_supervisor_lost._died_at_its_merge` with the session's writes given: a session that finished green
    whose supervisor died at its merge, its lease naming a dead pid."""
    p = make_project(tmp_path)
    add_task(p, stem, PARTS)
    tid = register(p, neo4j_driver, dc, stem, "2026-12-02T00:00:00Z")
    write_stub(p, {stem: {"write": write, "part_complete": ["A"], "stop_hook": True, "exit": 0}})

    def die(*a, **k):
        raise SupervisorDied(SUPERVISOR_DEATH)
    with monkeypatch.context() as m:
        m.setattr(W, "_merge", die)
        with pytest.raises(SupervisorDied):
            run_cli(p, dispatch_group, ["once"])
    assert _state(neo4j_driver, tid) == "in_progress"
    (named,) = [n for n in _payloads(p, W.EVENT_WORKTREE_NAMED) if n["task_id"] == tid]
    cfg = D.load_dispatch_config(p)
    body = {"holder": D.holder_id(DEAD_PID), "pid": DEAD_PID, "acquired_at": "2026-12-02T22:00:15Z",
            "heartbeat_at": "2026-12-02T22:00:15Z", "task": tid, "worktree_task": tid, "stem": stem,
            "source_file": f"cc_tasks/{stem}.md", "worktree": None, "branch": None, "base": None,
            "child_session_id": named["child_session_id"], "linked": [], "supervising": True}
    lease_path = D.worktree_lease_path(p, cfg, stem)
    lease_path.parent.mkdir(parents=True, exist_ok=True)
    lease_path.write_text(json.dumps(body), encoding="utf-8")
    return {"p": p, "tid": tid, "named": named}


@pytest.mark.usefixtures("neo4j_available")
def test_a_pass_whose_merge_lands_seldon_yaml_in_seldons_checkout_makes_no_later_sweep_reconcile_or_launch(
        tmp_path, neo4j_driver, clean_test_db, dc, monkeypatch):
    from seldon import release as REL
    from seldon.commands import release as RC
    from seldon.core import qc
    w = _lost_after_writing(tmp_path, neo4j_driver, dc, monkeypatch, "sel127_own_merge",
                            {"out/work.txt": "work\n",
                             "seldon.yaml": "# SEL-127: a merge that changes the configuration this pass runs\n"})
    p = w["p"]
    add_task(p, "sel127_next", NONEXCL.format(touches="out/next/"))
    nxt = register(p, neo4j_driver, dc, "sel127_next", "2026-12-02T00:00:01Z")
    before = _state(neo4j_driver, nxt)
    monkeypatch.setattr(REL, "source_checkout", lambda root=None: p)
    monkeypatch.setattr(RC, "promote_if_due", lambda *a, **k: {"outcome": "current", "sha": "x"})
    monkeypatch.setattr(qc, "parallel_opted_in", lambda project_dir, config: True)
    real_cfg = D.load_dispatch_config
    monkeypatch.setattr(D, "load_dispatch_config", lambda *a, **k: {**real_cfg(*a, **k), "max_parallel": 2,
                                                                    "resources": {"neo4j": {"paths": []}}})
    calls = []

    def merged() -> bool:
        return any(f["task_id"] == w["tid"] and f["outcome"] == "merged" for f in _payloads(p, D.EVENT_FINISHED))

    # SEL-276: the pass makes this merge once the filing lock is released, after its sweep, reconcile and cadence have
    # run on the old code. What R29 forbids is any of them after the merge.
    def spy(name, real):
        return lambda *a, **k: (calls.append(name) if merged() else None) or real(*a, **k)
    for mod, name in ((W, "sweep"), (S, "_reconcile"), (S, "_cadence"), (W, "_launch_worktree"),
                      (S, "_launch_inplace"), (S, "_main_red_regate"), (S, "_verdict_work")):
        monkeypatch.setattr(mod, name, spy(name, getattr(mod, name)))
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    fin = [f for f in _payloads(p, D.EVENT_FINISHED) if f["task_id"] == w["tid"]][-1]
    assert fin["outcome"] == "merged" and fin["finished_by"] == "pass", fin
    assert "SEL-127" in git(p, "show", "main:seldon.yaml").stdout, "the session's seldon.yaml is on main"
    assert calls == [], f"the pass went on after its own-code merge: {calls}"
    assert "AD-037-R29" in res.output
    assert _state(neo4j_driver, nxt) == before
    assert [x for x in _payloads(p, D.EVENT_LAUNCHED) if x.get("task_id") == nxt] == []
    # Recorded and pushed before it ended.
    assert git(p, "rev-parse", "main").stdout == git(p, "rev-parse", "origin/main").stdout


# ============================================================================== F-06: releases are retained by count

def _fake_release(home_dir: Path, sha: str, built_at: str) -> Path:
    from seldon import release as REL
    root = home_dir / sha
    (root / "seldon").mkdir(parents=True)
    (root / "seldon" / "__init__.py").write_text("", encoding="utf-8")
    (root / REL.MANIFEST).write_text(json.dumps({"sha": sha, "built_at": built_at, "source": "/x"}), encoding="utf-8")
    REL._read_only(root)
    return root


def test_prune_keeps_current_previous_the_leased_and_the_newest_n_and_removes_the_rest(home):
    from seldon import release as REL
    home.mkdir()
    shas = [f"{n:040d}" for n in range(7)]
    for n, sha in enumerate(shas):
        _fake_release(home, sha, f"2026-12-0{n + 1}T00:00:00Z")
    building = home / ".building-0000-x"
    building.mkdir()
    REL.promote(home, shas[2])
    REL.promote(home, shas[3])        # current 3, previous 2
    out = REL.prune(home, keep=2, protect={shas[0]})
    assert sorted(out["removed"]) == [shas[1], shas[4]]
    assert sorted(x.name for x in home.iterdir() if not x.name.startswith(".") and not x.is_symlink()) == \
        [shas[0], shas[2], shas[3], shas[5], shas[6]]
    assert REL.current(home).name == shas[3] and REL.previous(home).name == shas[2]
    assert building.is_dir(), "a build in progress is not a release and is never touched"
    assert out["failed"] == []


def test_prune_refuses_a_count_below_one(home):
    from seldon import release as REL
    home.mkdir()
    for bad in (0, -1, True, "5", None):
        with pytest.raises(REL.ReleaseError):
            REL.prune(home, keep=bad, protect=set())


def _four_promotions_with_a_lease_on_the_first(tmp_path, home, also: dict) -> tuple:
    """Promote four package commits with `release.keep: 1`; after the first, a registered repository that dispatches
    holds a live worktree lease naming it. `also` adds registered repositories (`name -> path`).

    SEL-145: each build is stamped one minute after the last. `REL.releases` orders by `built_at`, which has
    one-second resolution, and breaks a tie by sha. These stand-in builds take well under a second, so two of them
    could share a second, and release 1 then sorted as the newest half the time. It was kept, and four releases stayed
    on disk (the SEL-145 Stop gate's red; 5 of 10 runs failed with every build forced into one second). A real build
    compiles the package and smokes every repository, so it does not finish within a second of the one before."""
    from seldon import release as REL
    from seldon.commands import release as RC
    clock = iter(f"2026-12-05T{h:02d}:{m:02d}:00Z" for h in range(24) for m in range(60))
    with pytest.MonkeyPatch.context() as m:
        m.setattr(REL, "_now", lambda: next(clock))
        return _promote_four(tmp_path, home, also, RC)


def _promote_four(tmp_path, home, also: dict, RC) -> tuple:
    src, sha0 = _world(tmp_path, {"good": True})
    leased = make_project(tmp_path / "leased")
    (tmp_path / "portfolio.yaml").write_text(yaml.safe_dump(
        {"portfolio": {"repositories": {"leased": str(leased), **also}}}), encoding="utf-8")
    cfg = yaml.safe_load((src / "seldon.yaml").read_text(encoding="utf-8"))
    cfg["release"] = {"keep": 1}
    _commit(src, {"seldon.yaml": yaml.safe_dump(cfg)}, "keep one")
    rec = Recorder()
    shas = [RC.promote_if_due(src, "main", home, rec.record, rec.notify, rec.held)["sha"]]
    assert shas == [sha0]
    lcfg = D.load_dispatch_config(leased)
    lease = D.worktree_lease_path(leased, lcfg, "sel127_leased")
    lease.parent.mkdir(parents=True, exist_ok=True)
    lease.write_text(json.dumps({"holder": D.holder_id(os.getpid()), "pid": os.getpid(), "task": "t",
                                 "worktree_task": "t", "stem": "sel127_leased", "release": sha0}), encoding="utf-8")
    for n in range(1, 4):
        sha = _commit(src, {"seldon/mod.py": f"X = {n + 1}\n"}, f"package change {n}")
        out = RC.promote_if_due(src, "main", home, rec.record, rec.notify, rec.held)
        assert out["outcome"] == "promoted", out
        shas.append(sha)
    # SEL-161: releases only; `consumers/` (the pinned repositories' links, AD-037-R33) sits beside them.
    on_disk = sorted(x.name for x in home.iterdir() if not x.name.startswith(".") and not x.is_symlink()
                     and (x / "RELEASE.json").is_file())
    return shas, on_disk, rec, out


def test_a_promotion_removes_old_releases_by_the_configured_count_and_spares_a_leased_one(tmp_path, home):
    from seldon import release as REL
    shas, on_disk, rec, _ = _four_promotions_with_a_lease_on_the_first(tmp_path, home, {})
    # current (3), previous (2), the leased (0); the newest one is current. Release 1 is removed.
    assert on_disk == sorted([shas[0], shas[2], shas[3]])
    removed = [p["removed"] for t, p in rec.events if t == REL.EVENT_RELEASE_REMOVED]
    assert [r for batch in removed for r in batch] == [shas[1]]


def test_planted_control_a_repository_whose_leases_cannot_be_read_stops_every_removal(tmp_path, home):
    """`good`'s `dispatch:` block is a stand-in the smoke accepts and the dispatcher's config loader refuses, so its
    leases cannot be read: a release some process there runs might be removed, so none is."""
    from seldon import release as REL
    shas, on_disk, rec, out = _four_promotions_with_a_lease_on_the_first(tmp_path, home,
                                                                          {"good": str(tmp_path / "repos" / "good")})
    assert on_disk == sorted(shas)
    assert "the leases of good cannot be read" in out["retention"]["skipped"]
    assert [t for t, _ in rec.events if t == REL.EVENT_RELEASE_REMOVED] == []


def test_a_promotion_with_no_configured_count_removes_nothing_and_says_so(tmp_path, home):
    from seldon import release as REL
    from seldon.commands import release as RC
    src, sha0 = _world(tmp_path, {"good": True})
    rec = Recorder()
    RC.promote_if_due(src, "main", home, rec.record, rec.notify, rec.held)
    for n in range(1, 4):
        _commit(src, {"seldon/mod.py": f"X = {n + 1}\n"}, f"package change {n}")
        out = RC.promote_if_due(src, "main", home, rec.record, rec.notify, rec.held)
    assert out["outcome"] == "promoted"
    assert "release.keep" in out["retention"]["skipped"]
    assert len([x for x in home.iterdir() if not x.name.startswith(".") and not x.is_symlink()]) == 4
    assert [t for t, _ in rec.events if t == REL.EVENT_RELEASE_REMOVED] == []


def test_seldons_own_seldon_yaml_configures_the_count():
    from seldon.commands import release as RC
    repo = Path(__file__).resolve().parent.parent
    assert RC.retention_keep(repo) >= 1


def test_the_supervisor_argv_runs_without_the_cwd_on_its_path_in_this_interpreter():
    """`-P` exists in this interpreter (Python 3.11 or later), so the argv the launch builds is runnable here."""
    assert sys.version_info >= (3, 11)
    r = subprocess.run([sys.executable, "-P", "-c", "import sys; print(sys.flags.safe_path)"], capture_output=True,
                       text=True, timeout=60)
    assert r.stdout.strip() == "True"
