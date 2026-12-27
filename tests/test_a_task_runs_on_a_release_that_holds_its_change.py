"""SEL-236 Part A (AD-037-R37): a task that names the seldon change it depends on is launched only by a pass whose
session release holds it, and held with a reason otherwise; a task without the header launches as today.

The filing (`a12f8f81`, factory OODA-369): aacps-ai-policy AP-13 ran `seldon project new .` on its pass's launch
release `f0db82cb`, built before SEL-212 merged, and got `ignore ok`, exit 0 and nothing written. Here a throwaway
"seldon checkout" has a base commit and a change after it; the session's release is built at the base, as `current`.

SEL-333: a release is named by the newest commit that touches the package, and a merge records the branch's tip, which
is usually a later commit that touches none (the task's RESULT). The checkout therefore has a third commit, `tip`,
after the change, and the release built from that merge is named as the dispatcher names it, by
`REL.newest_package_commit`.
"""
from __future__ import annotations

import inspect
import subprocess
from pathlib import Path

import pytest

from seldon import release as REL
from seldon.commands import dispatch as CMD
from seldon.core import dispatch as D


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True).stdout.strip()


def _commit(repo: Path, path: str, message: str) -> str:
    """One commit that writes `path`; its sha."""
    (repo / path).parent.mkdir(parents=True, exist_ok=True)
    (repo / path).write_text(f"# {message}\n")
    _git(repo, "add", path)
    _git(repo, "commit", "-q", "-m", message)
    return _git(repo, "rev-parse", "HEAD")


def _merged(commit: str) -> list:
    """seldon's record of SEL-212's merge at `commit`."""
    return [{"event_type": D.EVENT_FINISHED, "payload": {
        "outcome": "merged", "source_file": "cc_tasks/2026-12-10_SEL-212_ignore_rule.md",
        "merge": {"commit": commit}}}]


@pytest.fixture
def seldon_checkout(tmp_path):
    """A repository with three commits: `base` (the release's), `change` (the package, merged after the release was
    built) and `tip` (the RESULT commit that ends the same branch, and the commit its merge records)."""
    repo = tmp_path / "seldon"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "config", "user.email", "t@example.invalid")
    _git(repo, "config", "user.name", "t")
    _git(repo, "config", "core.hooksPath", "/dev/null")
    base = _commit(repo, "seldon/a.py", "base")
    change = _commit(repo, "seldon/a.py", "feat(SEL-212): the change")
    tip = _commit(repo, "cc_tasks/2026-12-10_SEL-212_RESULT.md", "result(SEL-212)")
    return {"repo": repo, "base": base, "change": change, "tip": tip}


@pytest.fixture
def home_at_base(tmp_path, seldon_checkout, monkeypatch):
    """A releases home whose `current` is the base release, and this process running no release (a worktree)."""
    home = tmp_path / "releases"
    REL.build(seldon_checkout["repo"], seldon_checkout["base"], home)
    REL.promote(home, seldon_checkout["base"])
    monkeypatch.setenv(REL.HOME_ENV, str(home))
    monkeypatch.delenv(REL.RELEASE_ENV, raising=False)
    monkeypatch.setattr(REL, "running", lambda root=None: None)
    yield home
    REL._writable(home)


def _task(project: Path, name: str, needs: str | None) -> dict:
    lines = [f"# {name}", "", "**Status:** proposed"]
    if needs is not None:
        lines.append(f"**Needs seldon:** {needs}")
    (project / "cc_tasks").mkdir(exist_ok=True)
    rel = f"cc_tasks/2026-12-13_{name}.md"
    (project / rel).write_text("\n".join(lines) + "\n\nBody.\n")
    return {"task_id": name, "name": name, "candidate": True, "source_file": rel, "eligible": True,
            "criteria": {"c1": {"ok": True}}, "failed": []}


def _release(seldon_checkout, sha_key="base", live=False) -> dict:
    return {"sha": seldon_checkout[sha_key], "root": "/nowhere", "source": str(seldon_checkout["repo"]), "live": live}


# ------------------------------------------------------------------------------------------- the session's release

