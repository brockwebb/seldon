"""`seldon release status | build | promote | rollback`, and the pass's promotion step (SEL-114 Part B, AD-037-R27).

`current` moves only after a candidate has been built and has passed a smoke run in every registered repository: the
consumers then start their next process on it, and a held candidate leaves them on the last release that passed. The
step runs in seldon's own pass, under its pass lease, before the pass launches anything (`promote_if_due`); the commands
are the operator's view and hand, and run from the checkout as `python -m seldon release ...` they work when a release
is broken (`python -m seldon` is never repinned, AD-037-R26).

The smoke reads and writes nothing tracked: under the candidate, import every module of the package in one process,
then run `dispatch status` in every registered repository that dispatches. A repository whose `seldon.yaml` has no
`dispatch:` block runs no dispatcher, so no seldon process there can be broken by a release; it is skipped and named.
Measured 2026-12-03 (`docs/evidence/sel114/`): `dispatch status` exits 0 in all eight dispatching repositories in 6 to
24 s each, leaves every tree unchanged, and exits 1 in icsp_notebook ("no `dispatch:` block").
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import click
import yaml

from seldon import release as REL

#: The repository key `release_held` names when the import of every module failed, before any repository ran.
IMPORT_STEP = "(import every module)"
#: Seconds one smoke command may run. Basis: `dispatch status` took 6 to 24 s in each of the eight dispatching
#: repositories on 2026-12-03 (`docs/evidence/sel114/status_probe.txt`; the whole smoke of this branch took 191 s,
#: `promotion_probe.txt`); 300 s is more than ten times the slowest.
#: A named constant and not a `seldon.yaml` key on purpose: a key the pass that merges this task does not know would
#: stop that pass at its sweep (the 11-29 case this task closes); moving it to config is safe after the first promotion.
SMOKE_TIMEOUT_S = 300
#: Python run under the candidate: import every module, print where `seldon` came from.
IMPORT_ALL = ("import importlib, pkgutil, seldon\n"
              "names = [m.name for m in pkgutil.walk_packages(seldon.__path__, 'seldon.')"
              " if not m.name.endswith('__main__')]\n"
              "for n in names:\n    importlib.import_module(n)\n"
              "print(seldon.__file__)\n")


# ============================================================================================ the registered list

def registered_repositories(checkout) -> dict:
    """`{name: path}` of every registered repository, from the ONE list: seldon's `seldon.yaml`
    `prior_art.internal_roots_from` (`<file>#<dotted.key>`, factory's `portfolio.repositories`, SEL-052), each path
    relative to the file that holds it. A missing or malformed reference raises: promotion without the list would
    smoke nobody."""
    checkout = Path(checkout)
    cfg = yaml.safe_load((checkout / "seldon.yaml").read_text(encoding="utf-8")) or {}
    ref = ((cfg.get("prior_art") or {}).get("internal_roots_from"))
    if not isinstance(ref, str) or "#" not in ref:
        raise REL.ReleaseError(f"{checkout}/seldon.yaml prior_art.internal_roots_from is {ref!r}, not "
                               f"`<file>#<dotted.key>`: the registered repositories cannot be read")
    rel, dotted = ref.split("#", 1)
    target = (checkout / os.path.expanduser(rel)).resolve()
    if not target.is_file():
        raise REL.ReleaseError(f"prior_art.internal_roots_from names {target}, which does not exist")
    node = yaml.safe_load(target.read_text(encoding="utf-8"))
    for key in dotted.split("."):
        if not isinstance(node, dict) or key not in node:
            raise REL.ReleaseError(f"{target} has no key {dotted!r}")
        node = node[key]
    if not isinstance(node, dict):
        raise REL.ReleaseError(f"{target}#{dotted} is not a `{{name: path}}` map")
    return {str(name): (target.parent / os.path.expanduser(str(path))).resolve() for name, path in node.items()}


def _dispatches(repo: Path) -> bool:
    path = repo / "seldon.yaml"
    if not path.is_file():
        return False
    return isinstance((yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("dispatch"), dict)


# ======================================================================================================= the smoke

def _last_line(text: str) -> str:
    lines = [x for x in (text or "").splitlines() if x.strip()]
    return lines[-1].strip()[:400] if lines else ""


def _base_env() -> dict:
    """The environment a smoke command starts from: this process's, without a release it may itself run."""
    return {k: v for k, v in os.environ.items()
            if k not in (REL.RELEASE_ENV, REL.PINNED_ENV, REL.ASSERT_ENV, REL.UNPINNED_ENV, "PYTHONPATH")}


def smoke(root: Path, sha: str, repos: dict, python: str = sys.executable) -> dict:
    """Run the candidate at `root`: every module imported, then `dispatch status` in each dispatching repository.

    `{ok, repository, last_line, exit_code, ran, skipped}`; on the first failure it stops and names it."""
    env = REL.child_env(root, sha, _base_env())
    ran, skipped = [], []

    def failed(repository, last_line, code):
        return {"ok": False, "repository": repository, "last_line": last_line, "exit_code": code, "ran": ran,
                "skipped": skipped}
    try:
        r = subprocess.run([python, "-P", "-c", IMPORT_ALL], cwd=root, env=env, capture_output=True, text=True,
                           timeout=SMOKE_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        # SEL-127 (REVIEW-011 F-03): a held candidate, like every other failure of the smoke.
        return failed(IMPORT_STEP, f"importing every module ran past {SMOKE_TIMEOUT_S} s", None)
    if r.returncode != 0:
        return failed(IMPORT_STEP, _last_line(r.stderr or r.stdout), r.returncode)
    where = Path(r.stdout.strip().splitlines()[-1]).resolve()
    if Path(root).resolve() not in where.parents:
        return failed(IMPORT_STEP, f"`import seldon` resolved to {where}, not the candidate at {root}", 0)
    for name, repo in sorted(repos.items()):
        if not repo.is_dir():
            return failed(name, f"{repo} is not on this machine", None)
        try:
            dispatches = _dispatches(repo)
        except (OSError, UnicodeDecodeError, yaml.YAMLError) as exc:
            # SEL-127 (REVIEW-011 F-03): a repository whose `seldon.yaml` cannot be read cannot be smoked, so the
            # candidate is held naming it; before, the error ended seldon's pass and every later pass repeated it.
            return failed(name, f"{repo}/seldon.yaml cannot be read: {type(exc).__name__}: "
                                f"{' '.join(str(exc).split())[:300]}", None)
        if not dispatches:
            skipped.append({"repository": name, "why": "no `dispatch:` block: no dispatcher runs seldon there"})
            continue
        try:
            r = subprocess.run([python, "-P", "-m", "seldon", "dispatch", "status"], cwd=repo,
                               env={**env, REL.ASSERT_ENV: str(root)}, capture_output=True, text=True,
                               stdin=subprocess.DEVNULL, timeout=SMOKE_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            return failed(name, f"`dispatch status` ran past {SMOKE_TIMEOUT_S} s", None)
        if r.returncode != 0:
            return failed(name, _last_line(r.stderr) or _last_line(r.stdout), r.returncode)
        ran.append(name)
    return {"ok": True, "repository": None, "last_line": None, "exit_code": 0, "ran": ran, "skipped": skipped}


# ===================================================================================================== promotion

def rolled_back(checkout, sha: str, repository: str | None = None) -> bool:
    """REVIEW-016 F-03: did a person last take release `sha` off `repository`'s link, or off `current` (None)?

    Read from seldon's own store, where the by-hand verbs write (`_record_by_hand`): a `release_rolled_back` from `sha`
    says yes, a later `release promote` of it by hand says no. A pass that finds the rolled-back release newest would
    otherwise put it back at once: the gate or smoke that passed it the first time passes it again, and what he saw is
    what they did not. A fix is a newer commit, which this does not hold."""
    from seldon.core.events import read_events
    off = False
    for e in read_events(Path(checkout)):
        p = e.get("payload") or {}
        if p.get("by") != "command" or p.get("repository") != repository:
            continue
        if e.get("event_type") == REL.EVENT_RELEASE_ROLLED_BACK and p.get("from") == sha:
            off = True
        elif e.get("event_type") in (REL.EVENT_RELEASE_PROMOTED, REL.EVENT_RELEASE_PINNED) and p.get("to") == sha:
            off = False
    return off


def promote_if_due(checkout, branch: str, home_dir, record, notify, held_before, smoke_fn=smoke) -> dict:
    """The pass's step: build, smoke and promote the newest package commit on `branch` when `current` is not it.

    `record(event_type, payload)` writes an event; `notify(payload)` rings the operator once per held candidate;
    `held_before(sha)` says whether this candidate was already held (it is not smoked again: a fix is a new commit,
    or `seldon release promote <sha>` by hand); one he rolled `current` back from is left off likewise
    (:func:`rolled_back`). Returns `{outcome, sha, ...}`; outcome is `current`, `promoted`, `held`, `held_before` or
    `rolled_back`."""
    checkout, home_dir = Path(checkout), Path(home_dir)
    sha = REL.newest_package_commit(checkout, branch)
    if sha is None:
        raise REL.ReleaseError(f"no commit on {branch} in {checkout} touches {', '.join(REL.PACKAGE_PATHS)}")
    was = REL.current(home_dir)
    if was is not None and was.name == sha:
        return {"outcome": "current", "sha": sha}
    if held_before(sha):
        return {"outcome": "held_before", "sha": sha}
    if rolled_back(checkout, sha):
        return {"outcome": "rolled_back", "sha": sha}
    return _build_smoke_promote(checkout, sha, home_dir, record, notify, smoke_fn, was)


def _said(exc: BaseException) -> str:
    """An exception as the one line a `release_held` record carries: its type, unless it is a ReleaseError (whose
    message already says what failed)."""
    text = " ".join(str(exc).split())
    return (text if isinstance(exc, REL.ReleaseError) else f"{type(exc).__name__}: {text}")[:400]


def _build_smoke_promote(checkout, sha, home_dir, record, notify, smoke_fn, was) -> dict:
    """Build, smoke, promote, then remove old releases.

    SEL-127 (REVIEW-011 F-03): every failure of the build, of reading the registered list and of the smoke is a held
    candidate, recorded and notified once (Nygard, *Release It!*, 2007: a bulkhead keeps a failure in one step of a
    loop inside that step). Before, only a `ReleaseError` was; a timeout, an unparseable `seldon.yaml` or a refused
    rename ended seldon's pass before it ran, the candidate was never recorded `held`, and every following pass failed
    the same way. The broad catches below are that bulkhead: each one records what it caught, none swallows it."""
    started = time.monotonic()
    try:
        root = REL.build(checkout, sha, home_dir)
    except Exception as exc:                                        # noqa: BLE001  (held with the error, F-03)
        return _hold(record, notify, sha, "(build)", _said(exc), None, was)
    record(REL.EVENT_RELEASE_BUILT, {"sha": sha, "root": str(root), "source": str(Path(checkout).resolve()),
                                     "seconds": round(time.monotonic() - started, 3)})
    try:
        repos = registered_repositories(checkout)
    except Exception as exc:                                        # noqa: BLE001  (held with the error, F-03)
        return _hold(record, notify, sha, "(registered repositories)", _said(exc), None, was)
    # SEL-161 (AD-037-R33): every consumer that can run its own trial is pinned to what it runs now BEFORE `current`
    # moves, so this promotion reaches seldon and the followers only; the pinned move at their own trials (R34).
    try:
        pinned = pin_newcomers(checkout, home_dir, repos, was, record)
    except Exception as exc:                                        # noqa: BLE001  (held with the error, F-03)
        return _hold(record, notify, sha, "(pin consumers)", _said(exc), None, was)
    followers = {n: p for n, p in repos.items() if n not in pinned}
    try:
        result = smoke_fn(root, sha, followers)
    except Exception as exc:                                        # noqa: BLE001  (held with the error, F-03)
        return _hold(record, notify, sha, "(smoke)", _said(exc), None, was)
    if not result["ok"]:
        return _hold(record, notify, sha, result["repository"], result["last_line"], result["exit_code"], was)
    moved = REL.promote(home_dir, sha)
    record(REL.EVENT_RELEASE_PROMOTED, {**moved, "smoke": {"ran": result["ran"], "skipped": result["skipped"]},
                                        "pinned": sorted(pinned)})
    return {"outcome": "promoted", "sha": sha, **moved, "retention": retain(checkout, home_dir, repos, record)}


# ================================================================================= consumers pinned (R33)

def gated(repo: Path) -> bool:
    """Whether `repo` declares a gate seldon can run on a candidate: a `dispatch:` block with a non-empty
    `gate_command`. One that does not stays on promotion at merge (the task's stop condition): squiddy,
    ai-readiness-kg and arnold on 2026-12-09 (`docs/evidence/sel161/observed.md` section 2)."""
    path = Path(repo) / "seldon.yaml"
    if not path.is_file():
        return False
    block = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("dispatch")
    command = block.get("gate_command") if isinstance(block, dict) else None
    return isinstance(command, str) and bool(command.strip())


def pin_newcomers(checkout, home_dir, repos: dict, was, record) -> set:
    """The names of every registered repository with a consumer link after this call. A gated repository (not
    seldon's own checkout) with no link yet is pinned to `was`, the release it runs now, with one `release_pinned`
    (`by: first`); with no release promoted yet (`was` None) nothing is pinned, and the first promotion reaches all.

    SEL-273 (REVIEW-016 F-11): a link that points at no release is recorded (`release_link_broken`) and passed over.
    That repository runs `current`, so it is not in the returned set, and this promotion is smoked in it. It raised,
    and one broken link held every later promotion for everyone. The link is left for `seldon release promote <sha>
    --repository <name>` or `rollback --repository <name>`: which release it should run is not this pass's to say."""
    own = Path(checkout).resolve()
    out = set()
    for name, repo in sorted(repos.items()):
        if Path(repo).resolve() == own:
            continue
        try:
            linked = REL.consumer_release(home_dir, repo) is not None
        except REL.ReleaseError as exc:
            record(REL.EVENT_RELEASE_LINK_BROKEN, {"repository": name, "path": str(Path(repo).resolve()),
                                                   "error": _said(exc)})
            continue
        if linked:
            out.add(name)
            continue
        if was is None or not Path(repo).is_dir() or not gated(repo):
            continue
        moved = REL.pin_consumer(home_dir, repo, was.name)
        record(REL.EVENT_RELEASE_PINNED, {"repository": name, "path": str(Path(repo).resolve()), **moved,
                                          "by": "first"})
        out.add(name)
    return out


def follow_current(home_dir, repo, record, why: str) -> dict | None:
    """SEL-161 (AD-037-R35): a pinned consumer whose own `seldon.yaml` its release cannot read (AD-037-R32's other
    side) moves to `current`: its main already asks for a newer seldon, and every pass it stays refuses. `{from, to}`
    and one `release_pinned` (`by: config_unreadable`), or None when it has no link or already runs `current`."""
    pinned, cur = REL.readable_consumer_release(home_dir, repo), REL.current(home_dir)
    if pinned is None or cur is None or pinned.name == cur.name:
        return None
    moved = REL.pin_consumer(home_dir, repo, cur.name)
    record(REL.EVENT_RELEASE_PINNED, {"repository": Path(repo).resolve().name, "path": str(Path(repo).resolve()),
                                      **moved, "by": "config_unreadable", "why": why[:400]})
    return moved


# ================================================================================= the trial at stated times (R34)

#: SEL-161 (AD-037-R34): where the stated times are configured: `release.rollout_at_utc` in seldon's own `seldon.yaml`,
#: a list of "HH:MM" in UTC. Top-level `release:` for SEL-127's reason (no loader validates top-level keys, so the
#: release running when the key merges reads past it). The value's basis is written beside it there.
ROLLOUT_KEY = "rollout_at_utc"


def rollout_times(checkout) -> list:
    """`[(hour, minute)]`, sorted, from `release.rollout_at_utc`. Missing or malformed raises: a consumer is never
    moved on a guessed time, and the trial is said not to run on every pass until it is set."""
    path = Path(checkout) / "seldon.yaml"
    cfg = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    block = cfg.get(RETENTION_BLOCK)
    value = block.get(ROLLOUT_KEY) if isinstance(block, dict) else None
    bad = REL.ReleaseError(f"{path} `{RETENTION_BLOCK}.{ROLLOUT_KEY}` is {value!r}, not a non-empty list of \"HH:MM\" "
                           f"in UTC: no consumer is moved until it is set (SEL-161)")
    if not isinstance(value, list) or not value:
        raise bad
    out = set()
    for item in value:
        if not isinstance(item, str) or len(item.split(":")) != 2:
            raise bad
        h, m = item.split(":")
        if not (h.isdigit() and m.isdigit() and len(m) == 2 and 0 <= int(h) < 24 and 0 <= int(m) < 60):
            raise bad
        out.add((int(h), int(m)))
    return sorted(out)


def slot(times: list, now: datetime) -> str:
    """The newest stated time at or before `now` (UTC), as `YYYY-MM-DDTHH:MM:00Z`: the slot a trial belongs to."""
    now = now.astimezone(timezone.utc)
    for day in (now, now - timedelta(days=1)):
        for h, m in reversed(times):
            at = day.replace(hour=h, minute=m, second=0, microsecond=0)
            if at <= now:
                return at.strftime("%Y-%m-%dT%H:%M:%SZ")
    raise REL.ReleaseError(f"no stated time in {times!r}")


def seldon_commits(checkout, frm: str | None, to: str) -> list:
    """The package commits in release `to` that release `frm` does not have, newest first (`git log frm..to`)."""
    rng = f"{frm}..{to}" if frm else to
    r = subprocess.run(["git", "-C", str(checkout), "log", "--format=%H", rng, "--", *REL.PACKAGE_PATHS],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise REL.ReleaseError(f"git log {rng} in {checkout}: {(r.stderr or r.stdout).strip()[-300:]}")
    return r.stdout.split()


def _registered_name(seldon_checkout, repo: Path) -> str:
    for name, path in registered_repositories(seldon_checkout).items():
        if Path(path).resolve() == repo:
            return name
    return repo.name


def trial_due(project_dir, *, home_dir, seldon_checkout, now: datetime, tried) -> dict | None:
    """The release trial due in this repository now, `{slot, name, candidate, pinned}`, or None (`trial_if_due` says
    when). SEL-294 (AD-034-R72): a pass asks this before it starts main's child, and the child asks it again."""
    project_dir, home_dir = Path(project_dir).resolve(), Path(home_dir)
    pinned = REL.readable_consumer_release(home_dir, project_dir)     # a broken link runs `current` already (SEL-273)
    if pinned is None:
        return None
    cand = REL.current(home_dir)
    if cand is None or cand.name == pinned.name:
        return None
    at = slot(rollout_times(seldon_checkout), now)
    if tried(at):
        return None
    name = _registered_name(seldon_checkout, project_dir)
    if rolled_back(seldon_checkout, cand.name, name):
        click.echo(f"release trial: not run: {name} was rolled back from {cand.name[:12]} by hand; it stays on "
                   f"{pinned.name[:12]} until a newer release or `seldon release promote {cand.name[:12]} --repository "
                   f"{name}`", err=True)
        return None
    return {"slot": at, "name": name, "candidate": cand, "pinned": pinned}


def _when(stamp: str) -> datetime:
    return datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))


def _arrived(checkout, commit: str, merged_at: str | None, events: list) -> tuple:
    """`(when, shas)`: when `current` came to be a release that brings `commit`, and every release it has named since,
    newest first; `(None, [])` while it has not. Read from seldon's promotions and by-hand moves of `current`.

    A pass's promotion after the merge was recorded is that merge's release, whatever the containment test says of it:
    seldon promotes its branch's newest package commit, and a merge and a promotion never overlap (both hold seldon's
    pass lease). Reading it this way lets a fault in that test still ring (squiddy SQ-285, 2026-12-26). Every other
    release counts when it holds `commit` (`REL.holds`): an earlier one, any for a `commit` with no recorded merge, and
    one a person moved `current` to (`by: command`), since `release rollback` goes back to an older release and
    `release promote <sha>` takes any commit (SEL-340, REVIEW-024 F-03)."""
    since, shas = None, []
    for e in reversed(events):
        p = e.get("payload") or {}
        if e.get("event_type") not in (REL.EVENT_RELEASE_PROMOTED, REL.EVENT_RELEASE_ROLLED_BACK) \
                or p.get("repository") is not None or not p.get("to"):
            continue
        at = _when(e["timestamp"])
        by_pass = e["event_type"] == REL.EVENT_RELEASE_PROMOTED and p.get("by") != "command"
        if not (by_pass and merged_at and at > _when(merged_at)) and not REL.holds(checkout, commit, p["to"]):
            break
        since = at
        shas.append(p["to"])
    return since, shas


def release_ahead(project_dir, commit: str, *, merged_at: str | None, running_sha: str, home_dir, seldon_checkout,
                  branch: str, seldon_events: list, own_events) -> str | None:
    """SEL-334 (AD-037-R37 as amended): what a repository whose pass runs release `running_sha`, which lacks `commit`,
    still waits for, in words; None when the event that would have brought it has passed, so the hold is not a wait.

    No link: seldon's next promotion. A link: that, and then this repository's trial (AD-037-R34) of a slot that began
    after it. `merged_at` is when seldon recorded the merge, None for a commit the header names itself. `own_events()`
    reads this repository's store, called only for a pinned one. Whatever cannot be read raises, and the caller counts
    the hold: not knowing is not waiting."""
    if not REL.holds(seldon_checkout, commit, branch, live=True):
        return None                                  # not on the branch releases come from: none will ever hold it
    since, shas = _arrived(seldon_checkout, commit, merged_at, seldon_events)
    if since is None:
        return f"seldon's next release: `current` does not hold {commit[:12]} yet"
    project_dir = Path(project_dir).resolve()
    if REL.readable_consumer_release(home_dir, project_dir) is None or running_sha in shas:
        return None
    if any(e.get("event_type") == REL.EVENT_RELEASE_TRIAL and _when(e["payload"]["slot"]) > since for e in own_events()):
        return None
    rollout_times(seldon_checkout)                   # raises when no trial can come at all
    if rolled_back(seldon_checkout, shas[0], _registered_name(seldon_checkout, project_dir)):
        return None                                  # `trial_due` runs no trial of a release a person took off
    return (f"this repository's release trial (AD-037-R34): `current` has held {commit[:12]} since "
            f"{since.strftime('%Y-%m-%dT%H:%M:%SZ')}")


def trial_if_due(project_dir, cfg: dict, *, home_dir, seldon_checkout, now: datetime, record, tried, notify,
                 smoke_fn=smoke, gate_fn=None, extra: dict | None = None) -> dict | None:
    """SEL-161 (AD-037-R34), a consumer's pass's step: at the first pass at or after a stated time, a pinned consumer
    whose release is not `current` runs `current` (the candidate) in its own repository, `dispatch status` and then
    its declared gate in a scratch checkout of its main, under the candidate. A pass moves its link to the candidate;
    a failure leaves it where it is, writes one `release_trial` naming the failed test files and the seldon commits
    in the candidate, and notifies once. One trial per slot (`tried(slot)` reads this repository's records).

    None when there is nothing to do: no link (seldon itself, or a follower), already on `current`, or this slot
    already tried. A scratch checkout another run holds (`ScheduledBusy`) is raised and nothing is recorded, so the
    next pass tries again; any other failure is recorded as outcome `error` for the slot, and notified. `extra` is
    added to the record (SEL-294: `slot_wait_s`)."""
    from seldon.commands import dispatch_gate as GATE
    project_dir, home_dir = Path(project_dir).resolve(), Path(home_dir)
    due = trial_due(project_dir, home_dir=home_dir, seldon_checkout=seldon_checkout, now=now, tried=tried)
    if due is None:
        return None
    at, name, cand, pinned = due["slot"], due["name"], due["candidate"], due["pinned"]
    out = {**(extra or {}), "slot": at, "repository": name, "candidate": cand.name, "from": pinned.name,
           "commits": seldon_commits(seldon_checkout, pinned.name, cand.name)}
    started = time.monotonic()
    try:
        sm = smoke_fn(cand, cand.name, {name: project_dir})
        if not sm["ok"]:
            out.update({"outcome": "fail", "step": "smoke", "failed_files": [], "last_line": sm["last_line"],
                        "exit_code": sm["exit_code"], "main": None, "log_path": None})
        else:
            g = (gate_fn or GATE.trial_gate)(project_dir, cfg, cand, cand.name)
            out.update({"outcome": "pass" if g["ok"] else "fail", "step": "gate", "gate_outcome": g["outcome"],
                        "failed_files": list(g["failed_files"]), "exit_code": g["exit_code"],
                        "tests_run": g.get("tests_run"), "main": g["commit"], "log_path": g["log_path"],
                        "last_line": None if g["ok"] else (_last_line(g.get("tail") or "") or None)})
    except GATE.ScheduledBusy:
        raise
    except Exception as exc:                                        # noqa: BLE001  (recorded and notified below)
        out.update({"outcome": "error", "step": "trial", "failed_files": [], "last_line": _said(exc),
                    "exit_code": None, "main": None, "log_path": None})
    out["seconds"] = round(time.monotonic() - started, 3)
    record(REL.EVENT_RELEASE_TRIAL, out)
    if out["outcome"] == "pass":
        moved = REL.pin_consumer(home_dir, project_dir, cand.name)
        record(REL.EVENT_RELEASE_PINNED, {"repository": name, "path": str(project_dir), **moved, "by": "trial",
                                          "slot": at})
    else:
        notify(out)
    return out


# ===================================================================================================== retention

#: SEL-127 (AD-037-R27 as amended): where the number of releases kept is configured: the top-level `release:` block
#: of seldon's own `seldon.yaml`, key `keep`. A top-level block because no loader validates seldon.yaml's top-level
#: keys (`seldon.config.load_project_config` checks `event_store:` alone), so the release that is running when this
#: key merges reads past it; a key under `dispatch:` is refused by that code (the 11-29 "unknown key(s)" failure).
RETENTION_BLOCK = "release"
RETENTION_KEY = "keep"


def retention_keep(checkout) -> int:
    """`release.keep` from `checkout/seldon.yaml`: how many of the newest releases a promotion keeps beyond `current`,
    `previous` and the leased. Missing or not an integer of at least 1 raises: nothing is removed on a guess."""
    path = Path(checkout) / "seldon.yaml"
    cfg = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    block = cfg.get(RETENTION_BLOCK)
    keep = block.get(RETENTION_KEY) if isinstance(block, dict) else None
    if isinstance(keep, bool) or not isinstance(keep, int) or keep < 1:
        raise REL.ReleaseError(f"{path} `{RETENTION_BLOCK}.{RETENTION_KEY}` is {keep!r}, not an integer of at least 1: "
                               f"no release is removed until it is set (SEL-127)")
    return keep


def leased_releases(repos: dict) -> set:
    """The releases a live lease names in any registered repository that dispatches (`_leases`: the pass lease and
    every live worktree lease). A repository whose leases cannot be read raises: a release some process there may
    be running is never removed on a guess."""
    out = set()
    for name, repo in sorted(repos.items()):
        if not repo.is_dir() or not _dispatches(repo):
            continue
        for lease in _leases(repo):
            if lease.get("error"):
                raise REL.ReleaseError(f"the leases of {name} cannot be read: {lease['error']}")
            if lease.get("release"):
                out.add(lease["release"])
    return out


def retain(checkout, home_dir, repos: dict, record) -> dict:
    """After a promotion: remove every release but `current`, `previous`, the leased and the newest `release.keep`
    (`REL.prune`). `{removed, kept, failed}`, or `{skipped: why}` when the count or the leases cannot be read; one
    `release_removed` record when anything was removed or failed to be. Never raises: the promotion has happened, and
    a retention that cannot run leaves the releases as they were, which is the state before SEL-127."""
    try:
        keep = retention_keep(checkout)
        leased = leased_releases(repos)
        out = REL.prune(home_dir, keep, leased)
    except Exception as exc:                                        # noqa: BLE001  (returned and printed, never lost)
        return {"skipped": _said(exc)}
    if out["removed"] or out["failed"]:
        record(REL.EVENT_RELEASE_REMOVED, {**out, "keep": keep, "leased": sorted(leased)})
    return out


def _hold(record, notify, sha, repository, last_line, code, was) -> dict:
    payload = {"sha": sha, "repository": repository, "last_line": last_line, "exit_code": code,
               "current": was.name if was is not None else None}
    record(REL.EVENT_RELEASE_HELD, payload)
    notify(payload)
    return {"outcome": "held", **payload}


# ================================================================================================= the commands

def _checkout_option(f):
    f = click.option("--checkout", type=click.Path(file_okay=False, path_type=Path), default=None,
                     help="seldon's checkout (default: the one this code was built from)")(f)
    return click.option("--branch", default=None, help="the branch releases come from (default: dispatch.branch)")(f)


def _where(checkout, branch) -> tuple:
    checkout = Path(checkout) if checkout else REL.source_checkout()
    if branch is None:
        from seldon.core import dispatch as D
        branch = D.load_dispatch_config(checkout)["branch"]
    return checkout, branch


@click.group("release")
def release_group():
    """Releases of seldon: what `current` names, building, promoting and rolling back (SEL-114, AD-037-R27)."""


def _leases(repo: Path) -> list:
    """What each live lease in `repo` names as its release (`release` absent: a holder from before SEL-114, or one
    that runs the live checkout)."""
    from seldon.core import dispatch as D
    try:
        cfg = D.load_dispatch_config(repo)
    except Exception as exc:                                        # noqa: BLE001  (shown in the status line)
        return [{"lease": None, "error": f"{type(exc).__name__}: {str(exc)[:200]}"}]
    out = []
    lease_file = D.config_path(repo, cfg["lease_file"])
    body = D.read_lease(lease_file)
    if body.get("holder") and D.flock_held(lease_file):
        out.append({"lease": "pass", "task": body.get("task"), "release": body.get("release")})
    # SEL-294 (AD-034-R72): main's child runs the release of the pass that started it, for as long as it lives.
    from seldon.commands.dispatch_gate import main_run_path
    path = main_run_path(repo, cfg)
    body = D.read_lease(path)
    if D.worktree_holder_alive(path, body):
        out.append({"lease": "main_run", "task": None, "release": body.get("release")})
    lease_dir = D.config_path(repo, cfg.get("lease_dir", ".seldon/leases"))
    for path in sorted(lease_dir.glob("*.lock")) if lease_dir.is_dir() else []:
        body = D.read_lease(path)
        if body.get("worktree_task") and D.worktree_holder_alive(path, body):
            out.append({"lease": path.stem, "task": body.get("worktree_task"), "release": body.get("release")})
    return out


@release_group.command("status")
@_checkout_option
@click.option("--json", "as_json", is_flag=True)
def release_status(checkout, branch, as_json):
    """`current`, `previous`, the branch's newest package commit, any held candidate, and each live lease's release."""
    from seldon.core.events import read_events
    checkout, branch = _where(checkout, branch)
    home_dir = REL.home()
    cur, prev = REL.current(home_dir), REL.previous(home_dir)
    held = [e["payload"] for e in read_events(checkout) if e.get("event_type") == REL.EVENT_RELEASE_HELD]
    newest = REL.newest_package_commit(checkout, branch)
    held_now = [h for h in held if h.get("sha") == newest and (cur is None or cur.name != newest)]
    repos, pinned, broken = {}, {}, {}
    try:
        for name, repo in registered_repositories(checkout).items():
            repos[name] = _leases(repo) if _dispatches(repo) else []
            try:
                link = REL.consumer_release(home_dir, repo)
            except REL.ReleaseError as exc:
                broken[name] = str(exc)                 # SEL-273: said on its own line; the others are still shown
                continue
            if link is not None:
                pinned[name] = link.name
    except REL.ReleaseError as exc:
        repos = {"error": str(exc)}
    out = {"home": str(home_dir), "current": cur.name if cur else None, "previous": prev.name if prev else None,
           "newest_package_commit": newest, "held": held_now[-1] if held_now else None, "repositories": repos,
           "pinned": pinned, "broken_links": broken, "running": REL.running()}
    if as_json:
        click.echo(json.dumps(out, indent=1, default=str))
        return
    click.echo(f"releases: {out['home']}")
    click.echo(f"current:  {out['current'] or '(none promoted: every process runs the live checkout)'}")
    click.echo(f"previous: {out['previous'] or '-'}")
    click.echo(f"newest package commit on {branch}: {newest}"
               + ("" if cur and cur.name == newest else "  (not yet current)"))
    if out["held"]:
        click.echo(f"HELD: {newest[:12]} failed its smoke in {out['held']['repository']}: {out['held']['last_line']}")
    if "error" in repos:
        click.echo(f"repositories: {repos['error']}", err=True)
        return
    for name in sorted(repos):
        # SEL-161 (AD-037-R33): a pinned repository runs its own link; the rest follow `current` at every promotion.
        if name in broken:
            click.echo(f"  {name}: LINK BROKEN: {broken[name]}; it runs current. Repair it with `seldon release promote "
                       f"<sha> --repository {name}`")
            continue
        click.echo(f"  {name}: " + (f"pinned to {pinned[name]}" if name in pinned
                                    else "follows current (promoted at each seldon merge)"))
    for name, leases in sorted(repos.items()):
        for lease in leases:
            click.echo(f"  {name}: {lease.get('lease')} {str(lease.get('task') or '')[:8]} runs "
                       f"{lease.get('release') or lease.get('error') or 'the live checkout (no release recorded)'}")


@release_group.command("build")
@click.argument("sha", required=False)
@_checkout_option
def release_build(sha, checkout, branch):
    """Build the release of SHA (default: the branch's newest package commit). Promotes nothing."""
    checkout, branch = _where(checkout, branch)
    sha = sha or REL.newest_package_commit(checkout, branch)
    try:
        root = REL.build(checkout, sha, REL.home())
    except REL.ReleaseError as exc:
        raise click.ClickException(str(exc))
    click.echo(f"built {root}")


def _repository_option(f):
    return click.option("--repository", "repository", default=None, metavar="NAME",
                        help="act on this registered repository's own link instead of `current` (SEL-161)")(f)


def _registered(checkout, name: str) -> Path:
    try:
        repos = registered_repositories(checkout)
    except REL.ReleaseError as exc:
        raise click.ClickException(str(exc))
    if name not in repos:
        raise click.ClickException(f"{name!r} is not a registered repository (registered: {', '.join(sorted(repos))})")
    return Path(repos[name]).resolve()


@release_group.command("promote")
@click.argument("sha")
@_checkout_option
@_repository_option
def release_promote(sha, checkout, branch, repository):
    """Build SHA if needed, smoke it in every registered repository, and point `current` at it; refuse if it fails.

    With `--repository NAME`: build SHA if needed, smoke it in that repository alone, and point that repository's own
    link at it (SEL-161, AD-037-R33): the operator's hand, which no stated time or trial gate binds."""
    checkout, branch = _where(checkout, branch)
    home_dir = REL.home()
    try:
        full = REL.resolve_commit(checkout, sha)
    except REL.ReleaseError as exc:
        raise click.ClickException(str(exc))
    if repository is not None:
        _promote_one(checkout, home_dir, full, repository)
        return
    records = []
    out = _build_smoke_promote(checkout, full, home_dir, lambda t, p: records.append((t, p)), lambda p: None,
                               smoke, REL.current(home_dir))
    _record_by_hand(checkout, records)
    if out["outcome"] != "promoted":
        raise click.ClickException(f"{full[:12]} held: {out['repository']}: {out['last_line']}")
    click.echo(f"promoted {out['from'] or '(none)'} -> {out['to']}")
    click.echo(retention_line(out["retention"]), err=bool(out["retention"].get("skipped")))


def retention_line(retained: dict) -> str:
    """One line on what a promotion's retention did (SEL-127)."""
    if retained.get("skipped"):
        return f"release: old releases NOT removed: {retained['skipped']}"
    line = f"release: removed {len(retained['removed'])} old release(s), kept {len(retained['kept'])}"
    if retained["failed"]:
        line += "; could not remove " + ", ".join(f"{f['sha'][:12]} ({f['error']})" for f in retained["failed"])
    return line


def _promote_one(checkout: Path, home_dir: Path, sha: str, name: str) -> None:
    """`release promote SHA --repository NAME`: build, smoke in NAME alone, move NAME's link; refuse on a failure."""
    repo = _registered(checkout, name)
    try:
        root = REL.build(checkout, sha, home_dir)
    except REL.ReleaseError as exc:
        raise click.ClickException(str(exc))
    result = smoke(root, sha, {name: repo})
    if not result["ok"]:
        raise click.ClickException(f"{sha[:12]} not pinned for {name}: {result['repository']}: {result['last_line']}")
    try:
        moved = REL.pin_consumer(home_dir, repo, sha)
    except REL.ReleaseError as exc:
        raise click.ClickException(str(exc))
    _record_by_hand(checkout, [(REL.EVENT_RELEASE_PINNED, {"repository": name, "path": str(repo), **moved})])
    click.echo(f"{name}: pinned {moved['from'] or '(current)'} -> {moved['to']}")


@release_group.command("rollback")
@_checkout_option
@_repository_option
def release_rollback(checkout, branch, repository):
    """Point `current` back at `previous`; with `--repository NAME`, that repository's own link back at its previous."""
    checkout, _ = _where(checkout, branch)
    try:
        if repository is not None:
            moved = {**REL.rollback_consumer(REL.home(), _registered(checkout, repository)), "repository": repository}
        else:
            moved = REL.rollback(REL.home())
    except REL.ReleaseError as exc:
        raise click.ClickException(str(exc))
    _record_by_hand(checkout, [(REL.EVENT_RELEASE_ROLLED_BACK, moved)])
    click.echo(f"rolled back {repository + ' ' if repository else ''}{moved['from']} -> {moved['to']}")


def _record_by_hand(checkout: Path, records: list) -> None:
    """A command's records go to seldon's store as the operator's (the pass's reconcile commits them)."""
    from seldon.core.events import append_event, make_event
    for event_type, payload in records:
        append_event(checkout, make_event(event_type=event_type, actor="human", authority="accepted",
                                          payload={**payload, "by": "command"}))
