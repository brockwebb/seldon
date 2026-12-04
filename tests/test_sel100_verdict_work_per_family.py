"""SEL-100 (REVIEW-008 F-01, F-03..F-07): the dispatcher's verdict work is filed once per note FAMILY, a stalled filing
counts against its budget, the filing is recorded in the same write as the task's registration, and registration's
own verify is bounded.

- F-01: `held_notes` grouped c14's rows by member note while judging each member by its family's verdict (SEL-095,
  AD-036-R40), so two held members of one family got two filings for one family's work.
- F-03: the filed task's Governing line named bare `AD-036`, which a consumer with its own `AD-036_*.md` resolves to
  ITS note; it now names `seldon:AD-036`, which only the seldon repository resolves.
- F-04: a filed task left `proposed` or `blocked` kept its note `open` forever, so the escalation never rang.
- F-05: `act` filed, then emitted `prior_art_work_filed` in a second write; an emit that raised left nothing `plan`
  read, and the next pass filed again. The filing is now a property on the task's own `artifact_created`.
- F-07: registration ran `prior_art.verify_note` with no bound; it now waits at most
  `dispatch.verdict_work.registration_verify_timeout_s`, after which the hold stands and verdict work takes it.

The plan, render and config tests need nothing; the bounded verify uses SEL-084's project (real git, real hook); the
end-to-end filing uses real Neo4j, as `tests/test_sel088_held_fail_gets_verdict_work.py`.
"""
from __future__ import annotations

import copy
import threading
import time
from pathlib import Path

import pytest
import yaml

from seldon.core import dispatch as D
from seldon.core import governing_commit as gc
from seldon.core import prior_art as pa
from seldon.core import verdict_work as VW

ROOT = Path(__file__).resolve().parent.parent
BASE = "docs/design/AD-098_base.md"
ADD1 = "docs/design/AD-098_ADDENDUM_01_a_later_ruling.md"
ADD2 = "docs/design/AD-098_ADDENDUM_02_another_ruling.md"
NOW = "2026-12-02T12:00:00Z"


def _held(note=BASE, sha="f1", members=(ADD1, ADD2)):
    return {"note": note, "sha256": sha, "state": "fail", "problems": ["missing: no `## Prior art` section"],
            "members": list(members), "files": [note, *members],
            "tasks": [{"task_id": "held-1", "name": "probe", "source_file": "cc_tasks/x.md"}]}


def _filed(note=BASE, task_id="vt-1", sha="f1", ts="2026-12-02T11:00:00Z"):
    return {"event_type": VW.EVENT_FILED, "timestamp": ts, "payload": {"note": note, "sha256": sha, "task_id": task_id}}


def _family_project(tmp_path) -> tuple[Path, dict]:
    """A project with a base note and two addenda, no verdict for any: c14 holds every member as its family's."""
    d = tmp_path / "proj"
    (d / "docs" / "design").mkdir(parents=True)
    (d / BASE).write_text("# AD-098 a base\n", encoding="utf-8")
    (d / ADD1).write_text("# AD-098 ADDENDUM 01\n", encoding="utf-8")
    (d / ADD2).write_text("# AD-098 ADDENDUM 02\n", encoding="utf-8")
    (d / "docs/design/AD-036_baseline.txt").write_text("", encoding="utf-8")
    config = yaml.safe_load((ROOT / "seldon.yaml").read_text(encoding="utf-8"))
    config["prior_art"]["gate"]["verdict_ledger_without_governed"] = "state/verdicts.jsonl"
    config.pop("governed", None)
    return d, config


def _row(task_id, note):
    return {"candidate": True, "task_id": task_id, "name": task_id, "source_file": f"cc_tasks/{task_id}.md",
            "criteria": {"c14": {"ok": False, "unverified": [{"note": note}]}}}


# --------------------------------------------------------------------------------------------- F-01: a family

def test_sel100_two_held_members_of_one_family_are_one_held_entry(tmp_path):
    d, config = _family_project(tmp_path)
    held = VW.held_notes([_row("t1", ADD1), _row("t2", ADD2)], d, config)
    assert [h["note"] for h in held] == [BASE], held
    [h] = held
    assert sorted(h["members"]) == [ADD1, ADD2]
    assert h["files"] == [BASE, ADD1, ADD2]
    assert sorted(t["task_id"] for t in h["tasks"]) == ["t1", "t2"]
    assert h["state"] == "missing"