def test_the_session_release_is_current_when_the_pass_runs_none(tmp_path, seldon_checkout, home_at_base):
    got = REL.launch_release(cwd=tmp_path)
    assert got["sha"] == seldon_checkout["base"]
    assert got["live"] is False
    assert Path(got["source"]).resolve() == seldon_checkout["repo"].resolve()


def test_the_session_release_is_the_passs_own_when_it_runs_one(monkeypatch, seldon_checkout):
    monkeypatch.setattr(REL, "running", lambda root=None: {"sha": seldon_checkout["change"], "root": "/r",
                                                            "source": str(seldon_checkout["repo"])})
    got = REL.launch_release()
    assert got == {"sha": seldon_checkout["change"], "root": "/r", "source": str(seldon_checkout["repo"]),
                   "live": False}


def test_holds_reads_ancestry_and_refuses_an_unknown_commit(seldon_checkout):
    repo, base, change = seldon_checkout["repo"], seldon_checkout["base"], seldon_checkout["change"]
    assert REL.holds(repo, base, change) is True
    assert REL.holds(repo, change, change) is True
    assert REL.holds(repo, change, base) is False
    with pytest.raises(REL.ReleaseError):
        REL.holds(repo, "deadbeefdeadbeef", base)


# ------------------------------------------------------------- SEL-333: the release built from a merge holds that merge

def test_a_task_launches_on_the_release_built_from_the_merge_it_needs(tmp_path, seldon_checkout):
    """squiddy SQ-285 on 2026-12-26: the merge recorded SEL-319's RESULT commit, the release was named by its fix."""
    c = seldon_checkout
    named = REL.newest_package_commit(c["repo"], "main")
    assert named == c["change"] != c["tip"]
    row = _task(tmp_path, "SQ-285", "SEL-212")
    release = {**_release(c), "sha": named}
    assert CMD.release_holds_change(tmp_path, [row], release=release, seldon_events=_merged(c["tip"])) == []
    assert row["eligible"] is True and row["criteria"]["c20"]["ok"] is True


def test_the_release_before_the_change_still_holds_the_task_back(tmp_path, seldon_checkout):
    """The message names the ref, the recorded commit and the package commit the release lacks."""
    c = seldon_checkout
    row = _task(tmp_path, "SQ-285", "SEL-212")
    assert CMD.release_holds_change(tmp_path, [row], release=_release(c, "base"),
                                    seldon_events=_merged(c["tip"])) == ["SQ-285"]
    c20 = row["criteria"]["c20"]
    assert c20["missing"][0]["commit"] == c["tip"]
    for named in ("SEL-212", c["tip"][:12], c["change"][:12]):
        assert named in c20["message"]


def test_a_later_package_commit_of_the_same_merge_is_still_needed(seldon_checkout):
    c = seldon_checkout
    again = _commit(c["repo"], "pyproject.toml", "fix(SEL-212): what installs it")
    tip = _commit(c["repo"], "docs/a.md", "result(SEL-212), again")
    assert REL.holds(c["repo"], tip, c["change"]) is False
    assert REL.holds(c["repo"], tip, again) is True


def test_a_merge_commit_that_brings_no_package_change_is_held(seldon_checkout):
    """A hand merge of a docs branch cut before the change: the package at the merge is the change's own."""
    c = seldon_checkout
    _git(c["repo"], "checkout", "-q", "-b", "docs-only", c["base"])
    _commit(c["repo"], "docs/b.md", "docs")
    _git(c["repo"], "merge", "-q", "--no-ff", "-m", "merge main", "main")
    merge = _git(c["repo"], "rev-parse", "HEAD")
    assert REL.holds(c["repo"], merge, REL.newest_package_commit(c["repo"], merge)) is True
    assert REL.holds(c["repo"], merge, c["base"]) is False
    # `git rev-list <release>..<merge> -- <paths>` lists the merge for a release later than the parent it merged.
    _git(c["repo"], "checkout", "-q", "main")
    later = _commit(c["repo"], "seldon/a.py", "a later package change")
    assert REL.holds(c["repo"], merge, later) is True


