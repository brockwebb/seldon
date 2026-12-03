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
    r = subprocess.run([python, "-P", "-c", IMPORT_ALL], cwd=root, env=env, capture_output=True, text=True,
                       timeout=SMOKE_TIMEOUT_S)
    if r.returncode != 0:
        return failed(IMPORT_STEP, _last_line(r.stderr or r.stdout), r.returncode)
    where = Path(r.stdout.strip().splitlines()[-1]).resolve()
    if Path(root).resolve() not in where.parents:
        return failed(IMPORT_STEP, f"`import seldon` resolved to {where}, not the candidate at {root}", 0)
    for name, repo in sorted(repos.items()):
        if not repo.is_dir():
            return failed(name, f"{repo} is not on this machine", None)
        if not _dispatches(repo):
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

def promote_if_due(checkout, branch: str, home_dir, record, notify, held_before, smoke_fn=smoke) -> dict:
    """The pass's step: build, smoke and promote the newest package commit on `branch` when `current` is not it.

    `record(event_type, payload)` writes an event; `notify(payload)` rings the operator once per held candidate;
    `held_before(sha)` says whether this candidate was already held (it is not smoked again: a fix is a new commit,
    or `seldon release promote <sha>` by hand). Returns `{outcome, sha, ...}`; outcome is `current`, `promoted`,
    `held` or `held_before`."""
    checkout, home_dir = Path(checkout), Path(home_dir)
    sha = REL.newest_package_commit(checkout, branch)
    if sha is None:
        raise REL.ReleaseError(f"no commit on {branch} in {checkout} touches {', '.join(REL.PACKAGE_PATHS)}")
    was = REL.current(home_dir)
    if was is not None and was.name == sha:
        return {"outcome": "current", "sha": sha}
    if held_before(sha):
        return {"outcome": "held_before", "sha": sha}
    return _build_smoke_promote(checkout, sha, home_dir, record, notify, smoke_fn, was)


def _build_smoke_promote(checkout, sha, home_dir, record, notify, smoke_fn, was) -> dict:
    started = time.monotonic()
    try:
        root = REL.build(checkout, sha, home_dir)
    except REL.ReleaseError as exc:
        return _hold(record, notify, sha, "(build)", str(exc), None, was)
    record(REL.EVENT_RELEASE_BUILT, {"sha": sha, "root": str(root), "source": str(Path(checkout).resolve()),
                                     "seconds": round(time.monotonic() - started, 3)})
    try:
        repos = registered_repositories(checkout)
    except REL.ReleaseError as exc:
        return _hold(record, notify, sha, "(registered repositories)", str(exc), None, was)
    result = smoke_fn(root, sha, repos)
    if not result["ok"]:
        return _hold(record, notify, sha, result["repository"], result["last_line"], result["exit_code"], was)
    moved = REL.promote(home_dir, sha)
    record(REL.EVENT_RELEASE_PROMOTED, {**moved, "smoke": {"ran": result["ran"], "skipped": result["skipped"]}})
    return {"outcome": "promoted", "sha": sha, **moved}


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
    repos = {}
    try:
        for name, repo in registered_repositories(checkout).items():
            repos[name] = _leases(repo) if _dispatches(repo) else []
    except REL.ReleaseError as exc:
        repos = {"error": str(exc)}
    out = {"home": str(home_dir), "current": cur.name if cur else None, "previous": prev.name if prev else None,
           "newest_package_commit": newest, "held": held_now[-1] if held_now else None, "repositories": repos,
           "running": REL.running()}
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


@release_group.command("promote")
@click.argument("sha")
@_checkout_option
def release_promote(sha, checkout, branch):
    """Build SHA if needed, smoke it in every registered repository, and point `current` at it; refuse if it fails."""
    checkout, branch = _where(checkout, branch)
    home_dir = REL.home()
    try:
        full = REL.resolve_commit(checkout, sha)
    except REL.ReleaseError as exc:
        raise click.ClickException(str(exc))
    records = []
    out = _build_smoke_promote(checkout, full, home_dir, lambda t, p: records.append((t, p)), lambda p: None,
                               smoke, REL.current(home_dir))
    _record_by_hand(checkout, records)
    if out["outcome"] != "promoted":
        raise click.ClickException(f"{full[:12]} held: {out['repository']}: {out['last_line']}")
    click.echo(f"promoted {out['from'] or '(none)'} -> {out['to']}")


@release_group.command("rollback")
@_checkout_option
def release_rollback(checkout, branch):
    """Point `current` back at `previous`."""
    checkout, _ = _where(checkout, branch)
    try:
        moved = REL.rollback(REL.home())
    except REL.ReleaseError as exc:
        raise click.ClickException(str(exc))
    _record_by_hand(checkout, [(REL.EVENT_RELEASE_ROLLED_BACK, moved)])
    click.echo(f"rolled back {moved['from']} -> {moved['to']}")


def _record_by_hand(checkout: Path, records: list) -> None:
    """A command's records go to seldon's store as the operator's (the pass's reconcile commits them)."""
    from seldon.core.events import append_event, make_event
    for event_type, payload in records:
        append_event(checkout, make_event(event_type=event_type, actor="human", authority="accepted",
                                          payload={**payload, "by": "command"}))
