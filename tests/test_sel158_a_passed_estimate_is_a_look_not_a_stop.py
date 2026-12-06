"""SEL-158: a session that passes its spend estimate is recorded and looked at, and is not stopped; only a runaway is.

`cc_tasks/2026-12-06_SEL-158_a_session_that_passes_its_spend_estimate_is_recorded_and_looked_at_and_is_not_stopped_only_a_runaway_is.md`,
answering factory's filing of 2026-12-05 (FAC-280) under factory F-079: passing `Spend` times `spend_ceiling_factor`
is a measurement and a point to look (one `spend_estimate_passed` record per launch, sent down the notifier the held
alarm uses), never a stop. The one hard spend bound kept is the band (`dispatch.standing_band_ref`, the machine's
`job_token_cap_default`), and its stop is named `band`, never `spend_ceiling`. Every finish carries estimate, actual
and ratio. The sweep lane's zero cap (`prune.token_cap: 0`) is a different guard and is unchanged.

Prior art (held by factory FAC-280, `docs/evidence/fac280/prior_art.md`): Shewhart 1931 (a limit triggers a look);
the phi accrual detector (staged actions); RFC 6298 and the SRE book (one final hard bound). Seldon's own check runner
already looks before it stops (`look_s`, `stop_s`, SEL-095). Planted sessions, no model call.
"""
from __future__ import annotations

from datetime import datetime, timezone

import pytest
import yaml

from seldon.core import stations as S
from seldon.core.events import read_events
from tests import stations_scaffold as F

ESTIMATE = 1_000_000                          # the scaffold task's `**Spend:** est. 1M tokens`
FACTOR = S.STATIONS_DEFAULTS["spend_ceiling_factor"]
LOOK = int(ESTIMATE * FACTOR)
BAND = 2_000_000                              # job_token_cap_default today


def _inspect(p, band=BAND, now=None):
    return S.inspect(p, F.TASK_ID, F.events(p), S.load_stations_config({}), 300, F.emitter(p), band=band,
                     now=now or datetime.now(timezone.utc))


def _hard(p):
    """The spend hard stops: `disk_ceiling` reads this machine's own disk in `inspect_in_flight` and is not this
    task's subject."""
    return [e["payload"] for e in F.events(p, S.EVENT_SESSION_STOP) if e["payload"].get("kind") == "hard"
            and e["payload"].get("reason") != "disk_ceiling"]


# ------------------------------------------------------------------------------- the look, not a stop

def test_a_session_past_its_estimate_times_the_factor_is_not_halted_and_is_looked_at_once(tmp_path):
    p = F.make_project(tmp_path)
    F.launch(p, at=F.ago(60))
    F.write_log(p, LOOK + 100_000)            # past 1.2 x 1M, under the band
    for _ in range(3):                         # three polls
        out = _inspect(p)
        assert out["reap"] is None
    assert _hard(p) == [], "passing the estimate is not a stop"
    assert not F.events(p, S.EVENT_ANDON_HALTED)
    (look,) = F.events(p, S.EVENT_SPEND_ESTIMATE_PASSED)
    body = look["payload"]
    assert body["task_id"] == F.TASK_ID and body["child_session_id"] == "child-1"
    assert body["estimate"] == ESTIMATE and body["tokens"] == LOOK + 100_000 and body["look_at"] == LOOK
    assert body["ratio"] == round((LOOK + 100_000) / ESTIMATE, 4)
    assert body["class"] == "T", "the class is the task's token prefix when it has no Kind header"
    assert body["band"] == BAND


def test_the_look_is_once_per_launch_and_a_relaunch_looks_again(tmp_path):
    p = F.make_project(tmp_path)
    F.launch(p, at=F.ago(600))
    F.write_log(p, LOOK + 1)
    _inspect(p)
    _inspect(p)
    F.launch(p, session_id="child-2", at=F.ago(60))
    _inspect(p)
    _inspect(p)
    looks = F.events(p, S.EVENT_SPEND_ESTIMATE_PASSED)
    assert [e["payload"]["child_session_id"] for e in looks] == ["child-1", "child-2"]


def test_under_the_look_point_nothing_is_written(tmp_path):
    p = F.make_project(tmp_path)
    F.launch(p, at=F.ago(60))
    F.write_log(p, LOOK - 1)
    _inspect(p)
    assert not F.events(p, S.EVENT_SPEND_ESTIMATE_PASSED) and _hard(p) == []


