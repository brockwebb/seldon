"""SEL-161: a seldon release reaches each other repository at stated times, after that repository's own gate has
passed on it; seldon's own repository runs its own head.

The world is SEL-114's (`tests/test_sel114_promotion.py`): a stand-in seldon checkout whose `seldon` package answers
`dispatch status` (exiting 1 in a directory named `bad`) and holds `seldon/mod.py` with `X = <n>`, plus the
registered repositories reached through `seldon.yaml` `prior_art.internal_roots_from`. A *gated* consumer here is a
git repository whose `seldon.yaml` declares `dispatch.gate_command` and whose one test reads `seldon.mod.X`, so its
gate passes or fails on exactly the seldon it imports. No model is called.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

import pytest
import yaml

from tests.test_sel114_promotion import Recorder, _commit, _git, _world, home  # noqa: F401  (home is a fixture)

GATE = "python -m pytest tests -q -p no:cacheprovider"
TIMES = ["06:00", "18:00"]


def _register(tmp_path: Path, extra: dict) -> None:
    """Add `{name: path}` to the stand-in portfolio."""
    path = tmp_path / "portfolio.yaml"
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    doc["portfolio"]["repositories"].update(extra)
    path.write_text(yaml.safe_dump(doc), encoding="utf-8")


def _gated(tmp_path: Path, name: str, want_x: int, gate_command: str | None = GATE) -> Path:
    """A consumer with a `main` branch, a dispatch block naming `gate_command`, and one test that passes only when
    the seldon it imports has `mod.X == want_x`."""
    repo = tmp_path / "repos" / name
    repo.mkdir(parents=True)
    _git(repo, "init", "-q", "-b", "main")
    dispatch = {"enabled": True, "branch": "main"}
    if gate_command:
        dispatch["gate_command"] = gate_command
    _commit(repo, {"seldon.yaml": yaml.safe_dump({"dispatch": dispatch}),
                   "tests/test_x.py": f"from seldon import mod\n\n\ndef test_x():\n    assert mod.X == {want_x}\n"},
            "consumer")
    _register(tmp_path, {name: f"repos/{name}"})
    return repo


def _times(src: Path, times=TIMES) -> None:
    cfg = yaml.safe_load((src / "seldon.yaml").read_text(encoding="utf-8"))
    cfg["release"] = {"keep": 5, "rollout_at_utc": times}
    _commit(src, {"seldon.yaml": yaml.safe_dump(cfg)}, "the rollout times")


def _cycle(src, home, rec):
    from seldon.commands import release as RC
    return RC.promote_if_due(src, "main", home, rec.record, rec.notify, rec.held)


def _cfg(repo: Path, gate_command: str = GATE) -> dict:
    from seldon.core import gate_plan as GP
    return {"branch": "main", "gate_command": gate_command, "gate_timeout_s": 120, "log_dir": "logs",
            "worktree_links": [], GP.CONFIG_KEY: GP.load_gate_config(None, gate_command)}


def _at(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=timezone.utc)


def _two_releases(tmp_path, home, consumer_x: int, name: str = "gated"):
    """sha0 promoted (before the consumer joins the list), then a package change (X = 2) promoted to seldon alone: the
    consumer is pinned to sha0, the release it ran, by the second promotion."""
    src, sha0 = _world(tmp_path, {"follower": True})
    _times(src)
    rec = Recorder()
    assert _cycle(src, home, rec)["outcome"] == "promoted"
    repo = _gated(tmp_path, name, consumer_x)
    sha1 = _commit(src, {"seldon/mod.py": "X = 2\n"}, "a package change")
    out = _cycle(src, home, rec)
    return src, sha0, sha1, repo, rec, out


# ================================================================================== a merge promotes to nobody else

def test_a_seldon_merge_cuts_a_candidate_and_promotes_it_to_nobody_but_seldon(tmp_path, home):
    from seldon import release as REL
    src, sha0, sha1, repo, rec, out = _two_releases(tmp_path, home, consumer_x=2)
    assert out["outcome"] == "promoted" and REL.current(home).name == sha1
    # The gated consumer stays on what it ran: the second promotion pinned it there before moving `current`.
    assert REL.consumer_release(home, repo).name == sha0
    pinned = [p for t, p in rec.events if t == REL.EVENT_RELEASE_PINNED]
    assert pinned == [{"repository": "gated", "path": str(repo.resolve()), "from": None, "to": sha0, "by": "first"}]
    # What a process started in each place runs.
    assert REL.resolve({}, home, cwd=repo)["sha"] == sha0
    assert REL.resolve({}, home, cwd=repo / "tests")["sha"] == sha0           # a worktree or subdirectory of it
    assert REL.resolve({}, home, cwd=tmp_path / "repos" / "follower")["sha"] == sha1
    assert REL.resolve({}, home, cwd=src)["sha"] == sha1                     # seldon runs its own head
    assert REL.resolve({REL.RELEASE_ENV: sha1}, home, cwd=repo)["sha"] == sha1   # a named release still wins
    # The smoke at promotion runs where promotion at merge still reaches: the follower, not the pinned consumer.
    promoted = [p for t, p in rec.events if t == REL.EVENT_RELEASE_PROMOTED][-1]
    assert promoted["smoke"]["ran"] == ["follower"]
    assert promoted["pinned"] == ["gated"]


def test_seldons_own_checkout_is_never_pinned_even_when_it_declares_a_gate(tmp_path, home):
    from seldon import release as REL
    src, _ = _world(tmp_path, {})
    cfg = yaml.safe_load((src / "seldon.yaml").read_text(encoding="utf-8"))
    cfg["dispatch"] = {"enabled": True, "branch": "main", "gate_command": GATE}
    _commit(src, {"seldon.yaml": yaml.safe_dump(cfg)}, "seldon dispatches")
    _register(tmp_path, {"seldon": "seldon"})
    rec = Recorder()
    _cycle(src, home, rec)
    _commit(src, {"seldon/mod.py": "X = 2\n"}, "b")
    assert _cycle(src, home, rec)["outcome"] == "promoted"
    assert REL.consumer_release(home, src) is None
    assert not [1 for t, _ in rec.events if t == REL.EVENT_RELEASE_PINNED]


def test_a_pinned_consumer_whose_status_fails_does_not_hold_seldons_own_head(tmp_path, home):
    from seldon import release as REL
    src, sha0, sha1, repo, rec, out = _two_releases(tmp_path, home, consumer_x=2, name="bad")
    assert out["outcome"] == "promoted", out
    assert REL.current(home).name == sha1 and REL.consumer_release(home, repo).name == sha0


def test_a_follower_is_still_smoked_and_holds_the_candidate_as_before(tmp_path, home):
    """The stop condition's consumer (no gate it can run) stays on promotion at merge, so the smoke still guards it."""
    from seldon import release as REL
    src, sha0 = _world(tmp_path, {"good": True})
    rec = Recorder()
    _cycle(src, home, rec)
    bad = tmp_path / "repos" / "bad"
    bad.mkdir(parents=True)
    (bad / "seldon.yaml").write_text(yaml.safe_dump({"dispatch": {"enabled": False}}), encoding="utf-8")
    _register(tmp_path, {"bad": "repos/bad"})
    _commit(src, {"seldon/mod.py": "X = 2\n"}, "b")
    assert _cycle(src, home, rec)["outcome"] == "held"
    assert REL.current(home).name == sha0 and REL.consumer_release(home, bad) is None


