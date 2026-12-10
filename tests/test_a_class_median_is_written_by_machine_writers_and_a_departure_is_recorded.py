"""SEL-225: a return is its own class, seldon's machine writers write their class's stored median as Spend, and an
authored departure from it is recorded at registration.

`cc_tasks/2026-12-10_SEL-225_a_return_is_its_own_class_seldon_s_machine_writers_write_their_class_s.md`, from SEL-216's
RESULT ("What should happen next", steps 1 to 3; step 3's refusal stays off).

1. `stations.task_class`: a task carrying a `**Returns:**` header is classed `return`; every other class is unchanged.
2. `seldon qc spend-points --write` stores each class's median actual (`median_actual`) beside `mean_log`/`sd_log`;
   the same records give the same figure.
3. The two machine writers (`returns.write_return`'s default Spend, `spend_investigation`'s) write their class's stored
   median, with a Basis naming the class, its n and the date stored; a class below `min_class_n` keeps the constant
   and its Basis says so.
4. Registration records the author's figure, the class median and the departure ratio on the task's
   `artifact_created`, and refuses nothing on them.

Planted records only; no model calls.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest
import yaml

from seldon.core import dispatch as D
from seldon.core import reference_class as RC
from seldon.core import returns as RT
from seldon.core import spend_investigation as SI
from seldon.core import stations as ST
from seldon.core.events import read_events
from tests.test_sel008_cross_project_waits_and_block_reason import (  # noqa: F401  (fixtures)
    OTHER_DB, domain_config, other_db,
)
from tests.test_sel013r_answers_files_its_return import (  # noqa: F401  (fixtures)
    TASK_STEM, _answering_task, _config, _file_filing, _git, _invoke, _result, consumer, producer,
)
from tests.test_sel052_returns import _return_rel
from tests.testdb import TEST_DATABASE

neo4j_tests = pytest.mark.usefixtures("neo4j_available", "clean_test_db")


def _cls(n: int, median_actual: int) -> dict:
    return {"n": n, "mean_log": -0.5, "sd_log": 0.4, "sd1": 0.9, "sd2": 1.3, "sd3": 2.0,
            "median_actual": median_actual}


#: A stored `qc.spend_points` block as `--write` leaves it: `return`, `DIAG` and `SEL` have enough rows.
BLOCK = {"computed": "2026-12-10", "command": "seldon qc spend-points --write", "rows": 200, "used": 190,
         "min_class_n": 30, "overall": {"n": 190, "mean_log": -0.9, "sd_log": 0.7, "sd1": 0.8, "sd2": 1.6, "sd3": 3.1},
         "classes": {"return": _cls(41, 97_000), "DIAG": _cls(34, 285_823), "SEL": _cls(220, 200_000)}}
#: The same block where neither `return` nor `DIAG` has enough rows to be stored.
BLOCK_BELOW = {**BLOCK, "classes": {"SEL": _cls(220, 200_000)}}

RETURN_TEXT = ("# FAC-400: the return of seldon SEL-216\n\n**Status:** proposed\n"
               "**Author:** `seldon cc return`, 2026-12-10, for seldon SEL-216 (abcdef12).\n"
               "**Returns:** seldon:abcdef12-0000-0000-0000-000000000000 (SEL-216)\n**After:** none\n"
               "**Spend:** est. 0.1M tokens.\n\n## Part A: apply it\n")


# ----------------------------------------------------------------------------------------- 1. the return class

def test_a_task_carrying_a_returns_header_is_classed_return():
    assert ST.task_class(RETURN_TEXT, "cc_tasks/2026-12-10_FAC-400_the_return_of_seldon_sel_216.md") == "return"
    assert ST.task_class(RETURN_TEXT, "cc_tasks/2026-12-10_HB-77_the_return.md") == ST.CLASS_RETURN
    # The finish record's class is this function's, so a return's finish carries `return`.
    assert ST.finish_spend.__module__ == ST.__name__


def test_every_other_class_is_unchanged():
    plain = "# SEL-1: a task\n\n**Spend:** est. 0.3M tokens.\n\n## Part A\n"
    assert ST.task_class(plain, "cc_tasks/2026-12-10_SEL-001_a_task.md") == "SEL"
    assert ST.task_class(plain, "cc_tasks/2026-12-10_OODA-372_check_in.md") == "OODA"
    assert ST.task_class(plain, "cc_tasks/2026-12-10_a_task.md") == ST.CLASS_UNNUMBERED
    assert ST.task_class("# x\n\n**Kind:** filing\n\nbody\n", "cc_tasks/2026-12-10_filing_from_x.md") == "filing"
    # A `**Returns:**` line below the header block is prose, not the header: the class stays the prefix.
    prose = plain + "\nA return reads like this:\n\n**Returns:** seldon:abc (SEL-1)\n"
    assert ST.task_class(prose, "cc_tasks/2026-12-10_SEL-002_b.md") == "SEL"
    assert ST.task_class("", "cc_tasks/2026-12-10_DIAG-009_why.md") == "DIAG"


# ------------------------------------------------------------------------------- 2. the stored median actual

def _rows():
    base = datetime(2026, 11, 1, tzinfo=timezone.utc)
    rows = []
    for i in range(35):
        rows.append({"repository": "ra", "task_id": f"a{i}", "source_file": f"cc_tasks/x_AA-{i:03d}.md",
                     "child_session_id": f"ca{i}", "outcome": "merged", "class": "AA", "estimate": 100_000,
                     "actual": 1_000 * (i + 1), "ratio": round(1_000 * (i + 1) / 100_000, 4), "source": "recorded",
                     "finished_at": (base + timedelta(hours=i)).isoformat().replace("+00:00", "Z")})
    for i in range(5):
        rows.append({"repository": "rb", "task_id": f"b{i}", "source_file": f"cc_tasks/x_BB-{i:03d}.md",
                     "child_session_id": f"cb{i}", "outcome": "merged", "class": "BB", "estimate": 100_000,
                     "actual": 50_000, "ratio": 0.5, "source": "recorded",
                     "finished_at": (base + timedelta(days=2, hours=i)).isoformat().replace("+00:00", "Z")})
    return rows


def test_the_points_carry_each_classs_median_actual_by_nearest_rank():
    from seldon.core import qc as Q
    out = Q.spend_points(_rows(), min_class_n=30)
    # 35 actuals 1,000..35,000: nearest rank ceil(0.5 * 35) = 18th = 18,000, a value of the data.
    assert out["classes"]["AA"]["median_actual"] == 18_000
    assert "BB" not in out["classes"]
    block = Q.points_block(out, computed="2026-12-10", command="seldon qc spend-points --write")
    assert block["classes"]["AA"]["median_actual"] == 18_000
    assert set(block["classes"]["AA"]) == {"n", "mean_log", "sd_log", "sd1", "sd2", "sd3", "median_actual"}
    assert "median_actual" not in block["overall"], "the overall points are unchanged (SEL-170's keys)"


def test_spend_points_write_stores_the_median_beside_mean_log_and_the_same_records_give_the_same_figure(
        tmp_path, monkeypatch):
    from click.testing import CliRunner
    from seldon.commands.qc import qc_group
    from seldon.core import qc as Q
    monkeypatch.setattr(Q, "spend_repositories", lambda project_dir, config: {"ra": tmp_path, "rb": tmp_path})
    monkeypatch.setattr(Q, "spend_rows", lambda repos, read=None: {"rows": _rows(), "unread": []})
    proj = tmp_path / "proj"
    proj.mkdir()
    (proj / "seldon.yaml").write_text("project:\n  name: proj\n# keep me\nqc:\n  chart_min_points: 10\n",
                                      encoding="utf-8")
    monkeypatch.chdir(proj)
    w = CliRunner().invoke(qc_group, ["spend-points", "--write"])
    assert w.exit_code == 0, w.output
    text = (proj / "seldon.yaml").read_text(encoding="utf-8")
    stored = yaml.safe_load(text)["qc"]["spend_points"]["classes"]["AA"]
    assert stored["median_actual"] == 18_000 and "mean_log" in stored and "sd_log" in stored
    lines = text.splitlines()
    at = {k: next(i for i, ln in enumerate(lines) if ln.strip().startswith(f"{k}:") and i > lines.index("      AA:"))
          for k in ("mean_log", "sd_log", "median_actual")}
    assert at["mean_log"] < at["sd_log"] < at["median_actual"], "stored beside mean_log/sd_log, in the class entry"
    w2 = CliRunner().invoke(qc_group, ["spend-points", "--write"])
    assert w2.exit_code == 0 and (proj / "seldon.yaml").read_text(encoding="utf-8") == text
    printed = json.loads(CliRunner().invoke(qc_group, ["spend-points", "--json"]).output)
    assert printed["points"]["classes"]["AA"]["median_actual"] == 18_000


def test_the_class_estimate_reads_the_stored_median_and_names_class_n_and_date():
    got = RC.class_estimate(BLOCK, "DIAG")
    assert got == {"class": "DIAG", "tokens": 285_823, "n": 34, "computed": "2026-12-10", "min_class_n": 30,
                   "stored": True, "error": None}
    below = RC.class_estimate(BLOCK_BELOW, "DIAG")
    assert below["tokens"] is None and below["stored"] is False and below["min_class_n"] == 30
    none = RC.class_estimate(None, "DIAG")
    assert none["tokens"] is None and none["stored"] is False and none["error"] is None
    bad = RC.class_estimate({**BLOCK, "classes": {"DIAG": {**_cls(34, 1), "median_actual": "lots"}}}, "DIAG")
    assert bad["tokens"] is None and "median_actual" in bad["error"], "a malformed figure is named, not guessed"


# --------------------------------------------------------------------------------------- 3. the machine writers

def test_a_returns_default_spend_is_the_return_classs_stored_median():
    line = RT.default_spend({"qc": {"spend_points": BLOCK}})
    assert D.spend_tokens(line) == 97_000
    assert "`return`" in line and "41" in line and "2026-12-10" in line, line
    assert "applying a change another repository landed" in line, "what a return is stays in its Basis"


def test_a_returns_default_spend_below_min_class_n_keeps_the_constant_and_says_so():
    for config in ({"qc": {"spend_points": BLOCK_BELOW}}, {}):
        line = RT.default_spend(config)
        assert D.spend_tokens(line) == 100_000, line
        assert line.startswith(RT.DEFAULT_HEADERS["Spend"]), line
        assert "`return`" in line and "constant" in line, line
    assert "fewer than 30" in RT.default_spend({"qc": {"spend_points": BLOCK_BELOW}})


def _finish():
    return {"task_id": "t-1", "source_file": "cc_tasks/2026-12-09_SEL-300_a_task.md", "child_session_id": "child-1",
            "branch": "worktree-x", "worktree": ".claude/worktrees/x", "outcome": "hard_stopped",
            "hard_stop": {"reasons": ["spend_kill"], "stops": [{"reason": "spend_kill", "reading": {
                "tokens": 3_100_000, "estimate": 300_000, "multiple": 10, "kill_at": 3_000_000}}]}}


def _file_investigation(points):
    filed = []

    def file(content, name, props):
        filed.append(content)
        return {"artifact_id": "inv-1", "rel_path": f"cc_tasks/{name}"}
    SI.file_for_finish(_finish(), events=[], project="seldon", token="DIAG-009", date="2026-12-10", model="judge",
                       file=file, emit=lambda t, p: None, points=points)
    assert len(filed) == 1
    return D.parse_headers(filed[0])[D.HEADER_SPEND]


def test_a_spend_investigation_carries_the_diag_classs_stored_median():
    line = _file_investigation(BLOCK)
    assert D.spend_tokens(line) == 285_823, line
    assert "`DIAG`" in line and "34" in line and "2026-12-10" in line, line


def test_a_spend_investigation_below_min_class_n_keeps_the_constant_and_says_so():
    for points in (BLOCK_BELOW, None):
        line = _file_investigation(points)
        assert D.spend_tokens(line) == SI.SPEND_TOKENS, line
        assert "`DIAG`" in line and "constant" in line, line


@neo4j_tests
def test_a_return_written_by_write_return_carries_the_stored_median(neo4j_driver, producer, consumer,
                                                                    domain_config):
    cfg = _config(producer)
    cfg["qc"] = {"spend_points": BLOCK}
    (producer / "seldon.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")
    _git(producer, "commit", "-qam", "qc.spend_points")
    _file_filing(consumer, neo4j_driver, domain_config)
    _answering_task(producer, neo4j_driver, domain_config)
    _result(producer, "# RESULT: SEL-900\n\nLanded.\n\n## For consumer\n\n**Title:** re-pin the producer\n\n"
                      "1. Re-pin.\n")
    filed = _invoke("return", f"cc_tasks/{TASK_STEM}.md", "--to", "consumer")
    assert filed.exit_code == 0, filed.output
    rel = _return_rel(filed.output)
    text = (consumer / rel).read_text(encoding="utf-8")
    line = D.parse_headers(text)[D.HEADER_SPEND]
    assert D.spend_tokens(line) == 97_000 and "`return`" in line, line
    assert ST.task_class(text, rel) == "return"


# ------------------------------------------------------------------------------- 4. registration records both

@neo4j_tests
def test_registration_records_both_figures_and_the_departure_and_refuses_nothing(neo4j_driver, producer,
                                                                                 domain_config):
    from seldon.commands.cc import register_task_file
    cfg = _config(producer)
    cfg["qc"] = {"spend_points": BLOCK}
    created = {}
    for stem, spend in (("2026-12-10_SEL-901_near", "est. 0.3M tokens."),
                        ("2026-12-10_SEL-902_far", "est. 9M tokens.")):
        f = producer / "cc_tasks" / f"{stem}.md"
        f.write_text(f"# {stem}\n\n**Spend:** {spend}\n**Network:** none.\n**After:** none\n\n## Part A\n",
                     encoding="utf-8")
        out = register_task_file(project_dir=producer, config=cfg, driver=neo4j_driver, database=TEST_DATABASE,
                                 domain_config=domain_config, session_id=None, task_path=f, actor="cc",
                                 allow_untracked=True)
        created[stem] = out["artifact_id"]
    events = {(e.get("payload") or {}).get("artifact_id"): (e.get("payload") or {}).get("properties") or {}
              for e in read_events(producer) if e.get("event_type") == "artifact_created"}
    near = events[created["2026-12-10_SEL-901_near"]]
    assert near["spend_estimate"] == 300_000 and near["spend_class"] == "SEL"
    assert near["spend_class_median"] == 200_000 and near["spend_class_n"] == 220
    assert near["spend_class_stored"] == "2026-12-10" and near["spend_departure"] == 1.5
    far = events[created["2026-12-10_SEL-902_far"]]
    assert far["spend_estimate"] == 9_000_000 and far["spend_departure"] == 45.0, "45 times the median registers"


@neo4j_tests
def test_registration_with_no_stored_median_records_the_estimate_and_class_only(neo4j_driver, producer,
                                                                                 domain_config):
    from seldon.commands.cc import register_task_file
    f = producer / "cc_tasks" / "2026-12-10_SEL-903_none.md"
    f.write_text("# x\n\n**Spend:** est. 0.3M tokens.\n**Network:** none.\n**After:** none\n\n## Part A\n",
                 encoding="utf-8")
    out = register_task_file(project_dir=producer, config=_config(producer), driver=neo4j_driver,
                             database=TEST_DATABASE, domain_config=domain_config, session_id=None, task_path=f,
                             actor="cc", allow_untracked=True)
    props = next((e.get("payload") or {}).get("properties") for e in read_events(producer)
                 if e.get("event_type") == "artifact_created"
                 and (e.get("payload") or {}).get("artifact_id") == out["artifact_id"])
    assert props["spend_estimate"] == 300_000 and props["spend_class"] == "SEL"
    assert "spend_class_median" not in props and "spend_departure" not in props


def test_registration_spend_properties_are_owned_by_registration():
    from seldon.commands import cc
    assert set(RC.REGISTRATION_SPEND_PROPERTIES) <= cc._REGISTRATION_OWNED_PROPERTIES
