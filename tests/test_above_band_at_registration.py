"""SEL-140: a task above the band is refused at registration with both numbers, and alarmed on its first refused pass.

`cc_tasks/2026-12-04_SEL-140_filing_b33fcbdd_is_answered_a_task_above_the_band_is_refused_at_registration_and_alarmed_on
_its_first_pass.md`, answering factory's filing `b33fcbdd` (`cc_tasks/2026-12-02_filing_from_factory_a_task_above_the_
band_registers_without_a_word_and_its_alarm_waits_three_passes.md`); ruling AD-038 ADDENDUM 04 as amended by SEL-140.

A. Registration (`seldon cc register` and `seldon cc file`, which both call `register_task_file` and so
   `registration_static_refusal`) holds the declared Spend against the band as it resolves at that moment, and refuses
   a file above it as `above_band`, naming the declared tokens, the band and the band's reference. A file at the band
   registers; a `**Kind:** filing` is not held to it. A band that cannot be resolved refuses as the dispatch block
   that cannot load does: nothing is known about what the dispatcher would accept.
B. The pass keeps c4 (a band that moves after registration): the dispatcher still refuses the same file `above_band`.
C. A candidate refused `above_band` raises `dispatch_stuck` on its FIRST refused pass, under the kit default and
   under a project map that names only `dirty_tree` (the map every consumer copied); the payload carries
   `declared_tokens`, `standing_band` and `band_ref`.
"""
from __future__ import annotations

import pytest
import yaml

from seldon.commands import cc
from seldon.commands import dispatch as S
from seldon.core import dispatch as D
from seldon.core import prior_art
from seldon.core import verdict_work as VW
from tests.models_fixture import write_models_home
from tests.test_dispatch import _commit, _controls, _row, _seldon_yaml, project  # noqa: F401  (fixture)

TASK = """\
# CC Task — {stem}

**Date:** 2026-12-04
**Framework layer served (DN-005 §5 rule 1):** none.
**Spend:** {spend}
**Network:** none.
**Parts:** A 1.

## Part A: do the thing.
"""

FILING = """\
# Filing from somewhere: a report

**Kind:** filing
**Spend:** est. 9M tokens.

What was seen.
"""

BAND = 300_000


@pytest.fixture
def held(project, tmp_path, monkeypatch):
    """The fixture project with its band at 300,000, the Parts gate on with an empty baseline, a models home on disk,
    and the gates that are not this task's stubbed (as SEL-011's test does)."""
    monkeypatch.setenv(cc.models.MODELS_HOME_ENV, str(write_models_home(tmp_path)))
    monkeypatch.setenv(D.STUCK_STATE_ENV, str(tmp_path / "stuck.json"))
    _controls(project, BAND)
    (project / "baseline.txt").write_text("", encoding="utf-8")
    doc = _seldon_yaml(project)
    doc["qc"] = {"parts_baseline": "baseline.txt"}
    (project / "seldon.yaml").write_text(yaml.safe_dump(doc), encoding="utf-8")
    _commit(project, "band 300k")
    monkeypatch.setattr(cc, "enforce_design_reference", lambda *a, **k: None)
    monkeypatch.setattr(cc.models, "ensure_fresh", lambda *a, **k: None)
    monkeypatch.setattr(prior_art, "registration_holds", lambda *a, **k: [])
    return project


def _config(project):
    return yaml.safe_load((project / "seldon.yaml").read_text(encoding="utf-8"))


def _file(project, stem, spend, text=None):
    p = project / "cc_tasks" / f"{stem}.md"
    p.write_text(text if text is not None else TASK.format(stem=stem, spend=spend), encoding="utf-8")
    _commit(project, stem)
    return p


def _register(project, task):
    return cc.register_task_file(project_dir=project, config=_config(project), driver=None, database="none",
                                 domain_config=None, session_id=None, task_path=task)


# ------------------------------------------------------------------------------------------- A. registration

def test_registration_refuses_a_file_above_the_band_with_both_numbers_and_the_reference(held):
    task = _file(held, "over", "est. 0.4M tokens.")
    with pytest.raises(ValueError) as exc:
        _register(held, task)
    msg = str(exc.value)
    assert msg.startswith("above_band: "), msg
    assert "400,000" in msg and "300,000" in msg, msg
    assert "controls.yaml#spend.daily_tokens" in msg and "File: cc_tasks/over.md" in msg, msg


def test_the_refusal_is_the_same_text_registration_static_refusal_returns(held):
    """`seldon cc file` (CLI and MCP) goes through `filing.file_task` -> `register_task_file` -> this function, so the
    refusal is the same for every filing route (the filing's 'did not read' item 2)."""
    task = _file(held, "over2", "est. 2M tokens.")
    refusal = cc.registration_static_refusal(task, held, _config(held))
    assert refusal is not None and refusal.startswith("above_band: "), refusal
    assert "2,000,000" in refusal and "300,000" in refusal


def test_a_file_at_the_band_registers_as_today(held):
    task = _file(held, "at", "est. 300K tokens.")
    assert cc.registration_static_refusal(task, held, _config(held)) is None
    task = _file(held, "under", "est. 0.1M tokens.")
    assert cc.registration_static_refusal(task, held, _config(held)) is None


def test_a_filing_is_not_held_to_the_band(held):
    task = _file(held, "2026-12-04_filing_from_x_a_report", None, text=FILING)
    assert cc.registration_static_refusal(task, held, _config(held)) is None


