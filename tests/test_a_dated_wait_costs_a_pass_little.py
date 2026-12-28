"""SEL-358: a task that waits for a later date costs a pass almost nothing until that date.

`docs/evidence/pass_slower_since_1223/finding.md` (SEL-350) measured about 3.4 s for each waiting task on every pass,
nearly all of it the same work done again: the whole event store copied three times for each task, and `seldon.yaml`
parsed again for each candidate. The counts here are of that work, never of seconds. AD-038-R47 is unchanged: the
check itself still runs on every pass, so a wait that ends early launches early.

What these tests rely on elsewhere: a waiting task gives its slot to the next
(`tests/test_premise_wait_releases_parallel_slot.py`), a wait's timeout counts from its date
(`tests/test_sel070_part_a.py`), a timed-out check counts its streak (`tests/test_sel072_part_b.py`,
`tests/test_sel077_part_a.py`), a wait is refused once with no Issue (`tests/test_sel065_seven_filings.py`).
"""
from __future__ import annotations

import datetime as dt
import os
import subprocess

import pytest
import yaml

from seldon.commands import dispatch as S
from seldon.core import dispatch as D
from seldon.core import events as EV
from seldon.core import prior_art as PA
from seldon.core import stations as Q
from seldon.core import workspace_port as WP
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import (
    NEO4J_DB, RESEARCH_YAML, add_task, make_project, register, run_cli, write_stub,
)

neo4j_tests = pytest.mark.usefixtures("neo4j_available", "clean_test_db")


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    for var in D.API_KEY_VARS:
        monkeypatch.delenv(var, raising=False)


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


def _waits(command: str, statement: str = "the day has come (2099-01-01 or later)") -> str:
    return f"**Premises:**\n- premise: {statement} | check: {command} | at: launch\n"


DATED = _waits('sh -c "test $(date +%Y%m%d) -ge 20990101"')


def _once(p) -> str:
    res = run_cli(p, S.dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    return res.output


def _events(p, kind: str, reason: str | None = None) -> list:
    return [e["payload"] for e in EV.read_events(p) if e["event_type"] == kind
            and (reason is None or e["payload"].get("reason") == reason)]


# ==================================================================== the work of a pass does not grow with the waits

@neo4j_tests
def test_a_pass_reads_the_store_and_the_configuration_as_often_for_three_waiting_tasks_as_for_one(
        tmp_path, neo4j_driver, dc, monkeypatch):
    p = make_project(tmp_path)
    count = {"store": 0, "config": 0}
    copy, load = EV._copy, yaml.safe_load
    config_text = (p / "seldon.yaml").read_text(encoding="utf-8")

    def counted_copy(events):
        count["store"] += 1
        return copy(events)

    def counted_load(stream):
        count["config"] += stream == config_text
        return load(stream)
    monkeypatch.setattr(EV, "_copy", counted_copy)
    monkeypatch.setattr(yaml, "safe_load", counted_load)

    def a_pass() -> dict:
        count.update(store=0, config=0)
        _once(p)
        return dict(count)

    ids = []
    seen = {}
    for n, names in ((1, ["w1"]), (3, ["w2", "w3"])):
        for name in names:
            add_task(p, name, DATED)
            ids.append(register(p, neo4j_driver, dc, name, f"2026-12-28T00:00:0{len(ids) + 1}Z"))
        a_pass()                                    # records each new wait
        seen[n] = a_pass()                          # the pass that comes back every few minutes
        waits = D.read_last_pass(p, D.load_dispatch_config(p))["premise_waits"]
        assert set(waits) == set(ids), "every waiting task is still listed"
        assert {w["waiting"][0]["until"] for w in waits.values()} == {"2099-01-01"}
    assert seen[3] == seen[1], "a pass repeats work for each task that waits"
    assert len(_events(p, D.EVENT_REFUSED, Q.REFUSED_PREMISE_WAITING)) == 3, "one record for each wait"
    with neo4j_driver.session(database=NEO4J_DB) as s:
        assert s.run("MATCH (i:Issue) RETURN count(i) AS n").single()["n"] == 0


# ============================================================================ the date is the check's to judge

@neo4j_tests
def test_a_wait_whose_check_can_pass_early_launches_before_the_date_it_names(tmp_path, neo4j_driver, dc):
    """`premise_until` reads 2099 from this command, but the check also passes once a file exists."""
    p = make_project(tmp_path)
    add_task(p, "w", _waits('sh -c "test -f .seldon/came_early || test $(date +%Y%m%d) -ge 20990101"'))
    tid = register(p, neo4j_driver, dc, "w", "2026-12-28T00:00:01Z")
    write_stub(p, {"w": {"write": {"out/w.txt": "w\n"}}})
    _once(p)
    _once(p)
    assert [w["waiting"][0]["until"] for w in _events(p, D.EVENT_REFUSED, Q.REFUSED_PREMISE_WAITING)] == ["2099-01-01"]
    assert not _events(p, D.EVENT_LAUNCHED)
    (p / ".seldon" / "came_early").write_text("")
    _once(p)
    assert [e["task_id"] for e in _events(p, D.EVENT_LAUNCHED)] == [tid]


@neo4j_tests
def test_a_task_whose_file_changes_while_it_waits_is_read_as_it_is_now(tmp_path, neo4j_driver, dc):
    """The first premise is the recorded wait's; the file then names a date that has come, and the task launches."""
    p = make_project(tmp_path)
    add_task(p, "w", DATED)
    tid = register(p, neo4j_driver, dc, "w", "2026-12-28T00:00:01Z")
    write_stub(p, {"w": {"write": {"out/w.txt": "w\n"}}})
    _once(p)
    assert not _events(p, D.EVENT_LAUNCHED)
    add_task(p, "w", _waits('sh -c "test $(date +%Y%m%d) -ge 20200101"', "the day has come (2020-01-01 or later)"))
    _once(p)
    assert [e["task_id"] for e in _events(p, D.EVENT_LAUNCHED)] == [tid]


def _review(tmp_path, premises: str) -> dict:
    return Q.review_premises(tmp_path, premises, Q.load_stations_config({}))


def test_a_date_only_in_the_prose_does_not_hold_a_check_that_passes(tmp_path):
    text = _waits("test -f arrived", "the reply is here, expected 2099-01-01 or later")
    assert [w["until"] for w in _review(tmp_path, text)["waiting"]] == ["2099-01-01"]
    (tmp_path / "arrived").write_text("")
    assert _review(tmp_path, text)["ok"]


def test_a_bare_day_ends_when_the_machines_day_does_whatever_the_day_is_in_utc(tmp_path, monkeypatch):
    """Two zones 26 hours apart never share a day. The check's own `date` decides, in the machine's zone."""
    def in_zone(zone: str) -> tuple:
        monkeypatch.setenv("TZ", zone)
        today = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=14)     # the day it is in the eastern zone
        return _review(tmp_path, _waits(f'sh -c "test $(date +%Y%m%d) -ge {today:%Y%m%d}"')).get("waiting"), today
    assert in_zone("XXX-14")[0] is None                                       # POSIX: 14 hours east, the day has come
    waiting, today = in_zone("YYY+12")                                        # 12 hours west, it has not
    assert [w["until"] for w in waiting] == [f"{today:%Y-%m-%d}"]