def test_a_live_checkout_is_still_read_by_plain_ancestry(tmp_path, seldon_checkout):
    """The live checkout is its HEAD, a commit no package rule named."""
    c = seldon_checkout
    row = _task(tmp_path, "SQ-286", "SEL-212")
    assert CMD.release_holds_change(tmp_path, [row], release=_release(c, "change", live=True),
                                    seldon_events=_merged(c["tip"])) == ["SQ-286"]
    assert c["tip"][:12] in row["criteria"]["c20"]["message"]
    assert REL.holds(c["repo"], c["tip"], c["tip"], live=True) is True


def test_a_commit_with_no_package_history_is_read_by_plain_ancestry(seldon_checkout):
    c = seldon_checkout
    _git(c["repo"], "checkout", "-q", "--orphan", "elsewhere")
    _git(c["repo"], "rm", "-rqf", ".")
    other = _commit(c["repo"], "docs/c.md", "no package here")
    assert REL.holds(c["repo"], other, c["change"]) is False


# ---------------------------------------------------------------------------------------------------- the criterion

def test_a_task_naming_a_commit_its_release_lacks_is_never_launched_on_it(tmp_path, seldon_checkout, home_at_base):
    """The acceptance case: through the release the pass would hand, read from the releases home."""
    row = _task(tmp_path, "AP-13", f"`{seldon_checkout['change'][:12]}` (SEL-212's .DS_Store rule)")
    held = CMD.release_holds_change(tmp_path, [row])
    assert held == ["AP-13"]
    assert row["eligible"] is False
    assert row["failed"] == ["c20"]
    c20 = row["criteria"]["c20"]
    assert c20["ok"] is False and c20["release"] == seldon_checkout["base"]
    assert c20["missing"][0]["commit"] == seldon_checkout["change"][:12]
    assert "does not contain" in c20["message"]
    assert D.first_refusal_reason(row) == "release_lacks_change"
    assert "release_lacks_change" in D.REFUSAL_REASONS


def test_when_current_holds_it_the_hold_names_how_the_link_gets_there(tmp_path, seldon_checkout, home_at_base,
                                                                      monkeypatch):
    """A pinned repository (AD-037-R33) whose pass runs the base while `current` has moved to the change."""
    REL.build(seldon_checkout["repo"], seldon_checkout["change"], home_at_base)
    REL.promote(home_at_base, seldon_checkout["change"])
    monkeypatch.setattr(REL, "running", lambda root=None: {"sha": seldon_checkout["base"], "root": "/r",
                                                            "source": str(seldon_checkout["repo"])})
    row = _task(tmp_path, "AP-21", seldon_checkout["change"])
    assert CMD.release_holds_change(tmp_path, [row]) == ["AP-21"]
    msg = row["criteria"]["c20"]["message"]
    assert f"`current` ({seldon_checkout['change'][:12]}) holds it" in msg
    assert "--repository <name>" in msg


def test_a_task_naming_a_commit_its_release_holds_launches_as_today(tmp_path, seldon_checkout, home_at_base):
    row = _task(tmp_path, "FAC-1", seldon_checkout["base"])
    assert CMD.release_holds_change(tmp_path, [row]) == []
    assert row["eligible"] is True and row["failed"] == []
    assert row["criteria"]["c20"]["ok"] is True
    assert D.first_refusal_reason(row) is None


def test_a_task_with_no_header_launches_as_today_and_nothing_is_read(tmp_path, monkeypatch):
    def boom(**_):
        raise AssertionError("the release was read for a pass with no Needs seldon header")
    monkeypatch.setattr(REL, "launch_release", boom)
    row = _task(tmp_path, "FAC-2", None)
    before = dict(row, criteria=dict(row["criteria"]))
    assert CMD.release_holds_change(tmp_path, [row]) == []
    assert row == before


