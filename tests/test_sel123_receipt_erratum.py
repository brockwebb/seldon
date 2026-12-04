"""SEL-123 (AD-036-R41): an erratum can correct one receipt line of a committed note, and the verifier judges the
correction in its place.

The defect (squiddy filing `d14aef34`): squiddy's DN-043 ADDENDUM 03 carries prose in a library receipt's rows field
(`rows off-topic ...`). The addendum is committed, so it cannot be edited (AD-036-R7), and a bad receipt in any member
fails the whole family (R40). An erratum could add receipts but never replace a sibling's line, so the family could
never pass and four squiddy tasks were held by c14.

Synthetic repositories only (the `proj` fixture of `tests/test_prior_art.py`); the library arm is a stub. No Neo4j.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from seldon.core import prior_art as pa
from tests.test_prior_art import LIB_SHA, StubLibrary, _good_body, _note, _settings, proj  # noqa: F401 (fixture)

BASE = "docs/design/AD-097_the_base.md"
ADD = "docs/design/AD-097_ADDENDUM_03_revision_and_holds.md"
ERR = "docs/design/AD-097_ERRATUM_01_receipt_corrections.md"
#: The committed addendum, as squiddy's DN-043 ADDENDUM 03 is: one well-formed receipt, then one with prose rows.
ADD_BODY = ("# AD-097 ADDENDUM 03\n\n## Prior art\n\n### External\n\n"
            f'- library receipt: query "unit of extraction" | release lib.json sha256:{LIB_SHA} | rows lesson:x#p1:1:0-9\n'
            f'- library receipt: query "model revision" | release lib.json sha256:{LIB_SHA} | rows off-topic (prose)\n')
BAD_LINE = 8          # the `rows off-topic (prose)` receipt
NOT_A_RECEIPT = 1     # the addendum's title
FIXED = f'library receipt: query "model revision" | release lib.json sha256:{LIB_SHA} | rows none'


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _family(proj) -> Path:
    _note(proj, Path(BASE).name, _good_body(proj))
    add = _note(proj, Path(ADD).name, ADD_BODY)
    assert add.read_text().splitlines()[BAD_LINE - 1].endswith("rows off-topic (prose)")
    return add


def _correction(member: str, line: int, sha: str, receipt: str = FIXED,
                reason: str = "the author meant rows none; prose is not a row id") -> str:
    return f"- receipt correction: {member}:{line} sha256:{sha} | reason {reason} | {receipt}\n"


def _erratum(proj, *corrections: str, name: str = Path(ERR).name) -> Path:
    body = ("# AD-097 ERRATUM 01: receipt corrections\n\nCorrects receipt lines of committed members; edits "
            "nothing (AD-036-R7).\n\n" + "".join(corrections))
    return _note(proj, name, body)


def _verify(proj):
    return pa.verify_note(proj["dir"] / BASE, _settings(proj), library=StubLibrary())


def test_sel123_the_family_fails_without_an_erratum(proj):
    _family(proj)
    v = _verify(proj)
    assert v.verdict == "fail"
    assert any(p.startswith(f"{ADD}:{BAD_LINE} library receipt malformed") for p in v.problems), v.problems
    assert v.as_payload()["substitutions"] == []


def test_sel123_a_receipt_correction_is_judged_in_place_of_the_named_line(proj):
    add = _family(proj)
    err = _erratum(proj, _correction(ADD, BAD_LINE, _sha(add)))
    v = _verify(proj)
    assert v.verdict == "pass", v.problems
    # The substitution is reported: member, line, erratum, so the original line stays visible.
    subs = v.as_payload()["substitutions"]
    assert len(subs) == 1
    s = subs[0]
    assert (s["member"], s["line"], s["erratum"], s["erratum_line"]) == (ADD, BAD_LINE, ERR, 5)
    assert s["sha256"] == _sha(add) and "rows off-topic (prose)" in s["original"]
    assert "prose is not a row id" in s["reason"]
    # The corrected receipt stands where the original stood, judged by the same arm, and says what it corrects.
    fixed = [r for r in v.receipts if r.source == ERR]
    assert len(fixed) == 1 and fixed[0].query == "model revision" and fixed[0].status == pa.PASS
    assert fixed[0].corrects == f"{ADD}:{BAD_LINE}" and fixed[0].section == "External"
    assert not any(r.source == ADD and r.line == BAD_LINE for r in v.receipts)
    # Nothing committed was edited (R7), and the erratum is a member of the verdict's family.
    assert add.read_text() == ADD_BODY
    assert ERR in [a["path"] for a in v.addenda]
    assert err.is_file()


def test_sel123_the_recorded_family_verdict_clears_the_addenda_on_a_governing_line(proj):
    add = _family(proj)
    _erratum(proj, _correction(ADD, BAD_LINE, _sha(add)))
    v = _verify(proj)
    pa.record_verdict(v, proj["dir"], proj["config"])
    task = proj["dir"] / "cc_tasks" / "2026-12-03_SEL-T_probe.md"
    task.parent.mkdir(parents=True, exist_ok=True)
    task.write_text(f"# T\n\n**Governing:** `{ADD}`\n**Model:** primary\n\nBody.\n", encoding="utf-8")
    assert pa.registration_holds(task, proj["dir"], proj["config"]) == []


def test_sel123_a_correction_whose_sha256_is_not_the_members_fails_with_that_reason(proj):
    _family(proj)
    _erratum(proj, _correction(ADD, BAD_LINE, "0" * 64))
    v = _verify(proj)
    assert v.verdict == "fail"
    mine = [p for p in v.problems if p.startswith(f"{ERR}:5 receipt correction")]
    assert mine and "sha256" in mine[0] and "is not the member's" in mine[0], v.problems
    # The original line is judged as itself: a refused correction substitutes nothing.
    assert any(p.startswith(f"{ADD}:{BAD_LINE} library receipt malformed") for p in v.problems)
    assert v.as_payload()["substitutions"] == []


def test_sel123_a_correction_whose_line_is_not_a_receipt_fails_with_that_reason(proj):
    add = _family(proj)
    _erratum(proj, _correction(ADD, NOT_A_RECEIPT, _sha(add)))
    v = _verify(proj)
    assert v.verdict == "fail"
    mine = [p for p in v.problems if p.startswith(f"{ERR}:5 receipt correction")]
    assert mine and "is not a receipt" in mine[0], v.problems


def test_sel123_a_correction_of_a_line_in_the_erratum_itself_fails(proj):
    add = _family(proj)
    # The erratum carries a receipt of its own, and a correction naming it.
    _note(proj, Path(ERR).name, "# AD-097 ERRATUM 01\n\n## Prior art\n\n### External\n\n"
                                f"- {FIXED}\n\n## Corrections\n\n")
    err = proj["dir"] / ERR
    with err.open("a") as fh:
        fh.write(_correction(ERR, 7, _sha(err)))
    v = _verify(proj)
    assert v.verdict == "fail"
    assert any("names a line of the erratum that carries it" in p for p in v.problems), v.problems
    # The other bad line is still bad: nothing was substituted.
    assert any(p.startswith(f"{ADD}:{BAD_LINE} library receipt malformed") for p in v.problems)
    assert add.read_text() == ADD_BODY


def test_sel123_a_correction_is_honoured_only_in_an_erratum(proj):
    add = _family(proj)
    _note(proj, "AD-097_ADDENDUM_04_not_an_erratum.md", "# AD-097 ADDENDUM 04\n\n"
          + _correction(ADD, BAD_LINE, _sha(add)))
    v = _verify(proj)
    assert v.verdict == "fail"
    assert any("only an erratum" in p for p in v.problems), v.problems


def test_sel123_a_correction_naming_no_member_or_a_line_twice_or_malformed_fails(proj):
    add = _family(proj)
    sha = _sha(add)
    _erratum(proj, _correction("docs/design/AD-098_other.md", BAD_LINE, sha),
             _correction(ADD, BAD_LINE, sha),
             _correction(ADD, BAD_LINE, sha),
             "- receipt correction: no line, no sha, no receipt\n",
             _correction(ADD, BAD_LINE - 1, sha, receipt="library receipt: rows none"))
    v = _verify(proj)
    assert v.verdict == "fail"
    text = "\n".join(v.problems)
    assert f"{ERR}:5 receipt correction: names docs/design/AD-098_other.md, which is not a member" in text
    assert f"{ERR}:6 receipt correction: {ADD}:{BAD_LINE} is corrected more than once" in text
    assert f"{ERR}:7 receipt correction: {ADD}:{BAD_LINE} is corrected more than once" in text
    assert f"{ERR}:8 receipt correction malformed" in text
    # A corrected receipt outside R1's grammar is malformed like any receipt: no second parser.
    assert f"{ERR}:9 library receipt malformed" in text
    assert [s["line"] for s in v.as_payload()["substitutions"]] == [BAD_LINE - 1]


def test_sel123_a_malformed_corrected_receipt_fails_as_a_receipt(proj):
    add = _family(proj)
    _erratum(proj, _correction(ADD, BAD_LINE, _sha(add), receipt="library receipt: rows none"))
    v = _verify(proj)
    assert v.verdict == "fail"
    assert any(p.startswith(f"{ERR}:5 library receipt malformed") for p in v.problems), v.problems


def test_sel123_a_receipt_correction_line_is_never_read_as_a_receipt(proj):
    """Inside an erratum's own `### External`, the correction line is a correction, not a loose `unknown` receipt."""
    add = _family(proj)
    _note(proj, Path(ERR).name, "# AD-097 ERRATUM 01\n\n## Prior art\n\n### External\n\n"
                                + _correction(ADD, BAD_LINE, _sha(add)))
    v = _verify(proj)
    assert v.verdict == "pass", v.problems
    assert not [r for r in v.receipts if r.kind == "unknown"]


def test_sel123_the_verify_command_says_each_substitution(proj, monkeypatch):
    from click.testing import CliRunner

    from seldon.commands import prior_art as cmd

    add = _family(proj)
    _erratum(proj, _correction(ADD, BAD_LINE, _sha(add)))
    payload = _verify(proj).as_payload()
    monkeypatch.setattr(cmd, "run_verify", lambda note, record, project: payload)
    res = CliRunner().invoke(cmd.prior_art_group, ["verify", "--no-record", BASE])
    assert res.exit_code == 0, res.output
    assert f"CORRECTED {ADD}:{BAD_LINE} by {ERR}:5" in res.output
    assert "was: - library receipt: query \"model revision\"" in res.output
