"""SEL-066 Part A: filing, governed commits and protected paths.

`cc_tasks/2026-11-29_SEL-066_seven_open_filings_about_filing_governed_commits_the_reconciler_and_the_cost_dashboard_
are_answered.md` and its ADDENDUM 01, answering factory's filings (each `cc_tasks/<date>_filing_from_factory_...md`):

- `8a575457`: a task renumbered at filing keeps its old number inside its own acceptance check;
- `7647be0f`: `commit-governed` cannot commit a tracked deletion;
- `687837e8`: `commit-governed` paths take no glob, so `for_operator/done/` cannot be left out;
- `fe6517a8`: the protected-path list also needs `bank/grants/**` (AD-038-R49's build, its addendum's item 1).

Each was red before its fix. The merge scenarios run real `seldon dispatch once` passes against a scratch repository and
the per-process Neo4j test database, with the stub `claude` (SEL-054's harness).
"""
from __future__ import annotations

from pathlib import Path

import pytest

from seldon.commands.dispatch import dispatch_group
from seldon.core import desktop_commit as DC
from seldon.core import dispatch as D
from seldon.core import lane as L
from seldon.core import ooda as O
from seldon.core import wildmatch as WM
from tests.dispatch_scaffold import add_task, git, make_project, register, run_cli, write_stub
from tests.test_hooks import repo  # noqa: F401 (fixture)
from tests.test_sel014r_registration_retry import _holders, _review
from tests.test_sel020_project_new_state_and_commit_paths import _files_in_head, _git, _scanner
from tests.test_sel054_launch_path import LANE, _events, _no_api_key, _supervisor_log, _wait, dc  # noqa: F401

# ============================================================================ the one matcher (R49)


@pytest.mark.parametrize("pattern,path,want", [
    # `*` does not cross `/` (gitignore(5)); `fnmatch`'s does, which is the defect factory names.
    ("for_operator/*.md", "for_operator/2026-11-28_top_up_x.md", True),
    ("for_operator/*.md", "for_operator/done/2026-11-28_top_up_x.md", False),
    ("for_operator/[0-9]*.md", "for_operator/2026-11-28_top_up_x.md", True),
    ("for_operator/[0-9]*.md", "for_operator/README.md", False),
    ("for_operator/[!R]*.md", "for_operator/README.md", False),
    # `**` as a whole segment crosses `/`.
    ("for_operator/done/**", "for_operator/done/x.md", True),
    ("for_operator/done/**", "for_operator/done/a/b/x.md", True),
    ("for_operator/done/**", "for_operator/x.md", False),
    ("bank/grants/**", "bank/grants/2026-11-30.yaml", True),
    ("**/secret.yaml", "secret.yaml", True),
    ("**/secret.yaml", "a/b/secret.yaml", True),
    ("a/**/b.md", "a/b.md", True),
    ("a/**/b.md", "a/x/y/b.md", True),
    # Any other `**` is an ordinary `*`.
    ("a/x**.md", "a/x/y.md", False),
    ("a/x**.md", "a/xyz.md", True),
    ("?.md", "a.md", True),
    ("?.md", "/.md", False),
    # An exact path is its own pattern; a class never takes `/`.
    ("decisions.md", "decisions.md", True),
    ("decisions.md", "x/decisions.md", False),
    ("a[/]b", "a/b", False),
    (r"a\*b", "a*b", True),
    (r"a\*b", "axb", False),
    # Brackets as git reads them (SEL-304, factory 06eacd88); each answer is `git check-ignore`'s, core.ignorecase off.
    ("a[[:digit:]].txt", "a1.txt", True),
    ("a[[:digit:]].txt", "ax.txt", False),
    ("a[![:digit:]_]b", "a1b", False),
    ("a[![:digit:]_]b", "axb", True),
    ("a[[:space:]]b", "a\x0bb", False),        # git's own ctype table: a vertical tab is no space
    (r"a[\]]b", "a]b", True),
    (r"a[!\]]b", "axb", True),
    (r"a[\d]b", "adb", True),
    (r"a[\d]b", "a\\b", False),
    (r"a[\\]b", "a\\b", True),
    (r"a[a\-f]b", "acb", False),
    (r"a[a-\f]b", "acb", True),
    ("a[]-a]b", "a^b", True),
    ("a[!-a]b", "a-b", False),                 # a leading `-` is itself, negated or not
    ("a[!-a]b", "a0b", True),
    ("a[f-a]b", "afb", True),                  # a backward range holds its first character only
    ("a[f-a]b", "acb", False),
    ("a[[:digit:]-z]b", "a-b", True),          # no range starts at a class
    ("a[[:digit]b", "a:b", True),              # not closed by `:]`: an ordinary set
    ("a[+-0]b", "a/b", False),                 # a range across `/` still never takes it
    # git compares bytes, so a letter outside ASCII is as many characters as it has bytes.
    ("a?b", "aéb", False),
    ("a??b", "aéb", True),
    ("a[!x]b", "aéb", False),
    ("a*b", "aéb", True),
    ("é/*.md", "é/x.md", True),
])
def test_wildmatch_follows_gits_documented_semantics(pattern, path, want):
    assert WM.match(pattern, path) is want