def test_a_task_id_resolves_through_seldons_recorded_merge(tmp_path, seldon_checkout):
    events = [{"event_type": D.EVENT_FINISHED, "payload": {
        "outcome": "merged", "source_file": "cc_tasks/2026-12-10_SEL-212_ignore_rule.md",
        "merge": {"commit": seldon_checkout["change"]}}},
        {"event_type": D.EVENT_FINISHED, "payload": {   # a different task whose id shares the prefix
            "outcome": "merged", "source_file": "cc_tasks/2026-12-10_SEL-2120_other.md",
            "merge": {"commit": seldon_checkout["base"]}}}]
    assert CMD.merged_commit_of(events, "SEL-212") == seldon_checkout["change"]
    lacks = _task(tmp_path, "AP-13", "SEL-212")
    assert CMD.release_holds_change(tmp_path, [lacks], release=_release(seldon_checkout, "base"),
                                    seldon_events=events) == ["AP-13"]
    has = _task(tmp_path, "AP-14", "SEL-212")
    assert CMD.release_holds_change(tmp_path, [has], release=_release(seldon_checkout, "change"),
                                    seldon_events=events) == []


def test_an_unmerged_task_id_holds_and_says_why(tmp_path, seldon_checkout):
    row = _task(tmp_path, "AP-15", "SEL-999")
    assert CMD.release_holds_change(tmp_path, [row], release=_release(seldon_checkout, "change"),
                                    seldon_events=[]) == ["AP-15"]
    assert "no merge of SEL-999" in row["criteria"]["c20"]["message"]


def test_an_unknown_commit_and_an_unreadable_header_hold(tmp_path, seldon_checkout):
    unknown = _task(tmp_path, "AP-16", "abcdef1234567")
    garbled = _task(tmp_path, "AP-17", "the latest seldon please")
    held = CMD.release_holds_change(tmp_path, [unknown, garbled], release=_release(seldon_checkout, "change"),
                                    seldon_events=[])
    assert held == ["AP-16", "AP-17"]
    assert "resolves to no commit" in unknown["criteria"]["c20"]["message"]
    assert "does not parse" in garbled["criteria"]["c20"]["message"]


def test_a_live_checkout_session_is_read_at_its_head(tmp_path, seldon_checkout):
    row = _task(tmp_path, "AP-18", seldon_checkout["change"])
    assert CMD.release_holds_change(tmp_path, [row], release=_release(seldon_checkout, "base", live=True),
                                    seldon_events=[]) == ["AP-18"]
    assert "the live checkout" in row["criteria"]["c20"]["message"]


def test_another_criterions_hold_is_kept(tmp_path, seldon_checkout):
    row = _task(tmp_path, "AP-19", seldon_checkout["change"])
    row.update(eligible=False, failed=["c17"], criteria={"c17": {"ok": False, "waits_on": []}})
    CMD.release_holds_change(tmp_path, [row], release=_release(seldon_checkout, "base"), seldon_events=[])
    assert row["failed"] == ["c17", "c20"]
    assert D.first_refusal_reason(row) == "waits_on_unsatisfied"


def test_a_non_candidate_row_is_not_read(tmp_path, seldon_checkout):
    row = _task(tmp_path, "AP-20", seldon_checkout["change"])
    row["candidate"] = False
    assert CMD.release_holds_change(tmp_path, [row], release=_release(seldon_checkout, "base"),
                                    seldon_events=[]) == []
    assert "c20" not in row["criteria"]


def test_every_pass_and_view_applies_it_in_the_one_evaluation_stage():
    """AD-038-R46: `evaluate_queue` is the stage both passes, the lane's look and the status views run."""
    src = inspect.getsource(CMD.evaluate_queue)
    assert "release_holds_change(project_dir, rows)" in src
    assert src.index("_recurring_hold(") < src.index("release_holds_change(")


@pytest.mark.parametrize("value,refs", [
    ("SEL-212", ["SEL-212"]),
    ("`f0db82cb`, SEL-174R (the budget)", ["f0db82cb", "SEL-174R"]),
    ("abcdef1.", ["abcdef1"]),
])
def test_the_header_grammar(value, refs):
    assert CMD.parse_needs_seldon(value) == {"refs": refs, "error": None}


@pytest.mark.parametrize("value", ["", "latest", "SEL-212 and SEL-213", "abc12"])
def test_the_header_grammar_refuses(value):
    assert CMD.parse_needs_seldon(value)["error"]
