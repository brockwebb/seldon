"""SEL-170: seldon stops no session for spend, except at one parameter the operator chose, and a kill there files an
investigation.

`cc_tasks/2026-12-06_SEL-170_the_last_spend_stop_the_band_becomes_a_record_and_the_deviation_points_are_stored_as_parameters_as_sel158s_two_addenda_said.md`
and its two addenda, carrying out SEL-158's ADDENDUM 01 and 02:

* the band (`job_token_cap_default` through `standing_band_ref`) stops nothing: passing it is one record;
* the first time a session passes the old factor point, two and three standard deviations of the logarithm of actual
  over estimate, and the band, it gets one record for each, and nothing else (no ring, no check-in question);
* the deviation points are parameters stored in `seldon.yaml` (`qc.spend_points`), computed by `seldon qc
  spend-points` from the record (one row per finished session), and act on nothing;
* SEL-170 ADDENDUM 01: one spend stop, `dispatch.stations.spend_kill_multiple` times the task's own estimate, OFF when
  the key is absent. A kill writes one record and files one read-only investigation task, and the stopped session's
  branch and worktree are kept until the investigation's RESULT lands;
* the Stop gate fails no session for spend; the sweep lane's zero cap is unchanged.

Prior art: Shewhart 1931 and Wheeler's individuals chart (limits from observed variation call for a look, not a
stop); the log-normal model of estimate error (actual over estimate is right-skewed, so its spread is taken on the
logarithm; factory `docs/evidence/fac280/prior_art.md`, SEL-158 ADDENDUM 01). Planted sessions, no model call.
"""
from __future__ import annotations

import ast
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml

from seldon.core import stations as S
from seldon.core.events import append_event, make_event, read_events
from tests import stations_scaffold as F

ESTIMATE = 1_000_000                           # the scaffold task's `**Spend:** est. 1M tokens`
FACTOR = S.STATIONS_DEFAULTS["spend_ceiling_factor"]
LOOK = int(ESTIMATE * FACTOR)
BAND = 2_000_000
#: A planted `qc.spend_points` block: overall multiples that are not today's, so a literal in code would show.
POINTS = {"computed": "2026-12-09", "rows": 100, "used": 90, "min_class_n": 30,
          "overall": {"n": 90, "mean_log": -0.9, "sd_log": 0.6, "sd1": 0.74, "sd2": 1.35, "sd3": 2.46},
          "classes": {}}


def _scfg(**extra):
    return S.load_stations_config({"stations": extra} if extra else {})


def _inspect(p, band=BAND, points=POINTS, scfg=None, exited=False):
    return S.inspect(p, F.TASK_ID, F.events(p), scfg or _scfg(), 300, F.emitter(p), band=band, points=points,
                     now=datetime.now(timezone.utc), exited=exited)


def _hard(p):
    """Every hard stop but `disk_ceiling`, which reads this machine's own disk and is not this task's subject."""
    return [e["payload"] for e in F.events(p, S.EVENT_SESSION_STOP) if e["payload"].get("kind") == "hard"
            and e["payload"].get("reason") != "disk_ceiling"]


def _points(p):
    return [(e["payload"]["point"], e["payload"]["child_session_id"]) for e in F.events(p, S.EVENT_SPEND_POINT_PASSED)]


# ------------------------------------------------------------------------------- the band is a record

def test_a_session_past_the_band_is_not_halted_and_gets_one_band_record(tmp_path):
    p = F.make_project(tmp_path)
    F.launch(p, at=F.ago(60))
    F.write_log(p, 3 * BAND)
    for _ in range(3):
        out = _inspect(p)
        assert out["reap"] is None
    assert _hard(p) == [], "passing the band is not a stop"
    assert not F.events(p, S.EVENT_ANDON_HALTED)
    band = [e["payload"] for e in F.events(p, S.EVENT_SPEND_POINT_PASSED) if e["payload"]["point"] == "band"]
    assert len(band) == 1
    assert band[0]["tokens"] == 3 * BAND and band[0]["at"] == BAND and band[0]["estimate"] == ESTIMATE


