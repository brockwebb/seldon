"""SEL-116: a Spend that reads as zero gets the floor's ceiling, and a launch with no ceiling records why.

`cc_tasks/2026-12-03_SEL-116_a_spend_that_reads_as_zero_gets_the_floors_ceiling_and_a_launch_with_no_ceiling_records_why.md`,
designed by SEL-105's ruling on filing 5 (`56b7439a`, `docs/evidence/sel105/rulings.md`). `dispatch.spend_tokens` reads a
`zero` Spend line as 0, and `stations.spend_ceiling` gave no ceiling for any falsy estimate, so 33 launches ran with
no ceiling and nothing recorded it. Prior art: fail-safe defaults (Saltzer and Schroeder 1975): an absent limit must
not silently mean no limit.

The rule: the ceiling is `max(estimate, floor) x factor` with a zero read as 0, so the measured floor binds. The
ceiling is absent only for an unreadable estimate (`None`) or a zero with no floor measured yet, and then both the
`stop_gate` record and the launch record carry `ceiling_absent` with its reason. No model call, no Neo4j.
"""
from __future__ import annotations

from datetime import datetime, timezone

import pytest

from seldon.commands import dispatch as CD
from seldon.core import dispatch as D
from seldon.core import stations as S
from seldon.core.events import append_event, make_event, read_events
from tests.dispatch_scaffold import make_project

FACTOR = S.STATIONS_DEFAULTS["spend_ceiling_factor"]
FLOOR = {"value": 50_000, "n": 3, "window": 10, "within_s": 30.0, "launches": []}
CHILD = "11111111-2222-3333-4444-555555555116"

ZERO_TASK = """# T

**Date:** 2026-12-03
**Spend:** zero model calls; the pipeline is local.
**Network:** none
**Parts:** A 1.0.

## Part A: nothing declared here

Acceptance:
- `check: true`
"""

NO_SPEND_TASK = ZERO_TASK.replace("**Spend:** zero model calls; the pipeline is local.\n", "")


# ------------------------------------------------------------------------------------------------ spend_ceiling

def test_spend_tokens_still_reads_the_zero_line_as_zero():
    """The premise of the filing: the reading is 0, not None (the fix is in the ceiling, not the reader)."""
    assert D.spend_tokens("zero model calls; the pipeline is local.") == 0


def test_a_zero_estimate_with_a_measured_floor_gets_the_floors_ceiling():
    limit = S.spend_ceiling(0, FACTOR, FLOOR)
    assert limit["ceiling"] == int(FLOOR["value"] * FACTOR)
    assert limit["binding"] == "floor" and limit["floor"]["value"] == FLOOR["value"]
    assert "ceiling_absent" not in limit


def test_a_zero_estimate_with_no_floor_measured_has_no_ceiling_and_says_why():
    for floor in (None, {**FLOOR, "value": None, "n": 0}):
        limit = S.spend_ceiling(0, FACTOR, floor)
        assert limit["ceiling"] is None
        assert limit["ceiling_absent"] == {"reason": S.CEILING_ABSENT_ZERO_NO_FLOOR, "estimate": 0}


def test_an_unreadable_estimate_has_no_ceiling_and_says_why():
    limit = S.spend_ceiling(None, FACTOR, FLOOR)
    assert limit["ceiling"] is None
    assert limit["ceiling_absent"] == {"reason": S.CEILING_ABSENT_UNREADABLE, "estimate": None}


@pytest.mark.parametrize("estimate,floor,ceiling,binding", [
    (1_000_000, None, int(1_000_000 * FACTOR), "estimate"),
    (1_000_000, FLOOR, int(1_000_000 * FACTOR), "estimate"),
    (10_000, FLOOR, int(FLOOR["value"] * FACTOR), "floor"),
])
def test_an_ordinary_estimate_is_unchanged(estimate, floor, ceiling, binding):
    limit = S.spend_ceiling(estimate, FACTOR, floor)
    assert (limit["ceiling"], limit["binding"]) == (ceiling, binding)
    assert "ceiling_absent" not in limit


# ------------------------------------------------------------------------------------------------ the stop gate

