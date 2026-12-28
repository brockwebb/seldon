"""SEL-145 (REVIEW-013 F-01): every route by which a pass-made merge raises `OwnCodeMerged` (AD-037-R29) ends where it
should.

* `seldon dispatch regate <task>`: `W.regate` (and, on the R30 route, `W.land_lost`) merge with `pass_made=True`, so a
  merge that changed seldon's own code raises `OwnCodeMerged` after the finish is recorded and pushed. The handler
  printed "merged ..." and fell through to `(rec,) = out` with `out` never assigned: `UnboundLocalError`, exit 1, after
  a merge that succeeded, and the command's own `_record_and_push` skipped. It now commits the store's lines and
  returns, exit 0.
* `seldon dispatch once`: the breaker's re-merge and the regate step of `_land_kept_work` end the pass, with the push
  run and the lease released; no later step of the pass runs. (R30's `land_lost` route through `_reap_stale` is
  `tests/test_sel127_release_pass.py`.)
* `OwnCodeMerged` derives from `BaseException`, as `SystemExit` and `KeyboardInterrupt` do (Python docs, "Built-in
  Exceptions"): a control signal that passes through every bulkhead (`except Exception`) on its way to the pass, so no
  step added later can contain it by accident (Nygard, *Release It!*, 2007).
"""
from __future__ import annotations

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import RESEARCH_YAML, add_task, make_project, register, run_cli

#: What each fake own-code merge says it moved.
MOVED = ["seldon/commands/dispatch.py"]


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


def _lease_held(p) -> bool:
    return D.flock_held(D.config_path(p, D.load_dispatch_config(p)["lease_file"]))


def _spy(monkeypatch, mod, name, calls: list):
    real = getattr(mod, name)
    monkeypatch.setattr(mod, name, lambda *a, **k: calls.append(name) or real(*a, **k))


# ================================================================================== `dispatch regate <task>`

@pytest.mark.usefixtures("neo4j_available")
@pytest.mark.parametrize("route", ["regate", "land_lost"])
def test_dispatch_regate_whose_merge_changed_seldons_own_code_exits_0_and_commits_the_stores_lines(
        tmp_path, neo4j_driver, clean_test_db, dc, monkeypatch, route):
    p = make_project(tmp_path)
    add_task(p, "sel145_regate", "")
    tid = register(p, neo4j_driver, dc, "sel145_regate", "2026-12-06T00:00:00Z")

    def own_code_merge(*a, **k):
        raise S.OwnCodeMerged(tid, MOVED)
    if route == "regate":
        monkeypatch.setattr(W, "lost_candidates", lambda *a, **k: [])
        monkeypatch.setattr(W, "regate", own_code_merge)
    else:
        monkeypatch.setattr(W, "lost_candidates", lambda *a, **k: [
            {"task_id": tid, "finish": {"outcome": "holder_gone"}, "held": None,
             "landing": {"landable": True, "stem": "sel145_regate", "missing": []}}])
        monkeypatch.setattr(W, "land_lost", own_code_merge)
    pushed: list = []
    _spy(monkeypatch, S, "_record_and_push", pushed)
    res = run_cli(p, dispatch_group, ["regate", tid])     # catch_exceptions=False: an UnboundLocalError is raised here
    assert res.exit_code == 0, res.output
    assert f"merged {tid[:8]}" in res.output and "AD-037-R29" in res.output
    assert pushed == ["_record_and_push"], "the store's lines are committed and pushed before the command returns"
    assert not _lease_held(p)


# ======================================================================== `dispatch once`, `_land_kept_work`

@pytest.mark.usefixtures("neo4j_available")
@pytest.mark.parametrize("step", ["remerge_breaker_green", "regate"])
def test_dispatch_once_ends_the_pass_when_a_kept_work_step_merges_seldons_own_code(
        tmp_path, neo4j_driver, clean_test_db, monkeypatch, step):
    p = make_project(tmp_path)
    tid = "f" * 36

    def own_code_merge(*a, **k):
        raise S.OwnCodeMerged(tid, MOVED)
    monkeypatch.setattr(W, step, own_code_merge)
    later: list = []
    # SEL-276: these merges run once the filing lock is released, so what must not follow them is the rest of the pass
    # from there; the sweep, the redrive, the reconcile and the cadence have run already.
    for mod, name in ((W, "land_lost_pending"), (S, "_main_red_regate"), (S, "_record_pending"),
                      (S, "_verdict_work"), (S, "_launch_gates"), (S, "_launch_inplace")):
        _spy(monkeypatch, mod, name, later)
    if step == "remerge_breaker_green":
        _spy(monkeypatch, W, "regate", later)
    pushed: list = []
    _spy(monkeypatch, S, "_push_unless_tried", pushed)
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    assert f"pass ended after merging {tid[:8]}" in res.output and "AD-037-R29" in res.output
    assert "NOT done" not in res.output, "the signal was contained as a failure of the step"
    assert later == [], f"the pass went on after its own-code merge: {later}"
    assert pushed == ["_push_unless_tried"]
    assert not _lease_held(p)


# ================================================================================================ the signal's class

def test_own_code_merged_is_not_an_exception_so_no_except_exception_contains_it():
    assert issubclass(S.OwnCodeMerged, BaseException) and not issubclass(S.OwnCodeMerged, Exception)
    with pytest.raises(S.OwnCodeMerged):
        try:
            raise S.OwnCodeMerged("a" * 36, MOVED)
        except Exception:                                               # noqa: BLE001  (the bulkhead under test)
            pytest.fail("an `except Exception` step contained OwnCodeMerged")


def test_a_pass_step_that_reports_every_exception_passes_own_code_merged_through(monkeypatch):
    """`_record_pending` is a real bulkhead of the pass: it prints any `Exception` as "gate record: NOT done" and
    returns. `W.record_pending` makes no `pass_made` merge today; were one added, the signal would still end the pass
    (the latent case REVIEW-013 F-01 named)."""
    def own_code_merge(*a, **k):
        raise S.OwnCodeMerged("b" * 36, MOVED)
    monkeypatch.setattr(W, "record_pending", own_code_merge)
    with pytest.raises(S.OwnCodeMerged):
        S._record_pending(None, {}, None, "neo4j", None, {})