def test_each_point_is_recorded_once_the_first_time_it_is_passed_and_a_relaunch_records_again(tmp_path):
    p = F.make_project(tmp_path)
    F.launch(p, at=F.ago(600))
    F.write_log(p, int(ESTIMATE * 1.30))        # past the factor (1.2), under sd2 (1.35)
    _inspect(p)
    assert len(F.events(p, S.EVENT_SPEND_ESTIMATE_PASSED)) == 1 and _points(p) == []
    F.write_log(p, int(ESTIMATE * 1.40))        # past sd2
    _inspect(p)
    _inspect(p)
    assert _points(p) == [("sd2", "child-1")]
    F.write_log(p, int(ESTIMATE * 2.50))        # past sd3, still under the band
    _inspect(p)
    F.write_log(p, BAND + 1)                    # past the band
    _inspect(p)
    _inspect(p)
    assert _points(p) == [("sd2", "child-1"), ("sd3", "child-1"), ("band", "child-1")]
    assert len(F.events(p, S.EVENT_SPEND_ESTIMATE_PASSED)) == 1
    assert _hard(p) == []
    F.launch(p, session_id="child-2", at=F.ago(60))
    F.write_log(p, int(ESTIMATE * 3.0))         # past sd3 (2.46) and the band (2M)
    _inspect(p)
    assert [pt for pt, child in _points(p) if child == "child-2"] == ["sd2", "sd3", "band"]


def test_a_deviation_record_carries_its_parameter_and_where_it_came_from(tmp_path):
    p = F.make_project(tmp_path)
    F.launch(p, at=F.ago(60))
    F.write_log(p, int(ESTIMATE * 1.40))
    _inspect(p)
    (rec,) = [e["payload"] for e in F.events(p, S.EVENT_SPEND_POINT_PASSED)]
    assert rec["point"] == "sd2" and rec["multiple"] == 1.35 and rec["at"] == int(ESTIMATE * 1.35)
    assert rec["basis"] == "overall" and rec["basis_n"] == 90 and rec["computed"] == "2026-12-09"
    assert rec["class"] == "T" and rec["ratio"] == 1.4 and rec["task_id"] == F.TASK_ID


def test_a_class_with_enough_rows_uses_its_own_points_and_says_so(tmp_path):
    p = F.make_project(tmp_path)
    F.launch(p, at=F.ago(60))
    F.write_log(p, int(ESTIMATE * 1.40))
    points = {**POINTS, "classes": {"T": {"n": 31, "mean_log": 0.0, "sd_log": 0.5, "sd1": 1.65, "sd2": 2.72,
                                          "sd3": 4.48}}}
    _inspect(p, points=points)
    assert _points(p) == [], "the class's own sd2 (2.72) is not passed at 1.4"
    F.write_log(p, int(ESTIMATE * 3.0))
    _inspect(p, points=points)
    (rec,) = [e["payload"] for e in F.events(p, S.EVENT_SPEND_POINT_PASSED) if e["payload"]["point"] != "band"]
    assert rec["basis"] == "class" and rec["basis_n"] == 31 and rec["multiple"] == 2.72


def test_no_points_configured_writes_no_deviation_record_and_says_so(tmp_path):
    p = F.make_project(tmp_path)
    F.launch(p, at=F.ago(60))
    F.write_log(p, int(ESTIMATE * 3.0))
    out = _inspect(p, points=None, band=None)
    assert _points(p) == [] and _hard(p) == []
    assert out["points"] is None
    assert len(F.events(p, S.EVENT_SPEND_ESTIMATE_PASSED)) == 1, "the factor look does not need the points"


def test_the_deviation_points_are_read_from_configuration_not_literals_in_code():
    """No number of `qc.spend_points` (today's or SEL-158 ADDENDUM 01's 1.55 and 2.99) is a literal in the code that
    acts on spend."""
    from tests.dispatch_scaffold import SELDON_REPO
    block = yaml.safe_load((SELDON_REPO / "seldon.yaml").read_text(encoding="utf-8"))["qc"]["spend_points"]
    values = {block["overall"][k] for k in ("sd1", "sd2", "sd3")} | {1.55, 2.99}
    for cls in (block.get("classes") or {}).values():
        values |= {cls[k] for k in ("sd1", "sd2", "sd3")}
    for rel in ("seldon/core/stations.py", "seldon/core/qc.py", "seldon/commands/dispatch_stations.py",
                "seldon/core/controls.py"):
        tree = ast.parse((SELDON_REPO / rel).read_text(encoding="utf-8"))
        floats = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, float)}
        assert not (floats & values), (rel, floats & values)