# ------------------------------------------------------------------------------- the runaway bound

def test_a_session_past_the_band_is_stopped_and_the_reason_is_band(tmp_path):
    p = F.make_project(tmp_path)
    F.launch(p, at=F.ago(60))
    F.write_log(p, BAND + 1)
    _inspect(p)
    _inspect(p)
    (stop,) = _hard(p)
    assert stop["reason"] == S.STOP_REASON_BAND == "band"
    assert stop["reading"]["tokens"] == BAND + 1 and stop["reading"]["band"] == BAND
    assert not any(s["reason"] == "spend_ceiling" for s in _hard(p))


def test_no_band_resolved_means_no_spend_stop_and_the_inspection_says_so(tmp_path):
    p = F.make_project(tmp_path)
    F.launch(p, at=F.ago(60))
    F.write_log(p, 10 * BAND)
    out = _inspect(p, band=None)
    assert _hard(p) == [] and out["band"] is None
    assert len(F.events(p, S.EVENT_SPEND_ESTIMATE_PASSED)) == 1


def test_no_spend_ceiling_stop_is_written_by_any_reading(tmp_path):
    """The old stop's reason is gone from the inspector whatever the reading."""
    p = F.make_project(tmp_path)
    F.launch(p, at=F.ago(60))
    for tokens in (LOOK + 1, 2 * LOOK, BAND - 1, BAND + 1, 5 * BAND):
        F.write_log(p, tokens)
        _inspect(p)
    assert [s["reason"] for s in _hard(p)] == ["band"]


def test_the_inspector_in_flight_reads_the_band_from_its_reference(tmp_path, monkeypatch):
    """`inspect_in_flight` resolves `standing_band_ref` as c4 does, and an unresolvable reference is a recorded
    `station_error`, not a silent missing bound; the inspection still runs."""
    from seldon.commands import dispatch as _CD  # noqa: F401  (imports dispatch_stations in its own order)
    from seldon.commands import dispatch_stations as ST
    from seldon.core import dispatch as D
    p = F.make_project(tmp_path)
    (p / "band.yaml").write_text(yaml.safe_dump({"cap": 3_000_000}), encoding="utf-8")
    cfg = {**D.load_dispatch_config(p), "standing_band_ref": "band.yaml#cap"}
    F.launch(p, at=F.ago(60))
    F.write_log(p, 3_000_001)
    out = ST.inspect_in_flight(p, cfg, F.TASK_ID, holder=True)
    assert out["band"] == 3_000_000 and [s["reason"] for s in _hard(p)] == ["band"]
    cfg["standing_band_ref"] = "band.yaml#missing"
    out = ST.inspect_in_flight(p, cfg, F.TASK_ID, holder=True)
    assert out["band"] is None and "band" in (out.get("band_error") or "")
    assert any("standing_band_ref" in e["payload"]["error"] for e in F.events(p, "station_error"))


# ------------------------------------------------------------------------------- the look reaches the check-in

def test_the_look_rings_the_notifier_once_per_launch_not_once_per_poll(tmp_path):
    """The held alarm's route (SEL-052): the record in the store, which the coordinator's tick reads, and the
    operator's `notify` with its outcome word. Three polls, one ring."""
    from seldon.commands import dispatch as _CD  # noqa: F401  (imports dispatch_stations in its own order)
    from seldon.commands import dispatch_stations as ST
    from seldon.core import dispatch as D
    p = F.make_project(tmp_path)
    (p / "band.yaml").write_text(yaml.safe_dump({"cap": BAND}), encoding="utf-8")
    rang = tmp_path / "rang.txt"
    cfg = {**D.load_dispatch_config(p), "standing_band_ref": "band.yaml#cap",
           "notify": f"echo \"$SELDON_NOTIFY_OUTCOME $SELDON_NOTIFY_TASK_ID\" >> {rang}"}
    F.launch(p, at=F.ago(60))
    F.write_log(p, LOOK + 5)
    for _ in range(3):
        ST.inspect_in_flight(p, cfg, F.TASK_ID, holder=True)
    assert rang.read_text().splitlines() == [f"{S.EVENT_SPEND_ESTIMATE_PASSED} {F.TASK_ID}"]
    assert len(F.events(p, S.EVENT_SPEND_ESTIMATE_PASSED)) == 1 and _hard(p) == []


# ------------------------------------------------------------------------------- the Stop gate

