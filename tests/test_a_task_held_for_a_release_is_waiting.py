"""SEL-334 (AD-037-R37 as amended): a task held for a seldon release is waiting, not stuck, while the event that ends the
hold is still ahead, and counts toward `dispatch_stuck` once that event has passed.

All three tasks that carried `**Needs seldon:**` on 2026-12-26 rang on their third pass; two of them were waiting for a merge
or a trial that was still to come, and the dispatcher launched all three itself (factory DIAG-046). The world here is a
throwaway seldon checkout with three commits (as `test_a_task_runs_on_a_release_that_holds_its_change`), a store of seldon's
events, and a repository that is pinned to a release or is not.
"""
from __future__ import annotations

import pytest
import yaml

from seldon import release as REL
from seldon.commands import dispatch as S
from seldon.core import dispatch as D
from tests.test_a_task_runs_on_a_release_that_holds_its_change import _commit, _git, _task

FILE = "cc_tasks/2026-12-10_SEL-212_ignore_rule.md"
MERGED_AT = "2026-12-26T13:40:06.000000Z"
PROMOTED_AT = "2026-12-26T13:41:33.000000Z"


def _ev(kind: str, at: str = "2026-12-26T12:00:00.000000Z", **payload) -> dict:
    return {"event_type": kind, "timestamp": at, "payload": payload}


def _registered(state: str = "proposed", file: str = FILE) -> list:
    """seldon's record of the needed task, moved to `state`."""
    out = [_ev("artifact_created", artifact_id="5e1212", artifact_type="ResearchTask",
               properties={"source_file": file, "name": "SEL-212"})]
    if state != "proposed":
        out.append(_ev("artifact_state_changed", artifact_id="5e1212", artifact_type="ResearchTask", to_state=state))
    return out


class World:
    """A seldon checkout, its events, and one repository whose pass runs the release at `base`."""

    def __init__(self, tmp_path, monkeypatch):
        self.src = tmp_path / "seldon"
        self.src.mkdir()
        _git(self.src, "init", "-q", "-b", "main")
        _git(self.src, "config", "user.email", "t@example.invalid")
        _git(self.src, "config", "user.name", "t")
        _git(self.src, "config", "core.hooksPath", "/dev/null")
        (tmp_path / "portfolio.yaml").write_text(yaml.safe_dump({"repositories": {"consumer": "consumer"}}))
        (self.src / "seldon.yaml").write_text(yaml.safe_dump({
            "prior_art": {"internal_roots_from": "../portfolio.yaml#repositories"},
            "dispatch": {"enabled": True, "branch": "main", "standing_band_ref": "c.yaml#x", "poll_interval_s": 300,
                         "permission_mode": "auto", "stop_file": "STOP", "log_dir": "logs", "lease_file": "l.lock"},
            "release": {"keep": 5, "rollout_at_utc": ["00:00", "06:00", "12:00", "18:00"]}}), encoding="utf-8")
        _git(self.src, "add", "seldon.yaml")
        self.base = _commit(self.src, "seldon/a.py", "base")
        self.change = _commit(self.src, "seldon/a.py", "feat(SEL-212): the change")
        self.tip = _commit(self.src, "cc_tasks/2026-12-10_SEL-212_RESULT.md", "result(SEL-212)")
        self.home = tmp_path / "releases"
        monkeypatch.setenv(REL.HOME_ENV, str(self.home))
        self.repo = tmp_path / "consumer"
        self.repo.mkdir()
        self.events: list = []
        self.trials: list = []
        self.runs = self.base

    def pin(self):
        REL.build(self.src, self.base, self.home)
        REL.pin_consumer(self.home, self.repo, self.base)

    def merge(self):
        self.events += _registered("completed")
        self.events.append(_ev(D.EVENT_FINISHED, MERGED_AT, outcome="merged", source_file=FILE,
                               merge={"commit": self.tip}))

    def promote(self, sha: str, at: str = PROMOTED_AT):
        self.events.append(_ev(REL.EVENT_RELEASE_PROMOTED, at, to=sha))

    def trial(self, slot: str, outcome: str = "fail"):
        self.trials.append(_ev(REL.EVENT_RELEASE_TRIAL, slot=slot, outcome=outcome, candidate=self.change))

    def row(self, needs: str = "SEL-212") -> dict:
        row = _task(self.repo, "SQ-285", needs)
        S.release_holds_change(self.repo, [row], seldon_events=self.events, own_events=self.trials,
                               release={"sha": self.runs, "root": "/nowhere", "source": str(self.src), "live": False})
        assert row["failed"] == ["c20"], row
        return row