def test_the_inspector_in_flight_reads_the_points_from_seldon_yaml_and_rings_nothing(tmp_path):
    """`inspect_in_flight` resolves `qc.spend_points` from the project's configuration; no record of any point rings
    the notifier (SEL-158's ring at the look is removed: no check-in question for any point)."""
    from seldon.commands import dispatch as _CD  # noqa: F401  (imports dispatch_stations in its own order)
    from seldon.commands import dispatch_stations as ST
    from seldon.core import dispatch as D
    p = F.make_project(tmp_path)
    cfg_file = yaml.safe_load((p / "seldon.yaml").read_text(encoding="utf-8"))
    cfg_file["qc"] = {"spend_points": POINTS}
    (p / "seldon.yaml").write_text(yaml.safe_dump(cfg_file), encoding="utf-8")
    (p / "band.yaml").write_text(yaml.safe_dump({"cap": BAND}), encoding="utf-8")
    rang = tmp_path / "rang.txt"
    cfg = {**D.load_dispatch_config(p), "standing_band_ref": "band.yaml#cap",
           "notify": f"echo \"$SELDON_NOTIFY_OUTCOME\" >> {rang}"}
    F.launch(p, at=F.ago(60))
    F.write_log(p, 3 * BAND)
    for _ in range(3):
        out = ST.inspect_in_flight(p, cfg, F.TASK_ID, holder=True)
    assert out["band"] == BAND
    assert _points(p) == [("sd2", "child-1"), ("sd3", "child-1"), ("band", "child-1")]
    assert len(F.events(p, S.EVENT_SPEND_ESTIMATE_PASSED)) == 1
    assert not rang.exists(), "no point rings anyone"
    assert _hard(p) == []
    assert not hasattr(ST, "ring_spend_look")


def test_a_malformed_points_block_is_a_station_error_and_the_inspection_still_runs(tmp_path):
    from seldon.commands import dispatch as _CD  # noqa: F401
    from seldon.commands import dispatch_stations as ST
    from seldon.core import dispatch as D
    p = F.make_project(tmp_path)
    cfg_file = yaml.safe_load((p / "seldon.yaml").read_text(encoding="utf-8"))
    cfg_file["qc"] = {"spend_points": {"overall": {"sd2": "wide"}}}
    (p / "seldon.yaml").write_text(yaml.safe_dump(cfg_file), encoding="utf-8")
    cfg = {**D.load_dispatch_config(p), "standing_band_ref": None}
    F.launch(p, at=F.ago(60))
    F.write_log(p, LOOK + 1)
    out = ST.inspect_in_flight(p, cfg, F.TASK_ID, holder=True)
    assert "spend_points" in (out.get("points_error") or "")
    assert any("spend_points" in e["payload"]["error"] for e in F.events(p, "station_error"))
    assert len(F.events(p, S.EVENT_SPEND_ESTIMATE_PASSED)) == 1


# ------------------------------------------------------------------------------- no spend stop reason survives

def test_no_reading_writes_a_spend_ceiling_or_band_stop(tmp_path):
    p = F.make_project(tmp_path)
    F.launch(p, at=F.ago(60))
    for tokens in (LOOK + 1, 2 * LOOK, BAND - 1, BAND + 1, 5 * BAND, 50 * BAND):
        F.write_log(p, tokens)
        _inspect(p)
    assert _hard(p) == []
    assert not hasattr(S, "STOP_REASON_BAND")


def test_a_search_of_the_code_finds_no_spend_stop_reason_but_the_kill():
    """No code path writes `session_stop` with reason `spend_ceiling` or `band`. Searched in the syntax tree of every
    module: the string `spend_ceiling` as a value anywhere, a `reason` key mapped to either word, a call that passes
    `"hard"` with either word, and the old constant's name. The only spend reason a stop is written with is
    `spend_kill` (SEL-170 ADDENDUM 01), and only `stations.inspect` writes it."""
    from tests.dispatch_scaffold import SELDON_REPO
    spend = {"spend_ceiling", "band"}
    hits, kill_writers = [], set()
    for f in sorted((SELDON_REPO / "seldon").rglob("*.py")):
        rel = f.relative_to(SELDON_REPO).as_posix()
        for node in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Constant) and node.value == "spend_ceiling":
                hits.append((rel, "constant spend_ceiling"))
            if isinstance(node, (ast.Name, ast.Attribute)) and getattr(node, "id", getattr(node, "attr", "")) \
                    == "STOP_REASON_BAND":
                hits.append((rel, "STOP_REASON_BAND"))
            if isinstance(node, ast.Dict):
                for k, v in zip(node.keys, node.values):
                    if isinstance(k, ast.Constant) and k.value == "reason" and isinstance(v, ast.Constant) \
                            and v.value in spend:
                        hits.append((rel, f"reason {v.value}"))
            if isinstance(node, ast.Call):
                words = [a.value for a in node.args if isinstance(a, ast.Constant)]
                if "hard" in words and spend & set(words):
                    hits.append((rel, f"hard stop {words}"))
                if "hard" in words and any(isinstance(a, (ast.Name, ast.Attribute)) and
                                           getattr(a, "id", getattr(a, "attr", "")) == "STOP_REASON_SPEND_KILL"
                                           for a in node.args):
                    kill_writers.add(rel)
    assert hits == [], hits
    assert kill_writers == {"seldon/core/stations.py"}
    assert S.STOP_REASON_SPEND_KILL == "spend_kill"