def test_a_moment_with_an_offset_ends_at_that_moment(tmp_path):
    """The statement names each moment as an hour from now in a zone five hours west; the check compares seconds."""
    now, west = dt.datetime.now(dt.timezone.utc), dt.timezone(-dt.timedelta(hours=5))

    def at(moment: dt.datetime) -> dict:
        return _review(tmp_path, _waits(f'sh -c "test $(date +%s) -ge {int(moment.timestamp())}"',
                                        f"{moment.astimezone(west).isoformat(timespec='seconds')} or later"))
    later = now + dt.timedelta(hours=1)
    (wait,) = at(later)["waiting"]
    assert Q.until_moment(wait["until"]) == later.replace(microsecond=0)
    assert at(now - dt.timedelta(hours=1))["ok"]


def test_a_wait_of_two_premises_ends_only_when_the_undated_one_holds_too(tmp_path):
    text = DATED.replace("20990101", "20200101") + "- premise: the file is here | check: test -f here | at: launch\n"
    (wait,) = _review(tmp_path, text)["waiting"]
    assert wait["statement"] == "the file is here" and wait["until"] is None
    (tmp_path / "here").write_text("")
    assert _review(tmp_path, text)["ok"]


# ================================================================================ one reading of the store, shared

def _append(p, **payload) -> None:
    EV.append_event(p, EV.make_event("x", "test", "accepted", payload))


def _by_n(events: list) -> dict:
    _by_n.calls += 1
    return {str(e["payload"]["n"]): e["payload"] for e in events}