@pytest.mark.parametrize("bad", ["", "/etc/x", "../x", "a/[bc", 3, r"a[\]b"])
def test_a_malformed_pattern_is_refused(bad):
    with pytest.raises(WM.PatternError):
        WM.validate([bad], "dispatch.protected_paths")


@pytest.mark.parametrize("bad,form", [
    ("a[[:nope:]]b", "[:nope:]"),              # git: matches nothing, `an]b` included, which seldon matched
    ("a[![:nope:]]b", "[:nope:]"),
    ("a[[:DIGIT:]]b", "[:DIGIT:]"),
    ("a[[::]]b", "[::]"),
    ("a[é]b", "'é'"),                          # git: one byte of the letter, so never the letter
    ("a[a-é]b", "'é'"),
    (r"a[\é]b", "'é'"),
])
def test_a_bracket_form_that_would_protect_nothing_is_refused_by_name(bad, form):
    """SEL-304: at every load that reads a pattern, with the pattern and the form in the message."""
    with pytest.raises(WM.PatternError) as e:
        WM.validate([bad], "dispatch.protected_paths")
    assert repr(bad) in str(e.value) and form in str(e.value) and "dispatch.protected_paths" in str(e.value)
    with pytest.raises(DC.CommitConfigError) as e:
        DC._deletable([bad])
    assert form in str(e.value)


def test_protected_paths_are_absent_unless_declared_and_a_bad_one_refuses_at_load(tmp_path):
    p = make_project(tmp_path)
    assert D.load_dispatch_config(p)["protected_paths"] == []
    bad = make_project(tmp_path / "bad", dispatch_extra={"protected_paths": ["bank/[grants"]})
    with pytest.raises(D.DispatchConfigError, match="unclosed"):
        D.load_dispatch_config(bad)


def test_the_protected_list_narrows_a_lanes_writes():
    """Addendum 01 item 1: R49 holds in every lane, so a lane `writes` glob that takes the path does not admit it."""
    lane = L.load_lane({**LANE, "writes": ["bank/grants/**", "notes/**"]})
    writes = ["bank/grants/2026-11-30.yaml", "notes/x.md"]
    assert L.outside_writes(writes, lane, set()) == [], "the lane's own reading admits both"
    assert L.protected_written(writes, ["bank/grants/**"]) == ["bank/grants/2026-11-30.yaml"]


def test_verify_warns_on_a_protected_pattern_that_matches_no_tracked_path():
    tracked = ["for_operator/done/a.md", "src/x.py"]
    assert L.unmatched_protected(["for_operator/done/**", "bank/grants/**"], tracked) == ["bank/grants/**"]