# ============================================================================================ the trial at the time

def _trial(src, repo, home, rec, now, **kw):
    from seldon.commands import release as RC
    return RC.trial_if_due(repo, _cfg(repo), home_dir=home, seldon_checkout=src, now=now, record=rec.record,
                           tried=lambda slot: any(t == "release_trial" and p["slot"] == slot for t, p in rec.events),
                           notify=rec.notify, **kw)


def test_at_the_stated_time_a_consumer_whose_gate_passes_moves_to_the_candidate(tmp_path, home):
    from seldon import release as REL
    src, sha0, sha1, repo, rec, _ = _two_releases(tmp_path, home, consumer_x=2)
    rec.events.append(("release_trial", {"slot": "2026-12-08T18:00:00Z"}))   # the slot before was already tried
    assert _trial(src, repo, home, rec, _at("2026-12-09T05:59:59")) is None
    assert REL.consumer_release(home, repo).name == sha0
    out = _trial(src, repo, home, rec, _at("2026-12-09T06:00:00"))
    assert out["outcome"] == "pass", out
    assert REL.consumer_release(home, repo).name == sha1
    trial = [p for t, p in rec.events if t == REL.EVENT_RELEASE_TRIAL][-1]
    assert trial["slot"] == "2026-12-09T06:00:00Z" and trial["repository"] == "gated"
    assert trial["candidate"] == sha1 and trial["from"] == sha0 and trial["outcome"] == "pass"
    assert trial["failed_files"] == [] and trial["commits"] == [sha1]
    assert trial["main"] == _git(repo, "rev-parse", "main")
    pinned = [p for t, p in rec.events if t == REL.EVENT_RELEASE_PINNED][-1]
    assert pinned == {"repository": "gated", "path": str(repo.resolve()), "from": sha0, "to": sha1, "by": "trial",
                      "slot": "2026-12-09T06:00:00Z"}
    # The scratch checkout is gone and the consumer's own tree untouched.
    assert not (repo / ".seldon" / "gate_main").exists()
    assert _git(repo, "status", "--porcelain", "--untracked-files=no") == ""
    # Nothing more in that slot, and nothing at all once the consumer runs `current`.
    assert _trial(src, repo, home, rec, _at("2026-12-09T06:30:00")) is None