def test_the_band_is_read_as_it_resolves_at_registration(held):
    """The band is a live reference (AD-038 ADDENDUM 04 section 4): registration reads it each time, never a copy."""
    task = _file(held, "moves", "est. 0.4M tokens.")
    assert cc.registration_static_refusal(task, held, _config(held)).startswith("above_band: ")
    _controls(held, 500_000)
    _commit(held, "band 500k")
    assert cc.registration_static_refusal(task, held, _config(held)) is None


def test_a_band_that_does_not_resolve_refuses_registration(held):
    doc = _config(held)
    doc["dispatch"]["standing_band_ref"] = "nope.yaml#spend.daily_tokens"
    task = _file(held, "noband", "est. 0.1M tokens.")
    refusal = cc.registration_static_refusal(task, held, doc)
    assert refusal is not None and refusal.startswith("dispatch_config_unreadable: "), refusal
    assert "does not exist" in refusal


def test_the_dispatchers_own_static_checks_do_not_refuse_above_band(held):
    """c4 stays the pass's criterion: `evaluate`'s call of `static_checks` (registration=False) leaves the task a
    candidate, so its refusal line and its `dispatch_stuck` alarm are c4's."""
    task = _file(held, "over3", "est. 0.4M tokens.")
    cfg = D.load_dispatch_config(held)
    checked = D.static_checks(task, cfg, held)
    assert checked["candidate"] and not checked["failures"], checked


# ------------------------------------------------------------------------------------- B and C. the pass

def _refused_row(project, stem="over_pass"):
    task = _file(project, stem, "est. 0.4M tokens.")
    cfg = D.load_dispatch_config(project)
    band = D.resolve_standing_band(project, cfg["standing_band_ref"])
    row = D.evaluate(project, _row(project, task), cfg, band, D.tree_state(project), None, {})
    return cfg, row


def test_the_pass_keeps_c4_and_refuses_above_band(held):
    _cfg, row = _refused_row(held)
    assert row["candidate"] and D.first_refusal_reason(row) == "above_band", row
    assert row["criteria"]["c4"]["declared_tokens"] == 400_000
    assert row["criteria"]["c4"]["standing_band"] == BAND


def test_above_band_alarms_on_its_first_pass_under_the_kit_default():
    assert D.STUCK_AFTER_PASSES_BY_CRITERION_DEFAULT["above_band"] == 1
    assert D.STUCK_AFTER_PASSES_BY_CRITERION_UNLESS_NAMED["above_band"] == 1


def test_above_band_alarms_on_its_first_pass_under_a_consumers_dirty_tree_only_map(held):
    """`dispatch adopt` copied `{dirty_tree: 1}` into every consumer: the new key must reach them anyway (SEL-022)."""
    doc = _config(held)
    doc["dispatch"]["stuck_after_passes_by_criterion"] = {"dirty_tree": 1}
    (held / "seldon.yaml").write_text(yaml.safe_dump(doc), encoding="utf-8")
    _commit(held, "consumer map")
    cfg = D.load_dispatch_config(held)
    assert D.stuck_threshold(cfg, "above_band") == 1
    # A project that names `above_band` itself keeps its own value.
    doc["dispatch"]["stuck_after_passes_by_criterion"] = {"dirty_tree": 1, "above_band": 3}
    (held / "seldon.yaml").write_text(yaml.safe_dump(doc), encoding="utf-8")
    _commit(held, "consumer names it")
    assert D.stuck_threshold(D.load_dispatch_config(held), "above_band") == 3


def test_the_first_refused_pass_writes_dispatch_stuck_with_both_numbers(held, monkeypatch):
    cfg, row = _refused_row(held)
    emitted, notified = [], []
    monkeypatch.setattr(S, "_emit", lambda _p, _s, event, payload: emitted.append((event, payload)))
    monkeypatch.setattr(S, "_run_notifier", lambda *a, **k: notified.append(a[3]))
    alarms = S._stuck(held, None, cfg, [row], D.tree_state(held), None, False)
    assert alarms == [row["task_id"]], alarms
    assert len(emitted) == 1 and emitted[0][0] == D.EVENT_STUCK
    payload = emitted[0][1]
    assert payload["criterion"] == "above_band" and payload["passes"] == 1 and payload["threshold"] == 1
    assert payload["declared_tokens"] == 400_000 and payload["standing_band"] == BAND
    assert payload["band_ref"] == "controls.yaml#spend.daily_tokens"
    assert "400,000" in notified[0]["SELDON_NOTIFY_MESSAGE"] and "300,000" in notified[0]["SELDON_NOTIFY_MESSAGE"]
    # One alarm per streak: the second pass is silent.
    assert S._stuck(held, None, cfg, [row], D.tree_state(held), None, False) == []
    assert len(emitted) == 1


# ------------------------------------------------------------------------------------------- the verdict size

def test_the_verdict_work_estimate_is_the_measured_one_and_not_the_template():
    """Step 3: set from the measured one-note runs (SEL-082 118k, CTAI-040 93k, FAC-168 87k; SEL-094 395k for three
    notes), not factory's build-class template's 0.55M, which they used a fifth of."""
    assert VW.SPEND_TOKENS_DEFAULT == 150_000
    text = VW.render({"note": "docs/design/AD-001.md", "sha256": "0" * 64, "state": "none", "tasks": [],
                      "problems": []}, token="SEL-999", project="seldon", date="2026-12-04",
                     spend_tokens=VW.SPEND_TOKENS_DEFAULT)
    spend = D._header_value(text, D.HEADER_SPEND)
    assert D.spend_tokens(spend) == 150_000 and "0.55M" not in spend, spend
