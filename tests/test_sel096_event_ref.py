"""SEL-096 Part A (AD-040-R2, R3): the seal, the placement's path, the push, the restore and the verify check.

`cc_tasks/2026-12-01_SEL-096_the_event_store_can_live_in_the_common_directory_and_be_sealed_to_its_own_ref_behind_a_switch.md`.
Real git repositories in `tmp_path` (a primary, a linked worktree, a bare origin); no Neo4j, no network.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
import yaml

from seldon.core import event_ref as ER
from seldon.core import events as EV


def git(cwd: Path, *args: str, check: bool = True) -> str:
    done = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if check and done.returncode != 0:
        raise AssertionError(f"git {' '.join(args)}: {done.stderr}")
    return done.stdout.strip()


def _repo(tmp_path: Path, placement: str | None = "common_dir", origin: bool = True, **block) -> Path:
    p = tmp_path / "proj"
    p.mkdir(parents=True)
    git(p, "init", "-q", "-b", "main")
    git(p, "config", "user.email", "t@t")
    git(p, "config", "user.name", "t")
    store = {"path": EV.EVENTS_FILENAME, **block}
    if placement:
        store["placement"] = placement
    (p / "seldon.yaml").write_text(yaml.safe_dump({"event_store": store}), encoding="utf-8")
    git(p, "add", "seldon.yaml")
    git(p, "commit", "-q", "-m", "init")
    if origin:
        bare = tmp_path / "origin.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(bare)], check=True, capture_output=True)
        git(p, "remote", "add", "origin", str(bare))
        git(p, "push", "-q", "-u", "origin", "main")
    return p


def _append(p: Path, n: int, tag: str = "e") -> list:
    evs = [EV.make_event("note_recorded", "cc", "accepted", {"stem": f"{tag}{i}"}) for i in range(n)]
    EV.append_events(p, evs)
    return evs


# ------------------------------------------------------------------ the placement (R1)

def test_common_dir_places_the_store_in_git_common_dir_and_a_linked_worktree_shares_it(tmp_path):
    p = _repo(tmp_path)
    git(p, "worktree", "add", "-q", "-b", "side", str(tmp_path / "wt"))
    wt = tmp_path / "wt"
    common = Path(git(p, "rev-parse", "--git-common-dir"))
    want = ((p / common) if not common.is_absolute() else common).resolve() / "seldon" / "events.jsonl"
    assert EV.store_path(p) == want
    assert EV.store_path(wt) == want
    _append(wt, 1, "wt")
    _append(p, 1, "main")
    assert [e["payload"]["stem"] for e in EV.read_events(p)] == ["wt0", "main0"]
    assert [e["payload"]["stem"] for e in EV.read_events(wt)] == ["wt0", "main0"]
    assert not (p / EV.EVENTS_FILENAME).exists() and not (wt / EV.EVENTS_FILENAME).exists()
    assert git(p, "status", "--porcelain") == ""


def test_the_default_placement_is_the_working_tree(tmp_path):
    p = _repo(tmp_path, placement=None)
    assert EV.placement(p) == "working_tree"
    assert EV.store_path(p) == p / EV.EVENTS_FILENAME


@pytest.mark.parametrize("block,word", [({"placement": "elsewhere"}, "placement"),
                                        ({"seal_attempts": 0}, "seal_attempts"),
                                        ({"remote": ""}, "remote")])
def test_a_malformed_placement_block_is_refused(block, word):
    refusal = EV.event_store_refusal({"event_store": {"path": EV.EVENTS_FILENAME, **block}})
    assert refusal and word in refusal


def test_a_common_dir_store_with_neither_file_nor_ref_refuses_a_reader_naming_the_repository(tmp_path):
    p = _repo(tmp_path)
    with pytest.raises(EV.StoreMissing, match="proj"):
        EV.read_events(p)


# ------------------------------------------------------------------ the seal (R2)

def test_a_seal_writes_the_store_to_the_ref_by_plumbing_alone(tmp_path):
    p = _repo(tmp_path)
    hooks = p / ".git" / "hooks"
    for name in ("pre-commit", "post-commit", "commit-msg", "reference-transaction"):
        (hooks / name).write_text(f"#!/bin/sh\necho {name} >> {tmp_path / 'hooks_ran'}\n")
        (hooks / name).chmod(0o755)
    index = p / ".git" / "index"
    before = (index.stat().st_mtime_ns, git(p, "rev-parse", "HEAD"))
    _append(p, 3)
    out = ER.seal(p)
    assert out["sealed"] and out["lines"] == 3 and out["old"] is None
    assert ER.blob_bytes(p, ER.rev(p)) == EV.store_path(p).read_bytes()
    assert git(p, "ls-tree", "--name-only", ER.REF) == ER.TREE_ENTRY
    # No working tree, index, branch or commit hook touched.
    assert (index.stat().st_mtime_ns, git(p, "rev-parse", "HEAD")) == before
    assert git(p, "status", "--porcelain") == ""
    ran = (tmp_path / "hooks_ran").read_text().split() if (tmp_path / "hooks_ran").exists() else []
    assert not {"pre-commit", "post-commit", "commit-msg"} & set(ran), ran


def test_a_second_seal_is_a_child_commit_holding_the_appended_bytes_and_an_unchanged_store_seals_nothing(tmp_path):
    p = _repo(tmp_path)
    _append(p, 2)
    first = ER.seal(p)["commit"]
    assert ER.seal(p)["reason"] == "unchanged"
    _append(p, 1, "x")
    second = ER.seal(p)
    assert second["sealed"] and second["old"] == first and second["lines"] == 1
    assert git(p, "rev-parse", f"{second['commit']}^") == first


def test_a_rewritten_store_is_refused_and_the_ref_does_not_move(tmp_path):
    p = _repo(tmp_path)
    _append(p, 2)
    sealed = ER.seal(p)["commit"]
    store = EV.store_path(p)
    lines = store.read_text().splitlines(keepends=True)
    store.write_text(lines[1] + lines[0])          # same bytes, another order: not an append
    with pytest.raises(ER.SealRefused, match="does not begin with"):
        ER.seal(p)
    store.write_text(lines[0])                      # truncated
    with pytest.raises(ER.SealRefused, match="does not begin with"):
        ER.seal(p)
    assert ER.rev(p) == sealed


def test_a_lost_compare_and_swap_is_retried_from_a_fresh_read_and_refused_when_attempts_run_out(tmp_path, monkeypatch):
    p = _repo(tmp_path)
    _append(p, 1)
    ER.seal(p)
    _append(p, 1, "y")
    real = ER._git
    state = {"raced": 0, "limit": 1}

    def racing(cwd, *args, **kw):
        # Another sealer moves the ref between this seal's read and its update-ref.
        if args and args[0] == "update-ref" and ER.REF in args and state["raced"] < state["limit"]:
            state["raced"] += 1
            _append(p, 1, f"race{state['raced']}")
            monkeypatch.setattr(ER, "_git", real)
            ER.seal(p, attempts=1)
            _append(p, 1, f"after{state['raced']}")   # so the retry has lines the racer did not seal
            monkeypatch.setattr(ER, "_git", racing)
        return real(cwd, *args, **kw)

    monkeypatch.setattr(ER, "_git", racing)
    out = ER.seal(p, attempts=3)
    assert out["sealed"] and out["attempts"] == 2
    assert ER.blob_bytes(p, ER.rev(p)) == EV.store_path(p).read_bytes()

    state.update(raced=0, limit=5)
    _append(p, 1, "z")
    with pytest.raises(ER.SealRefused, match="compare-and-swap was lost on all 2"):
        ER.seal(p, attempts=2)


def test_seal_attempts_come_from_the_event_store_block(tmp_path):
    p = _repo(tmp_path, seal_attempts=7)
    assert ER.seal_attempts(p) == 7
    assert ER.seal_attempts(_repo(tmp_path / "b")) == EV.SEAL_ATTEMPTS_DEFAULT


# ------------------------------------------------------------------ push, restore, verify (R2, R3)

def test_push_sends_the_ref_to_origin_and_verify_fails_a_ref_origin_lacks_or_holds_behind(tmp_path):
    p = _repo(tmp_path)
    _append(p, 1)
    ER.seal(p)
    assert any("lacks" in f for f in ER.origin_findings(p))
    out = ER.push(p)
    assert out["pushed"], out
    origin = tmp_path / "origin.git"
    assert git(origin, "rev-parse", ER.REF) == ER.rev(p)
    assert ER.origin_findings(p) == []
    assert ER.push(p)["reason"] == "up_to_date"
    _append(p, 1, "later")
    ER.seal(p)
    assert any("behind" in f for f in ER.origin_findings(p))


def test_verify_event_log_check_fails_a_common_dir_repository_whose_ref_is_not_on_origin(tmp_path):
    from seldon.commands.verify import check_event_log
    p = _repo(tmp_path)
    _append(p, 2)
    ER.seal(p)
    got = check_event_log(p)
    assert got.symbol == "fail" and any("lacks" in d for d in got.details)
    ER.push(p)
    assert check_event_log(p).symbol == "pass"


def test_verify_fails_a_common_dir_repository_with_no_origin(tmp_path):
    p = _repo(tmp_path, origin=False)
    _append(p, 1)
    ER.seal(p)
    assert any("no remote" in f for f in ER.origin_findings(p))


def test_a_missing_store_is_restored_from_the_ref_then_from_origins_copy(tmp_path):
    p = _repo(tmp_path)
    evs = _append(p, 2)
    ER.seal(p)
    ER.push(p)
    store = EV.store_path(p)
    data = store.read_bytes()
    store.unlink()
    assert [e["event_id"] for e in EV.read_events(p)] == [e["event_id"] for e in evs]
    assert store.read_bytes() == data
    # A clone: the local ref and the file are gone, origin's copy remains.
    store.unlink()
    git(p, "update-ref", "-d", ER.REF)
    assert [e["event_id"] for e in EV.read_events(p)] == [e["event_id"] for e in evs]
    assert ER.rev(p) == ER.rev(p, ER.TRACKING_REF.format(remote="origin"))
    # And an append after a restore continues the sealed log, so the next seal is an append.
    _append(p, 1, "after")
    assert ER.seal(p)["sealed"]


def test_a_fresh_clone_fetches_the_ref_by_the_declared_refspec_and_restores_the_store(tmp_path):
    p = _repo(tmp_path)
    evs = _append(p, 2)
    ER.seal(p)
    ER.push(p)
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", str(tmp_path / "origin.git"), str(clone)], check=True, capture_output=True)
    assert ER.ensure_refspec(clone)["added"]
    assert ER.ensure_refspec(clone)["reason"] == "present"
    git(clone, "fetch", "-q", "origin")
    assert [e["event_id"] for e in EV.read_events(clone)] == [e["event_id"] for e in evs]


def test_ensure_refspec_writes_nothing_without_the_remote(tmp_path):
    p = _repo(tmp_path, origin=False)
    assert ER.ensure_refspec(p)["reason"] == "no_remote"
    assert git(p, "config", "--get-all", "remote.origin.fetch", check=False) == ""


def test_the_project_new_refspec_step_declares_the_fetch_refspec_once(tmp_path):
    from seldon.core.project_new import refspec_step
    p = _repo(tmp_path)
    assert refspec_step(p).status == "changed"
    assert refspec_step(p).status == "ok"
    assert ER.FETCH_REFSPEC.format(remote="origin") in git(p, "config", "--get-all", "remote.origin.fetch")


# ------------------------------------------------------------------ the pass seals where it committed (R2)

def test_the_pass_record_step_seals_a_common_dir_store_and_commits_nothing(tmp_path):
    from seldon.commands import dispatch as S
    p = _repo(tmp_path)
    _append(p, 2)
    head = git(p, "rev-parse", "HEAD")
    config = yaml.safe_load((p / "seldon.yaml").read_text())
    out = S._record_own_lines(p, config, {"branch": "main"})
    assert out["reason"] == "sealed" and not out["committed"]
    assert git(p, "rev-parse", "HEAD") == head
    assert ER.blob_bytes(p, ER.rev(p)) == EV.store_path(p).read_bytes()
    pushed = S._push_store_ref(p)
    assert pushed["pushed"]
    assert json.loads(ER.blob_bytes(tmp_path / "origin.git", ER.rev(tmp_path / "origin.git")).splitlines()[0])


def test_the_tracked_placement_is_untouched_by_the_switch(tmp_path):
    from seldon.commands import dispatch as S
    p = _repo(tmp_path, placement=None)
    assert S._push_store_ref(p) is None
    from seldon.core.hooks import append_only_paths
    assert append_only_paths(p, yaml.safe_load((p / "seldon.yaml").read_text())) == [EV.EVENTS_FILENAME]
    q = _repo(tmp_path / "q")
    assert append_only_paths(q, yaml.safe_load((q / "seldon.yaml").read_text())) == []


# ------------------------------------------------------------------ `seldon events seal`

def test_the_events_seal_command_seals_and_pushes_and_refuses_the_tracked_placement(tmp_path):
    from click.testing import CliRunner

    from seldon.commands.events import events_group
    p = _repo(tmp_path)
    _append(p, 2)
    res = CliRunner().invoke(events_group, ["seal", "--project-dir", str(p), "--push"])
    assert res.exit_code == 0, res.output
    assert "sealed 2 line(s)" in res.output and ER.origin_findings(p) == []
    res = CliRunner().invoke(events_group, ["seal", "--project-dir", str(p)])
    assert res.exit_code == 0 and "nothing to seal (unchanged)" in res.output
    q = _repo(tmp_path / "q", placement=None)
    res = CliRunner().invoke(events_group, ["seal", "--project-dir", str(q)])
    assert res.exit_code != 0 and "working_tree" in res.output