# ------------------------------------------------------------------------------- the one stop: the kill parameter

def test_the_kill_key_is_off_when_absent_and_no_multiple_stops_a_session(tmp_path):
    assert S.STATIONS_DEFAULTS["spend_kill_multiple"] is None
    p = F.make_project(tmp_path)
    F.launch(p, at=F.ago(60))
    F.write_log(p, 100 * ESTIMATE)
    out = _inspect(p, band=None)
    assert _hard(p) == [] and out["kills"] == [] and not F.events(p, S.EVENT_SPEND_KILLED)


def test_a_session_past_ten_times_its_estimate_is_stopped_once_with_its_record(tmp_path):
    p = F.make_project(tmp_path)
    F.launch(p, at=F.ago(60))
    tool = {"type": "assistant", "message": {"id": "m9", "content": [
        {"type": "tool_use", "name": "Bash", "input": {"command": "pytest tests/ -x"}}]}}
    F.write_log(p, int(10.1 * ESTIMATE))
    with (p / "logs" / "dispatch" / f"{F.STEM}.log").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(tool) + "\n")
    scfg = _scfg(spend_kill_multiple=10)
    kills = [len(_inspect(p, scfg=scfg)["kills"]) for _ in range(3)]
    assert kills == [1, 0, 0], "one kill per launch, however many polls"
    (stop,) = _hard(p)
    assert stop["reason"] == S.STOP_REASON_SPEND_KILL and stop["kind"] == "hard"
    (kill,) = [e["payload"] for e in F.events(p, S.EVENT_SPEND_KILLED)]
    assert kill["task_id"] == F.TASK_ID and kill["estimate"] == ESTIMATE and kill["multiple"] == 10
    assert kill["tokens"] == int(10.1 * ESTIMATE) and kill["kill_at"] == 10 * ESTIMATE
    assert kill["child_session_id"] == "child-1" and kill["source_file"] == f"cc_tasks/{F.STEM}.md"
    assert kill["last_actions"] and kill["last_actions"][-1]["tool"] == "Bash"
    assert "pytest tests/ -x" in kill["last_actions"][-1]["input"]


def test_a_session_at_nine_point_nine_times_is_not_stopped(tmp_path):
    p = F.make_project(tmp_path)
    F.launch(p, at=F.ago(60))
    F.write_log(p, int(9.9 * ESTIMATE))
    out = _inspect(p, scfg=_scfg(spend_kill_multiple=10))
    assert _hard(p) == [] and out["kills"] == []


def test_the_kill_is_not_written_after_the_session_exited(tmp_path):
    p = F.make_project(tmp_path)
    F.launch(p, at=F.ago(60))
    F.write_log(p, 20 * ESTIMATE)
    _inspect(p, scfg=_scfg(spend_kill_multiple=10), exited=True)
    assert _hard(p) == [] and not F.events(p, S.EVENT_SPEND_KILLED)


@pytest.mark.parametrize("bad", [0, -1, float("nan"), float("inf"), "ten", True])
def test_a_malformed_kill_multiple_is_refused_at_load(bad):
    with pytest.raises(S.StationsConfigError, match="spend_kill_multiple"):
        _scfg(spend_kill_multiple=bad)


