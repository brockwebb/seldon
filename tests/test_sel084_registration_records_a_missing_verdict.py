"""SEL-084 (factory filing 1e0c0dea): a committed governing note with NO verdict for its bytes gets one at registration.

The cause the census found (`docs/evidence/sel084/unverified_notes.md`): an addendum is exempt from the commit gate,
so it reaches main with no verdict, and when its base note is baseline nothing ever verifies it. A later task that
names it on its Governing line was refused `governing_unverified` (c14) and waited for a person: SEL-081 (7ddfd29e),
b0ce4240 and SEL-085 (0106ea87) over seldon's addenda, REVIEW-001-F1R and REVIEW-002-F1R over critical-thinking-ai's,
HB-225 over hazbrief-mcp's. Two of seldon's three passed `seldon prior-art verify` unchanged.

Registration already verified a governing note git did not hold (SEL-006). It now also verifies, and records, a
committed governing note that has no verdict at all for its current bytes, and commits the verdict, so a note that
passes never holds its task. A note that fails is still held (the verdict is not waived), now with its recorded
problems in the HOLD line. Real git, the real hook and real Neo4j, as `tests/test_cc_register_commits_note.py`; only
the library arm is a stub.
"""
from __future__ import annotations

import pytest

from seldon.core import dispatch as D
from seldon.core import prior_art as pa
from tests.test_cc_register_commits_note import (LIB_SHA, _git, _head, _status, make_repo,
                                                  seldon_cc_register)

pytestmark = pytest.mark.usefixtures("neo4j_available", "clean_test_db")

BASE = "docs/design/AD-098_base.md"
ADDENDUM = "docs/design/AD-098_ADDENDUM_01_a_later_ruling.md"
TASK = "cc_tasks/2026-12-01_SEL-T_governed_by_an_addendum.md"


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """`make_repo`'s project with a BASELINE note (never verified, as AD-034 and AD-036 are in seldon)."""
    r = make_repo(tmp_path, monkeypatch)
    d = r["dir"]
    (d / BASE).write_text("# AD-098 a baseline note\n\nWritten before the gate.\n", encoding="utf-8")
    (d / "docs/design/AD-036_baseline.txt").write_text(f"docs/design/OLD.md\n{BASE}\n", encoding="utf-8")
    _git(d, "add", "-A")
    _git(d, "commit", "-qm", "a baseline note")
    return r


def _addendum(repo, passing: bool) -> str:
    """Commit an addendum the way SEL-074 and SEL-078 did: through the hook, which exempts addenda, so no verdict."""
    if passing:
        body = (f"# AD-098 ADDENDUM 01\n\n## 2. Prior art\n\n### External\n\n"
                f'- library receipt: query "unit of extraction" | release lib.json sha256:{LIB_SHA} '
                f"| rows lesson:x#p1:1:0-9\n\n### Internal\n\n"
                f'- internal receipt: query "unit of extraction" | repo sib@{repo["sib_sha"]} '
                f"| hits docs/design/DN-001_unit.md:5\n")
    else:
        body = "# AD-098 ADDENDUM 01\n\nA ruling with no prior-art section.\n"
    (repo["dir"] / ADDENDUM).write_text(body, encoding="utf-8")
    _git(repo["dir"], "add", ADDENDUM)
    _git(repo["dir"], "commit", "-qm", "fix: an addendum, committed through the hook")
    return pa._sha((repo["dir"] / ADDENDUM).read_bytes())


def _task(repo, commit: bool = True) -> None:
    (repo["dir"] / TASK).write_text(f"# CC Task: probe\n\n**Governing:** AD-098 ADDENDUM 01 (`{ADDENDUM}`).\n**Model:** primary\n\n"
                                    "A task a review session filed, naming the addendum on its Governing line.\n",
                                    encoding="utf-8")
    if commit:
        _git(repo["dir"], "add", TASK)
        _git(repo["dir"], "commit", "-qm", "a task file")