def test_seldon_verify_names_the_pattern_that_protects_nothing(tmp_path):
    from seldon.commands.verify import check_protected_paths
    from seldon.config import load_project_config
    p = make_project(tmp_path, dispatch_extra={"protected_paths": ["cc_tasks/**", "bank/grants/**"]})
    (p / "cc_tasks" / "t.md").write_text("# t\n")
    git(p, "add", "-A")
    git(p, "commit", "-qm", "t")
    r = check_protected_paths(p, load_project_config(p))
    assert r.symbol == "warn" and r.details == ["bank/grants/** matches no tracked path"]
    clean = make_project(tmp_path / "clean")
    assert check_protected_paths(clean, load_project_config(clean)).symbol == "pass"


# ============================================================================ the merge round refuses (R49)

def _protected_project(tmp_path, **extra):
    p = make_project(tmp_path, dispatch_extra={"protected_paths": ["for_operator/done/**", "bank/grants/**"],
                                               "poll_interval_s": 1, **extra})
    git(p, "add", "-A")
    return p


def _finished(p, stem):
    return [e["payload"] for e in _events(p, D.EVENT_FINISHED) if e["payload"].get("source_file") ==
            f"cc_tasks/{stem}.md"]


@pytest.mark.usefixtures("neo4j_available")
def test_a_build_branch_that_writes_for_operator_done_is_refused_before_any_gate(tmp_path, neo4j_driver, dc):
    """R49's named red test: factory's `for_operator/done/**` case. The gate command would fail if it ran, so a
    `protected_path_written` outcome shows the refusal came first."""
    p = _protected_project(tmp_path, gate_command="sh -c 'echo gate ran >&2; exit 1'")
    add_task(p, "FAC-90")
    register(p, neo4j_driver, dc, "FAC-90", "2026-11-29T01:00:00Z")
    write_stub(p, {"FAC-90": {"write": {"src/ok.txt": "ok\n", "for_operator/done/2026-11-29_top_up.md": "yes\n"},
                              "complete": True}})
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    _wait(lambda: _finished(p, "FAC-90"), "FAC-90's finish")
    fin = _finished(p, "FAC-90")[-1]
    assert fin["outcome"] == "merge_blocked", _supervisor_log(p, "FAC-90")
    assert fin["merge"]["reason"] == L.MERGE_PROTECTED_PATH_WRITTEN
    assert fin["merge"]["files"] == ["for_operator/done/2026-11-29_top_up.md"]
    assert git(p, "show", "main:src/ok.txt", check=False).returncode != 0, "nothing of the branch merged"


@pytest.mark.usefixtures("neo4j_available")
def test_a_lane_branch_whose_writes_list_bank_grants_is_refused_all_the_same(tmp_path, neo4j_driver, dc):
    """Addendum 01 item 1's second red test: `bank/grants/**` written by a coordination-lane branch whose `writes`
    include it."""
    p = _protected_project(tmp_path, coordination_lane={**LANE, "writes": ["bank/grants/**", "notes/**"],
                                                        "merge_wait_s": 120})
    add_task(p, "OODA-070")
    register(p, neo4j_driver, dc, "OODA-070", "2026-11-29T01:00:00Z")
    write_stub(p, {"OODA-070": {"write": {"notes/o.md": "o\n", "bank/grants/2026-11-30.yaml": "g: 1\n"},
                                "complete": True}})
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    _wait(lambda: _finished(p, "OODA-070"), "OODA-070's finish")
    fin = _finished(p, "OODA-070")[-1]
    assert fin["outcome"] == "merge_blocked", _supervisor_log(p, "OODA-070")
    assert fin["merge"]["reason"] == L.MERGE_PROTECTED_PATH_WRITTEN
    assert fin["merge"]["files"] == ["bank/grants/2026-11-30.yaml"]


