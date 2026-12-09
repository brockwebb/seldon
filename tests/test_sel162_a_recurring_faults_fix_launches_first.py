"""SEL-162 (AD-034 ADDENDUM 35): a fix for a fault that has recurred launches ahead of other work, as a class named once
in configuration (`dispatch.recurring_fix_first`), not as a per-task priority.

The class is read from what a fix task already carries, factory DN-019 D3's `**Failure class:**` line: a task whose
line says "seen before" at least `min_seen` times and "change: removes the cause", whose key the failure-class
register holds with at least `min_seen` tasks of its own count. A claim with no register entry behind it is ordered as
ordinary work and one record says why. Finished work waiting to land (SEL-142) and the coordination lane (SEL-054)
still go ahead of it; within the class the order is first filed (DN-006 decision 9).

Planted tasks only; no graph. The replay over the week is `docs/evidence/sel162/replay.py`.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
import yaml

from seldon.core import dispatch as D
from seldon.core import fix_first as FF

RESOURCES = {"neo4j": {"paths": []}}
LINE = ("kind:stuck:dirty_tree:other | seen before: 3 (SEL-1, SEL-2, SEL-3) | cause: the store is tracked "
        "(record: docs/x.md:4) | change: removes the cause")


def _row(task_id: str, created_at: str, name: str | None = None, source: str | None = None) -> dict:
    return {"task_id": task_id, "created_at": created_at, "name": name or task_id, "source_file": source,
            "candidate": True, "eligible": True,
            "concurrency": D.parse_concurrency("no", f"area/{task_id}/**", RESOURCES)}


def _register(path: Path, classes: list[dict]) -> Path:
    path.write_text(json.dumps({"generated": "2026-12-09T00:00:00Z", "classes": classes}))
    return path


def _class(cid: str, tasks: int, keys: list[str] | None = None, candidate: bool = False) -> dict:
    return {"id": cid, "keys": keys or [cid], "instance_tasks": tasks, "candidate": candidate}


def _fx(register: Path | None, min_seen: int = 2) -> dict:
    return FF.load({"min_seen": min_seen, **({"register": str(register)} if register else {})}, base=Path("/"))


def _task(tmp: Path, name: str, failure_class: str | None) -> str:
    rel = f"cc_tasks/{name}.md"
    (tmp / "cc_tasks").mkdir(exist_ok=True)
    head = f"**Failure class:** {failure_class}\n" if failure_class else ""
    (tmp / rel).write_text(f"# {name}\n\n**Status:** proposed\n**Spend:** 1M tokens\n{head}\n## Part A\n\nwork\n")
    return rel


# ======================================================================================== the line (DN-019 D3)

def test_the_line_is_read_as_factory_reads_it():
    assert FF.parse_line(LINE) == {"key": "kind:stuck:dirty_tree:other", "seen": 3, "change": "removes the cause"}
    first = "k | seen before: first | cause: not established | change: catches its effects"
    assert FF.parse_line(first) == {"key": "k", "seen": 0, "change": "catches its effects"}
    # FAC-246: words after the count, before the `|`, are read as no ids, not as no line (SEL-162's own line).
    words = "kind:aged:x | seen before: 42 seldon fix tasks waited (s2) | cause: FIFO | change: removes the cause"
    assert FF.parse_line(words)["seen"] == 42
    assert FF.parse_line("kind:x | seen often | change: removes the cause") is None
    assert FF.parse_line(None) is None


# ======================================================================================== membership

def test_a_recurring_fix_that_removes_the_cause_and_the_register_holds_is_a_member(tmp_path):
    reg = FF.read_register(_register(tmp_path / "r.json", [_class("kind:stuck:dirty_tree:other", 5)]))
    j = FF.judge(LINE, _fx(tmp_path / "r.json"), reg)
    assert j["member"] is True and j["key"] == "kind:stuck:dirty_tree:other" and j["register_tasks"] == 5


def test_a_class_is_found_by_any_of_its_keys(tmp_path):
    reg = FF.read_register(_register(tmp_path / "r.json", [_class("c1", 4, keys=["kind:stuck:dirty_tree:other"])]))
    assert FF.judge(LINE, _fx(tmp_path / "r.json"), reg)["member"] is True


@pytest.mark.parametrize("line", [
    "kind:stuck:dirty_tree:other | seen before: 1 (SEL-1) | cause: c (record: x:1) | change: removes the cause",
    "kind:stuck:dirty_tree:other | seen before: first | cause: c (record: x:1) | change: removes the cause",
    "kind:stuck:dirty_tree:other | seen before: 3 | cause: c (record: x:1) | change: catches its effects",
])
def test_a_line_that_does_not_claim_the_class_is_ordinary_and_records_nothing(tmp_path, line):
    reg = FF.read_register(_register(tmp_path / "r.json", [_class("kind:stuck:dirty_tree:other", 5)]))
    j = FF.judge(line, _fx(tmp_path / "r.json"), reg)
    assert j["member"] is False and j["claims"] is False and j["reason"] is None


def test_a_claim_with_no_register_entry_behind_its_key_is_ordinary_work(tmp_path):
    reg = FF.read_register(_register(tmp_path / "r.json", [_class("kind:other", 9)]))
    j = FF.judge(LINE, _fx(tmp_path / "r.json"), reg)
    assert j["member"] is False and j["claims"] is True and j["reason"] == FF.NO_REGISTER_ENTRY


def test_a_candidate_group_is_not_a_register_entry(tmp_path):
    """Factory FAC-272: a candidate group is not a failure class; the lookup offers no key from it."""
    reg = FF.read_register(_register(tmp_path / "r.json", [_class("kind:stuck:dirty_tree:other", 9, candidate=True)]))
    assert FF.judge(LINE, _fx(tmp_path / "r.json"), reg)["reason"] == FF.NO_REGISTER_ENTRY


def test_a_claim_the_registers_own_count_does_not_reach_is_ordinary_work(tmp_path):
    """The stated count is the author's; the register's is the measurement. A claim of 3 the register knows as 1 is
    not a recurring fault, so no author can set a priority by writing a number."""
    reg = FF.read_register(_register(tmp_path / "r.json", [_class("kind:stuck:dirty_tree:other", 1)]))
    j = FF.judge(LINE, _fx(tmp_path / "r.json"), reg)
    assert j["member"] is False and j["reason"] == FF.REGISTER_COUNT_BELOW


def test_an_unreadable_register_admits_no_claim_and_says_why(tmp_path):
    reg = FF.read_register(tmp_path / "absent.json")
    assert reg["error"]
    j = FF.judge(LINE, _fx(tmp_path / "absent.json"), reg)
    assert j["member"] is False and j["reason"] == FF.REGISTER_UNREADABLE and "absent.json" in j["detail"]


def test_with_no_register_configured_the_header_alone_decides(tmp_path):
    """The stop condition's reading: where no register can be read from seldon's side, order by the header alone."""
    j = FF.judge(LINE, _fx(None), FF.read_register(None))
    assert j["member"] is True and j["basis"] == FF.BASIS_HEADER


# ======================================================================================== the order

def _ten_then_fix(tmp_path):
    reg = _register(tmp_path / "r.json", [_class("kind:stuck:dirty_tree:other", 5)])
    rows = [_row(f"old{i}", f"2026-12-01T0{i}:00:00Z", source=_task(tmp_path, f"old{i}", None)) for i in range(10)]
    rows.append(_row("fix", "2026-12-02T00:00:00Z", source=_task(tmp_path, "fix", LINE)))
    return rows, _fx(reg)


def test_a_member_filed_after_ten_ready_tasks_launches_next_when_a_slot_frees(tmp_path):
    rows, fx = _ten_then_fix(tmp_path)
    fixes = FF.annotate(rows, tmp_path, fx)
    assert fixes == {"fix"}
    order = D.fifo(rows, None, first=set(), fixes=fixes)
    assert [r["task_id"] for r in order][:2] == ["fix", "old0"]
    running = [{"task_id": "busy", "concurrency": D.parse_concurrency("no", "area/busy/**", RESOURCES)}]
    plan = D.plan_launches([{"task_id": r["task_id"], "concurrency": r["concurrency"]} for r in order],
                           running, 2, RESOURCES)
    assert plan["launch"] == ["fix"]


def test_within_the_class_the_order_is_first_filed(tmp_path):
    reg = _register(tmp_path / "r.json", [_class("kind:stuck:dirty_tree:other", 5)])
    rows = [_row("old", "2026-12-01T00:00:00Z", source=_task(tmp_path, "old", None)),
            _row("later", "2026-12-03T00:00:00Z", source=_task(tmp_path, "later", LINE)),
            _row("earlier", "2026-12-02T00:00:00Z", source=_task(tmp_path, "earlier", LINE))]
    fixes = FF.annotate(rows, tmp_path, _fx(reg))
    assert [r["task_id"] for r in D.fifo(rows, None, fixes=fixes)] == ["earlier", "later", "old"]


def test_a_claim_with_no_register_entry_keeps_its_filed_place(tmp_path):
    reg = _register(tmp_path / "r.json", [_class("kind:other", 5)])
    rows = [_row("old", "2026-12-01T00:00:00Z", source=_task(tmp_path, "old", None)),
            _row("claim", "2026-12-02T00:00:00Z", source=_task(tmp_path, "claim", LINE))]
    fixes = FF.annotate(rows, tmp_path, _fx(reg))
    assert fixes == set()
    assert [r["task_id"] for r in D.fifo(rows, None, fixes=fixes)] == ["old", "claim"]
    assert rows[1][FF.ROW_KEY]["reason"] == FF.NO_REGISTER_ENTRY


def test_finished_work_waiting_to_land_still_goes_ahead_of_the_class_and_the_lane_ahead_of_both(tmp_path):
    rows, fx = _ten_then_fix(tmp_path)
    rows.append(_row("kept", "2026-12-03T00:00:00Z"))
    rows.append(_row("ooda", "2026-12-04T00:00:00Z", name="OODA-1"))
    lane = {"name_pattern": r"^OODA-", "_re": re.compile(r"^OODA-")}
    fixes = FF.annotate(rows, tmp_path, fx)
    order = [r["task_id"] for r in D.fifo(rows, lane, first={"kept"}, fixes=fixes)]
    assert order[:4] == ["ooda", "kept", "fix", "old0"]


def test_a_project_without_the_key_orders_exactly_as_before(tmp_path):
    rows, _ = _ten_then_fix(tmp_path)
    assert FF.annotate(rows, tmp_path, None) == set()
    assert [r["task_id"] for r in D.fifo(rows, None, first=set())][-1] == "fix"
    assert all(FF.ROW_KEY not in r for r in rows)


def test_a_row_that_is_not_a_candidate_is_not_read(tmp_path):
    rows, fx = _ten_then_fix(tmp_path)
    rows[-1]["candidate"] = False
    assert FF.annotate(rows, tmp_path, fx) == set()


# ======================================================================================== the one record

def test_a_claim_ordered_as_ordinary_work_is_recorded_once_with_its_reason(tmp_path):
    reg = _register(tmp_path / "r.json", [_class("kind:other", 5)])
    rows = [_row("claim", "2026-12-02T00:00:00Z", source=_task(tmp_path, "claim", LINE))]
    FF.annotate(rows, tmp_path, _fx(reg))
    first = FF.records_due(rows, [])
    assert [(p["task_id"], p["key"], p["reason"]) for p in first] == [
        ("claim", "kind:stuck:dirty_tree:other", FF.NO_REGISTER_ENTRY)]
    assert "kind:stuck:dirty_tree:other" in first[0]["why"]
    seen = [{"event_type": FF.EVENT_ORDINARY, "payload": first[0]}]
    assert FF.records_due(rows, seen) == []


def test_a_member_and_a_task_with_no_line_write_no_record(tmp_path):
    rows, fx = _ten_then_fix(tmp_path)
    FF.annotate(rows, tmp_path, fx)
    assert FF.records_due(rows, []) == []


# ======================================================================================== configuration

def test_the_key_is_validated_at_load():
    assert FF.load(None, base=Path("/")) is None
    assert FF.load({}, base=Path("/"))["min_seen"] == FF.MIN_SEEN_DEFAULT == 2
    with pytest.raises(FF.FixFirstConfigError, match="min_seen"):
        FF.load({"min_seen": 0}, base=Path("/"))
    with pytest.raises(FF.FixFirstConfigError, match="min_seen"):
        FF.load({"min_seen": True}, base=Path("/"))
    with pytest.raises(FF.FixFirstConfigError, match="unknown"):
        FF.load({"priority": 3}, base=Path("/"))
    with pytest.raises(FF.FixFirstConfigError, match="register"):
        FF.load({"register": ""}, base=Path("/"))
    assert FF.load({"register": "../factory/state/f.json"}, base=Path("/a/seldon"))["register_path"] == \
        Path("/a/seldon/../factory/state/f.json")
    # A loader that refuses its own output fails a second load of the same block (SEL-074's trap).
    once = FF.load({"min_seen": 3}, base=Path("/"))
    assert FF.load(once, base=Path("/"))["min_seen"] == 3


def test_seldon_names_the_class_once_in_its_own_configuration():
    root = Path(__file__).resolve().parents[1]
    block = yaml.safe_load((root / "seldon.yaml").read_text())["dispatch"][FF.KEY]
    assert block["min_seen"] == 2
    assert block["register"].endswith("state/failure_classes.json")
    cfg = D.load_dispatch_config(root)
    assert cfg[FF.KEY]["min_seen"] == 2


def test_the_pass_writes_the_record_once_and_nothing_on_a_dry_run(tmp_path):
    from seldon.commands import dispatch as CD
    from seldon.core.events import read_events
    (tmp_path / "seldon.yaml").write_text("project: t\n")
    reg = _register(tmp_path / "r.json", [_class("kind:other", 5)])
    rows = [_row("claim", "2026-12-02T00:00:00Z", source=_task(tmp_path, "claim", LINE))]
    FF.annotate(rows, tmp_path, _fx(reg))
    assert CD._fix_first_records(tmp_path, "s1", rows, dry_run=True) == []
    assert len(CD._fix_first_records(tmp_path, "s1", rows, dry_run=False)) == 1
    assert CD._fix_first_records(tmp_path, "s1", rows, dry_run=False) == []
    written = [e for e in read_events(tmp_path) if e["event_type"] == FF.EVENT_ORDINARY]
    assert [e["payload"]["reason"] for e in written] == [FF.NO_REGISTER_ENTRY]