def test_seldon_yaml_does_not_carry_the_kill_key_and_its_points_say_whose_decision_a_stop_is():
    """Code first, setting second (SEL-176, SEL-174R ADDENDUM 02): the running release refuses a `dispatch.stations`
    key it does not know, so the key is added after the release that reads it is promoted."""
    from tests.dispatch_scaffold import SELDON_REPO
    text = (SELDON_REPO / "seldon.yaml").read_text(encoding="utf-8")
    data = yaml.safe_load(text)
    assert "spend_kill_multiple" not in ((data["dispatch"].get("stations")) or {})
    block = data["qc"]["spend_points"]
    assert block["overall"]["n"] >= 30 and block["computed"] and block["min_class_n"] == 30
    head = text[:text.index("  spend_points:")].splitlines()[-12:]
    comment = " ".join(ln.strip() for ln in head if ln.strip().startswith("#"))
    assert "act on nothing" in comment and "operator's decision" in comment, comment


# ------------------------------------------------------------------------------- the Stop gate

def _gate(p):
    evs = F.events(p)
    return S.stop_gate(p, S.last_launch(evs, F.TASK_ID), evs, _scfg(), p, "main")


def test_the_stop_gate_fails_no_session_for_spend(tmp_path):
    p = F.make_project(tmp_path, check_a=F.FAIL)
    F.launch(p, at=F.ago(60))
    F.record(p, S.EVENT_PART_COMPLETE, {"part": "A"})
    F.write_log(p, 50 * BAND)
    out = _gate(p)
    assert out["block"] is True and out["hard_stop"] is None and out["record"]["verdict"] == "block"
    q = F.make_project(tmp_path / "q")
    F.launch(q, at=F.ago(60))
    F.record(q, S.EVENT_PART_COMPLETE, {"part": "A"})
    F.write_log(q, 50 * BAND)
    out = _gate(q)
    assert out["block"] is False and out["hard_stop"] is None and out["record"]["verdict"] == "pass"


# ------------------------------------------------------------------------------- the planted controls

def test_the_planted_controls_admit_the_band_and_try_the_kill_whether_or_not_it_is_set():
    from seldon.core import controls as C
    for scfg in (_scfg(), _scfg(spend_kill_multiple=10)):
        rows = {r["limit"]: r for r in (C.spend_control(scfg) + [C.spend_look_control(scfg)])}
        assert rows["band"]["admit"] is True and rows["band"]["refused"] is False, rows["band"]
        assert rows["spend_kill"]["refused"] is True, rows["spend_kill"]
        assert rows["spend_kill_under"]["admit"] is True and rows["spend_kill_under"]["refused"] is False
        assert rows["spend_look"]["refused"] is False
        assert not any(C._went_wrong(r) for r in rows.values()), rows
    off = {r["limit"]: r for r in C.spend_control(_scfg())}
    assert off["spend_kill_off"]["admit"] is True and off["spend_kill_off"]["refused"] is False
    spec = C.limits_spec("hook", [], _scfg(spend_kill_multiple=10))
    assert spec["spend_kill_multiple"] == 10


# ------------------------------------------------------------------------------- the record and the parameters

def _store(root: Path, rows: list) -> None:
    """A repository whose store holds one launch and one finish per row; `spend` is recorded when the row says so,
    else the finish predates SEL-158 and the reading is reconstructed from the task file and the log."""
    (root / "cc_tasks").mkdir(parents=True)
    (root / "logs" / "dispatch").mkdir(parents=True)
    (root / "seldon.yaml").write_text(yaml.safe_dump({"project": {"name": root.name},
                                                      "dispatch": {"log_dir": "logs/dispatch"}}), encoding="utf-8")
    (root / "seldon_events.jsonl").write_text("", encoding="utf-8")
    for i, r in enumerate(rows):
        stem = f"2026-11-{1 + i % 28:02d}_{r['prefix']}-{i + 1:03d}_x"
        src = f"cc_tasks/{stem}.md"
        (root / src).write_text(f"# x\n\n**Spend:** est. {r['estimate']} tokens.\n", encoding="utf-8")
        log = f"logs/dispatch/{stem}.log"
        (root / log).write_text(json.dumps({"type": "assistant", "message": {"id": "m", "usage": {
            "input_tokens": r["actual"], "output_tokens": 0}}}) + "\n", encoding="utf-8")
        at = r["at"]
        lev = make_event("dispatch_launched", "dispatcher", "accepted",
                         {"task_id": f"t{i}", "source_file": src, "child_session_id": f"c{i}", "log_path": log,
                          "launched_at": at})
        lev["timestamp"] = at
        append_event(root, lev)
        body = {"task_id": f"t{i}", "source_file": src, "child_session_id": f"c{i}", "log_path": log,
                "outcome": "merged"}
        if r.get("recorded"):
            body["spend"] = {"estimate": r["estimate"], "actual": r["actual"],
                             "ratio": round(r["actual"] / r["estimate"], 4), "class": r["prefix"],
                             "passed_estimate": r["actual"] > r["estimate"]}
        fev = make_event("dispatch_finished", "dispatcher", "accepted", body)
        fev["timestamp"] = at
        append_event(root, fev)


