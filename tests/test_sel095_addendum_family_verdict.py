"""SEL-095 (AD-036-R40): c14 judges a governing addendum by its family's verdict, base note and every addendum and
erratum together, as AD-036-R7 has it.

The defect SEL-089 measured (`docs/evidence/sel089/verdicts.md`): 42 of 52 recorded FAILs were an addendum or erratum
with no `## Prior art` section of its own. c14 judged the addendum by its own path, and `verify_note` read an addendum
with its sibling addenda but never with its base note, so the base's section never counted for it. R7 says a committed
note's section is completed by its addenda, and `verify_note(base)` already reads the base with them.

Synthetic repositories only (the `proj` fixture of `tests/test_prior_art.py`); the library arm is a stub. No Neo4j.
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from seldon.core import dispatch as D
from seldon.core import governing_commit as gc
from seldon.core import prior_art as pa
from seldon.core import verdict_work as VW
from tests.test_prior_art import LIB_SHA, StubLibrary, _good_body, _note, _settings, proj  # noqa: F401 (fixture)

BASE = "docs/design/AD-097_the_base.md"
ADD1 = "docs/design/AD-097_ADDENDUM_01_a_later_ruling.md"
ADD2 = "docs/design/AD-097_ADDENDUM_02_another_ruling.md"
NO_SECTION = "# an addendum\n\nA ruling that amends the base's rulings and carries no prior art of its own.\n"


def _bad_receipt_body() -> str:
    return ("# an addendum\n\n## Prior art\n\n### External\n\n"
            f'- library receipt: query "q" | release lib.json sha256:{LIB_SHA} | rows off-topic (not ids)\n')


def _write(proj, rel: str, body: str) -> Path:
    return _note(proj, Path(rel).name, body)


def _record(proj, rel: str):
    v = pa.verify_note(proj["dir"] / rel, _settings(proj), library=StubLibrary())
    pa.record_verdict(v, proj["dir"], proj["config"])
    return v


def _task(proj, governing: str) -> Path:
    p = proj["dir"] / "cc_tasks" / "2026-12-02_SEL-T_probe.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(f"# T\n\n**Governing:** {governing}\n**Model:** primary\n\nBody.\n", encoding="utf-8")
    return p


def _holds(proj, governing: str) -> list:
    return pa.registration_holds(_task(proj, governing), proj["dir"], proj["config"])


# ------------------------------------------------------------------------------------------------ the family

def test_sel095_an_addendum_resolves_to_its_base_note(proj):
    d = proj["dir"] / "docs" / "design"
    base = _write(proj, BASE, "# base\n")
    add = _write(proj, ADD1, NO_SECTION)
    assert pa.base_of(add) == base
    assert pa.base_of(base) is None
    # The dated forms squiddy and hazbrief-mcp use: the addendum's date is not the base's.
    dated = _note(proj, "2026-09-30_DN-097_the_base.md", "# base\n")
    assert pa.base_of(_note(proj, "2026-10-24_DN-097_ADDENDUM_00_x.md", NO_SECTION)) == dated
    # ai-readiness-kg's form: `<base stem>_ADDENDUM_NN.md`.
    stem = _note(proj, "2026-09-15_DN-096_reorientation.md", "# base\n")
    assert pa.base_of(_note(proj, "2026-09-15_DN-096_reorientation_ADDENDUM_01.md", NO_SECTION)) == stem
    # A note with no identifier: the name up to the marker.
    plain = _note(proj, "plain_decisions.md", "# base\n")
    assert pa.base_of(d / "other_decisions_ADDENDUM_01_x.md") is None          # no `other_decisions.md`
    assert pa.base_of(_note(proj, "plain_decisions_erratum_01_doi.md", NO_SECTION)) == plain


def test_sel095_a_member_with_no_single_base_is_judged_as_itself(proj):
    orphan = _note(proj, "AD-095_ADDENDUM_01_no_base.md", NO_SECTION)
    assert pa.base_of(orphan) is None
    _note(proj, "AD-094_one.md", "# one\n")
    _note(proj, "AD-094_two.md", "# two\n")
    assert pa.base_of(_note(proj, "AD-094_ADDENDUM_01_which.md", NO_SECTION)) is None   # two candidates: no guess
    rows = _holds(proj, "`docs/design/AD-095_ADDENDUM_01_no_base.md`")
    assert [r["note"] for r in rows] == ["docs/design/AD-095_ADDENDUM_01_no_base.md"]
    assert "family" not in rows[0] and "no prior-art verdict for its current bytes" in rows[0]["why"]


def test_sel095_an_erratum_is_a_family_member(proj):
    """Decision (AD-036-R40): an erratum corrects a committed note as an addendum completes it, and the gate exempts
    both names for the one reason that they are verified with their note, so the verify reads it with its base."""
    base = _write(proj, BASE, _good_body(proj))
    err = _note(proj, "AD-097_erratum_01_a_wrong_author.md", NO_SECTION)
    add = _write(proj, ADD1, NO_SECTION)
    assert pa.addenda_of(base) == sorted([add, err])
    assert pa.base_of(err) == base
    v = _record(proj, BASE)
    assert v.verdict == "pass", v.problems
    assert _holds(proj, "`docs/design/AD-097_erratum_01_a_wrong_author.md`") == []


def test_sel095_verifying_an_addendum_verifies_its_family(proj):
    _write(proj, BASE, _good_body(proj))
    _write(proj, ADD1, NO_SECTION)
    _write(proj, ADD2, NO_SECTION)
    v = pa.verify_note(proj["dir"] / ADD1, _settings(proj), library=StubLibrary())
    assert v.verdict == "pass", v.problems
    assert v.note == BASE
    assert [a["path"] for a in v.addenda] == [ADD1, ADD2]


# ----------------------------------------------------------------------------------------------------- c14

def test_sel095_an_addendum_with_no_section_whose_base_passes_is_not_held(proj):
    _write(proj, BASE, _good_body(proj))
    _write(proj, ADD1, NO_SECTION)
    _record(proj, BASE)
    assert _holds(proj, f"AD-097 ADDENDUM 01 (`{ADD1}`).") == []
    # The dispatcher's c14 reads the same rows.
    (proj["dir"] / "seldon.yaml").write_text(yaml.safe_dump(proj["config"]), encoding="utf-8")
    assert D.governing_unverified(proj["dir"], _task(proj, f"`{ADD1}`")) == []


def test_sel095_an_addendum_whose_family_does_not_pass_is_held(proj):
    _write(proj, BASE, "# a base with no prior-art section\n")
    _write(proj, ADD1, NO_SECTION)
    _record(proj, BASE)
    rows = _holds(proj, f"`{ADD1}`")
    assert [r["note"] for r in rows] == [ADD1]
    assert rows[0]["family"] == BASE and rows[0]["recorded"] is True
    assert "verdict is fail for its family (base docs/design/AD-097_the_base.md)" in rows[0]["why"]
    assert "missing: no `## Prior art` section" in rows[0]["why"]


def test_sel095_a_bad_receipt_in_any_member_still_fails_the_family(proj):
    _write(proj, BASE, _good_body(proj))
    _write(proj, ADD1, NO_SECTION)
    _write(proj, ADD2, _bad_receipt_body())
    v = _record(proj, BASE)
    assert v.verdict == "fail"
    assert any(p.startswith(f"{ADD2}:") and "malformed" in p for p in v.problems), v.problems
    rows = _holds(proj, f"`{ADD1}`")
    assert [r["note"] for r in rows] == [ADD1] and "is fail" in rows[0]["why"]


def test_sel095_a_base_verdict_that_did_not_read_the_member_clears_nothing(proj):
    """The verdict counts for the family's CURRENT bytes: a base verdict recorded before a member joined, or before a
    member changed, never read it."""
    _write(proj, BASE, _good_body(proj))
    _record(proj, BASE)                                   # the base alone, before any addendum
    _write(proj, ADD1, _bad_receipt_body())
    rows = _holds(proj, f"`{ADD1}`")
    assert [r["note"] for r in rows] == [ADD1] and rows[0]["recorded"] is False
    assert "no prior-art verdict for its family's current bytes" in rows[0]["why"]
    _write(proj, ADD1, NO_SECTION)
    _record(proj, BASE)
    assert _holds(proj, f"`{ADD1}`") == []
    _write(proj, ADD1, NO_SECTION + "\nA later line.\n")  # the member's bytes change
    assert [r["recorded"] for r in _holds(proj, f"`{ADD1}`")] == [False]


def test_sel095_a_base_note_is_judged_as_before(proj):
    """Scope: a base note named on a Governing line is judged by its own bytes, as before (unchanged here)."""
    _write(proj, BASE, _good_body(proj))
    _record(proj, BASE)
    _write(proj, ADD1, NO_SECTION)
    assert _holds(proj, "AD-097.") == []


# ---------------------------------------------------------------------------- registration and verdict work

def test_sel095_registration_verifies_the_family_once_and_the_hold_clears(proj):
    _write(proj, BASE, _good_body(proj))
    _write(proj, ADD1, NO_SECTION)
    _write(proj, ADD2, NO_SECTION)
    holds = _holds(proj, f"`{ADD1}`, `{ADD2}`")
    assert [r["note"] for r in holds] == [ADD1, ADD2]
    done = gc.verify_missing(proj["dir"], proj["config"], holds, library=StubLibrary())
    assert [n for n, _v in done] == [BASE]                # one verify for the one family
    assert done[0][1]["verdict"] == "pass"
    assert _holds(proj, f"`{ADD1}`, `{ADD2}`") == []
    # A recorded verdict for the family's bytes is not run again.
    assert gc.verify_missing(proj["dir"], proj["config"], holds, library=StubLibrary()) == []


def test_sel095_verdict_work_reads_the_family_verdict(proj):
    _write(proj, BASE, "# a base with no prior-art section\n")
    _write(proj, ADD1, NO_SECTION)
    rows = [{"candidate": True, "task_id": "t1", "name": "probe",
             "criteria": {"c14": {"ok": False, "unverified": [{"note": ADD1, "why": "x"}]}}}]
    got = VW.held_notes(rows, proj["dir"], proj["config"])
    # SEL-100 (REVIEW-008 F-01): keyed by the family's base, with the held member listed.
    assert [(h["note"], h["members"], h["state"]) for h in got] == [(BASE, [ADD1], "missing")]
    _record(proj, BASE)
    got = VW.held_notes(rows, proj["dir"], proj["config"])
    assert [(h["note"], h["members"], h["state"]) for h in got] == [(BASE, [ADD1], "fail")]
    assert any("missing: no `## Prior art` section" in p for p in got[0]["problems"])
    _write(proj, BASE, _good_body(proj))
    _record(proj, BASE)
    assert VW.held_notes(rows, proj["dir"], proj["config"]) == []


@pytest.mark.parametrize("name", ["AD-097_ADDENDUM_01_x.md", "x_erratum_01_y.md", "x_ERRATUM_01_y.md"])
def test_sel095_family_member_names(name):
    assert pa.is_family_member(name)
    assert not pa.is_family_member("AD-097_the_base.md")