@pytest.fixture
def world(tmp_path, monkeypatch):
    w = World(tmp_path, monkeypatch)
    yield w
    if w.home.is_dir():
        REL._writable(w.home)


def _waits(row: dict) -> bool:
    return S._stuck_refusals([row]) == {}


# ------------------------------------------------------------------------------------------ the end is still ahead

@pytest.mark.parametrize("state", ["proposed", "accepted", "in_progress", "blocked"])
def test_the_needed_task_is_open_and_not_merged(world, state):
    """squiddy SQ-288 at 20:25: SEL-325's session was still running."""
    world.events += _registered(state)
    row = world.row()
    assert _waits(row)
    assert f"waits for SEL-212 to merge ({state})" in "\n".join(S._refusal_lines([row], {}))


def test_the_needed_task_is_merged_and_its_release_is_not_current_yet(world):
    world.promote(world.base, "2026-12-26T12:55:50.000000Z")
    world.merge()
    row = world.row()
    assert _waits(row)
    line = "\n".join(S._refusal_lines([row], {}))
    assert "waits for seldon's next release" in line and "SEL-212" in line


def test_a_pinned_repository_waits_for_its_trial(world):
    """factory FAC-678 at 18:22: `current` held the change since 18:10, and the trial that would bring it had not run."""
    world.pin()
    world.merge()
    world.promote(world.change)
    row = world.row()
    assert _waits(row)
    assert "this repository's release trial" in "\n".join(S._refusal_lines([row], {}))


def test_a_trial_of_a_slot_that_began_before_the_release_was_current_does_not_end_the_wait(world):
    world.pin()
    world.merge()
    world.promote(world.change)
    world.trial("2026-12-26T12:00:00Z")
    assert _waits(world.row())


def test_a_named_commit_on_seldons_branch_waits_for_its_release(world):
    assert _waits(world.row(world.change[:12]))


# ------------------------------------------------------------------------------------------------ the end has passed

def test_a_header_that_does_not_parse_is_counted(world):
    assert not _waits(world.row("the latest seldon please"))


@pytest.mark.parametrize("ref", ["SEL-999", "abcdef1234567"])
def test_a_ref_that_resolves_to_nothing_is_counted(world, ref):
    world.events += _registered()
    assert not _waits(world.row(ref))


@pytest.mark.parametrize("state", ["completed", "withdrawn", "superseded"])
def test_a_needed_task_closed_with_no_merge_is_counted(world, state):
    world.events += _registered(state)
    assert not _waits(world.row())


def test_a_named_commit_that_is_not_on_seldons_branch_is_counted(world):
    """No release is built from it, so no later pass clears the hold."""
    _git(world.src, "checkout", "-q", "-b", "elsewhere")
    aside = _commit(world.src, "seldon/b.py", "never merged")
    _git(world.src, "checkout", "-q", "main")
    assert not _waits(world.row(aside))


def test_a_release_that_arrived_and_still_fails_the_test_is_counted(world, monkeypatch):
    """squiddy SQ-285 at 13:54: c20 was wrong about a release that had arrived. The arrival is read from the promotion's
    record and not from the containment test, so a fault in that test still rings."""
    monkeypatch.setattr(REL, "lacking", lambda checkout, needed, sha, live=False: REL.resolve_commit(checkout, needed))
    world.merge()
    world.promote(world.change)
    world.runs = world.change
    assert not _waits(world.row())