def _planted_repos(tmp_path):
    base = datetime(2026, 11, 1, tzinfo=timezone.utc)
    a = [{"prefix": "AA", "estimate": 1000, "actual": 300 + 20 * i, "recorded": i % 2 == 0,
          "at": (base + timedelta(hours=i)).isoformat().replace("+00:00", "Z")} for i in range(35)]
    b = [{"prefix": "BB", "estimate": 1000, "actual": 900 + 100 * i, "recorded": False,
          "at": (base + timedelta(days=20, hours=i)).isoformat().replace("+00:00", "Z")} for i in range(5)]
    b.append({"prefix": "BB", "estimate": 1000, "actual": 11_000, "recorded": True,
              "at": (base + timedelta(days=21)).isoformat().replace("+00:00", "Z")})
    _store(tmp_path / "ra", a)
    _store(tmp_path / "rb", b)
    return {"ra": tmp_path / "ra", "rb": tmp_path / "rb"}


def test_the_record_is_one_row_per_finished_session_recorded_or_reconstructed(tmp_path):
    from seldon.core import qc as Q
    repos = _planted_repos(tmp_path)
    got = Q.spend_rows(repos)
    assert len(got["rows"]) == 41 and got["unread"] == []
    by = {(r["repository"], r["task_id"]): r for r in got["rows"]}
    assert by[("ra", "t0")]["source"] == "recorded" and by[("ra", "t1")]["source"] == "reconstructed"
    assert by[("ra", "t1")]["ratio"] == round(320 / 1000, 4) and by[("ra", "t1")]["class"] == "AA"
    assert by[("rb", "t5")]["ratio"] == 11.0
    assert [r["finished_at"] for r in got["rows"]] == sorted(r["finished_at"] for r in got["rows"])


def test_the_points_are_the_log_spread_overall_and_per_class_with_enough_rows(tmp_path):
    from seldon.core import qc as Q
    rows = Q.spend_rows(_planted_repos(tmp_path))["rows"]
    out = Q.spend_points(rows, min_class_n=30, window_days=14, kill_multiple=10)
    logs = [math.log(r["ratio"]) for r in rows]
    mean = sum(logs) / len(logs)
    sd = (sum((x - mean) ** 2 for x in logs) / (len(logs) - 1)) ** 0.5
    o = out["overall"]
    assert o["n"] == 41 and abs(o["mean_log"] - round(mean, 4)) < 1e-9 and abs(o["sd_log"] - round(sd, 4)) < 1e-9
    assert o["sd2"] == round(math.exp(mean + 2 * sd), 4) and o["sd3"] == round(math.exp(mean + 3 * sd), 4)
    assert set(out["classes"]) == {"AA"}, "BB has 6 rows, under min_class_n: it uses the overall points"
    assert out["classes"]["AA"]["n"] == 35
    assert out["below_min"] == {"BB": 6}
    kill = out["kill"]
    assert kill["multiple"] == 10 and kill["passed"] == [{"repository": "rb", "task_id": "t5", "ratio": 11.0,
                                                          "source_file": rows[-1]["source_file"],
                                                          "outcome": "merged", "class": "BB"}]
    assert out["recent"]["window_days"] == 14 and out["recent"]["overall"]["n"] == 6