def test_sel100_the_family_key_changes_when_any_member_changes(tmp_path):
    d, config = _family_project(tmp_path)
    before = VW.held_notes([_row("t1", ADD1)], d, config)[0]["sha256"]
    (d / ADD2).write_text("# AD-098 ADDENDUM 02, changed\n", encoding="utf-8")
    assert VW.held_notes([_row("t1", ADD1)], d, config)[0]["sha256"] != before


def test_sel100_a_filing_recorded_for_a_member_counts_for_its_family():
    """Events written before SEL-100 name the member; the family's entry still reads them."""
    out = VW.plan([_held()], [_filed(note=ADD1)], {"vt-1": "in_progress"}, 2)
    assert out["file"] == [] and [h["task_id"] for h in out["open"]] == ["vt-1"]


def test_sel100_the_rendered_family_task_touches_every_file_of_the_family():
    text = VW.render({**_held(), "attempt": 1}, token="SEL-999", project="seldon", date="2026-12-02",
                     spend_tokens=550_000)
    touches = D._header_value(text, "Touches")
    for f in (BASE, ADD1, ADD2):
        assert f in touches, touches
    assert f"verify --no-record {BASE}" in text


# ------------------------------------------------------------------------------------- F-03: the Governing line

def test_sel100_a_consumers_own_ad036_does_not_hold_the_verdict_task(tmp_path):
    consumer = tmp_path / "consumer"
    (consumer / "docs" / "design").mkdir(parents=True)
    (consumer / "docs/design/AD-036_its_own_note.md").write_text("# AD-036 a consumer's own note\n", encoding="utf-8")
    (consumer / "docs/design/AD-036_baseline.txt").write_text("", encoding="utf-8")
    config = yaml.safe_load((ROOT / "seldon.yaml").read_text(encoding="utf-8"))
    config["prior_art"]["gate"]["verdict_ledger_without_governed"] = "state/verdicts.jsonl"
    config.pop("governed", None)
    text = VW.render({**_held(), "attempt": 1}, token="CON-1", project="consumer", date="2026-12-02",
                     spend_tokens=550_000)
    task = consumer / "cc_tasks" / "2026-12-02_CON-1_x.md"
    task.parent.mkdir()
    task.write_text(text, encoding="utf-8")
    assert pa.registration_holds(task, consumer, config) == []
    # The premise: a bare id WOULD be held there.
    task.write_text(text.replace("seldon:AD-036", "AD-036"), encoding="utf-8")
    assert [h["note"] for h in pa.registration_holds(task, consumer, config)] == ["docs/design/AD-036_its_own_note.md"]


def test_sel100_seldon_still_resolves_its_own_qualified_ad036():
    text = VW.render({**_held(), "attempt": 1}, token="SEL-999", project="seldon", date="2026-12-02",
                     spend_tokens=550_000)
    s = pa.settings(ROOT, yaml.safe_load((ROOT / "seldon.yaml").read_text(encoding="utf-8")))
    assert pa.governing_notes(text, ROOT, s) == ["docs/design/AD-036_prior_art_receipts_gate.md"]
    assert pa.governing_notes("**Governing:** factory:AD-036.\n", ROOT, s) == []


# ------------------------------------------------------------------------------------------- F-04: a stall

def test_sel100_a_filing_left_proposed_or_blocked_past_the_interval_counts_as_ended():
    for state in ("proposed", "blocked"):
        out = VW.plan([_held()], [_filed(ts="2026-12-01T00:00:00Z")], {"vt-1": state}, 2,
                      now=NOW, stalled_after_s=3600)
        assert [h["attempt"] for h in out["file"]] == [2], (state, out)
        events = [_filed(ts="2026-12-01T00:00:00Z"), _filed(task_id="vt-2", ts="2026-12-01T01:00:00Z")]
        out = VW.plan([_held()], events, {"vt-1": state, "vt-2": state}, 2, now=NOW, stalled_after_s=3600)
        assert out["file"] == [] and [h["filed"] for h in out["exhausted"]] == [["vt-1", "vt-2"]], (state, out)