@pytest.mark.usefixtures("neo4j_available")
def test_a_branch_that_writes_no_protected_path_still_merges(tmp_path, neo4j_driver, dc):
    """Negative control: the list refuses only what it names."""
    p = _protected_project(tmp_path)
    add_task(p, "FAC-91")
    register(p, neo4j_driver, dc, "FAC-91", "2026-11-29T01:00:00Z")
    write_stub(p, {"FAC-91": {"write": {"for_operator/2026-11-29_item.md": "x\n"}, "complete": True}})
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    _wait(lambda: _finished(p, "FAC-91"), "FAC-91's finish")
    assert _finished(p, "FAC-91")[-1]["outcome"] == "merged", _supervisor_log(p, "FAC-91")


# ============================================================================ 7647be0f: a tracked deletion

def _for_operator_cfg(repo, tmp_path, paths=("for_operator/",)):
    return dict(repo["config"], desktop_commit={"paths": list(paths), "scan": {"command": [_scanner(tmp_path)]}})


def _track(repo, rel, text="item\n"):
    f = repo["dir"] / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text)
    _git(repo["dir"], "add", rel)
    _git(repo["dir"], "commit", "-qm", f"add {rel}")


def test_an_operators_move_is_one_governed_commit(repo, tmp_path):
    """factory's case: the item is moved to `done/`; the deletion and the new file go in one commit, the tree is
    clean, and nothing else is staged."""
    cfg = _for_operator_cfg(repo, tmp_path)
    # SEL-070 (REVIEW-002 F-01, AD-038-R51): a tracked deletion is committed only for a declared deletable path.
    cfg["desktop_commit"]["deletable"] = ["for_operator/[0-9]*.md"]
    _track(repo, "for_operator/2026-11-27_item.md")
    (repo["dir"] / "for_operator" / "done").mkdir()
    (repo["dir"] / "for_operator" / "2026-11-27_item.md").rename(repo["dir"] / "for_operator/done/2026-11-27_item.md")
    (repo["dir"] / "unrelated.txt").write_text("dirty\n")

    out = DC.commit_governed(repo["dir"], ["for_operator/2026-11-27_item.md", "for_operator/done/2026-11-27_item.md"],
                             cfg)
    assert out.committed, out.detail
    # `--no-renames`: git would show the pair as one rename, which is the point, but the names are what is asserted.
    assert sorted(_git(repo["dir"], "show", "--name-status", "--no-renames", "--pretty=", "HEAD").splitlines()) == [
        "A\tfor_operator/done/2026-11-27_item.md", "D\tfor_operator/2026-11-27_item.md"]
    assert _git(repo["dir"], "status", "--porcelain", "--", "for_operator").strip() == ""
    assert _git(repo["dir"], "ls-files", "for_operator").split() == ["for_operator/done/2026-11-27_item.md"]
    assert _git(repo["dir"], "status", "--porcelain", "--", "unrelated.txt").startswith("??")
    assert out.deleted == ["for_operator/2026-11-27_item.md"]


def test_a_deletion_outside_the_roots_or_never_tracked_is_still_refused(repo, tmp_path):
    cfg = _for_operator_cfg(repo, tmp_path)
    _track(repo, "src/kept.py")
    (repo["dir"] / "src" / "kept.py").unlink()
    out = DC.commit_governed(repo["dir"], ["src/kept.py"], cfg)
    assert out.refusal == DC.OUTSIDE_ROOTS
    out = DC.commit_governed(repo["dir"], ["for_operator/never.md"], cfg)
    assert out.refusal == DC.NOT_FOUND and "is not a file, and git does not track it" in out.detail


# ============================================================================ 687837e8: a glob in desktop_commit.paths