def test_a_consumer_whose_gate_fails_stays_and_one_record_names_the_failed_files_and_the_seldon_commits(tmp_path,
                                                                                                       home):
    from seldon import release as REL
    from seldon.commands import dispatch_gate as GATE_MOD
    src, sha0, sha1, repo, rec, _ = _two_releases(tmp_path, home, consumer_x=1)
    sha2 = _commit(src, {"seldon/other.py": "Y = 1\n"}, "a second package change")
    rec2 = Recorder()
    assert _cycle(src, home, rec2)["outcome"] == "promoted"
    out = _trial(src, repo, home, rec, _at("2026-12-09T18:00:00"))
    assert out["outcome"] == "fail", out
    assert REL.consumer_release(home, repo).name == sha0
    trials = [p for t, p in rec.events if t == REL.EVENT_RELEASE_TRIAL]
    assert len(trials) == 1
    trial = trials[0]
    assert trial["candidate"] == sha2 and trial["from"] == sha0 and trial["step"] == "gate"
    assert trial["failed_files"] == ["tests/test_x.py"]
    assert trial["commits"] == [sha2, sha1]
    assert not [1 for t, _ in rec.events if t == REL.EVENT_RELEASE_PINNED and _.get("by") == "trial"]
    assert len(rec.notified) == 1 and rec.notified[0]["repository"] == "gated"
    # Planted control: the same gate in the same scratch checkout under the release the consumer runs passes, so the
    # red above is the candidate's, not the gate's or the live checkout's.
    control = GATE_MOD.trial_gate(repo, _cfg(repo), home / sha0, sha0)
    assert control["ok"], control["tail"]


def test_a_consumer_whose_candidate_fails_dispatch_status_stays_and_names_the_step(tmp_path, home):
    from seldon import release as REL
    src, sha0, sha1, repo, rec, _ = _two_releases(tmp_path, home, consumer_x=2, name="bad")
    out = _trial(src, repo, home, rec, _at("2026-12-09T18:00:00"))
    assert out["outcome"] == "fail" and out["step"] == "smoke"
    assert "DispatchConfigError" in out["last_line"]
    assert REL.consumer_release(home, repo).name == sha0


def test_a_consumer_with_no_gate_command_is_not_pinned_and_follows_current(tmp_path, home):
    """The stop condition: a consumer whose gate cannot be run is left on promotion at merge."""
    from seldon import release as REL
    src, sha0 = _world(tmp_path, {})
    repo = _gated(tmp_path, "nogate", 2, gate_command=None)
    rec = Recorder()
    _cycle(src, home, rec)
    sha1 = _commit(src, {"seldon/mod.py": "X = 2\n"}, "b")
    _cycle(src, home, rec)
    assert REL.consumer_release(home, repo) is None
    assert REL.resolve({}, home, cwd=repo)["sha"] == sha1
    assert _trial(src, repo, home, rec, _at("2026-12-09T18:00:00")) is None


def test_a_consumers_pass_runs_the_trial_and_its_records_land_in_its_own_store(tmp_path, home, monkeypatch):
    """The wiring: `dispatch._release_trial`, which `_pass` calls beside the scheduled gate, on a real scaffold
    project; the trial's records are the consumer's, and a second pass in the same slot runs nothing."""
    import subprocess

    from seldon import release as REL
    from seldon.commands import dispatch as S
    from seldon.core import dispatch as D
    from seldon.core.events import read_events
    from tests.dispatch_scaffold import make_project
    src, sha0 = _world(tmp_path, {})
    _times(src)
    REL.build(src, sha0, home)
    REL.promote(home, sha0)
    sha1 = _commit(src, {"seldon/mod.py": "X = 2\n"}, "a package change")
    REL.build(src, sha1, home)
    REL.promote(home, sha1)
    p = make_project(tmp_path / "consumer", dispatch_extra={"gate_command": GATE})
    (p / "tests").mkdir(exist_ok=True)
    (p / "tests" / "test_x.py").write_text("from seldon import mod\n\n\ndef test_x():\n    assert mod.X == 2\n",
                                           encoding="utf-8")
    for args in (["add", "tests/test_x.py"], ["-c", "core.hooksPath=/dev/null", "commit", "-q", "-m", "a test"]):
        r = subprocess.run(["git", "-C", str(p), *args], capture_output=True, text=True,
                           env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                                "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"})
        assert r.returncode == 0, r.stderr
    REL.pin_consumer(home, p, sha0)
    monkeypatch.setattr(REL, "source_checkout", lambda root=None: src)
    cfg = D.load_dispatch_config(p)
    out = S._release_trial(p, None, cfg, now=_at("2026-12-09T12:00:00"))
    assert out is not None and out["outcome"] == "pass", out
    kinds = [e["event_type"] for e in read_events(p) if str(e.get("event_type", "")).startswith("release_")]
    assert kinds == [REL.EVENT_RELEASE_TRIAL, REL.EVENT_RELEASE_PINNED]
    assert REL.consumer_release(home, p).name == sha1
    REL.pin_consumer(home, p, sha0)                       # back by hand: the slot is spent all the same
    assert S._release_trial(p, None, cfg, now=_at("2026-12-09T17:59:00")) is None
    assert REL.consumer_release(home, p).name == sha0