def _gate(p, band):
    evs = F.events(p)
    return S.stop_gate(p, S.last_launch(evs, F.TASK_ID), evs, S.load_stations_config({}), p, "main", band=band)


def test_the_stop_gate_keeps_a_failing_session_working_past_its_estimate(tmp_path):
    p = F.make_project(tmp_path, check_a=F.FAIL)
    F.launch(p, at=F.ago(60))
    F.record(p, S.EVENT_PART_COMPLETE, {"part": "A"})
    F.write_log(p, (LOOK + BAND) // 2)         # past the look, under the band
    out = _gate(p, BAND)
    assert out["block"] is True and out["hard_stop"] is None
    assert out["record"]["verdict"] == "block" and out["record"]["look_at"] == LOOK
    assert out["record"]["ceiling"] == BAND


def test_the_stop_gate_lets_a_failing_session_past_the_band_end_with_a_band_stop(tmp_path):
    p = F.make_project(tmp_path, check_a=F.FAIL)
    F.launch(p, at=F.ago(60))
    F.record(p, S.EVENT_PART_COMPLETE, {"part": "A"})
    F.write_log(p, BAND)
    out = _gate(p, BAND)
    assert out["block"] is False and out["record"]["verdict"] == "ceiling"
    assert out["hard_stop"]["reason"] == "band" and out["hard_stop"]["kind"] == "hard"
    assert out["hard_stop"]["reading"]["band"] == BAND


# ------------------------------------------------------------------------------- the finish carries the pair

def test_finish_spend_carries_estimate_actual_ratio_and_class_whether_or_not_passed(tmp_path):
    p = F.make_project(tmp_path)
    launch = F.launch(p, at=F.ago(60))["payload"]
    log = p / launch["log_path"]
    for tokens in (400_000, 1_500_000):
        F.write_log(p, tokens)
        got = S.finish_spend(p, launch["source_file"], log, launch)
        assert got == {"estimate": ESTIMATE, "actual": tokens, "ratio": round(tokens / ESTIMATE, 4),
                       "class": "T", "passed_estimate": tokens > ESTIMATE}
    # No reading and no estimate are recorded as None, never a guessed figure.
    (p / launch["source_file"]).write_text("# no spend line\n", encoding="utf-8")
    log.unlink()
    assert S.finish_spend(p, launch["source_file"], log, launch) == {
        "estimate": None, "actual": None, "ratio": None, "class": "T", "passed_estimate": None}


def test_the_class_is_the_kind_header_when_the_task_has_one(tmp_path):
    assert S.task_class("# x\n\n**Kind:** filing\n", "cc_tasks/2026-12-05_filing_from_factory_x.md") == "filing"
    assert S.task_class("# x\n", "cc_tasks/2026-12-06_SEL-158R_x.md") == "SEL"
    assert S.task_class("# x\n", "cc_tasks/2026-12-06_no_token_here.md") == "unnumbered"


# ------------------------------------------------------------------------------- the planted controls

def test_the_planted_controls_hold_a_runaway_and_admit_a_passed_estimate():
    from seldon.core import controls as C
    scfg = S.load_stations_config({})
    band = C.spend_control(scfg)
    assert band["limit"] == "band" and band["refused"] is True, band
    look = C.spend_look_control(scfg)
    assert look["limit"] == "spend_look" and look["admit"] is True and look["refused"] is False, look
    assert not C._went_wrong(band) and not C._went_wrong(look)


# ------------------------------------------------------------------------------- the sweep lane is unchanged

def test_a_lane_whose_cap_is_zero_is_still_stopped_by_its_first_charged_token():
    from seldon.core import prune as P
    from tests.dispatch_scaffold import SELDON_REPO
    block = yaml.safe_load((SELDON_REPO / "seldon.yaml").read_text(encoding="utf-8"))["prune"]
    assert block["token_cap"] == 0
    guard = P.SpendGuard(block["token_cap"], block["token_stop_factor"])
    guard.charge(0)
    with pytest.raises(P.PruneCeiling):
        guard.charge(1)


def test_the_factor_key_is_kept_and_its_comment_says_it_is_where_the_look_is_taken():
    from tests.dispatch_scaffold import SELDON_REPO
    text = (SELDON_REPO / "seldon.yaml").read_text(encoding="utf-8")
    lines = text[:text.index("spend_ceiling_factor:")].splitlines()
    comment = []
    for line in reversed(lines[:-1]):          # the key's own line is the last, partial one
        if not line.strip().startswith("#"):
            break
        comment.insert(0, line)
    body = " ".join(comment)
    assert "LOOK" in body and "SEL-158" in body and "band" in body, body


# ------------------------------------------------------------------------------- end to end through the dispatcher

USAGE_TASK = ("**Spend:** est. 1000 tokens. **Network:** none.\n")
#: How long the stub session stays alive waiting for its station record (a ceiling; poll_interval_s is 1).
AWAIT_CEILING_S = 45


def _e2e(tmp_path, neo4j_driver, usage, await_type, band):
    from seldon.commands.dispatch import dispatch_group
    from seldon.domain.loader import load_domain_config
    from tests.dispatch_scaffold import RESEARCH_YAML, add_task, make_project, register, run_cli, write_stub
    rang = tmp_path / "rang.txt"
    p = make_project(tmp_path, dispatch_extra={"poll_interval_s": 1, "standing_band_ref": ".seldon/band.yaml#cap",
                                               "notify": f"echo \"$SELDON_NOTIFY_OUTCOME\" >> {rang}"})
    (p / ".seldon").mkdir(exist_ok=True)
    (p / ".seldon" / "band.yaml").write_text(yaml.safe_dump({"cap": band}), encoding="utf-8")
    marks = tmp_path / "marks.txt"
    add_task(p, "a")
    rel = p / "cc_tasks" / "a.md"
    rel.write_text(rel.read_text().replace("**Spend:** zero model calls. **Network:** none.\n", USAGE_TASK))
    from tests.dispatch_scaffold import git
    git(p, "commit", "-q", "-am", "spend 1000")
    git(p, "push", "-q")
    tid = register(p, neo4j_driver, load_domain_config(RESEARCH_YAML), "a", "2026-12-06T00:00:01Z")
    write_stub(p, {"a": {"write": {"out/a.txt": "a\n"}, "worktree_name": "a", "usage_tokens": usage,
                         "await_event": {"type": await_type, "ceiling_s": AWAIT_CEILING_S}, "mark": str(marks)}})
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    events = read_events(p)
    fin = [e["payload"] for e in events if e["event_type"] == "dispatch_finished"][-1]
    return p, tid, events, fin, marks, rang


@pytest.mark.usefixtures("neo4j_available")
def test_a_session_past_its_estimate_runs_on_and_merges_on_a_green_gate(tmp_path, neo4j_driver, clean_test_db,
                                                                        monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    p, tid, events, fin, marks, rang = _e2e(tmp_path, neo4j_driver, usage=5_000,
                                            await_type=S.EVENT_SPEND_ESTIMATE_PASSED, band=55_000_000)
    assert "await_met" in marks.read_text(), "the look was written while the session ran"
    looks = [e["payload"] for e in events if e["event_type"] == S.EVENT_SPEND_ESTIMATE_PASSED]
    assert len(looks) == 1 and looks[0]["task_id"] == tid and looks[0]["estimate"] == 1000
    assert not [e for e in events if e["event_type"] == S.EVENT_SESSION_STOP]
    assert fin["outcome"] == "merged", fin
    assert fin["spend"]["estimate"] == 1000 and fin["spend"]["actual"] >= 5_000
    assert fin["spend"]["ratio"] == round(fin["spend"]["actual"] / 1000, 4) and fin["spend"]["passed_estimate"]
    assert rang.read_text().splitlines().count(S.EVENT_SPEND_ESTIMATE_PASSED) == 1


@pytest.mark.usefixtures("neo4j_available")
def test_a_session_past_the_band_is_hard_stopped_band_and_kept(tmp_path, neo4j_driver, clean_test_db, monkeypatch):
    from tests.dispatch_scaffold import NEO4J_DB
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    p, tid, events, fin, marks, rang = _e2e(tmp_path, neo4j_driver, usage=60_000,
                                            await_type=S.EVENT_SESSION_STOP, band=50_000)
    assert fin["outcome"] == "hard_stopped" and fin["hard_stop"]["reasons"] == ["band"], fin
    assert fin["spend"]["estimate"] == 1000 and fin["spend"]["actual"] >= 60_000
    with neo4j_driver.session(database=NEO4J_DB) as s:
        reason = s.run("MATCH (t:ResearchTask {artifact_id: $id}) RETURN t.block_reason AS r", id=tid).single()["r"]
    assert "hard_stopped: band" in reason and "spend_ceiling" not in reason