def test_a_glob_takes_the_items_and_leaves_done_out(repo, tmp_path):
    cfg = _for_operator_cfg(repo, tmp_path, paths=("for_operator/[0-9]*.md", "friction-log.md"))
    d = repo["dir"] / "for_operator"
    (d / "done").mkdir(parents=True)
    (d / "2026-11-28_top_up_seldon_sessions_w48.md").write_text("top up\n")
    (d / "done" / "2026-11-28_top_up_seldon_sessions_w48.md").write_text("answered\n")

    out = DC.commit_governed(repo["dir"], ["for_operator/2026-11-28_top_up_seldon_sessions_w48.md"], cfg)
    assert out.committed, out.detail
    assert out.message == "desktop: for_operator: 2026-11-28_top_up_seldon_sessions_w48.md"
    refused = DC.commit_governed(repo["dir"], ["for_operator/done/2026-11-28_top_up_seldon_sessions_w48.md"], cfg)
    assert refused.refusal == DC.OUTSIDE_ROOTS and "for_operator/[0-9]*.md" in refused.detail


def test_every_exact_path_and_directory_works_as_before(repo, tmp_path):
    """The task's own rule: a list with a glob keeps every exact path it takes today working, including an exact name
    that holds a glob character."""
    cfg = _for_operator_cfg(repo, tmp_path, paths=("friction-log.md", "docs/", "odd[1].md", "for_operator/*.md"))
    (repo["dir"] / "friction-log.md").write_text("# friction\n")
    (repo["dir"] / "docs" / "x.md").write_text("# x\n")
    (repo["dir"] / "odd[1].md").write_text("odd\n")
    out = DC.commit_governed(repo["dir"], ["friction-log.md", "docs/x.md", "odd[1].md"], cfg)
    assert out.committed, out.detail
    assert out.message == "desktop: file: friction-log.md, odd[1].md; docs: x.md"


def test_a_glob_written_as_a_directory_is_refused(repo):
    with pytest.raises(DC.CommitConfigError, match="glob"):
        DC.settings(repo["dir"], {"desktop_commit": {"paths": ["for_operator/*/"], "scan": {"command": ["x"]}}})
    with pytest.raises(DC.CommitConfigError, match="unclosed"):
        DC.settings(repo["dir"], {"desktop_commit": {"paths": ["for_operator/[0-9"], "scan": {"command": ["x"]}}})


# ============================================================================ 8a575457: a renumbered task's own references

OLD = "2026-11-27_TST-059_recall_is_measured"
NEW = "2026-11-27_TST-060_recall_is_measured"


def test_a_renumbered_task_carries_its_new_number_into_its_own_checks_and_addendum_glob(tmp_path):
    """factory's SEL-060 case: the RESULT path in its acceptance check and its addendum glob followed the old
    number, so the check could never pass. A reference to ANOTHER task holding the old number is left alone."""
    (tmp_path / "cc_tasks").mkdir()
    p = tmp_path / "cc_tasks" / f"{OLD}.md"
    p.write_text(
        "# TST-059: recall is measured\n\n"
        "**After:** TST-059 (the squiddy return holds that number: `cc_tasks/2026-11-27_TST-059_squiddy_rows.md`)\n\n"
        "Glob and read every sibling `*TST-059*ADDENDUM*.md`.\n\n"
        f"- `check: sh -c \"grep -q '^## For the consumer' cc_tasks/{OLD}_RESULT.md\"` passes.\n",
        encoding="utf-8")
    out = O.retry_registration(tmp_path, p, "number_taken: TST-059 is already registered ...",
                               register=lambda path: {"artifact_id": "x"},
                               holders=_holders("cc_tasks/2026-11-27_TST-059_squiddy_rows.md"),
                               allocate=lambda prefix: "TST-060", review=_review, record=lambda r: None)
    text = (tmp_path / "cc_tasks" / f"{NEW}.md").read_text()
    assert f"cc_tasks/{NEW}_RESULT.md" in text and OLD not in text
    assert "`*TST-060*ADDENDUM*.md`" in text
    assert "**After:** TST-059 (the squiddy return" in text, "another task's number is not this file's to change"
    assert "`cc_tasks/2026-11-27_TST-059_squiddy_rows.md`" in text
    lines = {c.get("line") for c in out["retried"]["changes"] if c["rule"] == O.RULE_NEXT_NUMBER}
    assert {1, 5, 7} <= lines, out["retried"]["changes"]