# =============================================================================================== the stated times

def test_the_stated_times_come_from_seldon_yaml_and_a_bad_value_is_refused(tmp_path):
    from seldon import release as REL
    from seldon.commands import release as RC
    src, _ = _world(tmp_path, {})
    with pytest.raises(REL.ReleaseError, match="rollout_at_utc"):
        RC.rollout_times(src)
    for bad in ([], ["25:00"], ["6"], "06:00", [6]):
        _times(src, bad)
        with pytest.raises(REL.ReleaseError, match="rollout_at_utc"):
            RC.rollout_times(src)
    _times(src, ["18:00", "06:00"])
    assert RC.rollout_times(src) == [(6, 0), (18, 0)]
    assert RC.slot([(6, 0), (18, 0)], _at("2026-12-09T05:00:00")) == "2026-12-08T18:00:00Z"
    assert RC.slot([(6, 0), (18, 0)], _at("2026-12-09T06:00:00")) == "2026-12-09T06:00:00Z"
    assert RC.slot([(6, 0), (18, 0)], _at("2026-12-09T23:59:00")) == "2026-12-09T18:00:00Z"


def test_seldons_own_yaml_states_the_times():
    from seldon.commands import release as RC
    times = RC.rollout_times(Path(__file__).resolve().parent.parent)
    assert times and all(0 <= h < 24 and 0 <= m < 60 for h, m in times)


# ======================================================================================= by hand, and what is kept

def test_by_hand_promote_and_rollback_of_one_consumer_and_of_current(tmp_path, home):
    from click.testing import CliRunner
    from seldon import release as REL
    from seldon.cli import main
    src, sha0, sha1, repo, rec, _ = _two_releases(tmp_path, home, consumer_x=2)
    runner = CliRunner()
    where = ["--checkout", str(src), "--branch", "main"]
    r = runner.invoke(main, ["release", "promote", sha1, "--repository", "gated", *where])
    assert r.exit_code == 0, r.output
    assert REL.consumer_release(home, repo).name == sha1 and REL.current(home).name == sha1
    r = runner.invoke(main, ["release", "rollback", "--repository", "gated", *where])
    assert r.exit_code == 0, r.output
    assert REL.consumer_release(home, repo).name == sha0 and REL.current(home).name == sha1
    r = runner.invoke(main, ["release", "promote", sha1, "--repository", "nobody", *where])
    assert r.exit_code != 0 and "nobody" in r.output
    r = runner.invoke(main, ["release", "status", *where, "--json"])
    assert r.exit_code == 0, r.output
    got = json.loads(r.output)
    assert got["pinned"] == {"gated": sha0}
    r = runner.invoke(main, ["release", "rollback", *where])
    assert r.exit_code == 0, r.output
    assert REL.current(home).name == sha0


def test_retention_keeps_every_release_a_consumer_is_pinned_to(tmp_path, home):
    from seldon import release as REL
    src, sha0, sha1, repo, rec, _ = _two_releases(tmp_path, home, consumer_x=2)
    for n in range(3):
        _commit(src, {"seldon/mod.py": f"X = {n + 3}\n"}, f"c{n}")
        assert _cycle(src, home, rec)["outcome"] == "promoted"
    out = REL.prune(home, 1, set())
    assert sha0 not in out["removed"] and (home / sha0 / REL.MANIFEST).is_file()


def test_a_consumer_whose_configuration_its_release_cannot_read_moves_to_current(tmp_path, home):
    """AD-037-R32's other side: the consumer's own main already asks for a seldon its pinned release is not."""
    from seldon import release as REL
    from seldon.commands import release as RC
    src, sha0, sha1, repo, rec, _ = _two_releases(tmp_path, home, consumer_x=2)
    out = RC.follow_current(home, repo, rec.record, "dispatch.x: unknown key(s) ['y']")
    assert out == {"from": sha0, "to": sha1}
    assert REL.consumer_release(home, repo).name == sha1
    pinned = [p for t, p in rec.events if t == REL.EVENT_RELEASE_PINNED][-1]
    assert pinned["by"] == "config_unreadable" and pinned["why"] == "dispatch.x: unknown key(s) ['y']"
    assert RC.follow_current(home, repo, rec.record, "again") is None          # already on current: nothing