@pytest.fixture
def project(tmp_path):
    p = make_project(tmp_path)
    (p / "cc_tasks" / "t.md").write_text(ZERO_TASK, encoding="utf-8")
    (p / "logs" / "dispatch").mkdir(parents=True)
    (p / "logs" / "dispatch" / "t.log").write_text("", encoding="utf-8")
    append_event(p, make_event(D.EVENT_LAUNCHED, "dispatcher", "accepted",
                               {"task_id": "task-0116-t", "source_file": "cc_tasks/t.md", "child_session_id": CHILD,
                                "log_path": "logs/dispatch/t.log", "launched_at": "2026-12-03T00:00:00Z",
                                "permission_mode": "auto"}))
    return p


def _gate(p, floor):
    events = read_events(p)
    launch = [e for e in events if e["event_type"] == D.EVENT_LAUNCHED][-1]
    return S.stop_gate(p, launch, events, dict(S.STATIONS_DEFAULTS), p, "main", floor=floor)["record"]


def test_the_stop_gate_gives_a_zero_spend_session_the_floors_ceiling(project):
    record = _gate(project, FLOOR)
    assert record["look_at"] == int(FLOOR["value"] * FACTOR)    # SEL-158: the estimate's product is the look
    assert "ceiling_absent" not in record


def test_the_stop_gate_records_a_ceiling_absent_for_zero_with_no_floor(project):
    record = _gate(project, None)
    assert record["look_at"] is None
    assert record["ceiling_absent"]["reason"] == S.CEILING_ABSENT_ZERO_NO_FLOOR


def test_the_stop_gate_records_a_ceiling_absent_for_an_unreadable_spend(project):
    (project / "cc_tasks" / "t.md").write_text(NO_SPEND_TASK, encoding="utf-8")
    record = _gate(project, FLOOR)
    assert record["look_at"] is None
    assert record["ceiling_absent"]["reason"] == S.CEILING_ABSENT_UNREADABLE


# ------------------------------------------------------------------------------- the dispatcher's hard stop

def test_the_inspector_looks_at_a_zero_spend_session_over_the_floors_ceiling(project, monkeypatch):
    """The second caller (`inspect`, station d): it measured no floor for a zero estimate, so it set no ceiling.
    SEL-158: past that point is a look (`spend_estimate_passed`), not a stop."""
    asked = []
    monkeypatch.setattr(S, "spend_floor", lambda *a, **k: asked.append(k) or FLOOR)
    monkeypatch.setattr(S, "launch_tokens", lambda log, lp: 10 * FLOOR["value"])
    emitted = []
    out = S.inspect(project, "task-0116-t", read_events(project), dict(S.STATIONS_DEFAULTS), 30.0,
                    lambda t, p: emitted.append((t, p)) or {"event_id": f"e{len(emitted)}"},
                    now=datetime(2026, 12, 3, tzinfo=timezone.utc))
    assert asked, "the floor is measured for a zero estimate"
    assert out["ceiling"]["ceiling"] == int(FLOOR["value"] * FACTOR)
    assert not [p for t, p in emitted if t == S.EVENT_SESSION_STOP]
    (look,) = [p for t, p in emitted if t == S.EVENT_SPEND_ESTIMATE_PASSED]
    assert look["binding"] == "floor" and look["look_at"] == int(FLOOR["value"] * FACTOR)


# ------------------------------------------------------------------------------------------- the launch record

def _chosen(tokens):
    return {"task_id": "task-0116-t", "premises": [], "criteria": {"c4": {"declared_tokens": tokens}}}


def test_the_launch_record_carries_ceiling_absent_for_zero_with_no_floor(project):
    cfg = D.load_dispatch_config(project)
    fields = CD._station_fields(project, cfg, _chosen(0), read_events(project))
    assert fields["ceiling_absent"]["reason"] == S.CEILING_ABSENT_ZERO_NO_FLOOR


def test_the_launch_record_carries_no_ceiling_absent_when_a_floor_binds(project, monkeypatch):
    monkeypatch.setattr(S, "spend_floor", lambda *a, **k: FLOOR)
    cfg = D.load_dispatch_config(project)
    fields = CD._station_fields(project, cfg, _chosen(0), read_events(project))
    assert "ceiling_absent" not in fields


def test_the_launch_record_carries_no_ceiling_absent_for_an_ordinary_estimate(project):
    cfg = D.load_dispatch_config(project)
    fields = CD._station_fields(project, cfg, _chosen(300_000), read_events(project))
    assert "ceiling_absent" not in fields
    assert fields["inspection_reserve"]["tokens"] == int(300_000 * S.STATIONS_DEFAULTS["inspection_reserve_share"])