def test_sel100_a_filing_inside_the_interval_or_running_stays_open():
    out = VW.plan([_held()], [_filed(ts="2026-12-02T11:30:00Z")], {"vt-1": "proposed"}, 2,
                  now=NOW, stalled_after_s=3600)
    assert out["file"] == [] and [h["task_id"] for h in out["open"]] == ["vt-1"]
    out = VW.plan([_held()], [_filed(ts="2026-12-01T00:00:00Z")], {"vt-1": "in_progress"}, 2,
                  now=NOW, stalled_after_s=3600)
    assert out["file"] == [] and [h["task_id"] for h in out["open"]] == ["vt-1"]


def test_sel100_the_new_keys_are_validated_with_defaults():
    s = VW.load_settings(None)
    assert s["stalled_after_s"] == VW.STALLED_AFTER_S_DEFAULT
    assert s["registration_verify_timeout_s"] == VW.REGISTRATION_VERIFY_TIMEOUT_S_DEFAULT
    for bad in ({"stalled_after_s": 0}, {"stalled_after_s": True}, {"registration_verify_timeout_s": -1},
                {"registration_verify_timeout_s": "10"}):
        with pytest.raises(VW.VerdictWorkConfigError, match=next(iter(bad))):
            VW.load_settings(bad)
    config = yaml.safe_load((ROOT / "seldon.yaml").read_text(encoding="utf-8"))
    cfg = D.load_dispatch_config(ROOT, copy.deepcopy(config))
    assert cfg[VW.CONFIG_KEY]["stalled_after_s"] == VW.STALLED_AFTER_S_DEFAULT


# ------------------------------------------------------------------------------------ F-05: one write

def test_sel100_a_filing_in_the_graph_with_no_event_is_not_filed_again():
    graph = [{"task_id": "vt-1", "note": BASE, "sha256": "f1", "state": "proposed", "created_at": NOW}]
    out = VW.plan([_held()], [], {}, 2, filings_in_graph=graph)
    assert out["file"] == [] and [h["task_id"] for h in out["open"]] == ["vt-1"]
    graph[0]["state"] = "completed"
    out = VW.plan([_held()], [], {}, 2, filings_in_graph=graph)
    assert [h["attempt"] for h in out["file"]] == [2]


def test_sel100_act_records_the_filing_on_the_registration_and_survives_a_failed_emit(tmp_path):
    d, config = _family_project(tmp_path)
    registered: list = []
    said: list = []

    def file(content, name, properties):
        registered.append({"task_id": f"vt-{len(registered) + 1}", "properties": properties})
        return {"artifact_id": registered[-1]["task_id"], "rel_path": f"cc_tasks/{name}"}

    def emit(t, p):
        raise RuntimeError("StoreLockTimeout: the store is held")

    def graph():
        return [{"task_id": r["task_id"], "note": r["properties"][VW.PROP_FOR],
                 "sha256": r["properties"][VW.PROP_SHA], "state": "proposed", "created_at": NOW}
                for r in registered]

    kw = dict(events=[], states=lambda ids: {}, filings_in_graph=graph, allocate=lambda p: f"SEL-{900 + len(registered)}",
              prefix=lambda: "SEL", file=file, emit=emit, escalate=lambda p: None, say=said.append, now=NOW)
    settings = VW.load_settings({"prefix": "SEL", "enabled": True})      # opt-in since SEL-130 (AD-036-R45)
    rows = [_row("t1", ADD1), _row("t2", ADD2)]
    first = VW.act(d, config, settings, rows, **kw)
    assert len(first["filed"]) == 1 and len(registered) == 1, (first, said)
    assert registered[0]["properties"][VW.PROP_FOR] == BASE
    assert any("not recorded" in line for line in said), said
    second = VW.act(d, config, settings, rows, **kw)
    assert second["filed"] == [] and len(registered) == 1, second


# ---------------------------------------------------------------------------- F-07: a bounded verify