def _family_verdict(repo, sha: str) -> dict:
    """SEL-095 (AD-036-R40): an addendum's verdict is its family's, recorded under its base note, and it read the
    addendum's current bytes."""
    d = repo["dir"]
    v = pa.verdicts(d, repo["config"])[BASE][pa._sha((d / BASE).read_bytes())]
    assert {"path": ADDENDUM, "sha256": sha} in v["addenda"], v["addenda"]
    return v


def test_the_premise_an_addendum_merges_with_no_verdict_and_holds_the_task_that_names_it(repo):
    """The condition as found: the hook let the addendum in, nothing recorded a verdict, and c14 refuses."""
    sha = _addendum(repo, passing=True)
    _task(repo)
    assert sha not in (pa.verdicts(repo["dir"], repo["config"]).get(ADDENDUM) or {})
    rows = D.governing_unverified(repo["dir"], repo["dir"] / TASK)
    assert [r["note"] for r in rows] == [ADDENDUM] and "no prior-art verdict" in rows[0]["why"]


def test_registration_records_and_commits_the_missing_verdict_so_the_task_is_not_held(repo):
    sha = _addendum(repo, passing=True)
    _task(repo)
    before = _head(repo)

    out = seldon_cc_register(TASK, project_dir=str(repo["dir"]))

    assert out.startswith("Registered:"), out
    assert "UNVERIFIED:" not in out, out
    assert f"verified at registration: {BASE}" in out and "pass" in out
    assert _family_verdict(repo, sha)["verdict"] == "pass"
    # The verdict is committed, so the dispatcher's c7 sees a clean ledger and its c14 reads a pass.
    assert _status(repo, "governed") == ""
    assert _head(repo) != before
    assert D.governing_unverified(repo["dir"], repo["dir"] / TASK) == []


def test_an_untracked_task_file_gets_the_verdict_committed_too(repo):
    """A task filed by a session that has no git (Desktop) is committed by registration; the verdict is as well."""
    sha = _addendum(repo, passing=True)
    _task(repo, commit=False)

    out = seldon_cc_register(TASK, project_dir=str(repo["dir"]), allow_untracked=True)

    assert out.startswith("Registered:") and "UNVERIFIED:" not in out, out
    assert _family_verdict(repo, sha)["verdict"] == "pass"
    assert _status(repo, "governed", "cc_tasks") == ""
    assert D.governing_unverified(repo["dir"], repo["dir"] / TASK) == []


def test_a_failing_note_is_held_with_its_recorded_problems_never_waived(repo):
    sha = _addendum(repo, passing=False)
    _task(repo)

    out = seldon_cc_register(TASK, project_dir=str(repo["dir"]))

    assert out.startswith("Registered:"), out
    assert f"UNVERIFIED: {ADDENDUM}" in out and "prior-art verdict is fail" in out
    assert "missing: no `## Prior art` section" in out
    assert _family_verdict(repo, sha)["verdict"] == "fail"
    assert _status(repo, "governed") == ""
    rows = D.governing_unverified(repo["dir"], repo["dir"] / TASK)
    assert [r["note"] for r in rows] == [ADDENDUM] and "verdict is fail" in rows[0]["why"]


def test_a_recorded_verdict_is_not_run_again(repo, monkeypatch):
    """Only a MISSING verdict is produced here; a recorded fail is the note's state until its bytes change."""
    _addendum(repo, passing=False)
    _task(repo)
    seldon_cc_register(TASK, project_dir=str(repo["dir"]))
    calls = []
    real = pa.verify_note
    monkeypatch.setattr(pa, "verify_note", lambda *a, **k: calls.append(a) or real(*a, **k))
    other = TASK.replace("probe", "probe_two").replace("governed_by", "also_governed_by")
    (repo["dir"] / other).write_text((repo["dir"] / TASK).read_text(encoding="utf-8"), encoding="utf-8")
    _git(repo["dir"], "add", other)
    _git(repo["dir"], "commit", "-qm", "a second task file")

    out = seldon_cc_register(other, project_dir=str(repo["dir"]))

    assert f"UNVERIFIED: {ADDENDUM}" in out and calls == []