def test_the_recompute_command_gives_the_same_values_for_the_same_records(tmp_path, monkeypatch):
    from click.testing import CliRunner
    from seldon.commands.qc import qc_group
    from seldon.core import qc as Q
    repos = _planted_repos(tmp_path)
    monkeypatch.setattr(Q, "spend_repositories", lambda project_dir, config: repos)
    proj = tmp_path / "proj"
    proj.mkdir()
    (proj / "seldon.yaml").write_text("project:\n  name: proj\n# keep me\nqc:\n  chart_min_points: 10\n",
                                      encoding="utf-8")
    monkeypatch.chdir(proj)
    runs = [CliRunner().invoke(qc_group, ["spend-points", "--json"]) for _ in range(2)]
    assert all(r.exit_code == 0 for r in runs), runs[0].output
    assert json.loads(runs[0].output)["points"] == json.loads(runs[1].output)["points"]
    assert "spend_points" not in (proj / "seldon.yaml").read_text(), "it writes nothing unless asked"
    w = CliRunner().invoke(qc_group, ["spend-points", "--write"])
    assert w.exit_code == 0, w.output
    text = (proj / "seldon.yaml").read_text()
    assert "# keep me" in text and "chart_min_points: 10" in text
    stored = yaml.safe_load(text)["qc"]["spend_points"]
    printed = json.loads(runs[0].output)["points"]["overall"]
    assert set(stored["overall"]) == {"n", "mean_log", "sd_log", "sd1", "sd2", "sd3"}
    assert all(printed[k] == v for k, v in stored["overall"].items())
    w2 = CliRunner().invoke(qc_group, ["spend-points", "--write"])
    assert w2.exit_code == 0 and (proj / "seldon.yaml").read_text() == text, "a second write of the same records"
    rows = CliRunner().invoke(qc_group, ["spend-points", "--rows"])
    assert rows.exit_code == 0 and len([ln for ln in rows.output.splitlines() if ln.startswith("{")]) == 41


# ------------------------------------------------------------------------------- the investigation a kill files

def test_a_kill_files_one_read_only_investigation_and_never_twice(tmp_path):
    from seldon.core import spend_investigation as SI
    filed = []
    finish = {"task_id": F.TASK_ID, "source_file": f"cc_tasks/{F.STEM}.md", "child_session_id": "child-1",
              "branch": "worktree-x", "worktree": ".claude/worktrees/x", "outcome": "hard_stopped",
              "hard_stop": {"reasons": ["spend_kill"], "stops": [{"reason": "spend_kill", "reading": {
                  "tokens": 10_100_000, "estimate": ESTIMATE, "multiple": 10, "kill_at": 10_000_000}}]}}
    killed = {"task_id": F.TASK_ID, "child_session_id": "child-1", "estimate": ESTIMATE, "tokens": 10_100_000,
              "multiple": 10, "kill_at": 10_000_000, "last_actions": [{"tool": "Bash", "input": "pytest"}]}
    events = [{"event_type": S.EVENT_SPEND_KILLED, "payload": killed}]
    emitted = []

    def file(content, name, properties):
        filed.append((content, name, properties))
        return {"artifact_id": "inv-1", "rel_path": f"cc_tasks/{name}"}

    got = SI.file_for_finish(finish, events=events, project="seldon", token="DIAG-009", date="2026-12-09",
                             model="judge", file=file, emit=lambda t, p: emitted.append((t, p)))
    assert got["filed"] and len(filed) == 1
    content, name, props = filed[0]
    assert name.startswith("2026-12-09_DIAG-009_") and name.endswith(".md")
    assert "**Model:** judge" in content and "diagnosing-bugs/SKILL.md" in content
    assert "fixing-a-fault/SKILL.md" in content and "worktree-x" in content and "10,100,000" in content
    for end in ("let it finish", "restart it clean", "withdraw it"):
        assert end in content
    assert props == {SI.PROP_FOR: "child-1"}
    assert emitted[0][0] == SI.EVENT_FILED and emitted[0][1]["investigation_task_id"] == "inv-1"
    events.append({"event_type": SI.EVENT_FILED, "payload": emitted[0][1]})
    again = SI.file_for_finish(finish, events=events, project="seldon", token="DIAG-010", date="2026-12-09",
                               model="judge", file=file, emit=lambda t, p: emitted.append((t, p)))
    assert not again["filed"] and len(filed) == 1
    other = {**finish, "hard_stop": {"reasons": ["disk_ceiling"], "stops": []}}
    assert SI.file_for_finish(other, events=[], project="seldon", token="DIAG-011", date="2026-12-09",
                              model="judge", file=file, emit=lambda t, p: None) == {"filed": False,
                                                                                 "why": "not a spend kill"}


def test_a_killed_sessions_tree_is_kept_while_its_investigation_has_not_landed():
    from seldon.core import spend_investigation as SI
    filed = {"event_type": SI.EVENT_FILED, "payload": {"task_id": "stopped", "investigation_task_id": "inv",
                                                         "investigation_source_file": "cc_tasks/x_DIAG.md"}}
    assert SI.investigation_open([filed], "stopped") is True
    landed = {"event_type": "dispatch_finished", "payload": {"task_id": "inv", "outcome": "merged"}}
    assert SI.investigation_open([filed, landed], "stopped") is False
    blocked = {"event_type": "dispatch_finished", "payload": {"task_id": "inv", "outcome": "hard_stopped"}}
    assert SI.investigation_open([filed, blocked], "stopped") is True
    assert SI.investigation_open([], "stopped") is False