def test_a_fold_is_made_once_while_the_store_is_unchanged_and_again_after_an_append(tmp_path):
    _by_n.calls = 0
    _append(tmp_path, n=1)
    with EV.pass_scope():
        first = EV.fold(tmp_path, _by_n)
        first["1"]["n"] = 99                                       # a caller's own copy
        assert EV.fold(tmp_path, _by_n) == {"1": {"n": 1}} and _by_n.calls == 1
        _append(tmp_path, n=2)
        assert EV.fold(tmp_path, _by_n) == {"1": {"n": 1}, "2": {"n": 2}} and _by_n.calls == 2
        store = EV.store_path(tmp_path)
        store.write_text(store.read_text(encoding="utf-8").splitlines()[1] + "\n", encoding="utf-8")
        assert EV.fold(tmp_path, _by_n) == {"2": {"n": 2}} == _by_n(EV.read_events_uncached(tmp_path))
    before = _by_n.calls
    EV.fold(tmp_path, _by_n)
    EV.fold(tmp_path, _by_n)
    assert _by_n.calls == before + 2, "nothing is kept outside a pass"


# ============================================================================== Part B: one parse of each configuration

@pytest.fixture
def parses(monkeypatch):
    seen = []
    real = yaml.safe_load

    def load(stream):
        seen.append(stream)
        return real(stream)
    monkeypatch.setattr(yaml, "safe_load", load)
    return seen


@pytest.fixture
def noted(tmp_path):
    """A project under the prior-art gate with one governing note no verdict was recorded for."""
    (tmp_path / "docs" / "design").mkdir(parents=True)
    (tmp_path / "cc_tasks").mkdir()
    (tmp_path / "docs" / "design" / "AD-001_a_note.md").write_text("# AD-001\n", encoding="utf-8")
    (tmp_path / "baseline.txt").write_text("", encoding="utf-8")
    block = {"log": "log.jsonl", "internal_roots": [{"name": "own", "path": "."}],
             "internal": {"default_include": ["docs/**"], "suffixes": [".md"], "top_n": 5, "max_file_bytes": 1000,
                          "bm25": {"k1": 1.2, "b": 0.75}},
             "graphs": {"graph": "graphs/none", "k": 5},
             "gate": {"design_dir": "docs/design", "baseline": "baseline.txt", "exempt_globs": [],
                      "verdict_ledger_without_governed": "ledger.jsonl"}}
    (tmp_path / "seldon.yaml").write_text(yaml.safe_dump({"prior_art": block}), encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    tasks = []
    for i in range(4):
        t = tmp_path / "cc_tasks" / f"t{i}.md"
        t.write_text(f"# t{i}\n\n**Governing:** AD-001.\n", encoding="utf-8")
        tasks.append(t)
    return tmp_path, tasks


def test_four_candidates_parse_the_configuration_once_in_a_pass_and_read_the_same(noted, parses):
    p, tasks = noted
    outside = [D.governing_unverified(p, t) for t in tasks]
    assert [r["note"] for r in outside[0]] == ["docs/design/AD-001_a_note.md"], outside
    parses.clear()
    with WP.pass_scope():
        assert [D.governing_unverified(p, t) for t in tasks] == outside
    assert len(parses) == 1


def test_four_candidates_ask_git_for_the_projects_place_once_in_a_pass(noted, monkeypatch):
    p, tasks = noted
    asked = []
    real = PA._git
    monkeypatch.setattr(PA, "_git", lambda root, *a, **k: (asked.append(a), real(root, *a, **k))[1])
    with WP.pass_scope():
        for t in tasks:
            D.governing_unverified(p, t)
    assert len([a for a in asked if a in (WP.TOPLEVEL, WP.COMMON_DIR)]) == 2, asked


def test_a_configuration_changed_during_a_pass_is_read_as_it_is_now(tmp_path):
    """SEL-352's fault cannot come back: what is kept is keyed by the text itself, not by its path or its time."""
    f = tmp_path / "seldon.yaml"
    f.write_text("gate: {limit: 1}\n", encoding="utf-8")
    stamp = f.stat()
    with WP.pass_scope():
        first = WP.parsed_yaml(f.read_text(encoding="utf-8"))
        first["gate"]["limit"] = 9                                 # a caller's own copy
        assert WP.parsed_yaml(f.read_text(encoding="utf-8")) == {"gate": {"limit": 1}}
        f.write_text("gate: {limit: 2}\n", encoding="utf-8")       # the same size, and the same time
        os.utime(f, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
        assert WP.parsed_yaml(f.read_text(encoding="utf-8")) == {"gate": {"limit": 2}}


def test_no_parse_is_kept_outside_a_pass_and_a_bad_text_is_refused_each_time(parses):
    WP.parsed_yaml("a: 1\n")
    WP.parsed_yaml("a: 1\n")
    assert len(parses) == 2
    with WP.pass_scope():
        for _ in range(2):
            with pytest.raises(yaml.YAMLError):
                WP.parsed_yaml("a: [\n")
        assert WP.parsed_yaml("") is None and WP.parsed_yaml("d: 2026-12-28\n") == {"d": dt.date(2026, 12, 28)}