def test_sel100_registrations_verify_is_bounded_and_records_nothing_past_the_bound(tmp_path, monkeypatch):
    d, config = _family_project(tmp_path)
    release = threading.Event()
    monkeypatch.setattr(pa, "verify_note", lambda *a, **k: release.wait(30) and None)
    recorded: list = []
    monkeypatch.setattr(pa, "record_verdict", lambda *a, **k: recorded.append(a))
    holds = [{"note": ADD1, "sha256": pa._sha((d / ADD1).read_bytes()), "family": BASE}]
    said: list = []
    t0 = time.monotonic()
    try:
        out = gc.verify_missing(d, config, holds, timeout_s=0.3, say=said.append)
        assert time.monotonic() - t0 < 10
        assert out == [] and recorded == []
        assert any("registration_verify_timeout_s" in line and BASE in line for line in said), said
    finally:
        release.set()


def test_sel100_registration_passes_its_configured_bound_to_the_verify():
    import inspect

    from seldon.commands import cc
    # SEL-101 (REVIEW-008 F-11): `register_task_file` opens the append capture and calls `_register_task_file`, which
    # holds the body this pin reads.
    src = inspect.getsource(cc._register_task_file)
    assert "registration_verify_timeout_s" in src and "timeout_s=" in src


# ---------------------------------------------------------------------------- the filing, end to end

@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_sel100_a_failed_filed_emit_files_nothing_more_on_the_next_pass(tmp_path, monkeypatch):
    from seldon.commands import dispatch as S
    from seldon.config import get_neo4j_driver
    from seldon.core.events import read_events
    from tests.test_cc_register_commits_note import _git, make_repo, seldon_cc_register
    from tests.test_sel084_registration_records_a_missing_verdict import ADDENDUM, BASE as B, TASK, _addendum, _task

    repo = make_repo(tmp_path, monkeypatch)
    d = repo["dir"]
    (d / B).write_text("# AD-098 a baseline note\n\nWritten before the gate.\n", encoding="utf-8")
    (d / "docs/design/AD-036_baseline.txt").write_text(f"docs/design/OLD.md\n{B}\n", encoding="utf-8")
    _git(d, "add", "-A")
    _git(d, "commit", "-qm", "a baseline note")
    _addendum(repo, passing=False)
    _task(repo)
    assert f"UNVERIFIED: {ADDENDUM}" in seldon_cc_register(TASK, project_dir=str(d))
    rows = [{"candidate": True, "task_id": "held-task", "name": "probe", "source_file": TASK,
             "criteria": {"c14": {"unverified": D.governing_unverified(d, d / TASK), "ok": False}}}]
    # SEL-130 (AD-036-R45): verdict work is opt-in now; this test opts in to exercise the filing.
    cfg = {VW.CONFIG_KEY: VW.load_settings({"prefix": "SEL", "enabled": True}), "notify": None}
    driver = get_neo4j_driver(repo["config"])
    database = repo["config"]["neo4j"]["database"]
    real = S._emit

    def failing(project_dir, session_id, event_type, payload):
        if event_type == VW.EVENT_FILED:
            raise RuntimeError("StoreLockTimeout: held by the merge round")
        return real(project_dir, session_id, event_type, payload)

    try:
        monkeypatch.setattr(S, "_emit", failing)
        first = S._verdict_work(d, None, cfg, rows, driver, database, dry_run=False)
        assert len(first["filed"]) == 1, first
        assert [e for e in read_events(d) if e.get("event_type") == VW.EVENT_FILED] == []
        [created] = [e for e in read_events(d) if e.get("event_type") == "artifact_created"
                     and (e["payload"].get("properties") or {}).get(VW.PROP_FOR)]
        assert created["payload"]["artifact_id"] == first["filed"][0]["task_id"]
        assert created["payload"]["properties"][VW.PROP_FOR] == B
        second = S._verdict_work(d, None, cfg, rows, driver, database, dry_run=False)
        assert second["filed"] == [] and [o["task_id"] for o in second["open"]] == [first["filed"][0]["task_id"]]
        assert len(list((d / "cc_tasks").glob("*_SEL-0*.md"))) == 1
    finally:
        driver.close()