def test_a_pinned_repository_already_on_the_release_is_counted(world, monkeypatch):
    monkeypatch.setattr(REL, "lacking", lambda checkout, needed, sha, live=False: REL.resolve_commit(checkout, needed))
    world.pin()
    world.merge()
    world.promote(world.change)
    world.runs = world.change
    assert not _waits(world.row())


@pytest.mark.parametrize("outcome", ["pass", "fail", "error"])
def test_a_finished_trial_of_a_later_slot_ends_the_wait(world, outcome):
    world.pin()
    world.merge()
    world.promote(world.change)
    world.trial("2026-12-26T18:00:00Z", outcome)
    assert not _waits(world.row())


def test_a_trial_that_will_not_run_is_no_wait(world):
    """A person took this release off the repository's link: no trial of it runs (`release.rolled_back`)."""
    from seldon.core.events import append_event, make_event
    world.pin()
    world.merge()
    world.promote(world.change)
    append_event(world.src, make_event(event_type=REL.EVENT_RELEASE_ROLLED_BACK, actor="human", authority="accepted",
                                       payload={"from": world.change, "to": world.base, "by": "command",
                                                "repository": world.repo.name}))
    assert not _waits(world.row())


def test_one_ref_whose_end_has_passed_is_enough(world):
    world.events += _registered()
    row = world.row("SEL-212, SEL-999")
    assert not _waits(row)


def test_a_reading_that_fails_is_counted_and_said(world):
    """Not knowing is not waiting: with seldon's configuration unreadable the hold counts, as before."""
    (world.src / "seldon.yaml").unlink()
    row = world.row(world.change)
    assert not _waits(row)
    assert "seldon.yaml" in row["criteria"]["c20"]["wait_unread"]


# ------------------------------------------------------------------------------------------- the streak and the alarm

@pytest.fixture
def passes(world, monkeypatch, tmp_path):
    """`_stuck`, as a pass runs it over one row, with its events and notifications kept."""
    monkeypatch.setenv(D.STUCK_STATE_ENV, str(tmp_path / "stuck.json"))
    emitted, notified = [], []
    monkeypatch.setattr(S, "_emit", lambda _p, _s, event, payload: emitted.append((event, payload)))
    monkeypatch.setattr(S, "_run_notifier", lambda *a, **k: notified.append(a[3]))
    cfg = {"branch": "main", "stuck_after_passes": 3, "stuck_after_passes_by_criterion": {}, "poll_interval_s": 300,
           "lease_file": ".seldon/dispatch.lock"}

    def run():
        return S._stuck(world.repo, None, cfg, [world.row()], {"dirty": False, "branch": "main"}, None, False)
    return run, emitted, notified


def test_the_streak_starts_where_the_end_passes_and_the_alarm_says_what_it_waits_for(world, passes, capsys):
    run, emitted, notified = passes
    world.pin()
    world.merge()
    world.promote(world.change)
    for _ in range(6):
        assert run() == []
    world.trial("2026-12-26T18:00:00Z")
    assert run() == [] and run() == []                      # the first two passes of the streak
    assert run() == ["SQ-285"]                              # its third, at the unchanged threshold
    assert run() == []                                      # once per streak
    assert [k for k, _ in emitted] == [D.EVENT_STUCK]
    payload = emitted[0][1]
    assert payload["criterion"] == "release_lacks_change" and payload["passes"] == payload["threshold"] == 3
    assert payload["needs"] == ["SEL-212"] and payload["release"] == world.base
    assert "SEL-212" in payload["message"] and world.base[:12] in payload["message"]
    assert payload["message"] in notified[0]["SELDON_NOTIFY_MESSAGE"]
    err = capsys.readouterr().err
    assert payload["message"] in err and "dirty: (none)" not in err


def test_a_pass_that_launches_nothing_names_the_waiting_task(world):
    """Its line is the only sign of the hold now, as for a task held behind its predecessor (SEL-258)."""
    world.events += _registered("in_progress")
    lines = S._held_behind_predecessor_lines([world.row()], {})
    assert lines[0].startswith("  SQ-285 release_lacks_change: c20")
    assert "waits for SEL-212 to merge" in lines[1]