# ------------------------------------------------------------------------------- end to end through the dispatcher

USAGE_TASK = "**Spend:** est. 1000 tokens. **Network:** none.\n"
AWAIT_CEILING_S = 45


def _e2e(tmp_path, neo4j_driver, usage, await_type, stations=None, band=50_000):
    from seldon.commands.dispatch import dispatch_group
    from seldon.domain.loader import load_domain_config
    from tests.dispatch_scaffold import RESEARCH_YAML, add_task, git, make_project, register, run_cli, write_stub
    rang = tmp_path / "rang.txt"
    extra = {"poll_interval_s": 1, "standing_band_ref": ".seldon/band.yaml#cap",
             "notify": f"echo \"$SELDON_NOTIFY_OUTCOME\" >> {rang}"}
    if stations:
        extra["stations"] = stations
    p = make_project(tmp_path, dispatch_extra=extra)
    (p / ".seldon").mkdir(exist_ok=True)
    (p / ".seldon" / "band.yaml").write_text(yaml.safe_dump({"cap": band}), encoding="utf-8")
    marks = tmp_path / "marks.txt"
    add_task(p, "a")
    rel = p / "cc_tasks" / "a.md"
    rel.write_text(rel.read_text().replace("**Spend:** zero model calls. **Network:** none.\n", USAGE_TASK))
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
def test_a_session_past_the_band_runs_on_gets_one_record_and_merges_on_a_green_gate(tmp_path, neo4j_driver,
                                                                                   clean_test_db, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    p, tid, events, fin, marks, rang = _e2e(tmp_path, neo4j_driver, usage=60_000,
                                            await_type=S.EVENT_SPEND_POINT_PASSED)
    assert "await_met" in marks.read_text(), "the band record was written while the session ran"
    band = [e["payload"] for e in events if e["event_type"] == S.EVENT_SPEND_POINT_PASSED
            and e["payload"]["point"] == "band"]
    assert len(band) == 1 and band[0]["task_id"] == tid and band[0]["at"] == 50_000
    assert not [e for e in events if e["event_type"] == S.EVENT_SESSION_STOP
                and e["payload"].get("reason") != "disk_ceiling"]
    assert fin["outcome"] == "merged", fin
    assert S.EVENT_SPEND_ESTIMATE_PASSED not in (rang.read_text().splitlines() if rang.exists() else [])


@pytest.mark.usefixtures("neo4j_available")
def test_a_session_past_its_kill_point_is_stopped_kept_and_gets_one_investigation(tmp_path, neo4j_driver,
                                                                                 clean_test_db, monkeypatch):
    from seldon.core import spend_investigation as SI
    from tests.dispatch_scaffold import NEO4J_DB, git
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    p, tid, events, fin, marks, rang = _e2e(tmp_path, neo4j_driver, usage=60_000,
                                            await_type=S.EVENT_SESSION_STOP,
                                            stations={"spend_kill_multiple": 10}, band=2_000_000)
    assert fin["outcome"] == "hard_stopped" and fin["hard_stop"]["reasons"] == ["spend_kill"], fin
    (kill,) = [e["payload"] for e in events if e["event_type"] == S.EVENT_SPEND_KILLED]
    assert kill["task_id"] == tid and kill["estimate"] == 1000 and kill["multiple"] == 10
    (filed,) = [e["payload"] for e in events if e["event_type"] == SI.EVENT_FILED]
    assert filed["task_id"] == tid
    assert (p / filed["investigation_source_file"]).is_file()
    with neo4j_driver.session(database=NEO4J_DB) as s:
        reason = s.run("MATCH (t:ResearchTask {artifact_id: $id}) RETURN t.block_reason AS r", id=tid).single()["r"]
        inv = s.run("MATCH (t:ResearchTask {artifact_id: $id}) RETURN t.state AS s",
                    id=filed["investigation_task_id"]).single()
    assert "hard_stopped: spend_kill" in reason and inv is not None
    assert git(p, "rev-parse", "--verify", "-q", fin["branch"]).returncode == 0, "the stopped branch is kept"
    assert (p / fin["worktree"]).exists(), "the stopped worktree is kept"
